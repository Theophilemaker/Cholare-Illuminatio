"""Branded email over SMTP. The log records the outcome only, never tokens or message text."""
import html
import logging
import smtplib
import ssl
from email.message import EmailMessage

from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..models import EmailLog
from .site import get_group

log = logging.getLogger("cims.email")


def send(db: Session, to: str, template: str, subject: str, paragraphs: list[str], button: tuple[str, str] | None = None) -> str:
    cfg, brand = get_settings(), get_group(db, "identity")
    subject = " ".join(subject.split())[:180]
    status, error = "accepted", ""
    if not cfg.smtp_configured:
        status = "not_configured"
        if not cfg.is_production:
            # Local development without SMTP: show the link in the terminal so flows can be tested.
            print(f"\n[EMAIL NOT SENT - SMTP is not configured] to={to} subject={subject}" + (f"\n  link: {button[1]}" if button else ""), flush=True)
    else:
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = subject, cfg.smtp_from, to
        msg.set_content("\n\n".join(paragraphs + ([f"{button[0]}: {button[1]}"] if button else [])) + f"\n\n{brand.name}\n{brand.motto}")
        body = "".join(f'<p style="margin:0 0 16px">{html.escape(p)}</p>' for p in paragraphs)
        if button:
            body += (f'<p style="margin:24px 0"><a href="{html.escape(button[1], quote=True)}" style="background:{brand.gold};color:{brand.navy};'
                     f'padding:12px 24px;border-radius:24px;font-weight:bold;text-decoration:none">{html.escape(button[0])}</a></p>')
        msg.add_alternative(
            '<div style="background:#F7F8FC;padding:24px;font-family:Arial,sans-serif;color:#0B1B3F;font-size:16px;line-height:1.5">'
            '<div style="max-width:560px;margin:auto;background:#fff;border-radius:12px;overflow:hidden">'
            f'<div style="background:{brand.navy};color:{brand.gold};padding:20px 28px;font-family:Georgia,serif;font-size:22px">{html.escape(brand.name)}</div>'
            f'<div style="padding:28px">{body}</div>'
            f'<div style="padding:16px 28px;border-top:1px solid #E3E7F1;color:#52607F;font-size:14px;font-style:italic">{html.escape(brand.motto)}</div></div></div>',
            subtype="html")
        try:
            ctx = ssl.create_default_context()
            if cfg.smtp_ssl:
                server = smtplib.SMTP_SSL(cfg.smtp_host, cfg.smtp_port, timeout=15, context=ctx)
            else:
                server = smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=15)
                server.starttls(context=ctx)
            with server:
                if cfg.smtp_username:
                    server.login(cfg.smtp_username, cfg.smtp_password)
                server.send_message(msg)
        except (OSError, smtplib.SMTPException) as e:
            status, error = "failed", type(e).__name__
            log.error("Email %s failed: %s", template, error)
    db.add(EmailLog(recipient=to, template=template, subject=subject, status=status, error=error))
    db.commit()
    return status
