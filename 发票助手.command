#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export PY="$PWD/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "请先按照 README.md 安装依赖。"
  exit 1
fi
mode=$(osascript -e 'button returned of (display dialog "选择处理方式。官网查验会将票号、日期和价税合计填入税务总局网站。" buttons {"取消","本地提取","官网查验"} default button "本地提取")') || exit 0
if [[ "$mode" == 本地提取 ]]; then
  folder=$(osascript -e 'POSIX path of (choose folder with prompt "选择发票文件夹")') || exit 0
  out="${folder%/}/发票清单-$(date +%Y%m%d-%H%M%S).xlsx"
  "$PY" -u scripts/check.py "$folder" "$out"
  open -R "$out"
else
  src=$(osascript -e 'POSIX path of (choose file with prompt "选择本助手生成的原始 Excel 清单")') || exit 0
  node scripts/app.cjs "$src"
fi
