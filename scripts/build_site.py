#!/usr/bin/env python3
"""
从工作区 cases/ 目录解析真实案例元数据，生成 site/data/cases.json，
并自动同步更新 site/sitemap.xml 的 lastmod。
所有展示字段均编译为干净、结构化的 HTML，杜绝前端裸露 Markdown 符号、编号重置、截断或表格变形。
"""
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_DIR = ROOT / "cases"
OUT_FILE = ROOT / "site" / "data" / "cases.json"
SITEMAP_FILE = ROOT / "site" / "sitemap.xml"

TAG_RULES = [
    ("AI时代/Junior", ["AI", "人工智能", "Junior", "初级岗位", "大模型", "Agent", "科研价值"]),
    ("读研/读博", ["读博", "博士", "硕士", "研究生", "学术", "科研", "考博"]),
    ("考公", ["考公", "公务员", "国考", "省考"]),
    ("考研", ["考研", "二战", "申研"]),
    ("考编/特岗", ["考编", "特岗", "教编", "事业编"]),
    ("社工/编外", ["社工", "社区", "编外"]),
    ("技能/技校", ["技校", "技师学院", "电气", "蓝领", "手艺", "双元制", "无人机", "飞手", "低空"]),
    ("外贸/产业带", ["义乌", "外贸", "跨境", "供应链"]),
    ("实体制造", ["制造业", "新能源工厂", "工厂", "进厂", "SQE", "车厂", "电池厂"]),
    ("国际化/出海", ["德国", "双元制", "Ausbildung", "出海", "驻外", "欧陆", "工签", "WHV", "日本", "技人国", "特定技能"]),
    ("防坑/维权", ["保过", "协议班", "退费", "维权", "陷阱", "黑中介", "骗局", "付费内推", "包就业"]),
]

TABLE_SEP_RE = re.compile(r"^\|?[\s:-]+\|[\s|:-]+$")


def infer_tags(text: str) -> list[str]:
    tags = []
    for label, kws in TAG_RULES:
        if any(kw in text for kw in kws):
            tags.append(label)
    return tags or ["转型样本"]


def strip_md_inline(text: str) -> str:
    """移除行内 Markdown 符号，输出干净纯文本。"""
    s = re.sub(r"<br\s*/?>", "；", text, flags=re.I)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"__([^_]+)__", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"^\s*>\s*", "", s)
    return s.strip()


def md_inline_to_html(text: str) -> str:
    """把行内 Markdown（粗体、代码、链接、裸 URL、显式 <br> 换行）转为安全干净的 HTML。"""
    # 先保护 Markdown 表格里常写的 <br> / <br/>
    s = re.sub(r"<br\s*/?>", "___BR___", text.strip(), flags=re.I)
    s = html.escape(s)
    s = s.replace("___BR___", "<br />")

    # [label](url)
    s = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
        r'<a href="\2" target="_blank" rel="noopener">\1</a>',
        s,
    )

    # `code` or `https://...`
    def _code_repl(m):
        val = m.group(1)
        if val.startswith(("http://", "https://")):
            return f'<a href="{val}" target="_blank" rel="noopener">{val}</a>'
        return f"<code>{val}</code>"

    s = re.sub(r"`([^`]+)`", _code_repl, s)
    # **bold**
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)

    # bare URLs not already inside href="..." or >...</a>
    def _bare_url(m):
        url = m.group(1)
        trail = ""
        while url and url[-1] in "。，、；：.,;:）)]":
            trail = url[-1] + trail
            url = url[:-1]
        return f'<a href="{url}" target="_blank" rel="noopener">{url}</a>{trail}'

    s = re.sub(r'(?<!href=")(?<!">)(https?://[^\s<]+)', _bare_url, s)
    return s


