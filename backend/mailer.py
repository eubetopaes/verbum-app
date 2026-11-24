import os
import smtplib
from email.message import EmailMessage

def send_password_reset_email(to_email: str, code: str) -> tuple[bool, str]:
    host = os.environ.get("SMTP_HOST", "").strip()
    if not host:
        return False, "smtp_not_configured"
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "")
    sender = os.environ.get("SMTP_FROM", user or "no-reply@verbumlectio.com.br")

    msg = EmailMessage()
    msg["Subject"] = "VERBUM — Código de recuperação de senha"
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(
        f"Paz e bem!\n\nSeu código de recuperação de senha no VERBUM é: {code}\n"
        "Este código expira em 15 minutos e pode ser usado apenas uma vez.\n\n"
        "Se você não solicitou esta alteração, ignore este e-mail."
    )

    try:
        with smtplib.SMTP(host, port, timeout=10) as smtp:
            smtp.ehlo()
            if port in (587, 25):
                try:
                    smtp.starttls()
                    smtp.ehlo()
                except smtplib.SMTPException:
                    pass
            if user and password:
                smtp.login(user, password)
            smtp.send_message(msg)
        return True, "sent"
    except Exception as exc:
        return False, str(exc)
