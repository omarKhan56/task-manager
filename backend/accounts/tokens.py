import uuid
from datetime import datetime, timezone

import jwt
from django.conf import settings

from .models import BlacklistedToken


def create_access_token(user):
    """Build a signed JWT for the given user."""
    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + settings.JWT_EXPIRY

    payload = {
        "sub": str(user.id),
        "username": user.username,
        "jti": uuid.uuid4().hex,
        "iat": issued_at,
        "exp": expires_at,
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, expires_at


def decode_access_token(token):
    """
    Return the payload of a valid token.
    Raises jwt.PyJWTError (ExpiredSignatureError, InvalidTokenError, ...) if the
    token is bad, so the caller can turn that into a 401.
    """
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])


def blacklist(payload):
    """Mark a token as logged out."""
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    BlacklistedToken.objects(jti=payload["jti"]).update_one(
        set__jti=payload["jti"], set__expires_at=expires_at, upsert=True
    )


def is_blacklisted(jti):
    return BlacklistedToken.objects(jti=jti).first() is not None
