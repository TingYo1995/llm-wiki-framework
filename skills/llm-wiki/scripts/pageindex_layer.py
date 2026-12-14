#!/usr/bin/env python3
"""PageIndex 層工具：為 raw 文件建立章節樹、輸出章節地圖、讀取原文片段。

用法：
  pageindex_layer.py build  <root> <raw檔> [--builder auto|pageindex|headings] [--force]
  pageindex_layer.py map    <root> <raw檔>
  pageindex_layer.py read   <root> <raw檔> <節點ID | 起-迄>
  pageindex_layer.py diff   <root> <raw檔>
  pageindex_layer.py status <root>

建樹器：
  pageindex  文字型 PDF，需 `pip install pageindex`；模型以環境變數設定：
             PAGEINDEX_INDEX_MODEL（建樹）、PAGEINDEX_CHAT_MODEL（選用）。
  headings   Markdown／純文字依 # 標題建樹；.docx 先用 pandoc 轉成 Markdown。

不變式：.pageindex/ 只由本腳本寫入；可整個刪除後重建；不含任何判斷或結論。
"""
import argparse
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

LAYER = ".pageindex"
MD_EXT = {".md", ".markdown", ".txt"}
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


# ---------- 共用 ----------

def layer_dir(root: Path) -> Path:
    return root / LAYER


def manifest_path(root: Path) -> Path:
    return layer_dir(root) / "manifest.json"


def load_manifest(root: Path) -> dict:
    p = manifest_path(root)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"version": 1, "documents": {}}


def save_manifest(root: Path, m: dict) -> None:
    p = manifest_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel_raw(root: Path, raw: str) -> str:
    p = Path(raw)
    p = (p if p.is_absolute() else (Path.cwd() / p)).resolve()
    if not p.exists():
        alt = (root / raw).resolve()
        if alt.exists():
            p = alt
    try:
        rel = p.relative_to(root).as_posix()
    except ValueError:
        sys.exit(f"{raw} 不在知識庫根目錄 {root} 之下")
    if not rel.startswith("raw/"):
        sys.exit(f"{rel} 不在 raw/ 之下；PageIndex 層只為 raw 文件建樹")
    if not p.is_file():
        sys.exit(f"找不到檔案：{p}")
    return rel


def tree_file(root: Path, rel: str) -> Path:
    name = rel[len("raw/"):].replace("/", "__")
    return layer_dir(root) / "trees" / f"{name}.json"


def load_tree(root: Path, rel: str) -> dict:
    p = tree_file(root, rel)
    if not p.exists():
        sys.exit(f"{rel} 尚未建樹；先執行 build")
    return json.loads(p.read_text(encoding="utf-8"))


def flatten(nodes, depth=0):
    for n in nodes:
        yield depth, n
        yield from flatten(n.get("nodes", []), depth + 1)


def find_node(tree: dict, node_id: str):
    for _, n in flatten(tree["nodes"]):
        if str(n.get("node_id")) == node_id:
            return n
    return None


def fmt_loc(tree: dict, n: dict) -> str:
    if tree["locator"] == "page":
        return f"p.{n['start']}" if n["start"] == n["end"] else f"p.{n['start']}–{n['end']}"
    return f"§{n['node_id']}（L{n['start']}–{n['end']}）"


# ---------- headings 建樹器 ----------

def docx_to_md(root: Path, rel: str) -> Path:
    if not shutil.which("pandoc"):
        sys.exit("轉換 .docx 需要 pandoc（brew install pandoc）；"
                 "或在 Word 匯出 PDF 放進 raw/ 後改用 pageindex 建樹器")
    out = layer_dir(root) / "converted" / (rel[len("raw/"):].replace("/", "__") + ".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pandoc", str(root / rel), "-t", "gfm", "--wrap=none", "-o", str(out)], check=True)
    return out


