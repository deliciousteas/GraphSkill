
#!/bin/bash
set -e

cd ~/GraphSkill


source .venv/bin/activate

echo "========== 实验 1 开始 =========="
python ./runners/run_topk_sensitivity_simple_small_tasks.py

echo "========== 实验 2 开始 =========="
python ./runners/run_topk_sensitivity_simple_large_tasks.py


echo "========== 实验 3 开始 =========="
python ./runners/run_topk_sensitivity.py

echo "========== 所有实验执行完成 =========="
