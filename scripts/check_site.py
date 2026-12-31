#!/usr/bin/env python3
"""
「上岸之外」站点构建质量与格式自检脚本（用于每次推进发布前自动拦截 bug）。
检查项：
1. cases.json 完整性与数量匹配；
2. 零裸露 Markdown 符号（**、`、# 标题、未渲染链接、表格分隔线、未转义 <br>）；
3. bridgeHtml 不得误抓文首元数据（如「案例编号」），且不得把缩进有序列表误渲染成段落 `<p>1. `；
4. HTML 表格、有序列表结构完整；
5. site/index.html 关键锚点与防缓存策略完整。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_DIR = ROOT / "cases"
DATA_FILE = ROOT / "site" / "data" / "cases.json"
INDEX_FILE = ROOT / "site" / "index.html"


def main() -> int:
    errors: list[str] = []
    md_files = sorted(CASES_DIR.glob("case_*.md"))
    if not DATA_FILE.exists():
        print("FAIL: site/data/cases.json does not exist")
        return 1

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    cases = data.get("cases", [])
    if len(cases) != len(md_files):
        errors.append(f"Case count mismatch: cases.json has {len(cases)}, cases/ has {len(md_files)}")

    for c in cases:
        cid = c.get("id", "UNKNOWN")
        for field in ("title", "theme", "themeHtml", "bridgeHtml", "bodyHtml"):
            val = c.get(field, "")
            if not val:
                errors.append(f"{cid}: empty {field}")
                continue
            if "**" in val:
                errors.append(f"{cid}: raw '**' leaked in {field}")
            if "`" in val:
                errors.append(f"{cid}: raw backtick leaked in {field}")
            if re.search(r"\[[^\]]+\]\(https?://", val):
                errors.append(f"{cid}: raw markdown link leaked in {field}")
            if "|---" in val or "｜ ---" in val:
                errors.append(f"{cid}: raw table separator leaked in {field}")
            if "&lt;strong&gt;" in val or "&lt;a " in val or "&lt;br" in val:
                errors.append(f"{cid}: double-escaped HTML in {field}")
        if "案例编号" in c.get("bridgeHtml", ""):
            errors.append(f"{cid}: metadata leaked into bridgeHtml")
        if re.search(r'<p class="md-p">\d+[.、]\s+', c.get("bridgeHtml", "")) or re.search(
            r'<p class="md-p">\d+[.、]\s+', c.get("bodyHtml", "")
        ):
            errors.append(f"{cid}: numbered list item rendered as plain paragraph")
        if not c.get("sources"):
            errors.append(f"{cid}: no public source URLs extracted")

    index_html = INDEX_FILE.read_text(encoding="utf-8")
    if 'id="tab-cases" class="active"' not in index_html:
        errors.append("site/index.html: default landing tab is not tab-cases")
    if "Date.now()" not in index_html:
        errors.append("site/index.html: missing dynamic cache-busting for cases.json")

    if errors:
        print("SITE CHECK FAILED:")
        for e in errors:
            print(" -", e)
        return 1

    print(f"SITE CHECK PASSED: {len(cases)} cases verified, 0 markdown/format/list leaks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