def build_headings(md_path: Path) -> dict:
    lines = md_path.read_text(encoding="utf-8", errors="replace").splitlines()
    heads = []  # (line_no, level, title)
    in_fence = False
    for i, line in enumerate(lines, 1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            heads.append((i, len(m.group(1)), m.group(2).strip()))

    doc_title = None
    if heads:
        top = min(h[1] for h in heads)
        if sum(1 for h in heads if h[1] == top) == 1 and len(heads) > 1:
            doc_title = next(h[2] for h in heads if h[1] == top)
            heads = [h for h in heads if h[1] != top]

    total = len(lines)
    head_lines = {h[0] for h in heads}

    def summary(start, end):
        text, fence = [], False
        for ln in range(start + 1, end + 1):
            if ln in head_lines:
                break
            s = lines[ln - 1].strip()
            if FENCE_RE.match(s):
                fence = not fence
                continue
            if s and not fence:
                text.append(s)
            if sum(len(t) for t in text) > 160:
                break
        s = " ".join(text)
        return s[:120] + ("…" if len(s) > 120 else "")

    roots, stack, counters = [], [], {}
    for idx, (ln, level, title) in enumerate(heads):
        end = total
        for ln2, level2, _ in heads[idx + 1:]:
            if level2 <= level:
                end = ln2 - 1
                break
        while stack and stack[-1][0] >= level:
            stack.pop()
        parent_id = stack[-1][1]["node_id"] if stack else ""
        key = parent_id
        counters[key] = counters.get(key, 0) + 1
        node_id = f"{parent_id}.{counters[key]}" if parent_id else str(counters[key])
        node = {"node_id": node_id, "title": title, "start": ln, "end": end,
                "summary": summary(ln, end), "nodes": []}
        (stack[-1][1]["nodes"] if stack else roots).append(node)
        stack.append((level, node))

    return {"locator": "section", "size": total, "doc_title": doc_title,
            "words": sum(len(re.findall(r"\w+", l)) for l in lines), "nodes": roots}


# ---------- pageindex 建樹器 ----------

def pageindex_client(root: Path):
    import os
    try:
        from pageindex import PageIndexClient
    except ImportError:
        sys.exit("未安裝 pageindex：pip install -U pageindex（或改用整份讀）")
    store = str(layer_dir(root) / "store")
    index = {"storage_path": store}
    if os.environ.get("PAGEINDEX_INDEX_MODEL"):
        index["model"] = os.environ["PAGEINDEX_INDEX_MODEL"]
    kwargs = {"index": index}
    if os.environ.get("PAGEINDEX_CHAT_MODEL"):
        kwargs["chat"] = os.environ["PAGEINDEX_CHAT_MODEL"]
    return PageIndexClient(**kwargs)


def normalize_pi(nodes):
    out = []
    for n in nodes or []:
        out.append({
            "node_id": str(n.get("node_id", "")),
            "title": n.get("title", ""),
            "start": n.get("start_index", n.get("start")),
            "end": n.get("end_index", n.get("end")),
            "summary": n.get("summary", ""),
            "nodes": normalize_pi(n.get("nodes")),
        })
    return out


def build_pageindex(root: Path, rel: str) -> dict:
    client = pageindex_client(root)
    doc_id = client.submit_document(str(root / rel))["doc_id"]
    struct = client.get_document_structure(doc_id)
    if isinstance(struct, dict):
        struct = struct.get("structure") or struct.get("nodes") or struct.get("result") or []
    nodes = normalize_pi(struct)
    size = max((n["end"] or 0 for _, n in flatten(nodes)), default=0)
    return {"locator": "page", "size": size, "doc_id": doc_id, "nodes": nodes}


# ---------- 指令 ----------

def cmd_build(root: Path, raw: str, builder: str, force: bool):
    rel = rel_raw(root, raw)
    ext = Path(rel).suffix.lower()
    if builder == "auto":
        builder = "pageindex" if ext == ".pdf" else "headings"
    digest = sha256(root / rel)
    m = load_manifest(root)
    old = m["documents"].get(rel)
    tf = tree_file(root, rel)
    if old and old["sha256"] == digest and old["builder"] == builder and tf.exists() and not force:
        print(f"未變更，略過：{rel}（要重建請加 --force）")
        return

    if builder == "headings":
        if ext == ".docx":
            src = docx_to_md(root, rel)
        elif ext in MD_EXT:
            src = root / rel
        else:
            sys.exit(f"headings 建樹器不支援 {ext}；PDF 請用 pageindex")
        tree = build_headings(src)
        tree["source_text"] = src.relative_to(root).as_posix()
    elif builder == "pageindex":
        if ext != ".pdf":
            sys.exit("pageindex 建樹器只用於 PDF")
        tree = build_pageindex(root, rel)
    else:
        sys.exit(f"未知建樹器：{builder}")

    tree.update({"raw_path": rel, "builder": builder, "sha256": digest,
                 "built_at": datetime.now().isoformat(timespec="seconds")})
    tf.parent.mkdir(parents=True, exist_ok=True)
    if tf.exists():
        shutil.copy2(tf, tf.with_suffix(".prev.json"))
    tf.write_text(json.dumps(tree, ensure_ascii=False, indent=2), encoding="utf-8")

    m["documents"][rel] = {
        "tree": tf.relative_to(root).as_posix(), "sha256": digest, "builder": builder,
        "locator": tree["locator"], "size": tree["size"], "doc_id": tree.get("doc_id"),
        "built_at": tree["built_at"],
    }
    save_manifest(root, m)
    count = sum(1 for _ in flatten(tree["nodes"]))
    action = "重建" if old else "建立"
    unit = "頁" if tree["locator"] == "page" else "行"
    print(f"{action}：{rel} → {tf.relative_to(root)}（{builder}，{count} 個節點，{tree['size']} {unit}）")
    if old:
        print("已保留舊樹，請執行 diff 對應節點、更新整合狀態")


def cmd_map(root: Path, raw: str):
    rel = rel_raw(root, raw)
    tree = load_tree(root, rel)
    print(f"<!-- 章節地圖：{rel}｜{tree['builder']}｜建於 {tree['built_at']}｜由 pageindex_layer.py map 產生 -->")
    print("| 節點 | 章節 | 位置 | 摘要 | 狀態 |")
    print("|---|---|---|---|---|")
    for depth, n in flatten(tree["nodes"]):
        title = ("　" * depth) + n["title"].replace("|", "\\|")
        summ = (n.get("summary") or "").replace("|", "\\|").replace("\n", " ")
        loc = f"p.{n['start']}–{n['end']}" if tree["locator"] == "page" else f"§{n['node_id']}"
        print(f"| {n['node_id']} | {title} | {loc} | {summ} | ⏳ |")


def cmd_read(root: Path, raw: str, target: str):
    rel = rel_raw(root, raw)
    tree = load_tree(root, rel)
    node = find_node(tree, target)
    if node:
        start, end = node["start"], node["end"]
        label = node["title"] if node["title"].startswith(node["node_id"]) else f"{node['node_id']} {node['title']}"
    else:
        m = re.fullmatch(r"(\d+)(?:\s*[-–]\s*(\d+))?", target)
        if not m:
            sys.exit(f"找不到節點 {target}，也不是頁碼／行號範圍")
        start, end = int(m.group(1)), int(m.group(2) or m.group(1))
        label = target
    if tree["locator"] == "page":
        client = pageindex_client(root)
        print(f"# {rel}｜{label}｜p.{start}–{end}\n")
        print(client.get_page_content(tree["doc_id"], f"{start}-{end}"))
    else:
        lines = (root / tree["source_text"]).read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"# {rel}｜{label}｜L{start}–{end}\n")
        print("\n".join(lines[start - 1:end]))


