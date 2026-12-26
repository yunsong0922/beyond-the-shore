import os
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "articles/xhs_cards_2027_kaoyan"
os.makedirs(OUT_DIR, exist_ok=True)

W, H = 1080, 1440

FONT_SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_SERIF_BOLD = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"

def font(path, size, index=2):
    # index 2 in Noto*CJK*.ttc is typically SC
    try:
        return ImageFont.truetype(path, size, index=index)
    except Exception:
        return ImageFont.truetype(path, size, index=0)

BG = (249, 247, 242)        # warm paper
INK = (28, 31, 35)          # deep charcoal
MUTED = (102, 108, 117)     # slate gray
ACCENT = (186, 68, 44)      # calm brick red
TEAL = (29, 98, 94)         # deep teal
CARD_BG = (255, 255, 255)
BORDER = (228, 223, 213)
SOFT_RED = (252, 239, 235)
SOFT_TEAL = (236, 245, 244)

def wrap_text(draw, text, fnt, max_w):
    lines = []
    for para in text.split("\n"):
        if not para:
            lines.append("")
            continue
        cur = ""
        for ch in para:
            test = cur + ch
            if draw.textlength(test, font=fnt) <= max_w:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
    return lines

def draw_header_footer(draw, page_num, total_pages, tag="上岸之外 · 考后冷静指南"):
    f_tag = font(FONT_SANS, 28)
    f_foot = font(FONT_SANS, 24)
    # Top bar
    draw.rectangle([72, 68, 86, 102], fill=ACCENT)
    draw.text((104, 67), tag, font=f_tag, fill=MUTED)
    pg = f"0{page_num} / 0{total_pages}"
    pw = draw.textlength(pg, font=f_tag)
    draw.text((W - 72 - pw, 67), pg, font=f_tag, fill=MUTED)
    draw.line([(72, 126), (W - 72, 126)], fill=BORDER, width=2)
    # Footer
    draw.line([(72, H - 108), (W - 72, H - 108)], fill=BORDER, width=2)
    draw.text((72, H - 86), "不卖课 · 不贩卖焦虑 · 公益开源档案「上岸之外」", font=f_foot, fill=MUTED)
    rtxt = "2026.12"
    rw = draw.textlength(rtxt, font=f_foot)
    draw.text((W - 72 - rw, H - 86), rtxt, font=f_foot, fill=MUTED)

def make_card_1():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_header_footer(draw, 1, 4)

    f_kicker = font(FONT_SANS, 34)
    f_title = font(FONT_SERIF_BOLD, 82)
    f_sub = font(FONT_SANS, 36)
    f_box_t = font(FONT_SERIF_BOLD, 34)
    f_box_b = font(FONT_SANS, 30)

    # Pill
    draw.rounded_rectangle([72, 185, 510, 248], radius=32, fill=SOFT_RED)
    draw.text((104, 198), "2027 考研初试 · 12.19–20", font=f_kicker, fill=ACCENT)

    y = 295
    for line in ["考完感觉崩了？", "先别急着决定二战"]:
        draw.text((72, y), line, font=f_title, fill=INK)
        y += 116

    y += 18
    sub_lines = wrap_text(draw, "考后 72 小时是情绪最脆弱、最容易被“二战保过班”和“付费内推”收割的窗口。先做完这份冷静急救清单，再决定下一步。", f_sub, W - 144)
    for l in sub_lines:
        draw.text((72, y), l, font=f_sub, fill=MUTED)
        y += 54

    # Three highlights
    items = [
        ("01  先停 72 小时，别在崩溃里做一年级的决定", "不对答案到凌晨，不立刻报名几万块的二战集训营"),
        ("02  用 6 维度红黄绿灯，算清你适不适合二战", "分数差、经济垫、心理状态、空窗期，2 盏红灯就别脱产死磕"),
        ("03  1 月中旬就要抢春招，别把 2 月耗在等出分里", "破除“两年应届保护期”幻想：绝大多数民企只认当年应届"),
    ]
    y = 780
    for title, desc in items:
        draw.rounded_rectangle([72, y, W - 72, y + 150], radius=20, fill=CARD_BG, outline=BORDER, width=2)
        draw.text((106, y + 26), title, font=f_box_t, fill=TEAL)
        draw.text((106, y + 86), desc, font=f_box_b, fill=MUTED)
        y += 172

    img.save(f"{OUT_DIR}/card_01_cover.png")

def make_card_2():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_header_footer(draw, 2, 4, "二战 vs 止损 · 6 维度自测")

    f_h = font(FONT_SERIF_BOLD, 56)
    f_sub = font(FONT_SANS, 30)
    f_item_t = font(FONT_SERIF_BOLD, 32)
    f_item_b = font(FONT_SANS, 27)

    draw.text((72, 165), "到底要不要二战？先测这 6 盏灯", font=f_h, fill=INK)
    draw.text((72, 242), "只要有 2 项亮红灯，就不建议继续【全职脱产】死磕", font=f_sub, fill=ACCENT)

    rows = [
        ("1. 估分差距", "红灯：距目标线 > 15 分，或短板长期卡壳无法明确提分"),
        ("2. 经济承受力", "红灯：积蓄见底、需要借贷，或对父母已产生强烈愧疚感"),
        ("3. 身心状态", "红灯：失眠、脱发、躯体化反应，或已长期屏蔽社交封闭在房间"),
        ("4. 应届与空窗", "红灯：已脱产 ≥ 1 年，再脱产将彻底错过市场化春招/社招窗口"),
        ("5. 专业与退路", "红灯：所考专业就业面窄，单纯用读研/考公逃避找工作"),
        ("6. 真实动机", "红灯：主要为了向父母、亲戚或同龄人“证明自己”"),
    ]
    y = 315
    for k, v in rows:
        draw.rounded_rectangle([72, y, W - 72, y + 148], radius=18, fill=CARD_BG, outline=BORDER, width=2)
        draw.rounded_rectangle([96, y + 24, 300, y + 72], radius=10, fill=SOFT_RED)
        draw.text((112, y + 30), k, font=f_item_t, fill=ACCENT)
        lines = wrap_text(draw, v, f_item_b, W - 200)
        ly = y + 84
        for l in lines:
            draw.text((96, ly), l, font=f_item_b, fill=INK)
            ly += 36
        y += 166

    img.save(f"{OUT_DIR}/card_02_selfcheck.png")

