#!/bin/zsh
# 全部重跑，2 个线程。顺序执行。
cd "${0:A:h}/.."; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
for f in 01_validate 02_sensitivity 03_measurement 03b_dominant 04_counterfactual 04b_fixed_rule 05_sim_vs_stat 06_independent_check 07_figures 08_initial_error 09_rigid_body 10_environment 11_budget 12_remedies 13_combined 14_figures 19_requirements; do
  [ -f experiments/$f.py ] && python3 experiments/$f.py </dev/null > results/${f%%_*}_log.txt 2>&1 && echo "$f ok"
done
for k in 20_drop_calibration 21_drop_audio; do python3 experiments/$k.py > /dev/null && echo "$k ok"; done   # 20 要装 node，用来和网页比
# 真实网球：坐标和落点表在 16_real_tennis/data 里，不用下载视频
( cd experiments/16_real_tennis && python3 predict.py && python3 compare.py ) > results/16_log.txt 2>&1 && echo "16 ok"
for w in 0.2 0.3; do python3 experiments/16_real_tennis/twin.py real $w; done; for s in 0.5 2; do for k in 1 2 3 4; do python3 experiments/16_real_tennis/twin.py sim $s $k; done; done
for k in 原来 实测 实测_好 实测_差 只换_{px,corner,x0,cd,lag,drop,z} 实测_去掉{测量,球与空气,风} 实测_{后方高2.5m,后方高1.2m,后方高4m,侧面高2.5m}; do python3 experiments/17_measured_precision.py $k; done; python3 experiments/17_measured_precision.py > results/17_log.txt; python3 experiments/18_figures_real.py
python3 experiments/22_rollout.py > /dev/null && python3 experiments/23_figure_rollout.py && echo "22 ok"
# 15 要先下载数据，见脚本开头
