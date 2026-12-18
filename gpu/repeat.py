import csv,json,os,subprocess as sp,sys,time
from statistics import median
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
def check(path):
 rows=[list(map(int,x)) for x in csv.reader(open(path))]
 assert len(rows)==344
 out=[]
 for base in (0,172):
  dims=rows[base][:2]
  p=base
  hold=[]
  for phase in range(4):
   ids=[0,1,2,3,4] if not phase else [0,winner]
   n=len(ids)
   train={j:[] for j in ids}
   for t in range(12 if phase else 20):
    pair={}
    for pos in range(n):
     j=ids[(t+(pos if t//n%2==0 else n-1-pos))%n]
     line=rows[p];p+=1
     assert line[:-1]==dims+[phase,t,pos,j] and line[-1]>0
     train[j].append(line[-1]);pair[j]=line[-1]
    if phase:hold.append((pair[0],pair[winner]))
   if not phase:winner=min(ids[1:],key=lambda j:median(train[j]))
  out.append(dict(shape='x'.join(map(str,dims)),winner=winner,eager_ns=median(a for a,b in hold),triton_ns=median(b for a,b in hold),ratio=median(a/b for a,b in hold),wins=sum(a>b for a,b in hold)))
 return out
if __name__=='__main__':
 if len(sys.argv)>1:
  assert [check(f'evidence/gpu-{i:02}.csv') for i in range(12)]==json.load(open('results/sweep.json'))
  sys.exit()
 start=time.time()
 ssh=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','pc']
 import re
 python=os.environ.get('RATTLE_GPU_PYTHON','python3')
 if not re.fullmatch(r'[a-zA-Z0-9_./+-]+',python) or python.startswith('-'):raise ValueError('invalid remote Python path')
 dest='rattle-lab-v1/sweep' 
 sp.run(ssh+['wsl.exe -d Ubuntu-24.04 --cd ~ -- mkdir -p '+dest],check=True)
 for name in ['bench.py','sweep.py']:
  sp.run(ssh+['wsl.exe -d Ubuntu-24.04 --cd ~ -- tee '+dest+'/'+name],stdin=open('gpu/'+name),stdout=sp.DEVNULL,check=True)
 for i in range(12):
  time.sleep(max(0,start+i*1800-time.time()))
  target=Path(f'evidence/gpu-{i:02}.csv')
  for retry in range(3):
   try:
    with open(f'results/sweep-{i}.log','ab') as log:
     data=sp.check_output(ssh+[f'wsl.exe -d Ubuntu-24.04 --cd ~ -- {python} {dest}/sweep.py {i}'],stderr=log,timeout=240)
    tmp=target.with_suffix('.tmp')
    tmp.write_bytes(data.replace(b'\r',b''))
    record=check(tmp)
    tmp.replace(target)
    Path(f'results/round-{i}.json').write_text(json.dumps(record))
    break
   except Exception as e:
    print(str(e),flush=True)
    time.sleep(50)
 Path('results/sweep.json').write_text(json.dumps([check(f'evidence/gpu-{i:02}.csv') for i in range(12)]))
