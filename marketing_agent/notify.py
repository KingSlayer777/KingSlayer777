"""Signed approve/reject links and email delivery (Resend, or a local outbox in dry-run)."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import html
import json
import logging
import smtplib
from email.message import EmailMessage
from pathlib import Path

import requests

from .compliance import full_caption
from .config import Settings

log = logging.getLogger(__name__)


def sign(secret: str, post_id: int, action: str) -> str:
    return hmac.new(secret.encode(), f"{post_id}:{action}".encode(), hashlib.sha256).hexdigest()[:32]


def verify(secret: str, post_id: int, action: str, token: str) -> bool:
    return hmac.compare_digest(sign(secret, post_id, action), token or "")


def action_url(s: Settings, post_id: int, action: str) -> str:
    return f"{s.public_base_url}/{action}?post={post_id}&token={sign(s.approval_secret, post_id, action)}"


def send_email(s: Settings, subject: str, body_html: str) -> str:
    if s.dry_run("email"):
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        path = s.outbox_dir / f"{stamp}-{subject[:40].replace(' ', '_').replace('/', '-')}.html"
        path.write_text(body_html)
        log.info("[dry-run] Email saved to %s", path)
        return str(path)
    if s.smtp_host and s.smtp_password:  # e.g. Gmail with an app password (free)
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = subject, s.email_from, s.email_to
        msg.set_content("This email needs an HTML-capable mail app.")
        msg.add_alternative(body_html, subtype="html")
        with smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=30) as smtp:
            smtp.login(s.smtp_user or s.email_from, s.smtp_password)
            smtp.send_message(msg)
        return "smtp"
    r = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {s.resend_key}"},
        json={"from": s.email_from, "to": [s.email_to], "subject": subject, "html": body_html},
        timeout=30,
    )
    r.raise_for_status()
    return r.json().get("id", "")


def digest_html(s: Settings, brand, posts) -> str:
    esc = html.escape
    cards = []
    for p in posts:
        script = json.loads(p["script_json"])
        issues = json.loads(p["issues_json"] or "[]")
        from .models import VideoScript
        caption = full_caption(VideoScript(**script), brand)
        scenes = "".join(
            f"<li><b>{esc(sc['on_screen_text'])}</b><br><i>{esc(sc['voiceover'])}</i></li>" for sc in script["scenes"]
        )
        warn = ("<p style='color:#b00'><b>Needs a look:</b> " + esc("; ".join(issues)) + "</p>") if issues else ""
        cards.append(f"""
<div style="border:1px solid #ddd;border-radius:8px;padding:16px;margin:16px 0">
  <h3 style="margin:0">#{p['id']} · {esc(p['product_title'])}</h3>
  <p><b>Hook:</b> {esc(p['hook'])}</p>{warn}
  <p><a href="{s.public_base_url}/media/{p['id']}.mp4">▶ Watch the video</a></p>
  <ol>{scenes}</ol>
  <p style="white-space:pre-wrap;background:#f6f6f6;padding:8px">{esc(caption)}</p>
  <p>Discount code: <b>{esc(p['discount_code'])}</b> · Bio link: {esc(p['tracked_link'] or '')}</p>
  <p><a href="{action_url(s, p['id'], 'approve')}" style="background:#1a7f37;color:#fff;padding:10px 18px;border-radius:6px;text-decoration:none">Approve</a>
     &nbsp; <a href="{action_url(s, p['id'], 'reject')}" style="background:#b00;color:#fff;padding:10px 18px;border-radius:6px;text-decoration:none">Reject</a></p>
</div>""")
    return (f"<div style='font-family:sans-serif;max-width:640px'><h2>{esc(brand.name)}: "
            f"{len(posts)} video(s) waiting for your approval</h2>"
            f"<p>Nothing is published until you click Approve.</p>{''.join(cards)}</div>")
