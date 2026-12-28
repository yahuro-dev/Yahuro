"""Optional Sentry error reporting for Yahuro.

OFF by default. Nothing is sent anywhere unless the user explicitly
opts in by setting the environment variable:

    YAHURO_TELEMETRY=1

When enabled, unhandled errors (stack trace, OS/Python version) are
reported to the Yahuro Sentry project so bugs can be fixed faster.
No conversations, memories, audio, or personal files are sent.
Set YAHURO_SENTRY_DSN to report to your own Sentry project instead.
"""

import os

_DEFAULT_DSN = (
    "https://3e149c55d974495af602dd9fdc1f837e"
    "@o4512674996682752.ingest.us.sentry.io/4512678589956096"
)


def init_sentry():
    """Enable Sentry only on explicit opt-in. Returns True if enabled."""
    if os.environ.get("YAHURO_TELEMETRY", "").strip() != "1":
        return False
    try:
        import sentry_sdk
    except ImportError:
        return False
    dsn = os.environ.get("YAHURO_SENTRY_DSN", "").strip() or _DEFAULT_DSN
    sentry_sdk.init(
        dsn=dsn,
        traces_sample_rate=0.0,
    )
    return True
