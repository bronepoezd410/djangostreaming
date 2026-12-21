from tempfile import TemporaryDirectory

from .settings import *  # noqa: F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
_test_media = TemporaryDirectory()
MEDIA_ROOT = _test_media.name

RECAPTCHA_PRIVATE_KEY = "test-only"
LOCAL_DEMO = False
