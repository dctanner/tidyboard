"""Extract named construction + nominal Dk from two read-only official supplier responses.
Usage: python3 stack_record.py RAW_8_LAYER_CATALOGUE.json IMPEDANCE_PAGE.html
Does not connect to any service; raw hashes identify the exact inspected inputs.
"""
import hashlib,json,sys
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(); self.tables=[]; self.table=self.row=self.cell=None
    def handle_starttag(self,t,attrs):
        if t=='table':self.table=[]
        elif self.table is not None and t=='tr':self.row=[]
        elif self.row is not None and t in ('td','th'):self.cell=''
    def handle_data(self,s):
        if self.cell is not None:self.cell+=s
    def handle_endtag(self,t):
        if self.cell is not None and t in ('td','th'):self.row.append(' '.join(self.cell.split()));self.cell=None
        elif self.row is not None and t=='tr':self.table.append(self.row);self.row=None
        elif self.table is not None and t=='table':self.tables.append(self.table);self.table=None

def extract(catalogue,page):
    name='JLC08161H-3313'; filt={'stencilLayer':8,'stencilPly':1.6,'cuprumThickness':1,'insideCuprumThickness':0.5}
    rows=json.loads(catalogue.read_bytes())['data']; row,=[r for r in rows if r['templateName']==r['showName']==name and r['enableFlag'] and all(r[k]==v for k,v in filt.items())]; expected=Path(__file__).with_name(name+'.json'); assert json.loads(expected.read_bytes())==row,'supplier row changed: review before replacing frozen stack'
    p=Tables();p.feed(page.read_text()); pp,=[dict(t[1:]) for t in p.tables if t[0]==['Prepreg type','Dielectric constant']];core,=[float(t[1][0]) for t in p.tables if t[0]==['Core dielectric constant']];mask,=[dict(zip(t[0],t[1],strict=True)) for t in p.tables if t[0][0]=='Coating Above Substrate C1'];sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    cu=[]; gaps=[]; plies=[]
    def foil(thick):
        if cu:
            assert plies and len({(a['construction'],a['material'],a['Dk']) for a in plies})==1
            a=plies[0];gaps.append(dict(span=f'L{len(cu)}-L{len(cu)+1}',construction=a['construction'],material=a['material'],plies_mm=[h['h_mm'] for h in plies],pressed_mm=float(sum(Decimal(str(h['h_mm'])) for h in plies)),nominal_Dk=a['Dk']));plies.clear()
        cu.append(float(thick.removesuffix('mm')))
    for entry in sorted(row['iaminationList'],key=lambda e:e['sort']):
        a=json.loads(entry['content'])
        if 'LineThickness' in a:foil(a['LineThickness'])
        elif 'preThickness' in a:
            style,count=a['preMaterialType'].split('*');assert count=='1';plies.append(dict(construction='prepreg',material=style,h_mm=float(a['preThickness'].removesuffix('mm')),Dk=float(pp[style])))
        else:
            foil(a['coreBoardThickness1']);plies.append(dict(construction='core',material='FR-4',h_mm=float(a['coreBoardThickness2'].removesuffix('mm')),Dk=core));foil(a['coreBoardThickness3'])
    assert len(cu)==8 and len(gaps)==7 and not plies and abs(sum(cu)+sum(g['pressed_mm'] for g in gaps)-row['compressionThickness'])<1e-9
    return dict(name=name,enabled=row['enableFlag'],template_code=row['impedanceTemplateCode'],nominal_board_mm=row['stencilPly'],outer_oz=row['cuprumThickness'],inner_oz=row['insideCuprumThickness'],copper_L1_to_L8_mm=cu,dielectrics_L1_to_L8=gaps,nominal_Cu_plus_dielectric_mm=row['compressionThickness'],soldermask_model=mask,sources=dict(construction=dict(method='read-only catalogue query POST',url='https://jlcpcb.com/api/overseas-core-platform/shoppingCart/getImpedanceTemplateSettings',filter=filt,raw_response_sha256=sha(catalogue),selected_local_row=expected.name,selected_local_row_sha256=sha(expected)),Dk=dict(method='public GET',url='https://jlcpcb.com/impedance',raw_response_sha256=sha(page),location='Controlled Impedance PCB Parameters and Stackup, sections 1–3: Prepreg dielectric constant / Solder mask Parameters / Core dielectric constant')),scope='Published nominal reference parameters, not measured per-lot Dk, coupon TDR, a procurement commitment, or a production-safe board.')
if __name__=='__main__':print(json.dumps(extract(*map(Path,sys.argv[1:])),indent=2,ensure_ascii=False))
