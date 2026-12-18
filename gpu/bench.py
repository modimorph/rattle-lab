"""Standalone GPU experiment. CSV without header: m,k,phase,trial,position,method,ns.
0 = eager, 1..4 = CONFIGS in order. ns is mean device time within a batch.
"""
import sys
from statistics import median

import torch
import triton
import triton.language as tl


CONFIGS = [(1, 1024, 4), (2, 1024, 4), (4, 512, 4), (1, 4096, 8)]
SEED_OFFSET = 0
REPS = 20


@triton.jit
def gemv(w, x, y, M: tl.constexpr, K: tl.constexpr,
         BM: tl.constexpr, BK: tl.constexpr):
    r = tl.program_id(0) * BM + tl.arange(0, BM)
    lane = tl.arange(0, BK)
    acc = tl.full((BM, BK), 0, tl.int32)
    for base in range(0, K, BK):
        c = base + lane
        weights = tl.load(w + r[:, None] * K + c[None, :],
                          mask=(r[:, None] < M) & (c[None, :] < K), other=0)
        vector = tl.load(x + c, mask=c < K, other=0)
        acc += weights.to(tl.int32) * vector[None, :].to(tl.int32)
    tl.store(y + r, tl.sum(acc, axis=1), mask=r < M)


def log(*args):
    print(*args, file=sys.stderr, flush=True)


@torch.no_grad()
def benchmark(m, k):
    # Reuse eager scratch. Both paths start from signed bytes on the GPU.
    scratch = torch.empty((m, k), device="cuda", dtype=torch.int32)
    x32 = torch.empty(k, device="cuda", dtype=torch.int32)
    y = torch.empty(m, device="cuda", dtype=torch.int32)
    ref = torch.empty(m, device="cuda", dtype=torch.int64)
    begin = torch.cuda.Event(enable_timing=True)
    end = torch.cuda.Event(enable_timing=True)
    winner = None

    def run(method):
        if method == 0:
            scratch.copy_(w)
            x32.copy_(x)
            scratch.mul_(x32)
            torch.sum(scratch, dim=1, dtype=torch.int32, out=y)
        else:
            bm, bk, warps = CONFIGS[method-1]
            gemv[(triton.cdiv(m, bm),)](w, x, y, m, k, bm, bk, num_warps=warps)

    def check(method):
        if not torch.equal(y.long(), ref):
            raise RuntimeError(f"mismatch {m=} {k=} {phase=} {trial=} {method=}")

    for phase in range(4):
        gen = torch.Generator(device="cuda").manual_seed(SEED_OFFSET + 1709 + m*100 + phase)
        def sample(shape):
            return torch.randint(-128, 128, shape, device="cuda",
                                 dtype=torch.int8, generator=gen)

        w = sample((m, k))
        methods = list(range(5)) if phase == 0 else [0, winner]
        n = len(methods)
        samples = {i: [] for i in methods}
        for trial in range(-1, 20 if phase == 0 else 12):
            x = sample((k,))
            vx = x.long()
            for start in range(0, m, 256):
                part = w[start:start+256].long()
                ref[start:start+256] = part.mul_(vx).sum(dim=1)
            if trial == -1:
                for method in methods:
                    y.fill_(2147483647)
                    run(method)
                    check(method)
                    for _ in range(30):
                        run(method)
                begin.record()
                end.record()
                end.synchronize()
                continue
            for position in range(n):
                offset = position if (trial//n) % 2 == 0 else n-1-position
                method = methods[(trial + offset) % n]
                y.fill_(2147483647)
                begin.record()
                for _ in range(REPS):
                    run(method)
                end.record()
                end.synchronize()
                ns = round(begin.elapsed_time(end)*1_000_000/REPS)
                check(method)
                if ns <= 0:
                    raise RuntimeError("invalid CUDA event time")
                samples[method].append(ns)
                print(m, k, phase, trial, position, method, ns, sep=",")
        sys.stdout.flush()
        if phase == 0:
            scores = {i: median(samples[i]) for i in methods}
            winner = min(methods[1:], key=scores.get)
            log(m, k, "training median ns", scores, "frozen", winner)
        else:
            log(m, k, phase, "median paired eager/winner",
                median(a/b for a, b in zip(samples[0], samples[winner])))


if __name__ == "__main__":
    log(torch.cuda.get_device_name(), torch.__version__, triton.__version__,
        "configs", CONFIGS, "reps", REPS)
    for dims in [(1024, 4096), (1027, 4097), (4096, 4096)]:
        benchmark(*dims)
    log("peak torch allocated bytes", torch.cuda.max_memory_allocated())
