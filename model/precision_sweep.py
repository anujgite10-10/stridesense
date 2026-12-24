"""How far can weights and neuron state be shortened? Each held-out Daphnet patient is run with the
weights of the fold that never saw that patient. Score: balanced accuracy, freeze vs not."""
import json, numpy as np, gait, network as net
D = gait.load_daphnet('../data'); F = [f for f in json.load(open('../results/loso.json'))['folds'] if f['snn']['sens'] is not None]
Q = {f['id']: dict(np.load(f"../results/fold_{f['id']}.npz")) for f in F}; E = {f['id']: gait.encode(D[f['id']][0], f['thr']) for f in F}
def ba(drop=0, bits=4):
    r = []; s = 2 ** (4 - bits)
    for k, q in Q.items():
        z = dict(q, w=np.clip(np.round(q['w'] / s), -2 ** (bits - 1), 2 ** (bits - 1) - 1).astype(np.int64) * s)
        p = net.confirm(net.fast.run(z, E[k], drop=drop)[0]); y = D[k][1]; m = y >= 0; r.append(float(.5 * (p[m & (y == 2)].mean() + 1 - p[m & (y != 2)].mean())))
    return r
R = {'state': {b: ba(16 - b) for b in (16, 14, 12, 11, 10, 9, 8)}, 'weight': {b: ba(0, b) for b in (4, 3, 2)}}
json.dump(R, open('../results/precision.json', 'w')); print({k: {b: round(float(np.mean(v)), 3) for b, v in r.items()} for k, r in R.items()})
