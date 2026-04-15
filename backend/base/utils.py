import os
import smtplib
from datetime import datetime, timedelta
from typing import Dict, Any

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from jose import jwt, JWTError

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from base.constant import WELCOME_EMAIL_SUBJECT, WELCOME_EMAIL_TEMPLATE, ORDER_CONFIRMATION_SUBJECT, ORDER_CONFIRMATION_TEMPLATE

# Load environment variables — override=False so Docker env vars take priority
load_dotenv(override=False)

# -------------------------------------------------------------------
# EMAIL UTILITIES
# -------------------------------------------------------------------

def _send_email(to_email: str, subject: str, html_content: str) -> None:
    smtp_host     = os.getenv("SMTP_HOST")
    smtp_port_str = os.getenv("SMTP_PORT")
    smtp_user     = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    smtp_use_tls  = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

    if not all([smtp_host, smtp_port_str, smtp_user, smtp_password]):
        print(f"[EMAIL] Skipping — SMTP env vars not configured. "
              f"host={smtp_host} port={smtp_port_str} user={smtp_user}")
        return

    smtp_port = int(smtp_port_str)

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = smtp_user
    message["To"] = to_email
    message.attach(MIMEText(html_content, "html"))

    try:
        server = smtplib.SMTP(smtp_host, smtp_port)
        try:
            if smtp_use_tls:
                server.starttls()
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, to_email, message.as_string())
            print(f"[EMAIL] Sent to {to_email}")
        finally:
            server.quit()
    except Exception as e:
        print(f"[EMAIL] Failed to send to {to_email}: {e}")


def send_welcome_email(to_email: str, full_name: str) -> None:
    html_content = WELCOME_EMAIL_TEMPLATE.replace("{{ full_name }}", full_name)
    _send_email(to_email, WELCOME_EMAIL_SUBJECT, html_content)


def send_order_confirmation_email(
    to_email: str,
    full_name: str,
    order_number: str,
    order_date: str,
    order_status: str,
    address: str,
    total_amount: str,
    items: list  # [{ name, size, color, quantity, price }]
) -> None:
    items_rows = "".join([
        f'<table width="100%" cellpadding="0" cellspacing="0" style="border-bottom:1px solid #f3f4f6;margin-bottom:0;">'
        f'<tr><td style="padding:10px 0;">'
        f'<p style="margin:0 0 3px 0;font-size:14px;font-weight:600;color:#111827;">{i["name"]}</p>'
        f'<p style="margin:0 0 3px 0;font-size:12px;color:#6b7280;">Size: {i["size"]} &nbsp;&bull;&nbsp; Color: {i["color"]} &nbsp;&bull;&nbsp; Qty: {i["quantity"]}</p>'
        f'<p style="margin:0;font-size:13px;font-weight:700;color:#374151;">\u20b9{i["price"]}</p>'
        f'</td></tr></table>'
        for i in items
    ])
    subject = ORDER_CONFIRMATION_SUBJECT.replace("{{ order_number }}", order_number)
    html = (
        ORDER_CONFIRMATION_TEMPLATE
        .replace("{{ full_name }}", full_name)
        .replace("{{ order_number }}", order_number)
        .replace("{{ order_date }}", order_date)
        .replace("{{ order_status }}", order_status)
        .replace("{{ address }}", address)
        .replace("{{ total_amount }}", total_amount)
        .replace("{{ items_rows }}", items_rows)
    )
    _send_email(to_email, subject, html)


# -------------------------------------------------------------------
# JWT UTILITIES
# -------------------------------------------------------------------

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 15))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", 7))


def _create_token(data: Dict[str, Any], expires_delta: timedelta) -> str:
    to_encode = data.copy()
    now = datetime.utcnow()

    to_encode.update({
        "iat": now,
        "exp": now + expires_delta
    })

    return jwt.encode(
        to_encode,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )


def create_access_token(user_id: str, email: str, extra: Dict[str, Any] = {}) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "token_type": "access",
        **extra
    }

    return _create_token(
        payload,
        timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )


def create_refresh_token(user_id: str, email: str) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "token_type": "refresh"
    }

    return _create_token(
        payload,
        timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )


def verify_token(token: str, expected_type: str) -> Dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM]
        )

        if payload.get("token_type") != expected_type:
            raise ValueError("Invalid token type")

        return payload

    except (JWTError, ValueError):
        raise


# -------------------------------------------------------------------
# FASTAPI AUTH DEPENDENCY  ✅ NEW
# -------------------------------------------------------------------

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """
    FastAPI dependency to get current user from JWT access token
    """
    try:
        payload = verify_token(token, expected_type="access")

        user_id = payload.get("user_id")
        email = payload.get("email")

        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
            )

        return {
            "user_id": user_id,
            "email": email,
        }

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )