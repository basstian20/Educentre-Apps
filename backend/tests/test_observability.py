"""Sentry setup (backend/observability.py): off without a DSN, and nothing personal leaves."""
import sys
from pathlib import Path

import sentry_sdk

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import observability  # noqa: E402


def test_off_without_dsn(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert observability.init_sentry() is False
    assert observability.init_sentry("   ") is False
    assert not sentry_sdk.get_client().is_active()


def test_masks_emails_and_tokens():
    text = (
        "Reset requested for siti.rahma@example.co.id: "
        "https://educentre-apps.vercel.app/reset-password?token=abc123XYZ&lang=id "
        "Authorization: Bearer eyJhbGciOi.payload.sig"
    )
    scrubbed = observability.scrub_text(text)
    assert "siti.rahma@example.co.id" not in scrubbed
    assert "abc123XYZ" not in scrubbed
    assert "eyJhbGciOi" not in scrubbed
    assert "lang=id" in scrubbed


def test_scrubs_whole_event():
    event = {
        "message": "login failed for budi@example.com",
        "exception": {"values": [{"value": "token=secret-value expired"}]},
        "breadcrumbs": {"values": [{"message": "mail to ana@example.com", "level": "warning"}]},
        "request": {"url": "https://api.example.com/api/auth/reset?token=t0k3n"},
        "level": "error",
        "extra": {"count": 3},
    }
    out = observability._before_send(event, {})
    flat = repr(out)
    for secret in ("budi@example.com", "secret-value", "ana@example.com", "t0k3n"):
        assert secret not in flat
    assert out["level"] == "error"
    assert out["extra"]["count"] == 3


def test_scrubs_logs():
    log = {"body": "Password reset for ana@example.com", "attributes": {"email": "ana@example.com", "n": 1}}
    out = observability._before_send_log(log, {})
    assert "ana@example.com" not in repr(out)
    assert out["attributes"]["n"] == 1
