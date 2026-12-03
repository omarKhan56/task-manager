from mongoengine.errors import MongoEngineException, NotUniqueError
from pymongo.errors import PyMongoError
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from django.conf import settings

from .models import User
from .serializers import LoginSerializer
from .throttles import LoginRateThrottle
from .tokens import blacklist, create_access_token

DB_ERROR = {"detail": "Could not reach the database. Please try again."}
MIN_PASSWORD_LENGTH = 6

# mongoengine wraps most problems, but a cluster it cannot reach surfaces as a
# raw pymongo error (ServerSelectionTimeoutError), so catch both.
DB_ERRORS = (MongoEngineException, PyMongoError)

@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
@throttle_classes([LoginRateThrottle])
def login(request):
    """
    Log in, and create the account the first time a username is used.

    There is no separate signup screen: if the username is not in the database
    yet it is registered with the password that was sent, otherwise the password
    is checked against the stored hash. The throttle on this view is what keeps
    that from being abused - see accounts/throttles.py.
    """
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"detail": "Username and password are required.", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    username = serializer.validated_data["username"].strip()
    password = serializer.validated_data["password"]

    try:
        user = User.objects(username=username).first()
    except MongoEngineException:
        return Response(DB_ERROR, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    created = False

    if user is None:
        if not settings.AUTO_CREATE_USERS:
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if len(password) < MIN_PASSWORD_LENGTH:
            return Response(
                {
                    "detail": (
                        f"New account: the password needs at least "
                        f"{MIN_PASSWORD_LENGTH} characters."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User(username=username)
        user.set_password(password)
        try:
            user.save()
            created = True
        except NotUniqueError:
            # Two requests registered the same name at once - take the winner.
            user = User.objects(username=username).first()
            if user is None or not user.check_password(password):
                return Response(
                    {"detail": "Invalid username or password."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
        except MongoEngineException:
            return Response(DB_ERROR, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    elif not user.check_password(password):
        return Response(
            {"detail": "Invalid username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    token, expires_at = create_access_token(user)
    return Response(
        {
            "token": token,
            "expires_at": expires_at.isoformat(),
            "created": created,
            "user": {"id": str(user.id), "username": user.username},
        },
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    try:
        blacklist(request.auth)
    except MongoEngineException:
        return Response(DB_ERROR, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    return Response({"detail": "Logged out."}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    """Used by the frontend to confirm a stored token is still good."""
    user = request.user
    return Response({"id": str(user.id), "username": user.username})