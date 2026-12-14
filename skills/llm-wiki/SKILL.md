---
name: llm-wiki
description: 建立與維護 Karpathy 式 LLM Wiki 知識庫：Raw / PageIndex / Wiki / Schema 四層，Ingest / Query / Deep Query / Lint 四種操作；長篇 PDF、規範、報告可用 PageIndex 建章節樹，精確到頁回原文查證。當使用者要「建立 LLM wiki / 知識庫 / 第二大腦」、「把這份資料 ingest 進 wiki」、「根據 wiki 回答」、「深入查 / deep query / 查原文」、「把答案回寫 wiki」、「lint / 健檢 wiki」、「建索引 / 重建章節樹」時使用。也適用於 Obsidian vault 形式的 Markdown 知識庫。
---

# LLM Wiki（Karpathy 式知識庫 + PageIndex 層）

在原始資料與使用者之間加一層**由 LLM 持續維護的 Wiki**，讓知識逐次累積；
長篇文件另有 **PageIndex 層**（章節樹）作為回原文、精確到頁的通道。

> 完整規格與所有判斷規則：`references/framework.md`。遇到門檻、判定、處置的問題，以該文件為準。

---

## 四層

| 層 | 位置 | 一句話 | 不變式 |
|---|---|---|---|
| **Raw** | `raw/` | 事實依據 | LLM 只讀不改 |
| **PageIndex** | `.pageindex/` | 原文的地圖 | 可刪除重建、不手改、不含判斷 |
| **Wiki** | `wiki/` | 累積的理解 | 唯一累積知識的地方；主張可追溯；整合進度記在這裡 |
| **Schema** | `CLAUDE.md` | 規則 | 修改需使用者同意 |

## 四種操作

| 操作 | 驅動 | 一句話 |
|---|---|---|
| **Ingest** | 新資料 | 以文件為中心整合進 wiki；長文件先建樹、逐節整合 |
| **Query** | 問題 | 只用 wiki 回答；位置已知的小範圍可查證原文 |
| **Deep Query** | 超出 wiki 的問題 | 透過章節樹回原文檢索推理，結果回寫 wiki |
| **Lint** | 品質 | 檢查 wiki 內容與 PageIndex 層的一致、正確、新鮮 |

## 判斷要執行哪個流程

1. 目標資料夾沒有 `CLAUDE.md` + `raw/` + `wiki/` → **Init**。
2. 新資料、「ingest」、或 `raw/` 有未整合檔案 → **Ingest**。
3. 「根據 wiki…」的問題 → **Query**（判定不足時建議升級）。
4. 「深入查 / deep query / 查原文 / 研究」，或使用者同意 Query 升級 → **Deep Query**。
5. 「lint / 健檢」，或距上次 lint 已 ingest ≥ 5 份 → **Lint**（可主動建議）。

不確定 wiki 根目錄時先詢問；不要在錯的資料夾建立結構。

## 工具腳本

`S=~/.claude/skills/llm-wiki/scripts`，`<root>` 為知識庫根目錄：

| 指令 | 用途 |
|---|---|
| `bash $S/init_wiki.sh <root> "<主題>"` | 建立骨架（不覆蓋既有檔案） |
| `python3 $S/pageindex_layer.py build <root> <raw檔> [--builder auto\|pageindex\|headings] [--force]` | 建樹／重建，登記 manifest |
| `python3 $S/pageindex_layer.py map <root> <raw檔>` | 輸出章節地圖 markdown（貼進來源頁） |
| `python3 $S/pageindex_layer.py read <root> <raw檔> <節點ID或範圍>` | 讀原文：`0007`、`3.2`、`22-28` |
| `python3 $S/pageindex_layer.py diff <root> <raw檔>` | 重建後新舊節點對應 |
| `python3 $S/pageindex_layer.py status <root>` | manifest 與 raw 一致性（L1） |
| `python3 $S/lint_wiki.py <root>` | 機械式 lint（W、L1–L3），只讀 |

PDF 建樹需要 `pip install pageindex`，並設定模型（見 README）。未安裝時：PDF 改走整份讀；Markdown／Word 用 `headings` 建樹器不需要 PageIndex。

---

## Init

1. 確認根目錄與主題。
2. `init_wiki.sh` 建立 `CLAUDE.md`、`README.md`、`raw/assets/`、`templates/`、`wiki/{index,log,overview}.md`、`wiki/{sources,concepts,syntheses}/`、`.pageindex/`。
3. 與使用者確認 `CLAUDE.md` 的主題範圍、領域分類、門檻（建樹頁數、查證頁數、Deep Query 上限）。
4. log 記 `init`。

