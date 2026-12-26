#!/usr/bin/env python3
"""
从工作区 cases/ 目录解析真实案例元数据，生成 site/data/cases.json，
供「上岸之外」开源静态 Web 工具站直接加载，实现 Markdown 案例库与前端页面自动同步。
所有展示字段均生成结构化纯文本/HTML 友好数据，避免前端裸露 Markdown 符号。
"""
import html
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
    ("实体制造", ["制造业", "新能源工厂", "工厂", "进厂", "SQE", "车厂", "电池厂"]),
    ("国际化/出海", ["德国", "双元制", "Ausbildung", "出海", "驻外", "欧陆", "工签", "WHV", "日本", "技人国", "特定技能"]),
    ("防坑/维权", ["保过", "协议班", "退费", "维权", "陷阱", "黑中介", "骗局", "付费内推"]),
]


def infer_tags(text: str) -> list[str]:
    tags = []
    for label, kws in TAG_RULES:
        if any(kw in text for kw in kws):
            tags.append(label)
    return tags or ["转型样本"]


def strip_md_inline(text: str) -> str:
    """移除常见行内 Markdown 符号，输出干净纯文本（保留可读标点）。"""
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", text)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"__([^_]+)__", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"^\s*>\s*", "", s)
    return s.strip()


def md_inline_to_html(text: str) -> str:
    """把安全转义后的行内 Markdown（粗体、代码、链接、裸 URL）转为干净 HTML。"""
    s = html.escape(text.strip())
    # [label](url)
    s = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
        r'<a href="\2" target="_blank" rel="noopener">\1</a>',
        s,
    )
    # `code`
    s = re.sub(r"`([^`]+)`", lambda m: (
        f'<a href="{m.group(1)}" target="_blank" rel="noopener">{m.group(1)}</a>'
        if m.group(1).startswith(("http://", "https://"))
        else f"<code>{m.group(1)}</code>"
    ), s)
    # **bold**
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    # bare URLs not already inside href="..." or >...</a>
    s = re.sub(
        r'(?<!href=")(?<!">)(https?://[^\s<）\)]+)',
        r'<a href="\1" target="_blank" rel="noopener">\1</a>',
        s,
    )
    return s


def md_block_to_html(md_text: str) -> str:
    """将简单 Markdown 段落/列表/子标题转为结构化 HTML，彻底杜绝裸露 # / ** / --- / >。"""
    out = []
    in_ul = False
    in_ol = False

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    for raw_ln in md_text.splitlines():
        ln = raw_ln.strip()
        if not ln or ln == "---" or ln == "***":
            close_lists()
            continue
        if ln.startswith("#"):
            close_lists()
            heading = ln.lstrip("#").strip()
            out.append(f'<div class="md-subhead">{md_inline_to_html(heading)}</div>')
            continue
        if ln.startswith(">"):
            close_lists()
            quote = ln.lstrip(">").strip()
            if quote:
                out.append(f'<div class="md-quote">{md_inline_to_html(quote)}</div>')
            continue
        m_ul = re.match(r"^[-*•]\s+(.+)$", ln)
        if m_ul:
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append('<ul class="md-list">')
                in_ul = True
            out.append(f"<li>{md_inline_to_html(m_ul.group(1))}</li>")
            continue
        m_ol = re.match(r"^\d+[.、]\s+(.+)$", ln)
        if m_ol:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append('<ol class="md-list">')
                in_ol = True
            out.append(f"<li>{md_inline_to_html(m_ol.group(1))}</li>")
            continue
        close_lists()
        out.append(f'<p class="md-p">{md_inline_to_html(ln)}</p>')

    close_lists()
    return "\n".join(out)


def extract_field(text: str, field: str) -> str:
    m = re.search(rf"-\s*\*\*{re.escape(field)}\*\*[：:]\s*(.+)", text)
    return m.group(1).strip() if m else ""


def extract_urls(text: str) -> list[str]:
    urls = re.findall(r"https?://[^\s\)）>\"'`]+", text)
    cleaned = [u.rstrip("。，、；：.,;:") for u in urls]
    return list(dict.fromkeys(cleaned))


def extract_bridge_md(text: str) -> str:
    """精确提取案例的「信息 Bridge / 冷静提炼 / 防坑建议 / 下一步动作」主段落。"""
    sections = re.split(r"(?m)^(?=##\s+)", text)
    preferred = []
    for sec in sections:
        first_line = sec.splitlines()[0] if sec.splitlines() else ""
        if any(k in first_line for k in ["信息 Bridge", "信息Bridge", "冷静提炼", "可复制", "防坑", "接下来一周", "7 天", "7天", "现实守则", "启示", "避坑"]):
            preferred.append(sec)
    target = "\n\n".join(preferred) if preferred else (sections[-1] if sections else text)

    lines = []
    for ln in target.splitlines():
        s = ln.strip()
        if not s or s == "---":
            continue
        if s.startswith("## "):
            # Skip redundant top section heading, keep ### subheadings cleanly
            continue
        if s.startswith("### "):
            lines.append(s)
            continue
        lines.append(s)
        if len(lines) >= 12:
            break
    return "\n".join(lines)


def extract_full_body_html(text: str) -> str:
    """去掉文首标题与元数据行，将全文主体渲染为干净 HTML，供弹窗/展开完整阅读。"""
    parts = re.split(r"(?m)^---\s*$", text, maxsplit=1)
    body = parts[1].strip() if len(parts) > 1 else "\n".join(text.splitlines()[1:]).strip()
    # Skip markdown tables into readable paragraphs/lists if present
    cleaned_lines = []
    for ln in body.splitlines():
        s = ln.strip()
        if re.match(r"^\|?[\s:-]+\|[\s|:-]+$", s):
            continue
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            cleaned_lines.append("- " + " ｜ ".join(cells))
        else:
            cleaned_lines.append(ln)
    return md_block_to_html("\n".join(cleaned_lines))


def parse_case(md_path: Path) -> dict:
    raw = md_path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    title = strip_md_inline(lines[0].lstrip("#").strip()) if lines else md_path.stem
    case_id = extract_field(raw, "案例编号").strip("`") or md_path.stem[:7].upper()
    theme_md = extract_field(raw, "核心主题")
    if not theme_md:
        for ln in lines[1:]:
            s = ln.strip()
            if s and not s.startswith(("#", "-", ">", "---")):
                theme_md = s[:180]
                break
    urls = extract_urls(raw)
    bridge_md = extract_bridge_md(raw)
    return {
        "id": case_id,
        "file": md_path.name,
        "title": title,
        "theme": strip_md_inline(theme_md),
        "themeHtml": md_inline_to_html(theme_md),
        "tags": infer_tags(title + "\n" + theme_md + "\n" + raw[:900]),
        "sources": urls[:3],
        "bridge": strip_md_inline(bridge_md),
        "bridgeHtml": md_block_to_html(bridge_md),
        "bodyHtml": extract_full_body_html(raw),
        "githubUrl": f"https://github.com/yunsong0922/beyond-the-shore/blob/main/cases/{md_path.name}",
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
