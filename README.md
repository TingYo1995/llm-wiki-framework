# llm-wiki-skill

A Claude Code skill for building and maintaining a **Karpathy-style LLM Wiki**, extended with a **PageIndex layer** for long documents.

在原始資料與使用者之間加一層由 LLM 持續維護的 Wiki，讓知識逐次累積；長篇 PDF、規範、報告另建章節樹，作為回原文、精確到頁的通道。

## 架構：四層 × 四操作

| 層 | 位置 | 一句話 | 不變式 |
|---|---|---|---|
| Raw | `raw/` | 事實依據 | LLM 只讀不改 |
| PageIndex | `.pageindex/` | 原文的地圖 | 可刪除重建、不手改、不含判斷 |
| Wiki | `wiki/` | 累積的理解 | 唯一累積知識的地方；主張可追溯 |
| Schema | `CLAUDE.md` | 規則 | 修改需使用者同意 |

| 操作 | 驅動 | 一句話 |
|---|---|---|
| Ingest | 新資料 | 以文件為中心整合進 wiki；長文件先建樹、逐節整合 |
| Query | 問題 | 只用 wiki 回答；位置已知的小範圍可查證原文 |
| Deep Query | 超出 wiki 的問題 | 透過章節樹回原文檢索推理，結果回寫 wiki |
| Lint | 品質 | 檢查 wiki 與 PageIndex 層的一致、正確、新鮮 |

完整規格：[`skills/llm-wiki/references/framework.md`](skills/llm-wiki/references/framework.md)

## 安裝

```bash
git clone <this-repo> && ln -s "$PWD/llm-wiki-skill/skills/llm-wiki" ~/.claude/skills/llm-wiki
```

選用依賴：

| 用途 | 安裝 |
|---|---|
| PDF 建樹 | `pip install -U pageindex`，並設定 `PAGEINDEX_INDEX_MODEL`（LiteLLM 模型名）與對應 API key |
| Word 建樹 | `brew install pandoc` |

未安裝時 skill 仍可運作：PDF 改走整份讀，Markdown 用內建標題解析器建樹。

## 使用

對 Claude 說：

- 「在 `~/wiki/xxx` 建立一個主題是 OOO 的 LLM wiki」
- 「把 raw 裡的新資料 ingest 進 wiki」
- 「根據 wiki，……？」
- 「深入查：……」
- 「lint 這個 wiki」

## 結構

```
skills/llm-wiki/
├─ SKILL.md                 # 操作摘要（Claude 讀這份）
├─ references/framework.md  # 完整規格與判斷規則
├─ templates/               # Schema、index、log、overview、source、concept、synthesis
└─ scripts/
   ├─ init_wiki.sh          # 建立知識庫骨架
   ├─ pageindex_layer.py    # build / map / read / diff / status
   └─ lint_wiki.py          # 機械式 lint（wiki 內容 + PageIndex L1–L3）
```

## 狀態

- Markdown 建樹、章節地圖、讀取、重建比對、lint：已用範例知識庫測試。
- PDF 經 PageIndex 建樹：依其 README 的 API 撰寫，**尚未實測**。

## 致謝

- Andrej Karpathy 的 LLM Wiki 構想
- [VectifyAI/PageIndex](https://github.com/VectifyAI/PageIndex)
