from datetime import datetime, timezone

from django.contrib.auth.hashers import check_password, make_password
from mongoengine import DateTimeField, Document, StringField


def utcnow():
    return datetime.now(timezone.utc)


class User(Document):
    """An application user. Stored in the `users` collection."""

    username = StringField(required=True, unique=True, min_length=3, max_length=50)
    password = StringField(required=True)  # PBKDF2 hash, never the raw password
    created_at = DateTimeField(default=utcnow)

    meta = {
        "collection": "users",
        "indexes": ["username"],
    }

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    # DRF checks request.user.is_authenticated in IsAuthenticated.
    @property
    def is_authenticated(self):
        return True

    def __str__(self):
        return self.username


class BlacklistedToken(Document):
    """
    JWTs are stateless, so logging out means remembering the token id (jti)
    until the token would have expired anyway. Mongo clears the document
    automatically once `expires_at` passes.
    """

    jti = StringField(required=True, unique=True)
    expires_at = DateTimeField(required=True)

    meta = {
        "collection": "blacklisted_tokens",
        "indexes": [
            {"fields": ["expires_at"], "expireAfterSeconds": 0},
        ],
    }