def make_card_3():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_header_footer(draw, 3, 4, "考后 72 小时 → 春招急救路线")

    f_h = font(FONT_SERIF_BOLD, 56)
    f_sub = font(FONT_SANS, 30)
    f_step = font(FONT_SERIF_BOLD, 34)
    f_body = font(FONT_SANS, 29)

    draw.text((72, 165), "考后到 2 月出分，最值钱的 4 件事", font=f_h, fill=INK)
    draw.text((72, 242), "两手准备不丢人，能拿到 Offer 再决定读不读研才最主动", font=f_sub, fill=TEAL)

    steps = [
        ("第 1–3 天｜先稳住情绪，把钱包锁紧",
         "• 彻底睡两天，恢复三餐与散步，别在崩溃夜里签任何高价协议班。\n• 凡是超过 5,000 元的“不过全退班”或“付费保进国企内推”，一律拉黑。"),
        ("第 4–7 天｜48 小时极速重构简历",
         "• 绝不造假社保或虚构公司（背调必穿帮）。\n• 把课程设计、毕业论文、兼职、学生工作拆成“动作+结果”量化表达。"),
        ("12 月底–1 月中｜先抢第一波春招提前批",
         "• 别干等 2 月出分！大厂/国企/制造业春招补录和日常实习 1 月就开。\n• 避开最卷的通用管培，优先投本专业下游一线岗（如医药 CRC、技术支持、外贸跟单）。"),
        ("1 月下旬–2 月｜用真实面试校准退路",
         "• 被问“为什么考研/还考不考”：坦诚承认曾全力投入→复盘看清自己更适合实操→明确表达已止损，打消 HR 怕你中途辞职的顾虑。"),
    ]
    y = 315
    for st, bd in steps:
        draw.rounded_rectangle([72, y, W - 72, y + 225], radius=18, fill=CARD_BG, outline=BORDER, width=2)
        draw.rectangle([72, y + 22, 84, y + 72], fill=TEAL)
        draw.text((104, y + 26), st, font=f_step, fill=TEAL)
        lines = wrap_text(draw, bd, f_body, W - 204)
        ly = y + 88
        for l in lines:
            draw.text((104, ly), l, font=f_body, fill=INK)
            ly += 42
        y += 245

    img.save(f"{OUT_DIR}/card_03_action.png")

def make_card_4():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_header_footer(draw, 4, 4, "考后必避 4 大割韭菜陷阱")

    f_h = font(FONT_SERIF_BOLD, 56)
    f_sub = font(FONT_SANS, 30)
    f_t = font(FONT_SERIF_BOLD, 33)
    f_b = font(FONT_SANS, 28)

    draw.text((72, 165), "落榜焦虑期，守住这 4 条底线", font=f_h, fill=INK)
    draw.text((72, 242), "真实新闻与法院判例复盘，先守住钱包，再谈重启", font=f_sub, fill=ACCENT)

    traps = [
        ("坑 1：高价“不过全退”二战保过协议班",
         "真实退费纠纷频发：机构常把退款拆成 10–24 期拖延，或扣掉高额资料/食宿费。底线：绝不碰超 5,000 元预付费，绝不办培训贷。"),
        ("坑 2：“付费内推 / 央国企直签”",
         "花 1–3 万买所谓远程实习或国企直签，99% 是卖公开网申链接或普通劳务派遣。正规校招/社招绝不向求职者收内推费。"),
        ("坑 3：“零门槛出国高薪 / 免德语保录”",
         "正规中企外派直接与国内主体签劳动合同、不收押金；走劳务必查商务部名录，严禁持旅游签/免签入境“落地转工签”。"),
        ("坑 4：“空窗期 0 基础副业月入过万”",
         "配音、AI 写作、跨境无货源包赚……本质都是收割空窗期焦虑者的学费。先找一份有正常底薪和社保的落地工作，比啥都强。"),
    ]
    y = 315
    for t, b in traps:
        draw.rounded_rectangle([72, y, W - 72, y + 200], radius=18, fill=CARD_BG, outline=BORDER, width=2)
        draw.text((104, y + 24), t, font=f_t, fill=ACCENT)
        lines = wrap_text(draw, b, f_b, W - 208)
        ly = y + 78
        for l in lines:
            draw.text((104, ly), l, font=f_b, fill=INK)
            ly += 40
        y += 218

    # Bottom calm note
    draw.rounded_rectangle([72, y + 10, W - 72, y + 115], radius=16, fill=SOFT_TEAL)
    note = "上岸之外不是失败者的收容所，而是把真实代价和出路摊开算清的档案馆。"
    draw.text((98, y + 46), note, font=font(FONT_SANS, 27), fill=TEAL)

    img.save(f"{OUT_DIR}/card_04_pitfalls.png")

if __name__ == "__main__":
    make_card_1()
    make_card_2()
    make_card_3()
    make_card_4()
    print("Generated 4 XHS cards in", OUT_DIR)
