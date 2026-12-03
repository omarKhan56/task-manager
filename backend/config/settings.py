"""
Django settings for the task manager backend.

We are not using Django's ORM here - all data lives in MongoDB and is accessed
through mongoengine - so the DATABASES setting is intentionally left empty and
the ORM-backed contrib apps (auth, admin, sessions) are not installed.
"""
import os
from datetime import timedelta
from pathlib import Path

import mongoengine
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv
from pymongo.errors import ConfigurationError
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

INSTALLED_APPS = [
    "corsheaders",
    "rest_framework",
    "accounts",
    "tasks",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# No relational database. MongoDB is connected below.
DATABASES = {}

TEMPLATES = []

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- MongoDB -----------------------------------------------------------------
# --- MongoDB -----------------------------------------------------------------
# Works with a local mongod or a MongoDB Atlas cluster - the only difference is
# the URI in .env.
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_NAME = os.getenv("MONGODB_NAME", "taskmanager")

# Atlas lives over the network, so don't let a request sit for the default 30
# seconds when the cluster is unreachable (usually an IP that is not allowed in
# Atlas -> Network Access). Five seconds is long enough for a normal round trip
# and short enough that the API returns its 503 quickly.
MONGODB_TIMEOUT_MS = int(os.getenv("MONGODB_TIMEOUT_MS", "5000"))

try:
    mongoengine.connect(
        db=MONGODB_NAME,
        host=MONGODB_URI,
        serverSelectionTimeoutMS=MONGODB_TIMEOUT_MS,
        connectTimeoutMS=MONGODB_TIMEOUT_MS,
        retryWrites=True,
    )
except ConfigurationError as exc:
    # A mongodb+srv:// URI is resolved through DNS right here, so a typo in the
    # cluster address shows up at startup rather than on the first query.
    raise ImproperlyConfigured(
        f"Could not use MONGODB_URI from backend/.env ({exc}).\n"
        "Check the connection string copied from Atlas: the real password "
        "instead of <password>, special characters percent-encoded "
        "(@ -> %40, # -> %23), and the cluster address spelled correctly."
    ) from exc
# --- JWT ---------------------------------------------------------------------
JWT_SECRET = os.getenv("JWT_SECRET", SECRET_KEY)
JWT_ALGORITHM = "HS256"
JWT_EXPIRY = timedelta(hours=int(os.getenv("JWT_EXPIRY_HOURS", "8")))


# There is no signup page: the first time a username is sent to the login
# endpoint the account is created with that password. Set this to False to lock
# the app down to the accounts that already exist.
AUTO_CREATE_USERS = os.getenv("AUTO_CREATE_USERS", "True").lower() == "true"

# --- DRF ---------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "accounts.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    # Throttling is applied per view (see accounts/throttles.py); login is
    # the only endpoint that needs it.
    "DEFAULT_THROTTLE_RATES": {
        "login": "5/min",
    },
    "UNAUTHENTICATED_USER": None,
}

# The throttle counters live in memory, which is fine for a local single
# process setup. Swap this for Redis if you ever run more than one worker.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "throttle-cache",
    }
}

# --- CORS --------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
