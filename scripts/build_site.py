#!/usr/bin/env python3
"""
从工作区 cases/ 目录解析真实案例元数据，生成 site/data/cases.json，
供「上岸之外」开源静态 Web 工具站直接加载，实现 Markdown 案例库与前端页面自动同步。
"""
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_DIR = ROOT / "cases"
OUT_FILE = ROOT / "site" / "data" / "cases.json"

TAG_RULES = [
    ("考公", ["考公", "公务员", "国考", "省考"]),
    ("考研", ["考研", "二战", "申研"]),
    ("考编/特岗", ["考编", "特岗", "教编", "事业编"]),
    ("社工/编外", ["社工", "社区", "编外"]),
    ("技能/技校", ["技校", "技师学院", "电气", "蓝领", "手艺", "双元制"]),
    ("外贸/产业带", ["义乌", "外贸", "跨境", "供应链"]),
    ("国际化/出海", ["德国", "双元制", "Ausbildung", "出海", "驻外", "欧陆", "工签", "WHV", "海外"]),
    ("防坑/维权", ["保过", "协议班", "退费", "维权", "陷阱", "黑中介", "骗局"]),
]


def infer_tags(text: str) -> list[str]:
    tags = []
    for label, kws in TAG_RULES:
        if any(kw in text for kw in kws):
            tags.append(label)
    return tags or ["转型样本"]


def extract_field(text: str, field: str) -> str:
    m = re.search(rf"-\s*\*\*{re.escape(field)}\*\*[：:]\s*(.+)", text)
    return m.group(1).strip() if m else ""


def extract_urls(text: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r"https?://[^\s\)）>\"'`]+", text)))


def extract_bridge(text: str) -> str:
    m = re.search(r"##\s*(?:二|三|四)?[、.]?\s*.*?(?:信息\s*Bridge|可复制|防坑|现实守则|启示)[\s\S]*", text, re.I)
    if not m:
        return text[-600:].strip()
    section = m.group(0).strip()
    lines = [ln.strip() for ln in section.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    return "\n".join(lines[:10])


def parse_case(md_path: Path) -> dict:
    raw = md_path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    title = lines[0].lstrip("#").strip() if lines else md_path.stem
    case_id = extract_field(raw, "案例编号").strip("`") or md_path.stem[:7].upper()
    theme = extract_field(raw, "核心主题")
    if not theme:
        for ln in lines[1:]:
            s = ln.strip()
            if s and not s.startswith(("#", "-", ">")):
                theme = s[:140]
                break
    urls = extract_urls(raw)
    return {
        "id": case_id,
        "file": md_path.name,
        "title": title,
        "theme": theme,
        "tags": infer_tags(title + "\n" + theme + "\n" + raw[:800]),
        "sources": urls[:3],
        "bridge": extract_bridge(raw),
        "charCount": len(raw),
    }


def main():
    cases = []
    for md in sorted(CASES_DIR.glob("case_*.md")):
        cases.append(parse_case(md))
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps({"updatedAt": date.today().isoformat(), "count": len(cases), "cases": cases}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Built {len(cases)} cases -> {OUT_FILE}")


if __name__ == "__main__":
    main()
