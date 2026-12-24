"""Fill README.md from the result files, so its numbers always match the reports."""
import json,re,numpy as np
H=json.load(open('results/physical.json'));L=json.load(open('results/loso.json'))['folds'];P=json.load(open('results/precision.json'))
g=lambda m,k:100*np.nanmean([f[m][k] if f[m][k] is not None else np.nan for f in L]); d=lambda m:np.nanmean([f[m]['delay'] for f in L if f[m]['delay'] is not None])
st=lambda p:re.search(r'steps=(\d+) mismatches=(\d+)',open(p).read()).groups(); sim=st('results/rtl_sim.log'); pl=st('results/postlayout_sim.log')
ep=lambda m:(sum(f[m]['detected'] for f in L),sum(f[m]['episodes'] for f in L)); W=lambda k,b:100*np.mean(P[k][str(b)]); A=lambda k:np.mean([f[k] for f in L if f[k]])
wins=sum(f['auc']>f['auc_fi'] for f in L if f['auc']); nf=sum(1 for f in L if f['auc'])
rl=open('results/route.log').read(); wire=float(re.findall(r'Total wire length = (\d+)',rl)[-1])/1000; vio=re.findall(r'Number of violations = (\d+)',rl)[-1]
co=open('results/corners.log').read()
def sl(c,k):
    t=co.split(f'== {c} {k}')[1].split('==')[0]; return min(float(x) for x in re.findall(r'(-?[\d.]+) \((?:MET|VIOLATED)\)',t))
drc=re.search(r'Total violations: (\d+)',open('results/drc.log').read()).group(1); lvs='match' if 'Netlists match' in open('results/lvs.log').read() else 'DO NOT MATCH'
con=re.search(r'pins checked (\d+).*open nets (\d+) \| shorted groups (\d+)',open('results/connectivity.log').read()).groups()
from scipy.stats import wilcoxon
C=json.load(open('results/patient_calibration.json')); cs=lambda K,m,z:100*np.array([r['k'][K][m][z] for r in C]); cb=lambda K,m:(cs(K,m,'sens')+cs(K,m,'spec'))/2
dg=cb('5','snn')-cb('5','fip'); db=cb('5','snn')-cb('0','snn'); cm=np.mean([r['k']['5']['cal_minutes'] for r in C]); cal=st('results/rtl_sim_calibrated.log')
row=lambda n,m,K:f"| {n} | {cs(K,m,'sens').mean():.1f}% | {cs(K,m,'spec').mean():.1f}% | {cb(K,m).mean():.1f}% |"
ctab=chr(10).join([row('StrideSense, before','snn','0'),row('**StrideSense, calibrated**','snn','5'),row('Freeze index, calibrated','fi','5'),row('Index + power gate, before','fip','0'),row('Index + power gate, calibrated','fip','5')])
NEURON = r'''$$
\begin{aligned}
x' &= c x - s y + 32 \sum_{e} w_e \\
y' &= s x + c y
\end{aligned}
\qquad
\text{spike} = (x' \gt 32 \theta)
$$

Each neuron is a small damped resonator. Its state (x, y) turns and shrinks a little every step, at a rate set by c and s, and each input event e adds that input's weight w<sub>e</sub>. Movement near the neuron's own frequency builds the state up until x passes the threshold θ. The turn is worked out one bit at a time with shifts and adds, so the chip has no multiplier. All 64 neurons share this one circuit.'''

