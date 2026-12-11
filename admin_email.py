import os
import ssl
import smtplib
import logging
from email.message import EmailMessage

logger = logging.getLogger("ticketconnect.email")

def send_admin_email(to, subject, body):

    sender = os.environ.get("TC_EMAIL")
    password = os.environ.get("TC_PASSWORD")

    if not sender or not password:
        raise RuntimeError("Admin email is not configured")

    message = EmailMessage()

    message["From"] = f"TicketConnect Admin <{sender}>"
    message["To"] = to
    message["Subject"] = subject

    message.set_content(body)

    try:
        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            context=ssl.create_default_context(),
            timeout=30
        ) as smtp:

            smtp.login(sender, password)

            smtp.send_message(message)

        logger.info("Email accepted by SMTP server")

    except Exception as error:

        logger.error(
            "Email delivery failed: %s: %s",
            type(error).__name__,
            str(error)
        )

        raise
