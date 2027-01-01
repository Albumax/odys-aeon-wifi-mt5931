"""Download for 12 s from Debian's server and show the speed, the CPU load and lost packets."""
import time, urllib.request
def cpu(): v = list(map(int, open("/proc/stat").readline().split()[1:])); return sum(v), v[3] + v[4]
def net(): return next(l.split()[1:] for l in open("/proc/net/dev") if "wlan0:" in l)
a, c, t, n = net(), cpu(), time.time(), 0
with urllib.request.urlopen("http://deb.debian.org/debian/dists/trixie/main/Contents-all.gz", timeout=10) as r:
    while time.time() - t < 12:
        b = r.read(65536)
        if not b: break
        n += len(b)
d, e, f = time.time() - t, net(), cpu()
print("%.1f Mbit/s (%.1f MB, %.1f s), islemci %%%d, wlan0 MB %.1f, hata/dusen %s" % (n * 8 / d / 1e6, n / 1e6, d, 100 - 100 * (f[1] - c[1]) / (f[0] - c[0]), (int(e[0]) - int(a[0])) / 1e6, [int(e[i]) - int(a[i]) for i in (2, 3)]))
