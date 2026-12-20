"""K3: exhaustive 3-flip closure over the 544 paragraph-edge letters.

Every paragraph contributes at most two edge positions (first alphabetic char, last
alphabetic char). C(544,3) = 26,683,744 documents per serialization. Shard split comes
from the SHARD env var (20 ways) so all runners do equal work regardless of space_bits.
"""
import os, sys, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rtl_ci


def run(start, end, join, idxs):
    P = rtl_ci.load()
    sep = b"\r\n\r\n" if join == "crlf" else (b"\r\n" if join == "cr" else b"\n\n")
    norm = [p.encode() for p in P]
    want = rtl_ci.CERT.get(sep)
    if want:
        got = hashlib.md5(sep.join(norm)).hexdigest()
        assert got == want, ("base drift", join, got, want)
        print("gate OK: %s base %s" % (join, got[:8]), flush=True)

    E = []
    for i, p in enumerate(P):
        a = [j for j, c in enumerate(p) if c.isalpha()]
        if not a:
            continue
        E.append((i, a[0]))
        if a[-1] != a[0]:
            E.append((i, a[-1]))
    N = len(E)
    from math import comb
    from bisect import bisect_right
    cum = [0]
    for i in range(N - 2):
        cum.append(cum[-1] + comb(N - 1 - i, 2))
    TOT = cum[-1]
    sh = int(os.environ.get("SHARD", "0")); ns = 20
    lo = TOT * sh // ns; hi = TOT * (sh + 1) // ns
    print("K3 edges=%d triples=%d shard=%d range=%d..%d join=%s" % (N, TOT, sh, lo, hi, join), flush=True)
    t0 = time.time(); n = 0
    targets = rtl_ci.TARGETS
    for c in range(lo, hi):
        i = bisect_right(cum, c) - 1
        r = c - cum[i]
        j = i + 1
        while True:
            b = N - 1 - j
            if r < b:
                break
            r -= b; j += 1
        q = list(P)
        for e in (i, j, j + 1 + r):
            pi, ci = E[e]
            s = q[pi]; ch = s[ci]
            q[pi] = s[:ci] + (ch.lower() if ch.isupper() else ch.upper()) + s[ci + 1:]
        d = hashlib.md5(sep.join(x.encode() for x in q)).hexdigest()
        n += 1
        for ix in idxs:
            a = rtl_ci.addr(d, ix)
            if a in targets:
                print("***HIT k3=%d,%d,%d join=%s idx=%d md5=%s addr=%s"
                      % (i, j, j + 1 + r, join, ix, d, a), flush=True)
        if n % 25000 == 0:
            print("n=%d c=%d rate=%.0f/s" % (n, c, n / (time.time() - t0)), flush=True)
    print("DONE %s %d..%d n=%d in %ds" % (join, lo, hi, n, time.time() - t0), flush=True)
