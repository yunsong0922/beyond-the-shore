#!/usr/bin/env python3
"""
「上岸之外」163 邮箱 SMTP 安全发送脚本（供回复读者投稿或发送定期汇总）。
用法：python3 scripts/send_mail.py --to <收件人> --subject <主题> --body-file <正文文件路径>
依赖环境变量 NETEASE_MAIL_AUTH_CODE（由安全卡片注入）。
"""
import argparse
import os
import smtplib
from email.header import Header
from email.mime.text import MIMEText
from email.utils import formataddr
from pathlib import Path

SMTP_HOST = "smtp.163.com"
SMTP_PORT = 465


def main():
    parser = argparse.ArgumentParser(description="Send email via 163 SMTP")
    parser.add_argument("--to", required=True, help="Recipient email address")
    parser.add_argument("--subject", required=True, help="Email subject")
    parser.add_argument("--body-file", required=True, help="Path to UTF-8 body text file")
    args = parser.parse_args()

    user = os.environ.get("MAIL_163_USER", "yunsong0922@163.com")
    auth_code = os.environ.get("NETEASE_MAIL_AUTH_CODE") or os.environ.get("MAIL_163_AUTH_CODE")
    if not auth_code:
        raise SystemExit("未检测到 NETEASE_MAIL_AUTH_CODE 环境变量，无法发送。")

    body = Path(args.body_file).read_text(encoding="utf-8")
    msg = MIMEText(body, "plain", "utf-8")
    msg["From"] = formataddr((str(Header("上岸之外", "utf-8")), user))
    msg["To"] = args.to
    msg["Subject"] = str(Header(args.subject, "utf-8"))

    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=20) as server:
        server.login(user, auth_code)
        server.sendmail(user, [args.to], msg.as_string())
    print(f"邮件发送成功 -> {args.to}")


if __name__ == "__main__":
    main()
