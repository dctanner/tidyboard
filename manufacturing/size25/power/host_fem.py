"""Linear triangular copper-sheet/vertical-barrel DC model. Not thermal or SI signoff.
CLI: python host_fem.py copper.json.gz result.json [max_triangle_area_mm2]
Requires numpy, scipy, shapely >=2, triangle. Geometry from host_copper.py.
"""
import collections,gzip,itertools,json,math,sys,os
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
import shapely as sh
from shapely.geometry import Polygon,Point,box
import triangle

def polys(geom):
    if geom.geom_type=='Polygon':yield geom
    elif hasattr(geom,'geoms'):
        for g in geom.geoms:yield from polys(g)

def assemble(d,area):
    rows=[];cols=[];vals=[];term={};base=0;nd={};roi=box(*d['roi_mm']);snap=float(os.environ.get('FEM_SNAP_MM','0.0001'));bo=float(os.environ.get('FEM_BARREL_MM','0.018'));assert 0<bo<=.020 and 0<=snap<=.0001
    def stamp(a,b,g):rows.extend([a,b,a,b]);cols.extend([a,b,b,a]);vals.extend([g,g,-g,-g])
    for key,items in d['planes'].items():
        net,layer=key.split(':');layer=int(layer);th=d['thickness'][layer]
        raw=[]
        for ring,*holes in items:
            if len(ring)<3:continue
            p=Polygon(ring,[h for h in holes if len(h)>=3]);raw.extend(polys(sh.make_valid(p) if not p.is_valid else p))
        shapes=sh.intersection(sh.union_all(raw,grid_size=.001),roi,grid_size=.001)
        # Nodes at every plated barrel and node of interest; explicit pin connection never inferred by proximity.
        xys=set(tuple(xy) for n,xy,_ in d['vias'] if n==net)|set(tuple(xy) for n,l,xy in d['pins'].values() if n==net and l==layer)
        for p in polys(shapes):
            if p.area<.00001:continue
            p=p.simplify(.0003); points=[];edges=[];holes=[]; idx={}
            def vertex(xy):
                xy=tuple(round(float(v)/snap)*snap for v in xy) if snap else tuple(xy)
                if xy not in idx:idx[xy]=len(points);points.append(xy)
                return idx[xy]
            for ring in [p.exterior,*p.interiors]:
                ids=[vertex(xy) for xy in ring.coords];edges.extend(zip(ids,ids[1:]));
            for ring in p.interiors:holes.append(Polygon(ring).representative_point().coords[0]);
            xmin,ymin,xmax,ymax=p.bounds; here={xy:vertex(xy) for xy in xys if xmin<=xy[0]<=xmax and ymin<=xy[1]<=ymax and p.covers(Point(xy))}
            if not here:continue
            # Prevent a refining mesh from creating singular zero-radius electrodes.
            # 50 um radius lands are smaller than the contacted metal; model those spots as equipotential.
            spots=[]
            for (x,y),i in sorted(here.items()):
                ring=[(round(x+.05*math.cos(a*math.pi/4),6),round(y+.05*math.sin(a*math.pi/4),6)) for a in range(8)]
                if p.covers(Polygon(ring)):
                    ids=[vertex(xy) for xy in ring];spots.extend((i,j) for j in ids)
            inp={'vertices':points,'segments':edges}
            if holes:inp['holes']=holes
            t=triangle.triangulate(inp,f'pQa{area:.5f}'); co=t['vertices'];tr=t['triangles'];v=co[tr];area2=np.abs((v[:,1,0]-v[:,0,0])*(v[:,2,1]-v[:,0,1])-(v[:,1,1]-v[:,0,1])*(v[:,2,0]-v[:,0,0]));assert min(area2)>0
            # P1 Laplace element stiffness: local conductance normalized by copper resistivity (ohm*mm).
            for i in range(3):
                di=v[:,(i+1)%3]-v[:,(i+2)%3]
                for j in range(3):
                    dj=v[:,(j+1)%3]-v[:,(j+2)%3];rows.extend(tr[:,i]+base);cols.extend(tr[:,j]+base);vals.extend(th*(di*dj).sum(axis=1)/(2*area2))
            for i,j in spots:stamp(base+i,base+j,10.) # <2 microohms per spoke after rho scaling
            for xy,i in here.items():nd[net,layer,xy]=base+i
            base+=len(co)
    # Scale fractional layer depths to a conservative 1.6 mm total through barrel; no credit for solder plug conductivity.
    zz=np.array(d['mm_center_depths']);assert len(zz)==len(d['thickness']) in (6,8) and all(np.diff(zz)>0);zz*=1.6/zz[-1]
    for net,xy,bore in d['vias']:
        pts=[(i,nd[net,i,tuple(xy)]) for i in range(len(zz)) if (net,i,tuple(xy)) in nd]; cross=math.pi*bo*(bore+bo)
        for (i,a),(j,b) in zip(pts,pts[1:]):stamp(a,b,cross/(zz[j]-zz[i]))
    for pin,(net,i,xy) in d['pins'].items():
        if (net,i,tuple(xy)) in nd:term[pin]=nd[net,i,tuple(xy)]
    return sp.coo_matrix((vals,(rows,cols)),shape=(base,base)).tocsr(),term