ARCH = r'''```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "Inter, Segoe UI, Helvetica, Arial, sans-serif", "fontSize": "14px", "primaryColor": "#ffffff", "primaryTextColor": "#1f2328", "primaryBorderColor": "#1f2328", "lineColor": "#57606a", "edgeLabelBackground": "#eaeef2", "tertiaryColor": "#f6f8fa"}}}%%
flowchart TB
    PIN_IN["<b>Host to chip</b><br/>9 acceleration values<br/>64 times a second<br/>SCK · CS_N · MOSI"]

    subgraph IN["Input stage"]
        direction LR
        SPI["SPI port<br/>spi_slave"] -->|sample| ENC["Spike encoder<br/>9 channels, send on change"] -->|event| FIFO[("Event FIFO<br/>36 × 5 b")]
    end

    subgraph CORE["Resonator core · 64 neurons, one circuit"]
        direction LR
        ACC["Add weights<br/>one event per clock"] --> ROT["Rotate and damp<br/>12 shift-add clocks"] --> CMP{"x′ > 32 θ ?"}
    end

    subgraph MEM["Memory · 2 × 1 KB SRAM"]
        direction LR
        PSRAM[("Parameter SRAM<br/>weights · c · s · θ<br/>4 words per neuron")]
        SSRAM[("State SRAM<br/>x · y, 16 b each<br/>1 word per neuron")]
    end

    subgraph OUT["Readout and cue"]
        direction LR
        SUM["3 leaky sums<br/>walk · stand · freeze"] --> WIN["Highest score<br/>plus bias wins"] --> CONF["8 freeze steps<br/>in a row"] --> TMR["Cue timer<br/>2 s"]
    end

    SEQ["<b>Sequencer</b><br/>registers · neuron loop · memory access"]
    PIN_OUT["<b>Chip to host</b><br/>CUE · FREEZE · CLS · BUSY · EVENT · MISO"]

    PIN_IN --> IN
    IN -->|"events of this step, replayed for each neuron"| CORE
    CORE <-->|"parameters · x · y"| MEM
    CORE -->|"spike and output weights"| OUT
    SEQ -.->|"read, add, rotate, write back"| CORE
    SEQ -.->|"bias · confirm · hold"| OUT
    OUT --> PIN_OUT

    classDef pins fill:#eaeef2,stroke:#57606a,color:#1f2328
    classDef mem fill:#fff1db,stroke:#b35c00,color:#1f2328
    classDef spike fill:#fbe7f1,stroke:#a3166f,color:#1f2328
    classDef data fill:#e3eefa,stroke:#1f4e79,color:#1f2328
    classDef plain fill:#ffffff,stroke:#57606a,color:#1f2328
    class PIN_IN,PIN_OUT pins
    class PSRAM,SSRAM mem
    class SUM,WIN,CONF,TMR spike
    class ACC,ROT,CMP data
    class SPI,ENC,FIFO,SEQ plain
    style IN fill:#f6f8fa,stroke:#57606a,color:#1f2328
    style CORE fill:#f3f8fd,stroke:#1f4e79,color:#1f2328
    style MEM fill:#fffaf3,stroke:#b35c00,color:#1f2328
    style OUT fill:#fdf5f9,stroke:#a3166f,color:#1f2328
```'''

