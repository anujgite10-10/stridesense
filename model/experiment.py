"""Leave-one-patient-out experiment with nested tuning.

For each test patient, the encoder threshold and training length are chosen by a two-fold
comparison INSIDE the other patients, so the test patient never influences any setting.
Uses Daphnet if ../data holds it, otherwise synthetic patients.
"""
import json, sys, time
import numpy as np
from scipy.signal import spectrogram
from scipy.stats import rankdata
import gait, network as net

real = gait.load_daphnet('../data'); src = 'Daphnet' if real else 'synthetic'
data = real or {f'V{i+1:02d}': gait.synth_subject(100 + i) for i in range(12)}
ids = list(data); CONF = [(40, 1200), (25, 1200)]      # (encoder threshold in mg, training iterations)
cache = {}; RESUME = '--resume' in sys.argv      # continue an interrupted run


def events(k, thr, g=1.0):                              # g scales the amplitude, for training only
    if (k, thr, g) not in cache: cache[k, thr, g] = gait.encode(np.round(data[k][0] * g).astype(np.int64), thr)
    return cache[k, thr, g]


def ba(p, y):                                           # balanced accuracy, freeze vs not
    m = y >= 0; return .5 * (p[m & (y == 2)].mean() + (~p[m & (y != 2)]).mean())


def fit_net(tr, thr, it):
    q, h = net.train([events(j, thr, g) for j in tr for g in (1.0, .7, 1.4)], [data[j][1] for j in tr for _ in range(3)], iters=it)
    return net.calibrate(q, [events(j, thr) for j in tr], [data[j][1] for j in tr]), h


def check(q, ks, thr):
    return ba(np.hstack([net.confirm(net.fast.run(q, events(k, thr))[0]) for k in ks]), np.hstack([data[k][1] for k in ks]))


def fi_feat(x):                                         # freeze index over a causal 4 s window, ankle vertical
    W = 256; z = x[:, 1] - x[:, 1].mean(); f, t, P = spectrogram(np.r_[np.zeros(W - 1), z], 64, 'hann', W, W - 8, detrend='constant')
    lo = P[(f >= .5) & (f < 3)].sum(0); hi = P[(f >= 3) & (f <= 8)].sum(0)
    i = np.minimum(np.arange(len(x)) // 8, len(t) - 1)
    return np.log((hi + 1e-3) / (lo + 1e-3))[i], np.log(lo + hi + 1e-3)[i]


F = {k: fi_feat(data[k][0]) for k in ids}


def fit_index(tr, power):                               # thresholds from the training patients
    a, b, y = (np.hstack([v[k] for k in tr])[::16] for v in ({k: F[k][0] for k in tr}, {k: F[k][1] for k in tr}, {k: data[k][1] for k in tr}))
    P = np.quantile(b, np.linspace(0, .6, 25)) if power else [-99]
    return max(((ba((a > u) & (b > v), y), u, v) for u in np.quantile(a, np.linspace(.02, .98, 60)) for v in P))[1:]


def auc(s, y):                                          # threshold-free comparison, per time step
    m = y >= 0; s, z = s[m], y[m] == 2; n = z.sum()
    return None if n == 0 else float((rankdata(s)[z].sum() - n * (n + 1) / 2) / (n * (len(z) - n)))


def score(p, y):
    f = lambda m: float(p[m].mean()) if m.any() else None
    tp = (p & (y == 2)).sum(); fp = (p & (y >= 0) & (y != 2)).sum()
    d = []; e = np.flatnonzero(np.diff((y == 2).astype(int), prepend=0) == 1)
    for a in e:
        b = a + np.argmax(y[a:] != 2) if (y[a:] != 2).any() else len(y)
        h = np.flatnonzero(p[a:b])
        if len(h): d.append(h[0] / 64)
    return dict(sens=f(y == 2), spec=1 - f((y >= 0) & (y != 2)), fa_stand=f(y == 1), fa_walk=f(y == 0),
                prec=float(tp / max(tp + fp, 1)), episodes=len(e), detected=len(d), delay=float(np.median(d)) if d else None)


if __name__ == '__main__':
    print(src, len(ids), 'patients', flush=True); res = []; hist = []; t0 = time.time()
    if RESUME: _d = json.load(open('../results/loso.json')); res, hist = _d['folds'], _d['loss']
    for k in ids[len(res):]:
        tr = [j for j in ids if j != k]; y = data[k][1]; half = [tr[::2], tr[1::2]]
        inner = [float(np.mean([check(fit_net(half[1 - z], *c)[0], half[z], c[0]) for z in (0, 1)])) for c in CONF]
        thr, it = CONF[int(np.argmax(inner))]; q, h = fit_net(tr, thr, it)
        cls, ns, V, _ = net.fast.run(q, events(k, thr)); r = dict(id=k, thr=thr, iters=it, inner=inner, snn=score(net.confirm(cls), y), spikes=float(ns.mean()))
        cm = np.zeros((3, 3), int); np.add.at(cm, (y[y >= 0], cls[y >= 0]), 1); r['cm'] = cm.tolist()
        for nm, pw in (('fi', 0), ('fip', 1)):
            u, v = fit_index(tr, pw); r[nm] = score((F[k][0] > u) & (F[k][1] > v), y)
        o = V + q['b']; r['auc'] = auc(o[:, 2] - np.maximum(o[:, 0], o[:, 1]), y); r['auc_fi'] = auc(F[k][0], y)
        res.append(r); hist.append(h); np.savez(f'../results/fold_{k}.npz', **q)
        g = lambda m: f"{100 * r[m]['sens']:.0f}/{100 * r[m]['spec']:.0f}" if r[m]['sens'] is not None else f"-/{100 * r[m]['spec']:.0f}"
        print(k, 'config', thr, it, [round(z, 3) for z in inner], 'AUC', r['auc'] and round(r['auc'], 3), 'FI AUC', r['auc_fi'] and round(r['auc_fi'], 3), '| sens/spec chip', g('snn'), 'FI', g('fi'), 'FI+P', g('fip'), round(time.time() - t0), 's', flush=True)
        json.dump(dict(source=src, folds=res, loss=hist), open('../results/loso.json', 'w'))
