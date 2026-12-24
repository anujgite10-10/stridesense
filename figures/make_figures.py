"""Publication figures (PNG 300 dpi + PDF) from the files in ../results."""
import json, os, sys, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '../model'); import network as net, gait
B, O, A, G, INK, MUT = '#257de0', '#f47230', '#00b894', '#c9c9c9', '#191919', '#666666'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': '#bbbbbb', 'axes.labelcolor': MUT, 'xtick.color': MUT, 'ytick.color': MUT,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#ececec', 'grid.linewidth': .7, 'axes.axisbelow': True, 'axes.titlesize': 10,
    'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'axes.titlecolor': INK, 'legend.frameon': False, 'text.color': INK, 'pdf.fonttype': 42})
R = '../results/'; L = json.load(open(R + 'loso.json')); F = L['folds']; SYN = L['source'] == 'synthetic'
TAG = 'Synthetic gait data (12 virtual patients), not patient recordings' if SYN else 'Daphnet recordings, each patient held out of training'
def save(f, n, tag=TAG):
    if tag: f.text(.995, .004, tag, ha='right', va='bottom', fontsize=7, color=MUT)
    f.savefig(n + '.png', dpi=300, facecolor='w'); f.savefig(n + '.pdf', facecolor='w'); plt.close(f)
get = lambda m, k: np.array([f[m][k] if f[m][k] is not None else np.nan for f in F], float)

# 1 ---- signal path on a 30 s test recording
d = np.load(R + 'demo.npz'); t = np.arange(len(d['y'])) / 64; fz = d['y'] == 2
f, ax = plt.subplots(4, 1, figsize=(7, 6.6), sharex=True, height_ratios=[1.3, 1.1, 1.5, .8], layout='constrained'); f.get_layout_engine().set(rect=(0, .025, 1, .975))
for a in ax:
    e = np.flatnonzero(np.diff(np.r_[0, fz.astype(int), 0]))
    for u, v in zip(e[::2], e[1::2]): a.axvspan(u / 64, v / 64, color='#f0f0f0', lw=0)
ax[0].plot(t, d['x'][:, 1] / 1000, color=B, lw=.8); ax[0].set_ylabel('g'); ax[0].set_title('Ankle vertical acceleration (shaded = freeze)')
i, c = np.nonzero(d['ev']); ax[1].scatter(t[i], c, s=1.2, color=B, lw=0); ax[1].set_ylabel('Event line'); ax[1].set_title('Encoder output: 18 event lines'); ax[1].set_ylim(-1, 18)
i, n = np.nonzero(d['spikes']); ax[2].scatter(t[i], net.FREQ[n], s=1.0, color=B, lw=0); ax[2].set_yscale('log'); ax[2].set_yticks([.5, 1, 2, 4, 8], ['0.5', '1', '2', '4', '8']); ax[2].minorticks_off()
ax[2].set_ylabel('Neuron tuning (Hz)'); ax[2].set_title('Spikes of the 64 resonate-and-fire neurons')
ax[3].step(t, fz * 1. + 1.3, color=MUT, lw=1.4); ax[3].step(t, d['cue'] * 1., color=O, lw=1.4); ax[3].set_yticks([.5, 1.8], ['Detected', 'True freeze']); ax[3].grid(False); ax[3].set_xlabel('Time (s)'); ax[3].set_title('Decision'); ax[3].set_xlim(0, 30)
save(f, 'fig1_signal_path')

# 2 ---- per patient comparison
f, ax = plt.subplots(1, 3, figsize=(7.2, 3.5), layout='constrained'); f.get_layout_engine().set(rect=(0, .045, 1, .955)); M = [('snn', 'Stride-\nSense', B), ('fi', 'Freeze\nindex', O), ('fip', 'Index +\npower gate', A)]; r = np.random.default_rng(1)
for a, (k, ti) in zip(ax, [('sens', 'Sensitivity (%)'), ('spec', 'Specificity (%)'), ('fa_stand', 'Low-motion alarms (%)' if not SYN else 'Standing alarms (%)')]):
    for j, (m, nm, c) in enumerate(M):
        v = 100 * get(m, k); v = v[~np.isnan(v)]; a.scatter(j + r.uniform(-.13, .13, len(v)), v, s=20, color=c, alpha=.75, edgecolor='w', lw=.5); a.plot([j - .27, j + .27], [np.nanmean(v)] * 2, color=INK, lw=1.8)
        a.annotate(f'{np.nanmean(v):.1f}', (j + .29, np.nanmean(v)), va='center', fontsize=8.5)
    a.set_title(ti); a.set_xticks(range(3), [x[1] for x in M], fontsize=7); a.set_xlim(-.45, 2.75); a.grid(axis='x', visible=False); a.set_ylim(*((-2, 102) if not SYN else (0, 45) if k == 'fa_stand' else (40, 101)))
