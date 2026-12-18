import csv
import sys
from statistics import median

with open(sys.argv[1]) as stream:
    rows = [list(map(int, row)) for row in csv.reader(stream)]
if len(rows) != 628:
    raise ValueError("expected 628 records")
names = ["scalar", "tile4", "split2", "split4", "split8"]
for m,k in [(1024,4096),(1539,5123)]:
    held = []
    for phase in range(4):
        ids = list(range(5)) if phase == 0 else [0,1,winner]
        n = len(ids)
        pairs = []
        for t in range(25 if phase == 0 else 21):
            times = {}
            for pos in range(n):
                order = pos if (t//n)%2 == 0 else n-1-pos
                method = ids[(order+t)%n]
                row = rows.pop(0)
                if len(row) != 7 or row[:-1] != [m,k,phase,t,pos,method] or row[-1] <= 0:
                    raise ValueError(row)
                times[method] = row[-1]
            if t >= n:
                pairs.append(times)
        if phase == 0:
            scores = [median(p[i] for p in pairs) for i in ids]
            winner = min(range(2,5), key=scores.__getitem__)
            print(f"{m}x{k} train median ns {dict(zip(names,scores))} frozen {names[winner]}")
        else:
            held.extend(pairs)
            for i in [0,1]:
                print(f"matrix {phase} {names[i]}/winner {median(p[i]/p[winner] for p in pairs):.4f}")
    for i in [0,1]:
        ratios = [p[i]/p[winner] for p in held]
        print(f"pooled {names[i]}/winner {median(ratios):.4f} winner faster {sum(r>1 for r in ratios)}/54")
