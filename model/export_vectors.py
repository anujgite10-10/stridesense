"""Write chip weights and RTL test vectors from a held-out patient.

Daphnet: patient S02, chosen because its score is in the middle of the eight patients who froze,
with the weights of the fold in which S02 was NOT used for training."""
import json, numpy as np, gait, network as net
real = gait.load_daphnet('../data')
if real:
    R = json.load(open('../results/loso.json')); k = 'S02'; f = next(r for r in R['folds'] if r['id'] == k); thr = f['thr']; q = dict(np.load(f'../results/fold_{k}.npz')); x, y = real[k]
else:
    data = {i: gait.synth_subject(100 + i) for i in range(12)}; thr = 40; tr = list(data)[:-1]; x, y = data[11]
    q, h = net.train([gait.encode(data[j][0], thr) for j in tr], [data[j][1] for j in tr], iters=1200); q = net.calibrate(q, [gait.encode(data[j][0], thr) for j in tr], [data[j][1] for j in tr])
np.savez('../results/weights.npz', thr=thr, **q)
T = 64 * 30; on = np.flatnonzero((y[:-1] != 2) & (y[1:] == 2)) + 1         # 30 s around the first freeze that lasts 3 s with annotated data around it
for c in on:
    a = c - 64 * 14; n = np.argmax(y[c:] != 2)
    if a >= 0 and n >= 192 and a + T <= len(y) and (y[a:a + T] >= 0).all(): break
x, y = x[a:a + T], y[a:a + T]; e = gait.encode(x, thr); cls, ns, V, tr = net.run_int(q, e, True); fr = net.confirm(cls)
np.savez('../results/demo.npz', x=x, y=y, ev=e, cls=cls, ns=ns, V=V, spikes=tr, cue=fr)
u = lambda v, b: int(v) & ((1 << b) - 1)
with open('../tb/params.hex', 'w') as f:                                   # four 32-bit words per neuron
    for n in range(64):
        z = sum(u(q['w'][i, n], 4) << 4 * i for i in range(18)) | u(q['th'][n], 8) << 72 | u(q['c'][n], 12) << 80 | u(q['s'][n], 12) << 92
        z |= sum(u(q['wo'][n, k], 6) << 104 + 6 * k for k in range(3)); [f.write('%08x\n' % (z >> 32 * j & 0xffffffff)) for j in range(4)]
with open('../tb/bias.hex', 'w') as f: [f.write('%04x\n' % u(b, 16)) for b in [thr, *q['b']]]      # registers 0-3: encoder threshold, biases
with open('../tb/samples.hex', 'w') as f: [f.write('%04x\n' % u(v, 16)) for v in x.reshape(-1)]
with open('../tb/expected.hex', 'w') as f:                                 # {freeze, cls, spikes, v0, v1, v2 (>>4)}
    for t in range(T): f.write('%01x%02x%04x%04x%04x\n' % (cls[t] | int(fr[t]) << 2, ns[t], *[u(V[t, k] >> 4, 16) for k in range(3)]))
print('vectors', T, 'steps, threshold', thr, '| spikes/step', ns.mean().round(2), '| freeze steps', (y == 2).sum(), 'detected', (fr & (y == 2)).sum(), 'false', (fr & (y != 2)).sum(), '| bias', q['b'])
