#!/usr/bin/env python3
"""
「上岸之外」163 邮箱一手投稿自动拉取与脱敏归档脚本。
用法：通过加密环境变量 NETEASE_MAIL_AUTH_CODE（兼容 MAIL_163_AUTH_CODE）与 MAIL_163_USER 运行。
绝不硬编码任何密码或授权码；仅读取主题含「投稿」「故事」「上岸之外」「求助」「经历」的未读邮件，
脱敏保存为 submissions/sub_YYYYMMDD_HHMMSS.md 草稿，等待复核。
"""
import email
import imaplib
import os
import re
from datetime import datetime
from email.header import decode_header
from email.message import Message
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "submissions"
IMAP_HOST = "imap.163.com"
KEYWORDS = ("投稿", "故事", "上岸之外", "求助", "经历")


def decode_str(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    out = []
    for text, enc in parts:
        if isinstance(text, bytes):
            out.append(text.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(text)
    return "".join(out)


def mask_sensitive(text: str) -> str:
    # 脱敏手机号与身份证号，保护投稿人隐私
    text = re.sub(r"(?<!\d)(1[3-9]\d)\d{4}(\d{4})(?!\d)", r"\1****\2", text)
    text = re.sub(r"(?<!\d)(\d{6})\d{8}(\d{3}[\dXx])(?!\d)", r"\1********\2", text)
    return text


def get_body(msg: Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")):
                payload = part.get_payload(decode=True)
                if payload:
                    return payload.decode(part.get_content_charset() or "utf-8", errors="replace")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            return payload.decode(msg.get_content_charset() or "utf-8", errors="replace")
    return ""


def main():
    user = os.environ.get("MAIL_163_USER", "yunsong0922@163.com")
    auth_code = os.environ.get("NETEASE_MAIL_AUTH_CODE") or os.environ.get("MAIL_163_AUTH_CODE")
    if not auth_code:
        print("未检测到 NETEASE_MAIL_AUTH_CODE 环境变量，已跳过拉取。请通过安全凭证卡片配置 163 客户端授权码。")
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    imap = imaplib.IMAP4_SSL(IMAP_HOST, 993)
    try:
        imap.login(user, auth_code)
        # 163 邮箱要求发送 IMAP ID 信息后才能 SELECT INBOX
        imap._simple_command("ID", '("name" "BeyondShore" "version" "1.0" "vendor" "BeyondShore")')
        status_sel, sel_data = imap.select("INBOX")
        if status_sel != "OK":
            print(f"INBOX 选择失败：{sel_data}")
            return
        status, data = imap.search(None, "UNSEEN")
        if status != "OK" or not data or not data[0]:
            print("IMAP 连通正常，暂无新未读邮件。")
            return

        saved = 0
        for num in data[0].split():
            _, msg_data = imap.fetch(num, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])
            subject = decode_str(msg.get("Subject"))
            if not any(kw in subject for kw in KEYWORDS):
                continue
            body = mask_sensitive(get_body(msg).strip())
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_file = OUT_DIR / f"sub_{ts}_{num.decode()}.md"
            content = (
                f"# 匿名一手投稿草稿（待复核）\n\n"
                f"- **接收时间**：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
                f"- **邮件主题**：{subject}\n"
                f"- **脱敏状态**：已自动隐藏手机号/身份证号，发件人地址未写入公开稿\n\n"
                f"---\n\n{body}\n"
            )
            out_file.write_text(content, encoding="utf-8")
            saved += 1
        print(f"IMAP 连通正常，拉取完成，共归档 {saved} 份一手投稿草稿至 {OUT_DIR}。")
    finally:
        try:
            imap.logout()
        except Exception:
            pass


if __name__ == "__main__":
    main()
