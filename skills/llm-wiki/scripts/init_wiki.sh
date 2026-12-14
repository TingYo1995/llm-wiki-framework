#!/usr/bin/env bash
# 建立 LLM Wiki 骨架。用法：init_wiki.sh <wiki根目錄> "<主題>"
# 不覆蓋任何既有檔案。
set -euo pipefail

ROOT="${1:?用法: init_wiki.sh <wiki根目錄> \"<主題>\"}"
TOPIC="${2:-My Knowledge Base}"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TPL="$SKILL_DIR/templates"
DATE="$(date +%Y-%m-%d)"

mkdir -p "$ROOT"/raw/assets "$ROOT"/templates "$ROOT"/.pageindex/trees \
         "$ROOT"/wiki/sources "$ROOT"/wiki/concepts "$ROOT"/wiki/syntheses

render() {  # render <template> <dest>
  local src="$1" dest="$2"
  if [[ -e "$dest" ]]; then
    echo "略過（已存在）：$dest"
  else
    sed -e "s|{{TOPIC}}|${TOPIC//|/\\|}|g" -e "s|{{DATE}}|$DATE|g" "$src" > "$dest"
    echo "建立：$dest"
  fi
}

render "$TPL/schema.md"   "$ROOT/CLAUDE.md"
render "$TPL/index.md"    "$ROOT/wiki/index.md"
render "$TPL/log.md"      "$ROOT/wiki/log.md"
render "$TPL/overview.md" "$ROOT/wiki/overview.md"
for t in source concept synthesis; do
  [[ -e "$ROOT/templates/$t.md" ]] && echo "略過（已存在）：$ROOT/templates/$t.md" \
    || { cp "$TPL/$t.md" "$ROOT/templates/$t.md"; echo "建立：$ROOT/templates/$t.md"; }
done

if [[ ! -e "$ROOT/README.md" ]]; then
  cat > "$ROOT/README.md" <<README
# $TOPIC — LLM Wiki

Karpathy 式 LLM Wiki 知識庫。

- \`raw/\`：原始資料（唯讀，事實依據）
- \`.pageindex/\`：長篇文件的章節樹（腳本產生，可刪除重建）
- \`wiki/\`：LLM 維護的知識頁（從 \`wiki/index.md\` 開始看）
- \`CLAUDE.md\`：Schema，定義操作規範

操作：
- **Ingest**：把檔案放進 \`raw/\`，對 Claude 說「ingest raw/ 的新資料」
- **Query**：「根據 wiki，……？」有價值的答案會回寫到 \`wiki/syntheses/\`
- **Deep Query**：「深入查……」透過章節樹回原文研究，結果回寫 wiki
- **Lint**：「lint 這個 wiki」
README
  echo "建立：$ROOT/README.md"
fi
touch "$ROOT/raw/assets/.gitkeep"
echo "完成：$ROOT"
