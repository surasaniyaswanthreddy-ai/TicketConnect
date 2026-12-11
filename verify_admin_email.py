import os
from admin_email import send_admin_email

send_admin_email(
    os.environ["TC_TEST_EMAIL"],
    "TicketConnect Admin - Email Test",
    """Hello Customer,

TicketConnect admin email service is working.

Your OTP and booking confirmation emails
will be sent from this admin account.

Regards,
TicketConnect Admin
"""
)

print("SUCCESS: Test email accepted by Gmail.")
