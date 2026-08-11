"""
Password-reset email delivery over plain SMTP (Gmail, SendGrid SMTP relay,
Mailgun SMTP, your own mail server, etc. all work the same way).
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip()
SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
SMTP_USER = os.environ.get("SMTP_USER", "").strip()
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "").strip()
SMTP_FROM = os.environ.get("SMTP_FROM", SMTP_USER).strip()
SMTP_FROM_NAME = os.environ.get("SMTP_FROM_NAME", "Condense").strip()


def send_email(to_email: str, subject: str, html_body: str, text_body: str = ""):
    if not SMTP_USER or not SMTP_PASSWORD:
        raise RuntimeError(
            "SMTP_USER / SMTP_PASSWORD are not configured. See backend/.env.example."
        )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{SMTP_FROM_NAME} <{SMTP_FROM}>"
    msg["To"] = to_email

    if text_body:
        msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    use_ssl = os.environ.get("SMTP_USE_SSL", "").strip().lower() in ("1", "true", "yes", "on")
    if SMTP_PORT == 465:
        use_ssl = True

    try:
        if use_ssl:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as server:
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.sendmail(SMTP_FROM, [to_email], msg.as_string())
        else:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.sendmail(SMTP_FROM, [to_email], msg.as_string())
    except smtplib.SMTPAuthenticationError as exc:
        raise RuntimeError(
            "SMTP authentication failed. Verify SMTP_USER, SMTP_PASSWORD, and use an app password if required."
        ) from exc
    except smtplib.SMTPException as exc:
        raise RuntimeError(
            f"SMTP error sending email: {exc}. Check SMTP_HOST, SMTP_PORT, and credentials."
        ) from exc


def send_password_reset_email(to_email: str, reset_link: str):
    subject = "Reset your Condense password"
    text_body = (
        "We received a request to reset your Condense password.\n\n"
        f"Reset it here: {reset_link}\n\n"
        "This link expires in 1 hour. If you didn't request this, you can "
        "ignore this email."
    )
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 480px; margin: auto;">
      <h2 style="color:#14161C;">Reset your password</h2>
      <p style="color:#333;">We received a request to reset the password for your
      Condense account.</p>
      <p>
        <a href="{reset_link}"
           style="display:inline-block;background:#0f766e;color:#fff;
                  padding:12px 20px;border-radius:6px;text-decoration:none;
                  font-weight:bold;">
          Reset password
        </a>
      </p>
      <p style="color:#666;font-size:13px;">This link expires in 1 hour.
      If you didn't request this, you can safely ignore this email.</p>
    </div>
    """
    send_email(to_email, subject, html_body, text_body)