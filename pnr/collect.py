"""Gather layout, timing and power numbers into results/physical.json for the figures and README."""
import re, json
P = open('results/power.log').read(); S = open('results/signoff.log').read(); Z = open('results/synth_stat.txt').read()
def tot(t): return float(re.search(r'^Total\s+\S+\s+\S+\s+\S+\s+(\S+)', t, re.M).group(1)) * 1e6
idle, act = P.split('== active')[0], P.split('== active')[1]
N = {'u_spi': 'SPI port', 'u_enc': 'Spike encoder', 'u_fifo': 'Event FIFO', 'u_ctl': 'Sequencer', 'u_neu': 'Resonator core', 'u_out': 'Readout + cue', 'u_sram_param': 'Parameter SRAM', 'u_sram_state': 'State SRAM'}
def blocks(t):
    o = {}
    for k, n in N.items():
        q = t.split(f'inst core/{k}\n')[1].split('\ninst ')[0]; o[n] = sum(float(l.split()[3]) for l in q.splitlines() if re.match(r'\s+\S+\s+\S+\s+\S+\s+\S+\s+core', l)) * 1e6
    return o
b = blocks(act); b['Clock tree'] = max(tot(act.split('inst ')[0]) - sum(b.values()), 0)
area = {}
import collections; lef = open('tools/orfs/flow/platforms/sky130hd/lef/sky130_fd_sc_hd_merged.lef').read(); sz = {m: float(a) * float(c) for m, a, c in re.findall(r'MACRO (\S+)\n.*?SIZE\s+(\S+) BY\s+(\S+)', lef, re.S)}
a = collections.Counter()
for m, i in re.findall(r'^ (sky130_fd_sc_hd__\w+) \\?(\S+)', open('results/netlist_final.v').read(), re.M):
    if 'fill' in m or 'tap' in m: a['fill'] += sz.get(m, 0); continue
    k = re.match(r'core/(u_\w+)/', i); a[N[k.group(1)] if k else 'Clock + buffers'] += sz[m]
area = {k: v for k, v in a.items() if k != 'fill'}; ns = float(re.search(r'ACTIVE_NS (\d+)', open('results/active.log').read()).group(1))
R = dict(area=area, power=b, power_title='Power by block (µW, 500 kHz)', note='Post-layout estimate, typical corner. SRAM area (191 thousand µm² each) not shown at left; pads excluded', idle_uW=tot(idle), active_uW=tot(act),
  step_nJ=(tot(act) - tot(idle)) * ns / 24 * 1e-6, setup=float(re.search(r'== setup\s+worst slack (\S+)', S).group(1)), hold=float(re.search(r'== hold\s+worst slack (\S+)', S).group(1)),
  antenna=int((re.findall(r'Found (\d+) net viol', S) or [0])[-1]), cell_area=sum(area.values()))
json.dump(R, open('results/physical.json', 'w'), indent=1); print(json.dumps(R, indent=1))
