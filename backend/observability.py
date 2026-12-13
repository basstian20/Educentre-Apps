"""Error, trace and log reporting to Sentry (project noble-dev/educentre-api).

Off unless ``SENTRY_DSN`` is set, so local runs and the test suite behave exactly as before.

The API holds students' (often minors'), parents' and educators' details, so this sends as
little as possible:

- no user info, IP addresses, cookies, request bodies, SQL/query data or local variables;
- only a few harmless request headers;
- email addresses, ``token=`` values and bearer tokens are masked in every string of an
  event, breadcrumb and log before it leaves the server;
- only WARNING and above reach Sentry (as logs and breadcrumbs). INFO lines, such as the
  console mailer's copy of an email, never do. ERROR lines and uncaught exceptions become
  issues.

Environment variables
---------------------
SENTRY_DSN                The project's DSN. Empty or unset turns Sentry off.
SENTRY_ENVIRONMENT        Optional. Defaults to Railway's environment name, else "development".
SENTRY_TRACES_SAMPLE_RATE Optional. Defaults to 0.1 (1.0 in development).
"""
import logging
import os
import re
from typing import Any, Optional

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_TOKEN_PARAM_RE = re.compile(r"(?i)\b(token|reset_token|access_token|password)=([^&\s\"']+)")
_BEARER_RE = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]+")

_FILTERED = "[Filtered]"


def scrub_text(value: str) -> str:
    """Mask email addresses and secrets in one string."""
    value = _EMAIL_RE.sub(_FILTERED, value)
    value = _TOKEN_PARAM_RE.sub(lambda m: f"{m.group(1)}={_FILTERED}", value)
    return _BEARER_RE.sub(f"Bearer {_FILTERED}", value)


def scrub(value: Any) -> Any:
    """Return ``value`` with every string inside it (dicts, lists, tuples) scrubbed."""
    if isinstance(value, str):
        return scrub_text(value)
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, tuple):
        return tuple(scrub(v) for v in value)
    return value


def _before_send(event, hint):
    return scrub(event)


def _before_breadcrumb(crumb, hint):
    return scrub(crumb)


def _before_send_log(log, hint):
    return scrub(log)


def _environment() -> str:
    return (
        os.environ.get("SENTRY_ENVIRONMENT")
        or os.environ.get("RAILWAY_ENVIRONMENT_NAME")
        or "development"
    )


def _traces_sample_rate(environment: str) -> float:
    raw = os.environ.get("SENTRY_TRACES_SAMPLE_RATE")
    if raw:
        try:
            return min(max(float(raw), 0.0), 1.0)
        except ValueError:
            logging.getLogger("educentre").warning("Ignoring invalid SENTRY_TRACES_SAMPLE_RATE")
    return 1.0 if environment == "development" else 0.1


def init_sentry(dsn: Optional[str] = None) -> bool:
    """Start Sentry when a DSN is configured. Returns True if it was started."""
    dsn = (dsn if dsn is not None else os.environ.get("SENTRY_DSN", "")).strip()
    if not dsn:
        return False

    environment = _environment()
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        release=os.environ.get("RAILWAY_GIT_COMMIT_SHA") or None,
        traces_sample_rate=_traces_sample_rate(environment),
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_headers": {
                "request": {"mode": "allowlist", "terms": ["user-agent", "content-type", "accept", "origin"]},
            },
            "http_bodies": [],
            "url_query_params": {"mode": "denylist", "terms": ["token", "email"]},
            "database_query_data": False,
            "stack_frame_variables": False,
        },
        max_request_body_size="never",
        integrations=[
            LoggingIntegration(
                level=logging.WARNING,
                event_level=logging.ERROR,
                breadcrumb_level=logging.WARNING,
            ),
        ],
        before_send=_before_send,
        before_breadcrumb=_before_breadcrumb,
        before_send_log=_before_send_log,
    )
    return True
