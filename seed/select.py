import csv,sys,json,statistics
data={}
for row in csv.reader(open(sys.argv[1])):
    m,k,t,u,ns=map(int,row)
    assert (m,k,t,u) not in data and ns>=0
    data[m,k,t,u]=ns
assert len(data)==288
for k in (1,7,31,257,1024,4096):
    m=17 if k<1000 else 1024
    rates={u:statistics.median(data[m,k,t,u] for t in range(2,8)) for u in [1,2,4,8]}
    pick=min(rates,key=rates.get)
    print(json.dumps(dict(m=m,k=k,selected=pick,validation_ns=[data[m,k,t,pick] for t in range(8,12)],baseline_ns=[data[m,k,t,1] for t in range(8,12)])))
