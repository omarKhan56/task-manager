import jwt
from rest_framework import authentication, exceptions

from .models import User
from .tokens import decode_access_token, is_blacklisted


class JWTAuthentication(authentication.BaseAuthentication):
    """
    Reads `Authorization: Bearer <token>` and resolves it to a User document.
    Returning None means "no credentials supplied" - DRF then lets the
    permission class decide (which gives a 401 on protected views).
    """

    keyword = "Bearer"

    def authenticate(self, request):
        header = authentication.get_authorization_header(request).decode("utf-8")
        if not header:
            return None

        parts = header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            raise exceptions.AuthenticationFailed("Authorization header must be 'Bearer <token>'.")

        token = parts[1]
        try:
            payload = decode_access_token(token)
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed("Token has expired. Please log in again.")
        except jwt.PyJWTError:
            raise exceptions.AuthenticationFailed("Invalid token.")

        if is_blacklisted(payload.get("jti", "")):
            raise exceptions.AuthenticationFailed("Token is no longer valid. Please log in again.")

        user = User.objects(id=payload["sub"]).first()
        if user is None:
            raise exceptions.AuthenticationFailed("User no longer exists.")

        # DRF puts these on request.user / request.auth
        return (user, payload)

    def authenticate_header(self, request):
        return self.keyword
