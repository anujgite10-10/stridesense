"""Loads fast.c (compiled on first use)."""
import ctypes, os, subprocess, tempfile, numpy as np
_d = os.path.dirname(os.path.abspath(__file__)); _so = os.path.join(tempfile.gettempdir(), 'stridesense_fast.so')
if not os.path.exists(_so) or os.path.getmtime(_so) < os.path.getmtime(_d + '/fast.c'): subprocess.check_call(['gcc', '-O3', '-march=native', '-shared', '-fPIC', '-o', _so, _d + '/fast.c'])
_l = ctypes.CDLL(_so); _p = lambda a: a.ctypes.data_as(ctypes.c_void_p); _i = lambda a: np.ascontiguousarray(a, np.int64)
def encode(x, thr=40):
    x = _i(x); o = np.zeros((len(x), 18), np.uint8); _l.encode(_p(x), ctypes.c_long(len(x)), int(thr), _p(o)); return o
def run(q, ev, trace=False, drop=0):
    ev = np.ascontiguousarray(ev, np.uint8); T = len(ev); c = np.zeros(T, np.int8); n = np.zeros(T, np.uint8); V = np.zeros((T, 3), np.int32); tr = np.zeros((T, 64), np.uint8) if trace else None
    a = [_i(q[k]) for k in ('w', 'wo', 'th', 'b', 'c', 's')]
    _l.run(_p(ev), ctypes.c_long(T), *[_p(z) for z in a], int(drop), _p(c), _p(n), _p(V), _p(tr) if trace else None); return c, n, V, (tr.astype(bool) if trace else None)
