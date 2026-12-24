# DRC and LVS on the final GDS (logic, wiring, power grid; vendor SRAM and pad interiors excluded)
set -e; cd "$(dirname "$0")/.."; F=tools/orfs/flow
gunzip -kfc layout/stridesense_chip.gds.gz > /tmp/final.gds; python3 pnr/strip_vendor.py /tmp/final.gds /tmp/final_core.gds
python3 pnr/check_macro_pins.py /tmp/final_core.gds > results/connectivity.log; python3 pnr/lvs_prepare.py /tmp/final_core.gds
python3 $F/util/klayout_drc.py --deck $F/platforms/sky130hd/drc/sky130hd_drc.py --in-gds /tmp/final_core.gds --report-file /tmp/drc_final.lyrdb > results/drc.log 2>&1
python3 pnr/drc_summary.py /tmp/drc_final.lyrdb /tmp/final_core.gds > results/drc_summary.txt
python3 $F/util/klayout_lvs.py --deck $F/platforms/sky130hd/lvs/sky130hd_lvs.py --in-gds /tmp/lvs.gds --cdl-file /tmp/lvs.cdl --top-cell stridesense_chip --report-file /tmp/lvs_final.lvsdb > results/lvs.log 2>&1
echo CHECKS DONE
