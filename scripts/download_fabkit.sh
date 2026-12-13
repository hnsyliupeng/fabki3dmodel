#!/usr/bin/env bash
# FabKit 一键下载（USD + GLB，默认尺寸，全部整机）
# 用法: bash scripts/download_fabkit.sh [额外参数...]
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== FabKit 下载：USD + GLB（default）=="
echo "来源: https://fabkit.dev/library  /  HuggingFace alaaeldakrory/fabkit (CC BY 4.0)"
python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes default "$@"
echo "完成。文件在 assets/<分类>/<资产>/ 下，报告 assets/_download_report.json"