def cmd_diff(root: Path, raw: str):
    rel = rel_raw(root, raw)
    tf = tree_file(root, rel)
    prev = tf.with_suffix(".prev.json")
    if not prev.exists():
        sys.exit("沒有舊樹可比對（只有重建後才會產生 .prev.json）")
    new = json.loads(tf.read_text(encoding="utf-8"))
    old = json.loads(prev.read_text(encoding="utf-8"))
    olds = [n for _, n in flatten(old["nodes"])]
    news = [n for _, n in flatten(new["nodes"])]
    used = set()
    print("| 舊節點 | 新節點 | 章節 | 建議狀態 |")
    print("|---|---|---|---|")
    for n in news:
        best, score = None, 0.0
        for i, o in enumerate(olds):
            if i in used:
                continue
            s = difflib.SequenceMatcher(None, o["title"], n["title"]).ratio()
            if s > score:
                best, score = i, s
        if best is not None and score >= 0.8:
            used.add(best)
            o = olds[best]
            same_span = (o["end"] - o["start"]) == (n["end"] - n["start"])
            same_text = (o.get("summary") or "") == (n.get("summary") or "")
            hint = ("沿用原狀態" if same_span and same_text
                    else "🔁 需複查（範圍或內容改變）")
            print(f"| {o['node_id']} | {n['node_id']} | {n['title']} | {hint} |")
        else:
            print(f"| — | {n['node_id']} | {n['title']} | ⏳ 新節點 |")
    for i, o in enumerate(olds):
        if i not in used:
            print(f"| {o['node_id']} | — | {o['title']} | 已移除（記錄在來源頁） |")


