"""Gait data for StrideSense: synthetic virtual patients, and a loader for the real Daphnet files.

Channel order follows Daphnet: ankle, thigh, trunk x (forward, vertical, lateral), in mg at 64 Hz.
Labels: 0 walk, 1 stand, 2 freeze (-1 = not annotated).
THE SYNTHETIC SIGNALS ARE NOT PATIENT DATA. They only encode textbook frequency bands:
walking energy near 0.5-3 Hz and trembling near 3-8 Hz during a freeze.
"""
import glob, os
import numpy as np
FS = 64
GRAV = np.array([80, 990, 60, 120, 980, 40, 150, 970, 30.])


def synth_subject(seed, minutes=6):
    r = np.random.default_rng(1000 + seed)
    n = int(minutes * 60 * FS)
    x = np.zeros((n, 9)); y = np.zeros(n, int)
    stride = r.uniform(0.75, 1.1)              # stride frequency, Hz
    trem = r.uniform(3.8, 6.8)                 # trembling frequency, Hz
    amp_w = r.uniform(0.6, 1.25); amp_f = r.uniform(0.55, 1.2)
    seg = np.array([1.0, .62, .33]).repeat(3) * np.tile([1.0, .8, .45], 3) * r.uniform(.8, 1.2, 9)
    ph = r.uniform(0, 2 * np.pi, (9, 5)); hw = r.uniform(.5, 1.2, (9, 5)) * np.array([1, .8, .45, .25, .15])
    i = 0; state = 0; p1 = p2 = 0.0
    while i < n:
        dur = {0: r.uniform(6, 20), 1: r.uniform(3, 10), 2: 1.5 + r.gamma(2.0, 2.5)}[state]
        m = min(int(dur * FS), n - i); t = np.arange(m)
        env = np.minimum(1, np.minimum(t + 1, m - t) / (0.35 * FS))[:, None]   # smooth on/off
        s = np.zeros((m, 9))
        if state == 0:
            f = stride * (1 + .05 * np.cumsum(r.normal(0, .06, m)).clip(-2, 2)) * r.uniform(.9, 1.1)
            p = p1 + 2 * np.pi * np.cumsum(f) / FS; p1 = p[-1]
            for h in range(5): s += 330 * hw[:, h] * np.sin((h + 1) * p[:, None] + ph[:, h])
            s *= seg * amp_w * r.uniform(.7, 1.15)
        elif state == 2:
            akinetic = r.random() < .15                                    # freeze with little trembling
            f = trem * (1 + .04 * np.cumsum(r.normal(0, .08, m)).clip(-3, 3))
            p = p2 + 2 * np.pi * np.cumsum(f) / FS; p2 = p[-1]
            wob = 1 + .5 * np.sin(2 * np.pi * r.uniform(.2, .6) * t / FS + r.uniform(0, 6))
            s = 210 * np.sin(p[:, None] + ph[:, 0]) * wob[:, None] + 60 * np.sin(2 * p[:, None] + ph[:, 1])
            s += 70 * hw[:, 0] * np.sin(p[:, None] * stride / trem * .8 + ph[:, 2])
            s *= seg * amp_f * (r.uniform(.12, .3) if akinetic else r.uniform(.7, 1.2))
        else:                                                              # sway and weight shifts
            sway = np.cumsum(r.normal(0, 5, (m, 9)), 0); sway -= sway.mean(0)
            s = 25 * np.sin(2 * np.pi * r.uniform(.15, .5) * t[:, None] / FS + ph[:, 0]) + .35 * sway * seg
            for _ in range(r.poisson(dur / 5)):
                c = r.integers(0, m); s += r.uniform(80, 260) * seg * np.exp(-((t - c) / (.18 * FS))[:, None] ** 2)
        x[i:i + m] = s * env; y[i:i + m] = state; i += m
        state = r.choice([1, 2], p=[.45, .55]) if state == 0 else (0 if r.random() < .8 else 3 - state)
    x += GRAV * r.uniform(.95, 1.05, 9) + r.normal(0, 14, x.shape)
    return np.clip(np.round(x), -32768, 32767).astype(np.int64), y


def load_daphnet(folder):
    """Read Daphnet S??R??.txt files -> {subject: (x, y)}. Daphnet has no 'standing' label:
    label 1 (no freeze) is split into walk/stand by movement energy, a stated approximation."""
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, '**', 'S*R*.txt'), recursive=True)):
        d = np.loadtxt(f).astype(np.int64); x, a = d[:, 1:10], d[:, 10]
        k = FS; e = np.convolve(np.abs(np.diff(x[:, 1], prepend=x[0, 1])), np.ones(k) / k, 'same')
        y = np.where(a == 0, -1, np.where(a == 2, 2, np.where(e < 25, 1, 0)))
        s = os.path.basename(f)[:3]
        out[s] = (np.vstack([out[s][0], x]), np.hstack([out[s][1], y])) if s in out else (x, y)
    return out


def encode_reference(x, thr=40):
    """Send-on-delta, identical to rtl/spike_encoder.v. Returns counts [T, 18], id = 2*channel + falling."""
    T = len(x); ref = np.zeros(9, np.int64); out = np.zeros((T, 18), np.int64); ch = np.arange(9)
    for t in range(T):
        d = x[t] - ref; n = np.minimum(np.abs(d) // thr, 4)
        dn = (d < 0).astype(int); out[t, 2 * ch + dn] = n; ref += np.sign(d) * n * thr
    return out


from fast import encode      # same result, much faster