open('README.md','w').write(f'''# StrideSense: event-driven freezing-of-gait detector

<p align="center">
  <img src="https://img.shields.io/badge/PDK-SkyWater%20130%20nm-22D3EE" alt="SkyWater 130 nm">
  <img src="https://img.shields.io/badge/Flow-OpenROAD-A78BFA" alt="OpenROAD">
  <img src="https://img.shields.io/badge/HDL-Verilog-F472B6" alt="Verilog">
  <img src="https://img.shields.io/badge/Data-Daphnet%2C%2010%20patients-8B949E" alt="Daphnet dataset, 10 patients">
</p>

**StrideSense** is a spiking neural network chip design that detects freezing of gait in Parkinson's
disease from three motion sensors and triggers a vibration cue. It is written in Verilog and laid out
in the open SkyWater 130 nm process. Movement arrives as events, sent only when a sensor value
changes; 64 resonate-and-fire neurons, built only from shifts and adds, respond to its rhythm; and a
readout scores walking, standing and freezing. Weights load over SPI, so retraining does not change
the chip. The layout is 1.262 × 1.380 mm and is estimated to use {H['active_uW']:.0f} µW at 500 kHz.

<p align="center">
  <img src="layout/stridesense_labelled.png" alt="StrideSense chip layout with each block outlined and labelled, 1.262 by 1.380 mm" width="75%">
</p>

<p align="center"><b>3D view:</b> <a href="https://anujgite10-10.github.io/stridesense/">anujgite10-10.github.io/stridesense</a></p>

---

## 🧠 At a glance

| | |
|---|---|
| **Task** | walk, stand or freeze, decided 64 times a second |
| **Input** | 3 accelerometers × 3 axes = 9 channels, 16-bit |
| **Encoder** | one event per 25 or 40 mg of change, up to 4 per channel per step |
| **Neurons** | 64 resonate-and-fire, time-shared on one circuit |
| **Neuron state** | x and y, 16-bit signed, saturating |
| **Weights** | 4-bit input weights, 6-bit output weights |
| **Cue** | after 8 freeze decisions in a row, held for 2 s |
| **Memory** | 2 SRAM macros, 1 KB each |
| **Clock** | 500 kHz; the longest step takes about 3,460 clocks, so 250 kHz is enough |
| **Power** | {H['active_uW']:.0f} µW at 500 kHz, post-layout estimate, typical corner, pads excluded |
| **Real-patient result** | {g('snn','sens'):.1f}% sensitivity, {g('snn','spec'):.1f}% specificity, on patients the network never saw |

---

## ⚡ The neuron

{NEURON}

<p align="center">
  <img src="figures/fig1_signal_path.png" alt="Signal path from acceleration to events, neuron spikes, class scores and cue" width="76%">
</p>

---

## 🔭 Architecture

{ARCH}

One time step:

1. The host sends nine acceleration values over SPI. The encoder turns changes into events and the FIFO keeps them.
2. For each of the 64 neurons, the sequencer reads its parameters and state, adds the weights of the step's events, rotates the state and writes it back.
3. Each spike adds that neuron's output weights to the walk, stand and freeze scores.
4. The highest score wins. Eight freeze decisions in a row raise `FREEZE` and `CUE`. Freeze decisions in the first 2 seconds after reset or clear are ignored while the encoder settles.

---

## 🔬 The chip

| Floorplan, power stripes and pads | Clock tree | Cell density |
|:---:|:---:|:---:|
| <img src="layout/openroad/a_floorplan_power.png" alt="Floorplan with power stripes, two SRAMs and I/O pads" width="260"> | <img src="layout/openroad/b_clock_tree.png" alt="Clock wires, clock buffers and flip-flops" width="260"> | <img src="layout/openroad/c_cell_density.png" alt="Cell density heat map in 10 micrometre bins" width="260"> |

<p align="center"><sub>Drawn by OpenROAD from the final layout. In the density map, the two SRAMs count as 100% full.</sub></p>

### Sign-off

| Check | Result |
|---|---|
| Router design rules | {vio} violations |
| DRC, metal layers and grid (KLayout) | {drc} violations |
| LVS, all logic at transistor level | netlists {lvs} |
| SRAM, core supply and signal pad connections ({con[0]} pins with logic) | {con[1]} open, {con[2]} shorted |
| Antenna | {H['antenna']} nets failing |
| Timing at 10 MHz, slow (100 °C, 1.60 V) | setup +{sl('ss','setup'):.1f} ns, hold +{sl('ss','hold'):.2f} ns |
| Timing at 10 MHz, typical (25 °C, 1.80 V) | setup +{sl('tt','setup'):.1f} ns, hold +{sl('tt','hold'):.2f} ns |
| Timing at 10 MHz, fast (-40 °C, 1.95 V) | setup +{sl('ff','setup'):.1f} ns, hold +{sl('ff','hold'):.2f} ns |

DRC and LVS cover the logic, wiring and power grid. The insides of the vendor SRAM and pad cells were left out.

| | |
|---|---|
| **Process** | SkyWater 130 nm, `sky130_fd_sc_hd` cells, 1.8 V core |
| **Flow** | Yosys, OpenROAD, KLayout |
| **Die** | 1.262 × 1.380 mm, 24 pads (12 signal, 12 supply) |
| **Logic cell area** | {H['cell_area']/1e6:.3f} mm² |
| **Wiring** | {wire:.0f} mm |
| **Top module** | `stridesense_chip` |

---

## 🔌 Interface

### Pins

| Pin | Dir | Function |
|---|---|---|
| `CLK` | in | system clock, at least 6 times faster than `SCK` |
| `RST_N` | in | reset, active low |
| `SCK`, `CS_N`, `MOSI` | in | SPI from the host |
| `MISO` | out | SPI read data |
| `CUE` | out | drives the vibration cue |
| `FREEZE` | out | freezing confirmed |
| `CLS1`, `CLS0` | out | current class: 0 walk, 1 stand, 2 freeze |
| `BUSY` | out | a time step is being computed |
| `EVENT` | out | pulses for every encoder event |

### SPI

A frame is one command byte (`write, target[2:0], 0000`), one address byte, then data, most significant bit first. The address moves on by itself, so one frame can carry many words.

| Target | Contents | Word |
|---|---|---|
| 0 | registers | 16 bit |
| 1 | parameter SRAM, 4 words per neuron | 32 bit |
| 3 | sensor sample, address = channel 0 to 8 | 16 bit |

### Registers

| Addr | Write | Reset | Read |
|---|---|---|---|
| 0 | encoder threshold, mg | 40 | status: `0x5A`, busy, cue, freeze, class |
| 1 | bias, walk | 0 | time steps since clear |
| 2 | bias, stand | 0 | walk score |
| 3 | bias, freeze | 0 | stand score |
| 4 | [15:8] cue hold, [7:0] freeze steps to confirm | 128, 8 | freeze score |
| 5 | bit 0: clear states, scores and cue | – | neurons that spiked in the last step |
| 6 | – | – | encoder threshold |
| 7 | – | – | cue hold, freeze steps to confirm |

After the last sample of a step, **wait 16 clocks before reading `BUSY`**, then wait for `BUSY` to go low before sending the next step.

---

## 🧪 Verification

| Test | What it checks | Result |
|---|---|---|
| Verilog against the integer model | real patient recording, every step | {sim[0]} steps, {sim[1]} mismatches |
| Calibrated settings | later recording of patient S02 | {cal[0]} steps, {cal[1]} mismatches |
| Netlist after place and route | driven at the bond pads | {pl[0]} steps, {pl[1]} mismatches |

---

## 📊 Results

### On patients the network never saw

Daphnet dataset: 10 people with Parkinson's disease, {ep('snn')[1]} freezes, 8 of the 10 patients froze. Each patient was tested with a network trained only on the other nine.

| | StrideSense | Freeze index | Freeze index + power gate |
|---|---|---|---|
| Sensitivity | {g('snn','sens'):.1f}% | {g('fi','sens'):.1f}% | {g('fip','sens'):.1f}% |
| Specificity | {g('snn','spec'):.1f}% | {g('fi','spec'):.1f}% | {g('fip','spec'):.1f}% |
| Mean of the two | {(g('snn','sens')+g('snn','spec'))/2:.1f}% | {(g('fi','sens')+g('fi','spec'))/2:.1f}% | {(g('fip','sens')+g('fip','spec'))/2:.1f}% |
| Freezes caught at least once | {ep('snn')[0]} of {ep('snn')[1]} | {ep('fi')[0]} of {ep('fi')[1]} | {ep('fip')[0]} of {ep('fip')[1]} |
| False alarms at low movement | {g('snn','fa_stand'):.1f}% | {g('fi','fa_stand'):.1f}% | {g('fip','fa_stand'):.1f}% |
| Area under ROC curve | {A('auc'):.2f} | {A('auc_fi'):.2f} | not defined (two thresholds) |

<p align="center">
  <img src="figures/fig7_auc_by_patient.png" alt="Area under the ROC curve for each patient, StrideSense against the freeze index" width="80%">
</p>

- **The chip ranks freezing above non-freezing better than the freeze index for {wins} of {nf} patients.** This is the strongest result.
- **At its chosen threshold it is level overall with the power-gated index,** not better. It gives fewer false alarms but misses more freezing time.
- The dataset's authors reported 73.1% sensitivity and 81.6% specificity for their own patient-independent system. Their protocol differs, so this is context, not a like-for-like comparison.
- Daphnet does not label standing. "Low movement" is a rule based on movement energy, not a clinical label.
- Encoder threshold and training length were picked inside the training patients only. A first pass with fixed settings gave 72.1% / 85.8% and is kept in `results/loso_first_pass.json`.

### Calibrated to each patient

The first five freezes of each patient (about {cm:.0f} minutes of recording) set one register, the freeze bias. The weights still come from other patients. All rows are scored on the same later recordings ({sum(r['test_freezes'] for r in C)} freezes, {sum(r['test_minutes'] for r in C):.0f} minutes), and the baselines were calibrated on the same data.

| Later recordings, 8 patients | Sensitivity | Specificity | Mean of the two |
|---|---|---|---|
{ctab}

<p align="center">
  <img src="figures/fig8_patient_calibration.png" alt="Effect of calibration for each patient" width="88%">
</p>

- Calibration helped {(db>0).sum()} of 8 patients, by {db.mean():.1f} points on average (Wilcoxon p = {wilcoxon(db).pvalue:.3f}).
- The lead over the calibrated power-gated index is {dg.mean():.1f} points and is not statistically significant ({(dg>0).sum()} of 8 patients, p = {wilcoxon(dg).pvalue:.2f}).
- With only one or two freezes, results were slightly worse than no calibration.
- Precision stays low ({cs('5','snn','prec').mean():.0f}%): most alarm time is still outside labelled freezes.
- The two patients who never froze cannot be calibrated this way and are not included.

### More figures

| | |
|:---:|:---:|
| <img src="figures/fig2_patient_comparison.png" alt="Results by patient" width="400"> | <img src="figures/fig3_confusion.png" alt="Confusion matrix" width="400"> |
| <img src="figures/fig4_resonator_bank.png" alt="Tuning of the 64 resonators" width="400"> | <img src="figures/fig5_precision.png" alt="Accuracy against number of bits" width="400"> |
| <img src="figures/fig6_area_power.png" alt="Area and power by block" width="400"> | |

- **Number of bits:** balanced accuracy is {W('state',16):.1f}% with 16-bit neuron state, {W('state',12):.1f}% with 12-bit and {W('state',8):.1f}% (chance) with 8-bit. For weights it is {W('weight',4):.1f}% at 4 bits and {W('weight',2):.1f}% at 2 bits.
- **Power is almost all standing cost:** SRAM leakage and the free-running clock. One time step adds only {H['step_nJ']:.1f} nJ.

---

## 🔁 Run it again

1. Download Daphnet (UCI dataset 245) and unzip it into `data/`. It is not included here. Without it, the model code uses synthetic gait and labels its figures as synthetic.
2. In `model/`: `python3 experiment.py`, then `calibrate_patient.py`, `export_vectors.py` and `precision_sweep.py`.
3. In `figures/`: `python3 make_figures.py`.
4. Layout, in order: `synth.ys`, `floorplan.py`, `1_floorplan.tcl`, `2_place.tcl` (needs `region_place.c` compiled to `/tmp/region_place`), `3_cts_groute.tcl`, `4_route.tcl`, `antenna_list.tcl`, `antenna_eco.py`, `antenna_eco.tcl`, `5_signoff.tcl`, `8_corners.tcl`, `make_gds.py`, `check_all.sh`, `render_layout.py`, `9_openroad_images.tcl`. Run every step from the project folder. Unzip `results/chip.spef.gz` before `8_corners.tcl`, and set `FINAL=results/5_final.odb`.

The layout steps read the PDK files from a folder named `tools/` inside the project (a link works too):

| In `tools/` | Get it from |
|---|---|
| `orfs/` | [OpenROAD-flow-scripts](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts) |
| `efabless_sram/` | [sky130_sram_macros](https://github.com/efabless/sky130_sram_macros) |
| `opdk/` | [open_pdks](https://github.com/RTimothyEdwards/open_pdks) |
| `io/` | [skywater-pdk-libs-sky130_fd_io](https://github.com/google/skywater-pdk-libs-sky130_fd_io) |
| `corners/` | `sky130_fd_sc_hd__ss_100C_1v60.lib` and `sky130_fd_sc_hd__ff_n40C_1v95.lib`, built from [skywater-pdk-libs-sky130_fd_sc_hd](https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd) |

| Folder | Contents |
|---|---|
| `rtl/` | the chip in Verilog |
| `tb/` | testbench, test vectors, simulation models |
| `model/` | training, integer model, experiments |
| `pnr/` | synthesis, floorplan, placement, routing, sign-off |
| `layout/` | final GDS and pictures |
| `docs/` | the 3D page (`index.html`); it also works offline |
| `view3d/` | chip file and viewer code behind the 3D page |
| `figures/` | plots as PNG and PDF, plus their code |
| `results/` | logs, reports, weights, final netlist |

---

## 📚 Credits

- **Data:** M. Bächlin et al., "Wearable Assistant for Parkinson's Disease Patients With the Freezing of Gait Symptom", IEEE Transactions on Information Technology in Biomedicine, 14(2), 2010, pp. 436-446. Cite it in any publication that uses Daphnet.
- **Tools and cells:** Yosys, OpenROAD, Icarus Verilog, KLayout; SkyWater open PDK; SRAM macros from OpenRAM/Efabless.
- **3D view:** a modified copy of the [Tiny Tapeout GDS viewer](https://github.com/TinyTapeout/tinytapeout_gds_viewer) (Apache 2.0). In it, the vendor memories and pads are simplified: no contact dots, and the memories start at metal 1.

---

<p align="center">
  <sub>Designed by <b>Anuj Gite</b> · OpenROAD · SkyWater 130 nm</sub>
</p>
''')
