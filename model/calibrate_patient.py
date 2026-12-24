"""Per-patient calibration, tested fairly.

The network weights stay those of the fold that never saw the patient. Only the freeze bias (one
register, bias2) is re-set, using the recording up to the end of the patient's first K freezes.
Every K is scored on the SAME later part: everything after the 5th freeze plus a 4 s gap.
Both freeze-index methods get the same calibration data. Plan fixed before looking at results:
main comparison K = 5; the two patients without freezes cannot be calibrated and are left out.
"""
import json
import numpy as np
from scipy.stats import wilcoxon
import experiment as ex, network as net
KS = (0, 1, 2, 3, 5); OFF = np.arange(-800, 801, 10)
folds = {f['id']: f for f in json.load(open('../results/loso.json'))['folds']}
ids = [k for k in folds if folds[k]['snn']['sens'] is not None]


def bal(p, y):
    m = y >= 0; return .5 * (p[m & (y == 2)].mean() + (~p[m & (y != 2)]).mean())


def middle_best(v):                                    # centre of the best plateau: steadier than its first point
    v = np.asarray(v); i = int(v.argmax()); j = i
    while j + 1 < len(v) and v[j + 1] >= v[i] - 1e-9: j += 1
    return (i + j) // 2


def main():
    R = []
    for k in ids:
        f = folds[k]; y = ex.data[k][1]; q = dict(np.load(f'../results/fold_{k}.npz')); e = ex.events(k, f['thr']); tr = [j for j in ex.ids if j != k]
        end = np.flatnonzero((y[:-1] == 2) & (y[1:] != 2)) + 1; cut = end[4] + 256; te = slice(cut, None); yt = y[te]
        P = np.array([net.confirm(net.fast.run(dict(q, b=q['b'] + np.array([0, 0, o])), e)[0]) for o in OFF]); zero = int(np.flatnonzero(OFF == 0)[0])
        a, b = ex.F[k]; ua, _ = ex.fit_index(tr, 0); ub, vb = ex.fit_index(tr, 1)
        A = np.unique(np.quantile(a[:cut], np.linspace(.01, .99, 80))); B = np.quantile(b[:cut], np.linspace(0, .8, 30))
        r = dict(id=k, test_minutes=float((yt >= 0).sum() / 64 / 60), test_freezes=int(len(end) - 5), k={})
        for K in KS:
            if K == 0: i, u, (g, v) = zero, ua, (ub, vb)
            else:
                c = slice(0, end[K - 1]); yc = y[c]
                i = middle_best([bal(p[c], yc) for p in P])
                u = A[middle_best([bal(a[c] > z, yc) for z in A])]
                g, v = max((bal((a[c] > z) & (b[c] > w), yc), z, w) for z in A for w in B)[1:]
            r['k'][K] = dict(offset=int(OFF[i]), cal_minutes=0. if K == 0 else float((y[:end[K - 1]] >= 0).sum() / 64 / 60),
                             snn=ex.score(P[i][te], yt), fi=ex.score((a > u)[te], yt), fip=ex.score(((a > g) & (b > v))[te], yt))
        o = [bal(p[te], yt) for p in P]; r['ceiling'] = float(max(o)); R.append(r)
    json.dump(R, open('../results/patient_calibration.json', 'w'))
    s = lambda K, m, z: np.array([r['k'][K][m][z] for r in R]); ba = lambda K, m: (s(K, m, 'sens') + s(K, m, 'spec')) / 2
    print('patients', len(R), 'test minutes', round(sum(r['test_minutes'] for r in R)), 'test freezes', sum(r['test_freezes'] for r in R))
    for K in KS: print('K', K, 'cal min %.1f' % np.mean([r['k'][K]['cal_minutes'] for r in R]), *[f"| {m} sens {100*s(K,m,'sens').mean():.1f} spec {100*s(K,m,'spec').mean():.1f} BA {100*ba(K,m).mean():.1f} prec {100*s(K,m,'prec').mean():.1f} caught {int(s(K,m,'detected').sum())}" for m in ('snn', 'fi', 'fip')])
    for r in R: print(r['id'], 'freezes', r['test_freezes'], 'offset', [r['k'][K]['offset'] for K in KS], *[m + ' ' + '->'.join(f"{50*(r['k'][K][m]['sens']+r['k'][K][m]['spec']):.0f}" for K in (0, 5)) for m in ('snn', 'fi', 'fip')], 'best possible', round(100 * r['ceiling']))
    x = ba(5, 'snn')
    for n, z in (('chip before', ba(0, 'snn')), ('index calibrated', ba(5, 'fi')), ('index+gate calibrated', ba(5, 'fip')), ('index+gate before', ba(0, 'fip'))):
        d = x - z; bs = np.random.default_rng(0).choice(d, (20000, len(d))).mean(1); print(f'calibrated chip minus {n}: {100*d.mean():+.1f} points, better in {(d>0).sum()} of {len(d)}, 95% interval {100*np.quantile(bs,.025):+.1f} to {100*np.quantile(bs,.975):+.1f}, Wilcoxon p={wilcoxon(d).pvalue:.3f}')


if __name__ == '__main__': main()