## Ingest

**一次一份來源**（初期務必如此）。

1. 讀 `CLAUDE.md`、`wiki/index.md`。
2. **建樹判斷**（依序）：無章節結構 → 整份讀；參考型文件（標準、規範、法規、手冊、合約、調查報告）→ 建樹；PDF ≥ 30 頁或 MD／Word ≥ 15,000 字 → 建樹；其他 → 整份讀。
3. 建 `wiki/sources/<slug>.md`，frontmatter 填 `index_mode`、`index_reason`。
4. **整份讀**：閱讀全文 → 更新或新建概念頁。
   **建樹**：`build` → `map` 貼進來源頁 → 依範圍把節點標 ⏳／⛔ → 逐一 `read` ⏳ 節點 → 更新或新建概念頁（主張附 `（[[sources/slug]] p.22–28）` 或 `§3.2`）→ 節點標 ✅。
5. 衝突放「⚠ 矛盾／待確認」區塊，不直接覆蓋。
6. 補雙向連結、更新 frontmatter 的 `updated` 與 `sources`。
7. 更新 `index.md`（必要時 `overview.md`），log 追加紀錄（含 PageIndex 動作）。
8. 回報：新建／更新的頁、矛盾、剩餘的 ⏳。

同一 raw 檔內容變更 → `build --force` → `diff` → 變動節點標 🔁。

## Query

1. 讀 `index.md` → 讀相關頁面。
2. 把問題拆成子主張，逐一判定：
   - ✅ 有依據：wiki 有明確說法、來源、位置引用
   - ◐ 有但不足：精確度不足（C2）、無位置引用／draft／矛盾區（C3）、相關節點仍 ⏳（C4）
   - ✗ 沒有：wiki 無相關內容（C1）
3. 全部 ✅ → 回答，附 `[[引用]]`。
   ◐ 且位置已知（單一文件、已知節點或頁碼、合計 ≤ 10 頁）→ `read` **查證** → 回答 → 補寫概念頁。
   有 ✗，或需要找位置、跨文件、> 10 頁 → 回答已知部分、列出缺口、**建議 Deep Query**，不自行擴大。
4. 具長期價值的答案回寫 `wiki/syntheses/`，更新 index、log。

## Deep Query

1. **規劃**：拆解問題；候選文件 = 相關概念頁的 sources ∪ index；讀取上限預設 60 頁。
2. **導覽**：讀候選文件的樹（`.pageindex/trees/<slug>.json` 或 `map`），選相關節點並記下理由；缺樹的長文件先 `build`。
3. **讀取**：`read` 選中節點，抽出證據並附位置引用。
4. **推理**：綜合回答；衝突並列，不自行裁決。
5. **回寫**：跨來源分析 → synthesis；概念補充 → 概念頁；新概念 → 新頁。
6. 讀過的節點 ⏳ → ◐。
7. log 記 `deep-query`，含**檢索軌跡**（文件、節點、理由）。

## Lint

1. `python3 $S/lint_wiki.py <root>`：wiki 內容（W）＋ PageIndex 一致性（L1）、樹品質（L2）、對齊（L3）。
2. LLM 檢查：矛盾、過時、缺頁、無來源主張；抽查位置引用是否與原文相符（L4，`read`）；從 log 看使用效益（L5）。
3. 報告分「可自動修正」與「需使用者判斷」。重建、換建樹器、降級為整份讀，需**先報告、經同意**。
4. 處置：過期 → 重建＋`diff`；孤兒樹 → 刪除；缺樹 → 補建；樹品質差 → 換模型 → 換建樹器 → 降級；引用錯誤 → 修 wiki，不動樹。
5. log 記 `lint`。

---

## 共通規範

- **raw/ 唯讀**；**.pageindex/ 不手改**，只能用腳本重建或刪除。
- 檔名：英文小寫 kebab-case；標題放 frontmatter `title`。
- 連結：`[[folder/slug]]`；每頁至少一個出連結且被至少一頁連入。
- 位置引用：PDF `p.22–28`，Markdown `§3.2`，寫在 wiki 連結後方。
- Frontmatter：`title`、`type`、`created`、`updated`、`sources`（concept／synthesis 必填）、`tags`、`status`；source 頁另加 `raw_path`、`index_mode`。
- index.md 是導覽而非全文；log.md 只追加。
- 事實須可追溯；推論標「（推論）」。
