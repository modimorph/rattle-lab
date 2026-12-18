import csv
import statistics
import sys

with open(sys.argv[1]) as f:
    rows = [list(map(int, row)) for row in csv.reader(f)]
if len(rows) != 288:
    raise ValueError("expected 288 records")
for k in (257, 1024, 1537, 4096):
    m = 513 if k == 257 else 1027
    ratios = []
    for t in range(36):
        pair = {}
        for pos in range(2):
            method = (pos+t)%2
            row = rows.pop(0)
            if len(row) != 5 or row[:4] != [m,k,t,method] or row[4] <= 0:
                raise ValueError(row)
            pair[method] = row[4]
        if t >= 12:
            ratios.append(pair[0]/pair[1])
    print(f"{m}x{k} median scalar_ns/tile4_ns {statistics.median(ratios):.3f} tile wins {sum(r>1 for r in ratios)}/24")
