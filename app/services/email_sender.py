import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from app.config import settings


def send_ipo_report(ipo_list: list[dict]) -> None:
    """IPO 현황을 Gmail SMTP로 발송합니다."""
    subject = f"[IPO 모니터링] 공모주 현황 ({len(ipo_list)}건)"
    html = _build_html(ipo_list)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.gmail_user
    msg["To"] = ", ".join(settings.recipient_list)
    msg.attach(MIMEText(html, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(settings.gmail_user, settings.gmail_app_password)
        server.sendmail(settings.gmail_user, settings.recipient_list, msg.as_string())


def _build_html(ipo_list: list[dict]) -> str:
    rows = ""
    for ipo in ipo_list:
        rows += f"""
        <tr>
            <td>{ipo.get('company_name', '')}</td>
            <td>{ipo.get('market', '')}</td>
            <td>{ipo.get('subscription_start', '')}</td>
            <td>{ipo.get('subscription_end', '')}</td>
            <td>{ipo.get('listing_date', '')}</td>
        </tr>"""

    return f"""
    <html><body>
    <h2>공모주 IPO 현황</h2>
    <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;">
        <thead>
            <tr>
                <th>기업명</th><th>시장</th><th>청약 시작</th><th>청약 마감</th><th>상장일</th>
            </tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
    </body></html>
    """
