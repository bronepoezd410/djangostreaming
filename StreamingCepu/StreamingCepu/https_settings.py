"""Settings for deployment checks behind a configured HTTPS endpoint."""
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

from .settings import *  # noqa: F403


def validated_origin(name):
    value = os.environ.get(name, "").rstrip("/")
    parts = urlsplit(value)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.path or parts.query or parts.fragment or parts.port == 0):
        raise ImproperlyConfigured(f"{name} must be a bare HTTPS origin")
    return value


DEBUG = False
FRONTEND_ORIGIN = validated_origin("FRONTEND_ORIGIN")
API_ORIGIN = validated_origin("API_ORIGIN")
ALLOWED_HOSTS = [urlsplit(API_ORIGIN).hostname]
if not RECAPTCHA_PRIVATE_KEY or not RECAPTCHA_PUBLIC_KEY:
    raise ImproperlyConfigured("Set both reCAPTCHA keys")
for variable in ("MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD"):
    if not os.environ.get(variable):
        raise ImproperlyConfigured(f"Set {variable}")

SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 3600
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
LOCAL_DEMO = False
