#!/bin/zsh
# 全部重跑，2 个线程。顺序执行。
cd "${0:A:h}/.."; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
for f in 01_validate 02_sensitivity 03_measurement 03b_dominant 04_counterfactual 04b_fixed_rule 05_sim_vs_stat 06_independent_check 07_figures 08_initial_error 09_rigid_body 10_environment 11_budget 12_remedies 13_combined 14_figures; do
  [ -f experiments/$f.py ] && python3 experiments/$f.py </dev/null > results/${f%%_*}_log.txt 2>&1 && echo "$f ok"
done
