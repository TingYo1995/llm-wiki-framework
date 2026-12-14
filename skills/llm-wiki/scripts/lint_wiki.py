#!/usr/bin/env python3
"""LLM Wiki 機械式 lint（只讀，不修改任何檔案）。

用法：python3 lint_wiki.py <wiki根目錄>

檢查：
  1. 斷鏈：[[link]] 指向不存在的頁面
  2. 孤立頁：沒有任何頁面連入（index/log/overview 除外）
  3. 無出連結的頁面
  4. index.md 漏列的頁面
  5. frontmatter 缺必要欄位
  6. raw/ 中尚未出現在 log.md 或任何 source 頁 raw_path 的檔案（疑似未 ingest）
  7. 多頁提到但沒有頁面的連結目標（缺頁候選，同斷鏈但依次數排序）

PageIndex 層（有 .pageindex/manifest.json 時）：
  L1 一致性：過期樹、孤兒樹
  L2 樹品質：頁碼缺口／重疊、節點過大、長文件節點過少、空白標題
  L3 對齊：index_mode: tree 的來源頁沒有樹；位置引用超出文件範圍

選項：--max-node-pages N（預設 20）
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pageindex_layer import check_status, flatten, load_manifest  # noqa: E402

LINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
SPECIAL = {"index", "log", "overview"}
REQUIRED = {
    "source": ["title", "type", "created", "updated", "raw_path"],
    "concept": ["title", "type", "created", "updated", "sources"],
    "synthesis": ["title", "type", "created", "updated", "sources"],
    "overview": ["title", "type", "updated"],
}


def parse_frontmatter(text):
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    fm = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = re.sub(r"\s+#.*$", "", m.group(2)).strip()
    return fm


def main():
    args = sys.argv[1:]
    max_node_pages = 20
    if "--max-node-pages" in args:
        i = args.index("--max-node-pages")
        max_node_pages = int(args[i + 1])
        del args[i:i + 2]
    root = Path(args[0] if args else ".").resolve()
    wiki = root / "wiki"
    raw = root / "raw"
    if not wiki.is_dir():
        sys.exit(f"找不到 {wiki}；請指定 wiki 根目錄（含 raw/、wiki/）")

    pages = {}  # key: path relative to wiki without .md
    for p in sorted(wiki.rglob("*.md")):
        key = p.relative_to(wiki).with_suffix("").as_posix()
        pages[key] = p.read_text(encoding="utf-8", errors="replace")

    by_stem = defaultdict(list)
    for key in pages:
        by_stem[key.rsplit("/", 1)[-1]].append(key)

    def resolve(target):
        t = target.strip().removesuffix(".md").removeprefix("wiki/")
        if t in pages:
            return t
        cands = by_stem.get(t.rsplit("/", 1)[-1], [])
        return cands[0] if len(cands) == 1 and "/" not in t else None

    out_links = defaultdict(set)
    in_links = defaultdict(set)
    broken = defaultdict(list)
    for key, text in pages.items():
        for m in LINK_RE.finditer(text):
            tgt = resolve(m.group(1))
            if tgt is None:
                broken[m.group(1).strip()].append(key)
            elif tgt != key:
                out_links[key].add(tgt)
                in_links[tgt].add(key)

    issues = 0

    def section(title, items):
        nonlocal issues
        print(f"\n## {title}（{len(items)}）")
        if not items:
            print("- 無")
        for it in items:
            print(f"- {it}")
        issues += len(items)

    content_pages = [k for k in pages if k not in SPECIAL]

    section("斷鏈 / 缺頁候選（依被提及次數）", [
        f"[[{t}]] ← 被 {len(srcs)} 頁提及：{', '.join(sorted(set(srcs))[:5])}"
        for t, srcs in sorted(broken.items(), key=lambda kv: -len(kv[1]))
    ])

    section("孤立頁（無其他頁連入，不含 index 連入）", [
        f"{k}" for k in content_pages
        if not (in_links[k] - {"index", "log"})
    ])

    section("無出連結的頁面", [k for k in content_pages if not out_links[k]])

    index_links = out_links.get("index", set())
    section("index.md 漏列", [k for k in content_pages if k not in index_links]
            if "index" in pages else ["找不到 wiki/index.md"])

    fm_issues = []
    for k in content_pages:
        fm = parse_frontmatter(pages[k])
        if fm is None:
            fm_issues.append(f"{k}：沒有 frontmatter")
            continue
        typ = fm.get("type", "")
        missing = [f for f in REQUIRED.get(typ, ["title", "type"]) if not fm.get(f) or fm.get(f) in ("[]", "")]
        if typ not in REQUIRED:
            fm_issues.append(f"{k}：type 不明（{typ or '空'}）")
        elif missing:
            fm_issues.append(f"{k}：缺少/空白 {', '.join(missing)}")
    section("Frontmatter 問題", fm_issues)

    if raw.is_dir():
        log = pages.get("log", "")
        raw_refs = log + "\n".join(
            pages[k] for k in pages if k.startswith("sources/"))
        pending = [
            p.relative_to(root).as_posix() for p in sorted(raw.rglob("*"))
            if p.is_file() and "assets" not in p.relative_to(raw).parts
            and not p.name.startswith(".")
            and p.name not in raw_refs and p.stem not in raw_refs
        ]
        section("raw/ 疑似尚未 ingest", pending)

    stale_log = sorted({m.group(1).strip() for m in LINK_RE.finditer(pages.get("log", ""))
                        if resolve(m.group(1)) is None})
    section("log.md 引用但已不存在的頁", stale_log)

    if (root / ".pageindex" / "manifest.json").exists() or any(
            (parse_frontmatter(pages[k]) or {}).get("index_mode") == "tree" for k in pages):
        lint_pageindex(root, pages, section, max_node_pages)

    stats = Counter(k.split("/")[0] if "/" in k else "(root)" for k in pages)
    print(f"\n## 統計\n- 頁面數：{len(pages)}（{', '.join(f'{d}: {n}' for d, n in sorted(stats.items()))}）")
    print(f"- 機械檢查問題總數：{issues}")
    print("\n（語意檢查：矛盾、過時、無來源主張，需由 LLM 閱讀內容另行判斷。）")


CITE_RE = re.compile(r"\[\[sources/([^\]|#]+)[^\]]*\]\][)）]?\s*[（(]?\s*p\.\s*(\d+)(?:\s*[–\-]\s*(\d+))?")


def lint_pageindex(root, pages, section, max_node_pages):
    manifest = load_manifest(root)["documents"]
    st = check_status(root)
    section("L1 過期樹（raw 已變更，需 build --force）", st["stale"])
    section("L1 孤兒樹（raw 已不存在，需刪除）", st["orphan"])

    quality = []
    for rel, info in sorted(manifest.items()):
        tp = root / info["tree"]
        if not tp.exists():
            continue
        tree = json.loads(tp.read_text(encoding="utf-8"))
        nodes = [n for _, n in flatten(tree["nodes"])]
        if any(not (n.get("title") or "").strip() for n in nodes):
            quality.append(f"{rel}：有空白標題的節點")
        if tree["locator"] != "page":
            continue
        size = tree.get("size") or 0
        if size >= 30 and len(nodes) < 3:
            quality.append(f"{rel}：{size} 頁只有 {len(nodes)} 個節點，樹可能太粗")
        for n in nodes:
            if not n.get("nodes") and n["start"] and n["end"] and n["end"] - n["start"] + 1 > max_node_pages:
                quality.append(f"{rel}：節點 {n['node_id']}「{n['title']}」{n['end'] - n['start'] + 1} 頁，超過 {max_node_pages}")

        def check_siblings(siblings, label):
            spans = sorted((n["start"], n["end"], n["node_id"]) for n in siblings if n["start"] and n["end"])
            for (s1, e1, a), (s2, e2, b) in zip(spans, spans[1:]):
                if s2 > e1 + 1:
                    gap = f"p.{e1 + 1}" if e1 + 1 == s2 - 1 else f"p.{e1 + 1}–{s2 - 1}"
                    quality.append(f"{rel}：{label}節點 {a} 與 {b} 之間缺 {gap}")
                elif s2 < e1:
                    quality.append(f"{rel}：{label}節點 {a} 與 {b} 頁碼重疊（p.{s2}–{e1}）")
            for n in siblings:
                if n.get("nodes"):
                    check_siblings(n["nodes"], f"{n['node_id']} 底下的")
        check_siblings(tree["nodes"], "")
    section("L2 樹品質", quality)

    align = []
    slug_to_raw = {}
    for k, text in pages.items():
        if not k.startswith("sources/"):
            continue
        fm = parse_frontmatter(text) or {}
        raw_path = fm.get("raw_path", "")
        slug_to_raw[k.split("/", 1)[1]] = raw_path
        if fm.get("index_mode") == "tree" and raw_path not in manifest:
            align.append(f"{k}：index_mode 為 tree，但 {raw_path or '（raw_path 空白）'} 沒有樹")
    for k, text in pages.items():
        for m in CITE_RE.finditer(text):
            slug, a, b = m.group(1).strip(), int(m.group(2)), int(m.group(3) or m.group(2))
            info = manifest.get(slug_to_raw.get(slug, ""))
            if info and info["locator"] == "page" and info.get("size") and b > info["size"]:
                align.append(f"{k}：引用 [[sources/{slug}]] p.{a}–{b} 超出文件頁數 {info['size']}")
            if a > b:
                align.append(f"{k}：引用 [[sources/{slug}]] p.{a}–{b} 起訖顛倒")
    section("L3 對齊", align)


if __name__ == "__main__":
    main()