save(f, 'fig2_patient_comparison', (TAG if SYN else 'Daphnet, 10 patients (8 with freezes)') + '. Dots: patients held out of training; bars: mean')

# 3 ---- confusion matrix
cm = np.sum([x['cm'] for x in F], 0); p = cm / cm.sum(1, keepdims=True) * 100; f, a = plt.subplots(figsize=(3.7, 3.6), layout='constrained'); f.get_layout_engine().set(rect=(0, .045, 1, .955))
from matplotlib.colors import LinearSegmentedColormap as LC
a.imshow(p, cmap=LC.from_list('b', ['#ffffff', '#cfe2fa', B]), vmin=0, vmax=100); a.grid(False)
for i in range(3):
    for j in range(3): a.text(j, i, f'{p[i, j]:.1f}%', ha='center', va='center', color='w' if p[i, j] > 60 else INK, fontsize=11)
n = ['Walk', 'Stand' if SYN else 'Low\nmovement', 'Freeze']; a.set_xticks(range(3), n); a.set_yticks(range(3), n); a.set_xlabel('Chip output, per time step'); a.set_ylabel('True state'); a.set_title('Three-way classification')
for s in a.spines.values(): s.set_visible(False)
a.tick_params(length=0); save(f, 'fig3_confusion', 'Synthetic gait, held-out patients' if SYN else 'Daphnet, held-out patients')

# 4 ---- resonator bank
f, a = plt.subplots(figsize=(6.4, 3.1), layout='constrained'); w = np.geomspace(.3, 20, 1500); z = np.exp(2j * np.pi * w / 64)
a.axvspan(.5, 3, color='#f3f3f3', lw=0); a.axvspan(3, 8, color='#e6e6e6', lw=0); a.text(1.22, 1.12, 'walking band', ha='center', fontsize=8, color=MUT); a.text(4.9, 1.12, 'freeze band', ha='center', fontsize=8, color=MUT)
for i in range(0, 64, 7): h = 1 / np.abs(z - (net.C[i] + 1j * net.S[i]) / 1024); a.plot(w, h / h.max(), color=B, lw=1.3, alpha=.35 + .6 * i / 63)
a.set_xscale('log'); a.set_xticks([.5, 1, 2, 4, 8, 16], ['0.5', '1', '2', '4', '8', '16']); a.minorticks_off(); a.set_ylim(0, 1.2); a.set_xlabel('Input frequency (Hz)'); a.set_ylabel('Response (normalised)'); a.set_title('Tuning of the resonator bank (every 7th neuron, chip coefficients)'); save(f, 'fig4_resonator_bank', None)

# 5 ---- precision
P = json.load(open(R + 'precision.json')); f, ax = plt.subplots(1, 2, figsize=(6.8, 3.1), sharey=True, width_ratios=[1.6, 1], layout='constrained'); f.get_layout_engine().set(rect=(0, .05, 1, .95))
for a, k, u in ((ax[0], 'state', 16), (ax[1], 'weight', 4)):
    b = sorted(map(int, P[k])); v = np.array([P[k][str(x)] for x in b]) * 100; a.fill_between(b, v.min(1), v.max(1), color=B, alpha=.13, lw=0); a.plot(b, v.mean(1), color=B, lw=2, marker='o', ms=6, mec='w'); a.set_xticks(b); a.set_xlabel(f'Neuron {k} width (bits)' if k == 'state' else 'Input weight width (bits)'); a.set_title('Neuron state' if k == 'state' else 'Input weights')
    a.annotate('this chip', (u, v.mean(1)[-1]), xytext=(u, v.mean(1)[-1] - 17), ha='center', fontsize=8, color=MUT, arrowprops=dict(arrowstyle='-', color=MUT, lw=.7)); a.margins(x=.12)
ax[0].set_ylabel('Balanced accuracy (%)'); ax[0].set_ylim(40, 100); save(f, 'fig5_precision', 'Synthetic gait' if SYN else 'Daphnet, 8 held-out patients with freezes; band = min to max')

