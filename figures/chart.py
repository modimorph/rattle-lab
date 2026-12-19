import csv,statistics as st
from pathlib import Path
root=Path(__file__).resolve().parents[1]
data=[]
for lang in ['rust','rattle']:
 rows=list(csv.reader(open(root/f'evidence/linux-{lang}.csv')))
 x={(int(t),int(u)):int(ns) for m,k,t,u,ns in rows if (m,k)==('1024','4096')}
 assert len(rows)==288 and len(x)==48
 u=min((1,2,4,8),key=lambda j:st.median(x[t,j] for t in range(2,8)))
 v=[x[t,u]/1e6 for t in range(8,12)]
 data.append((lang.capitalize(),v,st.median(v),u))
bg='#10191C';ink='#F7F6ED';sub='#B5C5C8';mint='#74E5BC';orange='#FFA16F'
s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1000" viewBox="0 0 1440 1000"><rect width="1440" height="1000" fill="{bg}"/>']
def text(x,y,t,size=26,color=ink,weight=500,anchor='start',face='Helvetica Neue'):
 s.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{face}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{t}</text>')
def line(x,y,X,Y,col='#39484D'):
 s.append(f'<path d="M{x} {y}L{X} {Y}" stroke="{col}" stroke-width="2"/>')
for i,h in enumerate([14,24,35,22]):
 s.append(f'<rect x="{68+i*10}" y="{76-h}" width="6" height="{h}" fill="{mint}"/>')
text(126,73,'MODIMORPH   /   KERNEL LAB',24,mint,600,face='Menlo')
text(1370,73,'CPU BENCHMARK     01',23,sub,500,'end','Menlo')
line(68,104,1372,104)
text(65,194,'Rattle vs Rust',85,ink,700)
text(68,249,'1,024 × 4,096  ·  INT8 matrix–vector multiply',33,sub)
text(1372,193,f'{data[1][2]/data[0][2]:.2f}×',83,orange,700,'end')
text(1372,245,'Rattle / Rust latency',29,sub,500,'end')
text(68,323,'Median latency (ms)',29,ink,600)
text(1370,323,'Lower is better',26,sub,500,'end')
for i in range(7):
 x=250+i*156
 line(x,355,x,571)
 text(x,613,f'{i*.25:.2f}',23,sub,400,'middle','Menlo')
for i,(name,vs,median,u) in enumerate(data):
 col=[mint,orange][i]; y=406+i*110
 text(68,y+12,name,39,ink,650)
 s.append(f'<rect x="250" y="{y-32}" width="{median*624}" height="64" rx="5" fill="{col}"/>')
 text(1370,y+13,f'{median:.3f}',43,col,700,'end','Menlo')
line(68,655,1372,655)
for j,h in enumerate(['Held-out runs (ms)','01','02','03','04']):
 text([68,532,793,1054,1315][j],713,h,26,sub,500,'middle' if j else 'start','Menlo')
for i,(name,vs,median,u) in enumerate(data):
 y=772+i*54
 text(68,y,name,30,[mint,orange][i],600)
 for j,v in enumerate(vs): text(532+j*261,y,f'{v:.4f}',30,ink,500,'middle','Menlo')
line(68,866,1372,866)
text(68,921,'Intel Core i9-14900K  ·  WSL2  ·  Rattle -O3 (unproved)  ·  rustc -O',26,sub)
text(68,965,'Each compiler used its best training width. Both passed 288 of 288 checks.',25,sub)
(root/'figures/latency.svg').write_text('\n'.join(s+['</svg>']))
