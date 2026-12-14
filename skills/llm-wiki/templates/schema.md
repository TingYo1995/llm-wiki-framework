# {{TOPIC}} — LLM Wiki Schema

本檔是此知識庫的 **Schema 層**。LLM 執行任何操作前必須先讀本檔。
完整規格見 llm-wiki skill 的 `references/framework.md`；本檔的設定優先於規格中的預設值。

## 1. 主題範圍
- 主題：{{TOPIC}}
- 收錄：（例如：調查報告、標準規範、論文、會議紀錄……）
- 不收錄：（例如：與主題無關的個人筆記）
- 參考型文件類別（不論長短都建樹）：標準、規範、法規、手冊、合約、調查報告

## 2. 四層
| 層 | 位置 | 規則 |
|---|---|---|
| Raw | `raw/`、`raw/assets/` | 使用者放入；**LLM 唯讀** |
| PageIndex | `.pageindex/` | 腳本產生的章節樹；**可刪除重建、不手改、不含判斷** |
| Wiki | `wiki/` | LLM 維護；唯一累積知識的地方；整合進度記在來源頁 |
| Schema | `CLAUDE.md`（本檔） | 修改需使用者同意 |

## 3. 門檻（可依本知識庫調整）
| 設定 | 值 |
|---|---|
| 建樹門檻：PDF 頁數 | 30 |
| 建樹門檻：MD／Word 字數 | 15000 |
| Query 查證上限（頁） | 10 |
| Deep Query 讀取上限（頁） | 60 |
| 樹品質：單一節點最大頁數 | 20 |
| 主動建議 Lint：距上次 lint 的 ingest 數 | 5 |

## 4. Wiki 結構與頁面類型
| 資料夾 | type | 內容 | 模板 |
|---|---|---|---|
| `wiki/sources/` | source | 每份 raw 一頁：摘要、主張、章節地圖 | `templates/source.md` |
| `wiki/concepts/` | concept | 概念、主題、實體；整合多來源 | `templates/concept.md` |
| `wiki/syntheses/` | synthesis | 跨來源分析、Query／Deep Query 回寫 | `templates/synthesis.md` |
| `wiki/index.md` | — | 全部頁面的導覽索引 | |
| `wiki/log.md` | — | 時序操作日誌（只追加） | |
| `wiki/overview.md` | overview | 知識庫整體理解 | |

（領域專屬分類可在此增加，並註明 type 與模板。）

## 5. 命名、連結、引用
- 檔名：英文小寫 kebab-case；source 頁檔名對應 raw 檔名。
- 標題：放 frontmatter `title`，可用中文。
- 連結：`[[concepts/slug]]` 或 `[[concepts/slug|顯示文字]]`；不可有孤立頁。
- 位置引用：`（[[sources/slug]] p.22–28）`（PDF）或 `（[[sources/slug]] §3.2）`（Markdown）。
- 整合狀態：✅ 已整合、◐ 部分整合、⏳ 待整合、⛔ 不在範圍、🔁 需複查。

## 6. Frontmatter（必備）
```yaml
---
title:
type: source | concept | synthesis | overview
created: YYYY-MM-DD
updated: YYYY-MM-DD
sources: []        # concept / synthesis 必填
tags: []
status: draft | stable | needs-review
---
```
source 頁另加：`raw_path`、`source_type`、`author`、`published`、`index_mode`（tree | full-read）、`index_reason`。

## 7. 操作
- **Ingest**：一次一份 → 建樹判斷 → 來源頁（＋章節地圖）→ 逐節整合 → index、log。
- **Query**：只用 wiki；子主張判定 ✅／◐／✗；◐ 且位置已知（≤ 查證上限）可查證；否則建議 Deep Query。
- **Deep Query**：規劃 → 讀樹選節點（記理由）→ 讀原文 → 推理 → 回寫 → 節點 ⏳→◐ → log 記檢索軌跡。
- **Lint**：`lint_wiki.py` ＋ 語意檢查 ＋ 抽查引用；重建、換建樹器、降級需先經同意。

## 8. log.md 格式
```
## [YYYY-MM-DD] <操作> | <對象>
- 新建：[[...]]
- 更新：[[...]]
- PageIndex：build / rebuild / delete <raw_path>
- 檢索軌跡（Deep Query）：<文件> 節點 0007（理由）
- 備註：
```
操作類型：`init` / `ingest` / `query` / `deep-query` / `lint` / `schema`。

## 9. 寫作原則
- 事實須可追溯到 source 頁；推論標「（推論）」。
- 摘要用自己的話，不大段複製原文。
- 保留不確定性，不編造資料。