# 7 ---- threshold-free comparison per patient
if all('auc' in x for x in F):
    G = sorted([x for x in F if x['auc']], key=lambda x: x['auc']); f, a = plt.subplots(figsize=(5.6, 3.4), layout='constrained'); f.get_layout_engine().set(rect=(0, .045, 1, .955))
    for i, x in enumerate(G): a.plot([x['auc_fi'], x['auc']], [i, i], color='#cccccc', lw=2, zorder=1)
    a.scatter([x['auc_fi'] for x in G], range(len(G)), s=46, color=O, edgecolor='w', zorder=2, label='Freeze index'); a.scatter([x['auc'] for x in G], range(len(G)), s=46, color=B, edgecolor='w', zorder=2, label='StrideSense')
    a.set_yticks(range(len(G)), [x['id'] for x in G]); a.grid(axis='y', visible=False); a.set_xlim(.5, 1); a.set_xlabel('Area under the ROC curve (0.5 = chance, 1 = perfect)'); a.set_title('Telling freezing from non-freezing, by patient'); a.tick_params(axis='y', length=0, labelcolor=INK)
    a.text(G[-1]['auc_fi'], len(G) - .55, 'Freeze index', ha='center', fontsize=8.5); a.text(G[-1]['auc'], len(G) - .55, 'StrideSense', ha='center', fontsize=8.5); a.set_ylim(-.6, len(G) - .1); save(f, 'fig7_auc_by_patient', TAG)

# 8 ---- per-patient calibration
if os.path.exists(R + 'patient_calibration.json'):
    C = json.load(open(R + 'patient_calibration.json')); b_ = lambda r, K, m: 50 * (r['k'][K][m]['sens'] + r['k'][K][m]['spec'])
    f, ax = plt.subplots(1, 2, figsize=(7.2, 3.6), width_ratios=[1.25, 1], layout='constrained'); f.get_layout_engine().set(rect=(0, .05, 1, .95))
    G = sorted(C, key=lambda r: b_(r, '5', 'snn')); a = ax[0]
    for i, r in enumerate(G): a.plot([b_(r, '0', 'snn'), b_(r, '5', 'snn')], [i, i], color='#cccccc', lw=2, zorder=1)
    a.scatter([b_(r, '0', 'snn') for r in G], range(len(G)), s=40, facecolor='w', edgecolor=B, lw=1.6, zorder=2, label='Before'); a.scatter([b_(r, '5', 'snn') for r in G], range(len(G)), s=44, color=B, edgecolor='w', zorder=3, label='After 5 freezes')
    a.set_yticks(range(len(G)), [r['id'] for r in G]); a.tick_params(axis='y', length=0, labelcolor=INK); a.grid(axis='y', visible=False); a.set_xlim(60, 95); a.set_xlabel('Balanced accuracy (%)'); a.set_title('StrideSense, by patient'); a.legend(loc='lower right', fontsize=8)
    a = ax[1]
    for j, (m, n, c) in enumerate(M):
        for K, o, al in (('0', -.19, .35), ('5', .19, 1)):
            v = np.mean([b_(r, K, m) for r in C]); a.bar(j + o, v, .34, color=c, alpha=al); a.text(j + o, v + .6, f'{v:.1f}', ha='center', fontsize=8)
    a.set_xticks(range(3), [m[1] for m in M], fontsize=7.5); a.set_ylim(0, 100); a.grid(axis='x', visible=False); a.set_ylabel('Balanced accuracy (%)'); a.set_title('Mean (pale: before, solid: after)'); save(f, 'fig8_patient_calibration', 'Daphnet, 8 patients with freezes. Scored only on recordings after the 5th freeze')

# 6 ---- physical results, when the layout reports exist
if os.path.exists(R + 'physical.json'):
    H = json.load(open(R + 'physical.json')); f, ax = plt.subplots(1, 2, figsize=(7.2, 3.5), layout='constrained'); f.get_layout_engine().set(rect=(0, .055, 1, .945))
    for a, k, ti, u in ((ax[0], 'area', 'Cell area by block (thousand µm²)', 1e3), (ax[1], 'power', H['power_title'], 1)):
        it = sorted(H[k].items(), key=lambda x: x[1]); v = [x[1] / u for x in it]; a.barh([x[0] for x in it], v, color=B, height=.62); a.grid(axis='y', visible=False); a.set_title(ti); a.set_xlim(0, max(v) * 1.2); a.tick_params(axis='y', length=0, labelcolor=INK)
        for i, x in enumerate(v): a.text(x + max(v) * .015, i, f'{x:.1f}' if x >= 1 else f'{x:.2f}', va='center', fontsize=8.5)
    save(f, 'fig6_area_power', H['note'])