def _render_table(lines: list[str]) -> str:
    rows = []
    for ln in lines:
        s = ln.strip()
        if TABLE_SEP_RE.match(s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        rows.append(cells)
    if not rows:
        return ""
    head = rows[0]
    body = rows[1:]
    parts = ['<div class="md-table-wrap"><table class="md-table">']
    parts.append("<thead><tr>" + "".join(f"<th>{md_inline_to_html(c)}</th>" for c in head) + "</tr></thead>")
    if body:
        parts.append("<tbody>")
        for r in body:
            padded = (r + [""] * len(head))[: len(head)]
            parts.append("<tr>" + "".join(f"<td>{md_inline_to_html(c)}</td>" for c in padded) + "</tr>")
        parts.append("</tbody>")
    parts.append("</table></div>")
    return "".join(parts)


def md_block_to_html(md_text: str) -> str:
    """将 Markdown（标题、段落、表格、多级有序/无序列表、引用）转为结构化 HTML。"""
    raw_lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(raw_lines)

    in_ul = False
    ul_li_open = False
    in_ol = False
    ol_li_open = False
    in_nested_ul = False
    in_nested_ol = False

    def close_all_lists():
        nonlocal in_ul, ul_li_open, in_ol, ol_li_open, in_nested_ul, in_nested_ol
        if in_nested_ul:
            out.append("</ul>")
            in_nested_ul = False
        if in_nested_ol:
            out.append("</ol>")
            in_nested_ol = False
        if ol_li_open:
            out.append("</li>")
            ol_li_open = False
        if in_ol:
            out.append("</ol>")
            in_ol = False
        if ul_li_open:
            out.append("</li>")
            ul_li_open = False
        if in_ul:
            out.append("</ul>")
            in_ul = False

    while i < n:
        raw_ln = raw_lines[i]
        ln = raw_ln.strip()
        indent = len(raw_ln) - len(raw_ln.lstrip(" \t"))

        if not ln or ln in ("---", "***"):
            close_all_lists()
            i += 1
            continue

        # Markdown table block
        if ln.startswith("|") and "|" in ln[1:]:
            close_all_lists()
            tbl_lines = []
            while i < n and raw_lines[i].strip().startswith("|"):
                tbl_lines.append(raw_lines[i].strip())
                i += 1
            out.append(_render_table(tbl_lines))
            continue

        # Headings
        if ln.startswith("#"):
            close_all_lists()
            level = len(ln) - len(ln.lstrip("#"))
            heading = ln.lstrip("#").strip()
            cls = "md-h2" if level <= 2 else "md-subhead"
            out.append(f'<div class="{cls}">{md_inline_to_html(heading)}</div>')
            i += 1
            continue

        # Blockquote
        if ln.startswith(">"):
            close_all_lists()
            quote = ln.lstrip(">").strip()
            if quote:
                out.append(f'<div class="md-quote">{md_inline_to_html(quote)}</div>')
            i += 1
            continue

        # Ordered list item: `1. xxx` (支持顶层与嵌套在无序列表下的 `  1. xxx`)
        m_ol = re.match(r"^(\d+)[.、]\s+(.+)$", ln)
        if m_ol:
            if in_ul and ul_li_open and indent >= 2:
                if in_nested_ul:
                    out.append("</ul>")
                    in_nested_ul = False
                if not in_nested_ol:
                    out.append('<ol class="md-sublist md-subol">')
                    in_nested_ol = True
                out.append(f"<li>{md_inline_to_html(m_ol.group(2))}</li>")
            else:
                if in_nested_ul:
                    out.append("</ul>")
                    in_nested_ul = False
                if in_nested_ol:
                    out.append("</ol>")
                    in_nested_ol = False
                if ul_li_open:
                    out.append("</li>")
                    ul_li_open = False
                if in_ul:
                    out.append("</ul>")
                    in_ul = False
                if ol_li_open:
                    out.append("</li>")
                    ol_li_open = False
                if not in_ol:
                    out.append('<ol class="md-list">')
                    in_ol = True
                out.append(f"<li>{md_inline_to_html(m_ol.group(2))}")
                ol_li_open = True
            i += 1
            continue

        # Unordered list item: `- xxx` or `   - xxx`
        m_ul = re.match(r"^[-*•]\s+(.+)$", ln)
        if m_ul:
            if in_ol and ol_li_open and indent >= 2:
                if not in_nested_ul:
                    out.append('<ul class="md-sublist">')
                    in_nested_ul = True
                out.append(f"<li>{md_inline_to_html(m_ul.group(1))}</li>")
            elif in_ul and ul_li_open and indent >= 2:
                if in_nested_ol:
                    out.append("</ol>")
                    in_nested_ol = False
                if not in_nested_ul:
                    out.append('<ul class="md-sublist">')
                    in_nested_ul = True
                out.append(f"<li>{md_inline_to_html(m_ul.group(1))}</li>")
            else:
                if in_nested_ul:
                    out.append("</ul>")
                    in_nested_ul = False
                if in_nested_ol:
                    out.append("</ol>")
                    in_nested_ol = False
                if ol_li_open:
                    out.append("</li>")
                    ol_li_open = False
                if in_ol:
                    out.append("</ol>")
                    in_ol = False
                if ul_li_open:
                    out.append("</li>")
                    ul_li_open = False
                if not in_ul:
                    out.append('<ul class="md-list">')
                    in_ul = True
                out.append(f"<li>{md_inline_to_html(m_ul.group(1))}")
                ul_li_open = True
            i += 1
            continue

        # Regular paragraph
        close_all_lists()
        out.append(f'<p class="md-p">{md_inline_to_html(ln)}</p>')
        i += 1

    close_all_lists()
    return "\n".join(out)


def extract_field(text: str, field: str) -> str:
    m = re.search(rf"-\s*\*\*{re.escape(field)}\*\*[：:]\s*(.+)", text)
    return m.group(1).strip() if m else ""


def extract_urls(text: str) -> list[str]:
    urls = re.findall(r"https?://[^\s\)）>\"'`]+", text)
    cleaned = [u.rstrip("。，、；：.,;:") for u in urls]
    return list(dict.fromkeys(cleaned))


def extract_bridge_md(text: str) -> str:
    """精确提取案例的「信息 Bridge / 冷静提炼 / 行动清单」## 章节，完整保留，绝不误匹配文首 # 标题。"""
    h2_sections = [s for s in re.split(r"(?m)^(?=##\s+)", text) if s.startswith("## ")]
    if not h2_sections:
        return ""

    bridge_secs = [
        s for s in h2_sections
        if any(k in s.splitlines()[0] for k in ["信息 Bridge", "信息Bridge"])
    ]
    if not bridge_secs:
        bridge_secs = [
            s for s in h2_sections
            if any(k in s.splitlines()[0] for k in ["冷静提炼", "可复制", "防坑", "接下来一周", "7 天", "7天", "现实守则", "避坑"])
        ]
    target = bridge_secs[-1] if bridge_secs else h2_sections[-1]

    kept = []
    for ln in target.splitlines()[1:]:
        if ln.strip() in ("---", "***"):
            continue
        kept.append(ln)
    return "\n".join(kept).strip()


def extract_full_body_html(text: str) -> str:
    """去掉文首标题与元数据行，将全文主体（含标准 HTML 表格）渲染为干净 HTML。"""
    parts = re.split(r"(?m)^---\s*$", text, maxsplit=1)
    body = parts[1].strip() if len(parts) > 1 else "\n".join(text.splitlines()[1:]).strip()
    return md_block_to_html(body)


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
        "sources": urls[:4],
        "bridge": strip_md_inline(bridge_md),
        "bridgeHtml": md_block_to_html(bridge_md),
        "bodyHtml": extract_full_body_html(raw),
        "githubUrl": f"https://github.com/yunsong0922/beyond-the-shore/blob/main/cases/{md_path.name}",
        "charCount": len(raw),
    }


def update_sitemap(today_str: str):
    if SITEMAP_FILE.exists():
        content = SITEMAP_FILE.read_text(encoding="utf-8")
        new_content = re.sub(r"<lastmod>[^<]+</lastmod>", f"<lastmod>{today_str}</lastmod>", content)
        if new_content != content:
            SITEMAP_FILE.write_text(new_content, encoding="utf-8")


def main():
    today_str = date.today().isoformat()
    cases = [parse_case(md) for md in sorted(CASES_DIR.glob("case_*.md"))]
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps({"updatedAt": today_str, "count": len(cases), "cases": cases}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    update_sitemap(today_str)
    print(f"Built {len(cases)} cases -> {OUT_FILE} (updatedAt={today_str})")


if __name__ == "__main__":
    main()
