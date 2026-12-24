"""Resonate-and-fire network: JAX training model and the bit-exact integer model of the chip."""
import fast
import numpy as np, jax, jax.numpy as jnp, optax
N = 64
FREQ = np.geomspace(0.5, 10, N)                       # resonator bank, Hz
DAMP = np.exp(-2 * np.pi * FREQ * 0.12 / 64)          # equal relative bandwidth
DAMP = np.clip(DAMP, 0.90, 0.985)
C = np.round(1024 * DAMP * np.cos(2 * np.pi * FREQ / 64)).astype(int)
S = np.round(1024 * DAMP * np.sin(2 * np.pi * FREQ / 64)).astype(int)


@jax.custom_vjp
def spike(u): return (u > 0).astype(jnp.float32)
spike.defvjp(lambda u: (spike(u), u), lambda u, g: (g / (1 + 0.15 * jnp.abs(u)) ** 2 * 0.15,))
def ste(x, lo, hi): return x + jax.lax.stop_gradient(jnp.clip(jnp.round(x), lo, hi) - x)


def forward(p, ev):
    """ev [B,T,18] -> class scores [B,T,3]. State is in units of 32 LSB."""
    w = ste(p['w'], -8, 7); wo = ste(p['wo'], -32, 31); th = ste(p['th'], 1, 255); b = p['b']
    c, s = jnp.array(C / 1024.), jnp.array(S / 1024.)
    I = ev @ w
    def f(carry, i):
        re, im, v = carry
        re, im = jnp.clip(c * re - s * im + i, -1024, 1023), jnp.clip(s * re + c * im, -1024, 1023)
        z = spike(re - th); v = v + z @ wo
        return (re, im, v * (1 - 1 / 32)), (v + b, z.mean(-1))
    B = ev.shape[0]
    _, (o, z) = jax.lax.scan(f, (jnp.zeros((B, N)), jnp.zeros((B, N)), jnp.zeros((B, 3))), I.transpose(1, 0, 2))
    return o.transpose(1, 0, 2), z.T


def train(ev, y, iters=250, T=448, B=32, seed=0, log=None):
    r = np.random.default_rng(seed)
    p = dict(w=jnp.array(r.normal(0, 2.0, (18, N)), jnp.float32), wo=jnp.array(r.normal(0, 3, (N, 3)), jnp.float32),
             th=jnp.full((N,), 25.), b=jnp.zeros(3))
    lr = dict(w=.06, wo=.15, th=.4, b=2.0)
    opt = optax.multi_transform({k: optax.adam(optax.cosine_decay_schedule(v, iters, .05)) for k, v in lr.items()}, {k: k for k in lr})
    st = opt.init(p)
    def loss(p, e, l):
        o, z = forward(p, e); o, l = o[:, 96:], l[:, 96:]
        m = l >= 0; w = jnp.array([1., 1.2, 1.4])[l] * m
        ce = optax.softmax_cross_entropy_with_integer_labels(o / 150., jnp.maximum(l, 0))
        return (ce * w).sum() / w.sum() + 2.0 * jnp.maximum(z.mean() - .08, 0)
    @jax.jit
    def step(p, st, e, l):
        v, g = jax.value_and_grad(loss)(p, e, l); u, st = opt.update(g, st, p); return optax.apply_updates(p, u), st, v
    h = []; fz = [np.flatnonzero(v == 2) for v in y]
    for i in range(iters):
        k = r.integers(0, len(ev), B); o = [r.integers(0, len(ev[j]) - T) for j in k]
        # Freezing is rare: half of the windows are drawn around a freeze
        for m in range(0, B, 2):
            if len(fz[k[m]]): o[m] = int(np.clip(r.choice(fz[k[m]]) - r.integers(96, T), 0, len(ev[k[m]]) - T - 1))
        e = np.stack([ev[j][a:a + T] for j, a in zip(k, o)]).astype(np.float32); l = np.stack([y[j][a:a + T] for j, a in zip(k, o)])
        p, st, v = step(p, st, jnp.array(e), jnp.array(l)); h.append(float(v))
    return quantise(p), h


def quantise(p):
    r = lambda a, lo, hi: np.clip(np.round(np.asarray(a)), lo, hi).astype(np.int64)
    return dict(w=r(p['w'], -8, 7), wo=r(p['wo'], -32, 31), th=r(p['th'], 1, 255), b=r(p['b'], -32768, 32767), c=C.copy(), s=S.copy())


def run_int(q, ev, trace=False):
    """Integer simulation, bit-exact with rtl/resonator_core.v and rtl/readout.v."""
    re = np.zeros(N, np.int64); im = re.copy(); v = np.zeros(3, np.int64)
    I = (ev @ q['w']) * 32; T = len(ev); cls = np.zeros(T, int); ns = np.zeros(T, int); V = np.zeros((T, 3), np.int64)
    th = q['th'] * 32; c, s, wo, b = q['c'], q['s'], q['wo'], q['b']; tr = np.zeros((T, N), bool) if trace else None
    for t in range(T):
        a = ((c * re - s * im) >> 10) + I[t]; bb = (s * re + c * im) >> 10
        re = np.clip(a, -32768, 32767); im = np.clip(bb, -32768, 32767)
        z = re > th; v = v + z @ wo; o = v + b
        cls[t] = 2 if o[2] > o[0] and o[2] > o[1] else int(o[1] > o[0])
        v = v - (v >> 5); V[t] = v; ns[t] = z.sum()
        if trace: tr[t] = z
    return cls, ns, V, tr


def confirm(cls, k=8, warm=128):
    """k freeze decisions in a row, ignoring the first `warm` steps (encoder start-up), as in rtl/readout.v."""
    z = np.asarray(cls) == 2; z[:warm] = False; i = np.arange(len(z)); return i - np.maximum.accumulate(np.where(z, -1, i)) >= k
    return out


def calibrate(q, evs, ys, k=8):
    """Pick the freeze-class bias offset that maximises balanced accuracy on the TRAINING patients."""
    best = (-1, 0)
    for off in range(-60, 301, 12):
        b = q['b'] + np.array([0, 0, off]); tp = fn = fp = tn = 0
        for e, y in zip(evs, ys):
            p = confirm(fast.run(dict(q, b=b), e)[0], k)
            tp += (p & (y == 2)).sum(); fn += (~p & (y == 2)).sum(); fp += (p & (y >= 0) & (y != 2)).sum(); tn += (~p & (y >= 0) & (y != 2)).sum()
        s = .5 * (tp / max(tp + fn, 1) + tn / max(tn + fp, 1)); best = max(best, (s, off))
    q = dict(q); q['b'] = q['b'] + np.array([0, 0, best[1]]); return q
