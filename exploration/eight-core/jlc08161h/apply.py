"""Restack the independently routed native checkpoint; keep its entire placement/copper body byte-identical. No guessed finished core and no routing claims."""
from pathlib import Path
import hashlib,re,json,sys
D=Path(__file__).resolve().parent;R=D.parents[2];sys.path.insert(0,str(R/'manufacturing/size25'));import fabstack as fab
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();S=D.parent/'unverified/tidyboard.kicad_pcb';CARD=R/'manufacturing/size25/JLC08161H-3313.json';assert H(S)=='c45a1850d0a81539c24c7e18650016687fb571990ae53f0b409db8d4dd24b701';assert H(CARD)=='b7dbfb8ef0690856b6e62f69cbf194bf570184a43a362e28011203870dc2c629';name,rows=fab.recipe(8);assert name=='JLC08161H-3313' and json.loads(CARD.read_text())['impedanceTemplateCode']=='202604290503317156';T=S.read_text();T=T.replace('(comment 1 "CORE8-R1 custom 1.60 mm FR4 1/0.5 oz supplier RFQ, UNAPPROVED")',f'(comment 1 "{name} / template 202604290503317156 / conditional engineering only")');T=T.replace('\n\t(layers\n',f'\n\t(property "FabStack" "{name}")\n\t(layers\n',1)
new=[]
for i,(typ,mat,h) in enumerate(rows):
 layer=fab.names(8)[i//2] if typ=='copper' else f'dielectric {(i+1)//2}';new.append(f'\t\t\t(layer "{layer}"\n\t\t\t\t(type "{typ}")\n\t\t\t\t(thickness {h})');
 if typ!='copper':new.extend([f'\t\t\t\t(material "{mat}")',f'\t\t\t\t(epsilon_r '+str({'3313':4.1,'2116':4.16,'FR4':4.6}[mat])+')','\t\t\t\t(loss_tangent 0.02)'])
 new.append('\t\t\t)')
T,count=re.subn(r'(?ms)^\t\t\t\(layer "F.Cu".*?(?=^\t\t\t\(layer "B.Mask")','\n'.join(new)+'\n',T,count=1);assert count==1
for m in ['Top','Bottom']:
 q=f'(type "{m} Solder Mask")\n\t\t\t\t(thickness 0.01524)';assert T.count(q)==1;T=T.replace(q,q+'\n\t\t\t\t(epsilon_r 3.8)')
# None of the electrical/mechanical object text after the stackup has been rewritten.
a=T[T.index('\n\t\t(pad_to_mask_clearance'):];s=S.read_text();assert a==s[s.index('\n\t\t(pad_to_mask_clearance'):];p=Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(T);print(json.dumps(fab.native(p)));print(H(p))