def check_status(root: Path) -> dict:
    """L1 一致性：回傳 missing_raw（孤兒樹）、stale（雜湊不同）、untracked（未建樹的 raw）。"""
    m = load_manifest(root)
    docs = m["documents"]
    res = {"orphan": [], "stale": [], "untracked": [], "ok": []}
    for rel, info in sorted(docs.items()):
        p = root / rel
        if not p.exists():
            res["orphan"].append(rel)
        elif sha256(p) != info["sha256"]:
            res["stale"].append(rel)
        elif not (root / info["tree"]).exists():
            res["stale"].append(rel)
        else:
            res["ok"].append(rel)
    raw = root / "raw"
    if raw.is_dir():
        for p in sorted(raw.rglob("*")):
            r = p.relative_to(root).as_posix()
            if (p.is_file() and not p.name.startswith(".")
                    and "assets" not in p.relative_to(raw).parts and r not in docs):
                res["untracked"].append(r)
    return res


def cmd_status(root: Path):
    res = check_status(root)
    labels = [("ok", "正常"), ("stale", "過期（需重建）"), ("orphan", "孤兒樹（raw 已不存在）"),
              ("untracked", "未建樹（若為 full-read 屬正常）")]
    for key, label in labels:
        print(f"\n## {label}（{len(res[key])}）")
        for r in res[key]:
            print(f"- {r}")


def main():
    ap = argparse.ArgumentParser(description="LLM Wiki 的 PageIndex 層工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("root"); b.add_argument("raw")
    b.add_argument("--builder", default="auto", choices=["auto", "pageindex", "headings"])
    b.add_argument("--force", action="store_true")
    for name in ("map", "diff"):
        s = sub.add_parser(name); s.add_argument("root"); s.add_argument("raw")
    r = sub.add_parser("read"); r.add_argument("root"); r.add_argument("raw"); r.add_argument("target")
    s = sub.add_parser("status"); s.add_argument("root")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    if not (root / "raw").is_dir():
        sys.exit(f"{root} 不是知識庫根目錄（找不到 raw/）")
    if a.cmd == "build":
        cmd_build(root, a.raw, a.builder, a.force)
    elif a.cmd == "map":
        cmd_map(root, a.raw)
    elif a.cmd == "read":
        cmd_read(root, a.raw, a.target)
    elif a.cmd == "diff":
        cmd_diff(root, a.raw)
    elif a.cmd == "status":
        cmd_status(root)


if __name__ == "__main__":
    main()
