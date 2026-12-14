# LLM Wiki × PageIndex 框架

**一套讓 LLM 持續維護個人／團隊知識庫的架構框架。**
以 Andrej Karpathy 的 LLM Wiki（三層三操作）為基礎，加入 PageIndex 章節樹作為回原文、精確到頁的通道，擴充為**四層 × 四操作**。

- **Wiki** 存消化過、會累積的理解
- **PageIndex 層** 是回到原文、精確到頁的地圖

## 框架總覽

```mermaid
flowchart TB
    S["Schema 層 · CLAUDE.md<br/>規則、門檻、格式"]
    R[("Raw 層 · raw/<br/>事實依據（唯讀）")]
    P["PageIndex 層 · .pageindex/<br/>原文的地圖（可重建）"]
    W["Wiki 層 · wiki/<br/>累積的理解"]
    R -- "建樹（長篇、參考型文件）" --> P
    R -- "整份讀（短文件）" --> W
    P -- "章節地圖、逐節讀取" --> W
    S -. "每次操作先讀" .-> W
```

### 四層

| 層 | 位置 | 一句話 | 不變式 |
|---|---|---|---|
| Raw | `raw/` | 事實依據 | 只有使用者新增或刪除；LLM 只讀 |
| PageIndex | `.pageindex/` | 原文的地圖 | 可完整重建、刪除不失知識、不手改、不含判斷 |
| Wiki | `wiki/` | 累積的理解 | 唯一累積知識的地方；主張可追溯；整合進度記在這裡 |
| Schema | `CLAUDE.md` | 規則 | 唯一存放規則的地方；修改需使用者同意 |

### 四種操作

| 操作 | 驅動 | 一句話 |
|---|---|---|
| **Ingest** | 新資料 | 以文件為中心整合進 wiki；長文件先建樹、逐節整合，可分次完成 |
| **Query** | 問題 | 只用 wiki 回答；子主張判定 ✅／◐／✗，位置已知的小範圍可查證原文 |
| **Deep Query** | 超出 wiki 的問題 | 以問題為中心，沿章節樹跨文件回原文研究，結果回寫 wiki |
| **Lint** | 品質 | 檢查 wiki 內容，以及 PageIndex 層的一致性、樹品質、引用正確性 |

```mermaid
flowchart LR
    Q["Query"] -->|"全部 ✅"| A["回答"]
    Q -->|"◐ 且位置已知"| V["查證原文"] --> A
    Q -->|"✗ 或需找位置"| D["Deep Query"]
    D --> T["讀章節樹選節點"] --> O["讀原文"] --> B["回寫 wiki"]
```

## 文件

| 文件 | 內容 |
|---|---|
| [docs/architecture.md](docs/architecture.md) | **架構設計**：背景、新舊架構差異、PageIndex 層 vs Wiki 層、生命週期、設計決策、支援格式 |
| [docs/framework.md](docs/framework.md) | **操作規格**：名詞、不變式、四種操作的步驟、Query「不夠」的判斷（C1–C5）、建樹條件、Lint L1–L5 |
| [docs/known-issues.md](docs/known-issues.md) | **已知問題與改進提案**：規格與實作不一致、架構漏洞、wiki 冗長對策（紀錄用，尚未處理） |

## 參考實作：Claude Code skill

`skills/llm-wiki/` 是本框架的 Claude Code skill 實作。

```
skills/llm-wiki/
├─ SKILL.md                 # 操作摘要（Claude 讀這份）
├─ references/framework.md  # → docs/framework.md（符號連結）
├─ templates/               # Schema、index、log、overview、source、concept、synthesis
└─ scripts/
   ├─ init_wiki.sh          # 建立知識庫骨架
   ├─ pageindex_layer.py    # build / map / read / diff / status
   └─ lint_wiki.py          # 機械式 lint（wiki 內容 + PageIndex L1–L3）
```

### 安裝

```bash
git clone https://github.com/TingYo1995/llm-wiki-framework.git
ln -s "$PWD/llm-wiki-framework/skills/llm-wiki" ~/.claude/skills/llm-wiki
```

請用符號連結安裝；若要複製資料夾，使用 `cp -RL`，讓 `references/framework.md` 一併複製實體檔案。

選用依賴：

| 用途 | 安裝 |
|---|---|
| PDF 建樹 | `pip install -U pageindex`，並設定 `PAGEINDEX_INDEX_MODEL`（LiteLLM 模型名）與對應 API key |
| Word 建樹 | `brew install pandoc` |

未安裝時仍可運作：PDF 改走整份讀，Markdown 用內建標題解析器建樹。

### 使用

對 Claude 說：

- 「在 `~/wiki/xxx` 建立一個主題是 OOO 的 LLM wiki」
- 「把 raw 裡的新資料 ingest 進 wiki」
- 「根據 wiki，……？」
- 「深入查：……」
- 「lint 這個 wiki」

### 實作狀態

| 項目 | 狀態 |
|---|---|
| Markdown 建樹、章節地圖、讀取、重建比對 | 已用範例知識庫測試 |
| Lint（wiki 內容、L1–L3） | 已測試 |
| PDF 經 PageIndex 建樹 | 依其 README 的 API 撰寫，**尚未實測** |
| Word 經 pandoc 轉檔 | **尚未實測** |

## 致謝

- Andrej Karpathy 的 LLM Wiki 構想
- [VectifyAI/PageIndex](https://github.com/VectifyAI/PageIndex)
