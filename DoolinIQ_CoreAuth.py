"""DoolinIQ local authentication prototype.

For local testing only. SQLite on a single machine is NOT a production-grade
shared session store for Streamlit Community Cloud. Do not deploy paid Core
content until a persistent server-side entitlement system is implemented.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from pathlib import Path

import resend
import stripe

CODE_EXPIRY_SECONDS = 600
SESSION_EXPIRY_SECONDS = 7200
REQUEST_COOLDOWN_SECONDS = 60
MAX_REQUESTS_PER_HOUR = 5
MAX_CODE_ATTEMPTS = 5
CORE_PRICE_IDS = {"price_1UqxlZ2UCDvCXuRUSIA2wjpd", "price_1UqxlX2UCDvCXuRUtUFdJwX4"}

DB_PATH = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'DoolinIQ' / 'Auth' / 'core_auth.db'


def _db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH), timeout=10)
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('''CREATE TABLE IF NOT EXISTS codes (
        email TEXT PRIMARY KEY, digest TEXT NOT NULL, salt TEXT NOT NULL,
        expires INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
        consumed INTEGER NOT NULL DEFAULT 0)''')
    con.execute('''CREATE TABLE IF NOT EXISTS requests (
        email TEXT NOT NULL, created INTEGER NOT NULL)''')
    con.execute('''CREATE TABLE IF NOT EXISTS sessions (
        token_digest TEXT PRIMARY KEY, email TEXT NOT NULL,
        expires INTEGER NOT NULL)''')
    return con


def _normalize_email(email: str) -> str:
    email = email.strip().lower()
    if not email or len(email) > 254 or email.count('@') != 1 or any(c.isspace() for c in email):
        raise ValueError('Enter a valid email address.')
    return email


def _digest(value: str, salt: str) -> str:
    return hashlib.sha256((salt + ':' + value).encode('utf-8')).hexdigest()


def send_code(email: str, resend_key: str, sender: str = 'DoolinIQ Verification <verify@dooliniq.com>') -> str:
    """Send a code. Returns generic status to avoid subscription enumeration."""
    email = _normalize_email(email)
    now = int(time.time())
    with _db() as con:
        con.execute('DELETE FROM requests WHERE created < ?', (now - 3600,))
        timestamps = [r[0] for r in con.execute('SELECT created FROM requests WHERE email=?', (email,))]
        if len(timestamps) >= MAX_REQUESTS_PER_HOUR or (timestamps and now - max(timestamps) < REQUEST_COOLDOWN_SECONDS):
            return 'If permitted, a code will be sent. Check your email before requesting another.'
        code = f'{secrets.randbelow(1000000):06d}'
        salt = secrets.token_hex(16)
        con.execute('INSERT INTO requests(email,created) VALUES(?,?)', (email, now))
        con.execute('''INSERT INTO codes(email,digest,salt,expires,attempts,consumed)
            VALUES(?,?,?,?,0,0) ON CONFLICT(email) DO UPDATE SET
            digest=excluded.digest,salt=excluded.salt,expires=excluded.expires,
            attempts=0,consumed=0''', (email, _digest(code, salt), salt, now + CODE_EXPIRY_SECONDS))
    resend.api_key = resend_key
    try:
        resend.Emails.send({
            'from': sender,
            'to': [email],
            'subject': 'Your DoolinIQ verification code',
            'text': (
                f'Your DoolinIQ code is {code}. It expires in 10 minutes. '
                'Do not share it.\n'
                'If you did not request this, ignore this email.'
            )
        })
    except Exception as exc:
        print(
            f"Resend delivery failure: {type(exc).__name__}; code={getattr(exc, 'code', 'unknown')}",
            flush=True
        )
        # Do not leave a usable code when email delivery fails.
        with _db() as con:
            con.execute(
                'UPDATE codes SET consumed=1 WHERE email=?',
                (email,)
            )
        raise RuntimeError(
            'Verification temporarily unavailable. Please try again.'
        ) from None
    return 'If permitted, a code will be sent. Check your email.'


def verify_code(email: str, code: str) -> bool:
    """Consume a valid code exactly once; does not grant paid access."""
    email = _normalize_email(email)
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        return False
    now = int(time.time())
    with _db() as con:
        row = con.execute('SELECT digest,salt,expires,attempts,consumed FROM codes WHERE email=?', (email,)).fetchone()
        if not row or row[2] <= now or row[3] >= MAX_CODE_ATTEMPTS or row[4]:
            return False
        con.execute('UPDATE codes SET attempts=attempts+1 WHERE email=?', (email,))
        valid = hmac.compare_digest(_digest(code, row[1]), row[0])
        if valid:
            con.execute('UPDATE codes SET consumed=1 WHERE email=?', (email,))
        return valid


def eligible_subscription(email: str, stripe_secret_key: str) -> bool:
    """Local Stripe TEST-mode check. Do not rely on email alone as identity."""
    email = _normalize_email(email)
    if not stripe_secret_key.startswith(('sk_live_', 'rk_live_')):
        raise RuntimeError('Stripe test credentials are not configured.')
    stripe.api_key = stripe_secret_key.strip()
    try:
        stripe.Balance.retrieve()
        print("Stripe credential accepted", flush=True)
    except stripe.error.AuthenticationError as exc:
        print(
            f"Stripe credential rejected: "
            f"status={getattr(exc, 'http_status', 'unknown')}; "
            f"request_id={getattr(exc, 'request_id', 'none')}",
            flush=True
        )
        stripped_key = stripe_secret_key.strip()
        unexpected_characters = any(
            not (ch.isascii() and (ch.isalnum() or ch == '_'))
            for ch in stripped_key
        )
        surrounding_whitespace = stripe_secret_key != stripped_key
        print(
            f"error_code={getattr(exc, 'code', None)}; "
            f"unexpected_characters={unexpected_characters}; "
            f"surrounding_whitespace={surrounding_whitespace}",
            flush=True
        )
        raise
    try:
        customers = stripe.Customer.list(email=email, limit=100)
    except stripe.error.AuthenticationError as exc:
        print(
            "Stripe authentication rejected; "
            f"HTTP status={getattr(exc, 'http_status', 'unknown')}; "
            f"error code={getattr(exc, 'code', 'unknown')}",
            flush=True
        )
        raise

    now = int(time.time())
    for customer in customers.auto_paging_iter():
        subscriptions = stripe.Subscription.list(customer=customer.id, status='all', limit=100)
        for sub in subscriptions.auto_paging_iter():
            status = sub.status
            items = getattr(sub, 'items', None)
            lines = items.get('data', []) if isinstance(items, dict) else getattr(items, 'data', [])
            matching_price = any(getattr(getattr(line, 'price', None), 'id', None) in CORE_PRICE_IDS for line in lines)
            if status == 'active' and matching_price:
                return True
            # Some cancellations retain access until the paid period ends.
            if status == 'canceled' and matching_price and getattr(sub, 'current_period_end', 0) > now:
                return True
    return False


def authenticate(email: str, code: str, stripe_secret_key: str) -> str | None:
    """Verify email ownership AND active sandbox subscription before issuing token.

    A consumed valid code cannot be retried. Stripe API errors fail closed.
    """
    email = _normalize_email(email)
    if not verify_code(email, code):
        return None
    if not eligible_subscription(email, stripe_secret_key):
        return None
    token = secrets.token_urlsafe(32)
    with _db() as con:
        con.execute('INSERT INTO sessions(token_digest,email,expires) VALUES(?,?,?)',
                    (hashlib.sha256(token.encode()).hexdigest(), email,
                     int(time.time()) + SESSION_EXPIRY_SECONDS))
    return token


def session_email(token: str) -> str | None:
    if not token:
        return None
    with _db() as con:
        row = con.execute('SELECT email,expires FROM sessions WHERE token_digest=?',
                          (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
        return row[0] if row and row[1] > int(time.time()) else None


def revoke_session(token: str) -> None:
    with _db() as con:
        con.execute('DELETE FROM sessions WHERE token_digest=?',
                    (hashlib.sha256(token.encode()).hexdigest(),))


def authorized_email(token: str, stripe_secret_key: str) -> str | None:
    """Check server-side session expiry and Stripe entitlement on each protected rerun."""
    email = session_email(token)
    if not email:
        return None
    if not eligible_subscription(email, stripe_secret_key):
        revoke_session(token)
        return None
    return email