def solve(K,p,d,temp,orientation,source,port_mohm,thickness_factor,distributed=False,extra_ground_pairs=(),contact_stats=False,*,mobile=None,uncut_control=False):
    # Measurements in the hot mated configuration: common plug and CM5 electrode nodes let current redistribute.
    if uncut_control:
        assert mobile and 'U941.18' not in p and d['sha256']=='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a', 'do not bypass the sensor on a cut board'
    sensor=mobile and not uncut_control
    local=sensor and 'R936.1' in p and 'R936.4' in p
    if local:assert 'U941.18' not in p and d['pins']['R936.1'][0]=='FIVE_IN' and d['pins']['R936.4'][0]=='+5V'
    other=['P0+','P1+','P0-','P1-','CC0','CC1','CM+','CM-']+(['IS+','IS-'] if sensor and not local else []);N=K.shape[0];idx={**p,**{r:N+i for i,r in enumerate(other)}};n=N+len(other);I=np.zeros(n); rows=[];cols=[];data=[]
    def R(a,b,r):
        a,b=idx[a],idx[b];g=1/r;rows.extend([a,b,a,b]);cols.extend([a,b,b,a]);data.extend([g,g,-g,-g]);
    if mobile:
        assert (mobile in ('usb7','mobile4.5','full8.5') and distributed) or (mobile=='stress5cm' and not distributed)
    if local:
        # New native force pads only. Kelvin contacts do not carry load. WSK 0.5mΩ, +1% and +350ppm/K at 80°C; extra solder/contact allowance 0.10mΩ total, not a qualified maximum.
        R('R936.1','R936.4',.0005*1.01*(1+.00035*(temp-25))+.00010)
    elif sensor:
        # INA253 package model: 2mΩ internal shunt, 2.5mΩ remaining typical burden;
        # three fingers per side. No Kelvin sense pins used as parallel current leads.
        for pin in (18,19,20):R('U941.'+str(pin),'IS+',.00375)
        for pin in (1,2,3):R('U941.'+str(pin),'IS-',.00375)
        R('IS+','IS-',.002)
    ron0,ron1=(.055,.051) if temp==20 else (.055,.068) # 3.3V RON row for U12 if its VIN falls below 5V; hot full-temperature maxima
    for ip,op in itertools.product((2,3),(14,15)):R(f'U530.{ip}',f'U530.{op}',ron0*4)
    R('U12.2','U12.5',ron1)
    # Suballocate controller/detector current and hot C53 leakage within the 50 mA board allowance.
    I[idx['U12.5']]=-.0007;I[idx['U12.2']]=-.0003;I[idx['U530.5']]=-.001;I[idx['U22.30']]=-.001;I[idx['U12.3']]=.001;I[idx['U530.21']]=.001;I[idx['U22.31']]=.001
    for a,(j,c,u,cc,ron) in enumerate(zip(('J530','J611'),('P0','P1'),('U530.4','U22.30'),(('U530.11','U530.13'),('U22.2','U22.1')),(.600,1.25))):
        for pad in ('A4','A9','B4','B9'):R(j+'.'+pad,c+'+',port_mohm/1000)
        for pad in ('A1','A12','B1','B12'):R(j+'.'+pad,c+'-',port_mohm/1000)
        o=orientation[a];R(u,cc[o],ron);R(j+'.'+'AB'[o]+'5','CC'+str(a),port_mohm/1000)
        load=(.40,.35)[a] if mobile=='mobile4.5' else 1.5
        I[idx[c+'+']]=-load;ic=0 if mobile=='mobile4.5' else (.25,.20)[a];I[idx['CC'+str(a)]]=-ic;I[idx[c+'-']]=load+ic
    for pin,(net,_,_) in d['pins'].items():
        if pin.startswith(('CN1.','CN2.')) and net in ('+5V','GND'):R(pin,'CM+' if net=='+5V' else 'CM-',.09) # what-if, not approval of socket pairing/current
    I[idx['CM+']]=-5;I[idx['CM-']]=5;I[idx['J102.1']]=-.047;I[idx['J102.3']]=.047
    if distributed:
        # Entire 8.50 A rail under the joined budget, including 0.595 A unused capacity deliberately stress-loaded at the fan branch, not a fan rating. 90 mOhm per CM terminal is a sensitivity assumption only.
        I[idx['CM+']]=-2.95;I[idx['CM-']]=2.95
        def pair(pos,neg,amps): I[idx[pos]]-=amps;I[idx[neg]]+=amps
        total={'usb7':7.,'mobile4.5':4.50}.get(mobile,8.50)
        if total==8.50:
            for pp in ('J101.1','J101.2'):pair(pp,'J101.3',.50)
        if mobile!='mobile4.5':pair('U11.4','U11.2',.055)
        pair('U22.30','U22.31',.097)
        pair('J102.1','J102.3',(.945-.047) if total==8.50 else total+I[I<0].sum())  # fan + explicit reserve test load
        assert abs(-I[I<0].sum()-total)<1e-9
    # Optional *additional* simultaneous pack/converter/servo return current on the same solved GND sheets. Does not alter any 5V allocation. Signs are conventional current injected at load return and removed at source return.
    for start,end,amp in extra_ground_pairs:
        assert d['pins'][start][0]==d['pins'][end][0]=='GND' and amp>0
        I[idx[start]]+=amp;I[idx[end]]-=amp
    rho=.01724*(1+.00393*(temp-20));A=sp.block_diag((K*(1000*thickness_factor/rho),sp.csr_matrix((len(other),len(other)))),format='csr')+sp.coo_matrix((data,(rows,cols)),shape=(n,n)).tocsr()
    fixed=[idx['U500.3'],idx['U500.4']];_,lab=sp.csgraph.connected_components(A,directed=False);keep=np.isin(lab,lab[fixed]);assert np.all(keep[I!=0]),'orphan load';keep[fixed]=False;D=np.zeros(n);D[keep]=spsolve(A[keep][:,keep],I[keep]);assert np.all(np.isfinite(D));assert np.max(abs((A@D-I)[keep]))<2e-5
    def v(a):return D[idx[a]]
    result=dict(area_nodes=n,orient=orientation,Cu_C=temp,U500_V=source,each_USB_contact_mohm=port_mohm,Cu_thickness_fraction=thickness_factor,J530_V=source+v('P0+')-v('P0-'),J611_V=source+v('P1+')-v('P1-'),VCONN0_V=source+v('CC0')-v('P0-'),VCONN1_V=source+v('CC1')-v('P1-'),CM5_V=source+v('CM+')-v('CM-'),U12_input_drop_mV=-1000*v('U12.2'),U530_input_drop_mV=-1000*(v('U530.2')+v('U530.3'))/2,J611_return_including_contacts_mV=v('P1-')*1000,J530_return_including_contacts_mV=v('P0-')*1000,U12_output_to_plug_mV=(v('U12.5')-v('P1+'))*1000,U530_output_to_plug_mV=((v('U530.14')+v('U530.15'))/2-v('P0+'))*1000)

    result['KCL_max_residual_A']=float(np.max(abs((A@D-I)[keep])))
    if contact_stats:
        currents={}
        for net,electrode,sign in [('+5V','CM+',1),('GND','CM-',-1)]:
            by_pin={pin:sign*(v(pin)-v(electrode))/.09 for pin,(nn,_,_) in d['pins'].items() if pin.startswith(('CN1.','CN2.')) and nn==net}
            currents[net]={'count':len(by_pin),'sum_A':sum(by_pin.values()),'min_A':min(by_pin.values()),'max_A':max(by_pin.values()),'max_pin':max(by_pin,key=by_pin.get),'by_pin_A':by_pin}
        result['CM5_mated_contact_current_assumed_equal_90mohm']=currents
    return result

def run(path,out,area,distributed=False):
    d=json.load(gzip.open(path));K,p=assemble(d,area);rs=[]
    for o in itertools.product(range(2),repeat=2):
        for t,src,r,factor in [(-40,5.19,50,.9),(20,5.06827,40,1),(80,4.96,50,.9)]:
            row=solve(K,p,d,t,o,src,r,factor,distributed);rs.append(row)
            # Fixed current linear circuit. The 68 mOhm U12 envelope is retained even above 5 V.
            if t==80:
                for u in (5.02827,5.15,5.19):rs.append({k:(v+u-src if k.endswith('_V') else v) for k,v in row.items()})
    with open(out,'w') as f:json.dump(dict(board_sha256=d['sha256'],load_case='distributed' if distributed else '5A-CM5-stress-not-rating',max_element_area_mm2=area,rows=rs),f,indent=2);f.write('\n')
if __name__=='__main__':run(sys.argv[1],sys.argv[2],float(sys.argv[3]) if len(sys.argv)>3 else .45,'--distributed' in sys.argv[4:])
