import json
import base64

from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from django.contrib.auth import get_user_model

from .models import UserProfile

User = get_user_model()

try:
    from google.oauth2 import id_token as google_id_token
    from google.auth.transport import requests as google_requests

    _GOOGLE_VERIFY_AVAILABLE = True
except ImportError:
    _GOOGLE_VERIFY_AVAILABLE = False


def _decode_jwt_payload(id_token_str):
    parts = id_token_str.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid token format (not a valid JWT)")
    payload = parts[1]
    padding = 4 - len(payload) % 4
    if padding != 4:
        payload += "=" * padding
    return json.loads(base64.urlsafe_b64decode(payload))


def _payload_from_id_token(id_token_str):
    """
    If GOOGLE_OAUTH_CLIENT_ID is set and google-auth is installed, verify the token
    with Google. Otherwise decode the payload only (local/tests).
    """
    client_id = getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "") or ""
    if client_id and _GOOGLE_VERIFY_AVAILABLE:
        try:
            return google_id_token.verify_oauth2_token(
                id_token_str,
                google_requests.Request(),
                client_id,
            )
        except ValueError as e:
            raise ValueError(str(e)) from e
    return _decode_jwt_payload(id_token_str)


def _user_role_dict(user):
    profile = getattr(user, "profile", None)
    role = profile.role if profile else UserProfile.ROLE_USER
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": role,
    }


class GoogleOAuthLoginView(APIView):
    """
    POST JSON: {"id_token": "<Google ID Token>"}
    Returns DRF token + user (including role).

    Set GOOGLE_OAUTH_CLIENT_ID in settings or env for production verification.
    """

    authentication_classes = []
    permission_classes = []

    def post(self, request):
        try:
            id_token_str = request.data.get("id_token")
            if not id_token_str:
                return Response(
                    {"error": "id_token required in request body"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                payload_json = _payload_from_id_token(id_token_str)
            except ValueError as e:
                return Response(
                    {"error": str(e)},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except Exception as e:
                return Response(
                    {"error": f"Failed to decode token payload: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            email = payload_json.get("email")
            if not email:
                return Response(
                    {"error": "Email not found in token"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user, created = User.objects.get_or_create(
                email=email,
                defaults={"username": email.split("@")[0]},
            )

            token, _ = Token.objects.get_or_create(user=user)

            return Response(
                {
                    "token": token.key,
                    "user": _user_role_dict(user),
                    "created": created,
                    "message": (
                        "Login successful"
                        if not created
                        else "Account created and logged in"
                    ),
                },
                status=status.HTTP_200_OK,
            )

        except json.JSONDecodeError as e:
            return Response(
                {"error": f"Invalid JSON in request: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"error": f"Authentication failed: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
