"""Repeat a 1024x4096 anchor and vary one projection each round on the PC."""
import sys, torch
import bench
SHAPES=[(512,1024),(1539,5123),(4096,4096),(4096,11008),(11008,4096),(1024,8191),(8192,1024),(3072,3072),(4097,4095),(4096,1536),(5120,4096),(1027,4097)]
i=int(sys.argv[1])
assert 0<=i<len(SHAPES)
assert '4090' in torch.cuda.get_device_name()
assert torch.cuda.mem_get_info()[0]>1500*1024**2
bench.SEED_OFFSET=1000003*(i+1)
print(i,torch.cuda.get_device_name(),torch.__version__,bench.SEED_OFFSET,file=sys.stderr)
for dims in [(1024,4096),SHAPES[i]]:
    bench.benchmark(*dims)
print('peak bytes',torch.cuda.max_memory_allocated(),file=sys.stderr)
