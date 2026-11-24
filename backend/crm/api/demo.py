"""Public demo showcase session + sandbox mint endpoints."""

from __future__ import annotations

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import UserProfile
from accounts.roles import ensure_profile, is_owner, user_public_dict
from crm.sandbox import mint_sandbox, wipe_expired_sandboxes


User = get_user_model()

DEMO_VIEWER_USERNAME = "demo_viewer"


def ensure_demo_viewer() -> tuple:
    """Return (user, token) for the public showcase viewer."""
    user, created = User.objects.get_or_create(
        username=DEMO_VIEWER_USERNAME,
        defaults={
            "is_staff": False,
            "is_superuser": False,
            "email": "demo@crmbanket.local",
            "is_active": True,
        },
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    profile = ensure_profile(user)
    changed = False
    if profile.role != UserProfile.Role.OWNER:
        profile.role = UserProfile.Role.OWNER
        changed = True
    if not profile.is_demo_readonly:
        profile.is_demo_readonly = True
        changed = True
    if not profile.full_name:
        profile.full_name = "Демо-витрина"
        changed = True
    if changed:
        profile.save()
    token, _ = Token.objects.get_or_create(user=user)
    return user, token


class DemoSessionView(APIView):
    """
    Public: issue a read-only showcase token (no password).
    GET /api/demo/session/
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        if not getattr(settings, "DEMO_SHOWCASE_ENABLED", True):
            return Response(
                {"detail": "Демо-витрина отключена.", "code": "demo_disabled"},
                status=status.HTTP_404_NOT_FOUND,
            )
        user, token = ensure_demo_viewer()
        profile = user_public_dict(user)
        contact = getattr(settings, "DEMO_CONTACT_URL", "") or ""
        contact_label = (
            getattr(settings, "DEMO_CONTACT_LABEL", "") or "Запросить персональный ключ"
        )
        return Response(
            {
                "token": token.key,
                "role": profile["role"],
                "user": profile,
                "readonly": True,
                "banner": "Демо-витрина CRMBanket · можно смотреть и пробовать формы",
                "cta_label": contact_label,
                "cta_url": contact,
                "mode": "showcase",
            }
        )


class DemoSandboxMintView(APIView):
    """
    Mint an ephemeral writable sandbox (cloned SQLite).
    POST /api/demo/sandbox/
    Auth: owner Token OR header X-Demo-Sandbox-Secret matching DEMO_SANDBOX_SECRET.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        secret = (request.META.get("HTTP_X_DEMO_SANDBOX_SECRET") or "").strip()
        expected = (getattr(settings, "DEMO_SANDBOX_SECRET", "") or "").strip()
        authorized = False
        if expected and secret and secret == expected:
            authorized = True
        else:
            # Fallback: owner token in Authorization
            from rest_framework.authtoken.models import Token as AuthToken

            auth = request.META.get("HTTP_AUTHORIZATION") or ""
            key = ""
            if auth.lower().startswith("token "):
                key = auth[6:].strip()
            if key:
                try:
                    tok = AuthToken.objects.select_related("user").get(key=key)
                    if is_owner(tok.user) and not ensure_profile(tok.user).is_demo_readonly:
                        authorized = True
                except AuthToken.DoesNotExist:
                    pass

        if not authorized:
            return Response(
                {
                    "detail": "Нужен секрет DEMO_SANDBOX_SECRET или токен владельца.",
                    "code": "sandbox_forbidden",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        label = str(request.data.get("label") or "")[:128]
        ttl = request.data.get("ttl_hours")
        try:
            ttl_hours = int(ttl) if ttl is not None else None
        except (TypeError, ValueError):
            ttl_hours = None

        wipe_expired_sandboxes()
        try:
            payload = mint_sandbox(label=label, ttl_hours=ttl_hours)
        except RuntimeError as exc:
            detail = str(exc)
            code = "sandbox_limit" if "лимит" in detail.lower() else "sandbox_error"
            status_code = (
                status.HTTP_429_TOO_MANY_REQUESTS
                if code == "sandbox_limit"
                else status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            return Response({"detail": detail, "code": code}, status=status_code)

        host_hint = request.build_absolute_uri("/").rstrip("/")
        # Prefer public SPA origin when behind nginx :18081
        payload["url"] = f"{host_hint}{payload['url_path']}"
        payload["banner"] = "Песочница CRMBanket · временная копия, можно менять"
        return Response(payload, status=status.HTTP_201_CREATED)


class DemoSandboxInfoView(APIView):
    """GET /api/demo/sandbox/<token>/ — metadata for the SPA boot."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, token: str):
        from crm.models import SandboxSession

        try:
            session = SandboxSession.objects.get(token=token)
        except SandboxSession.DoesNotExist:
            return Response(
                {"detail": "Песочница не найдена.", "code": "sandbox_not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        if session.wiped_at or not session.is_active:
            return Response(
                {"detail": "Песочница истекла.", "code": "sandbox_expired"},
                status=status.HTTP_410_GONE,
            )
        return Response(
            {
                "token": session.token,
                "auth_token": session.auth_token,
                "expires_at": session.expires_at.isoformat(),
                "label": session.label,
                "mode": "sandbox",
                "readonly": False,
                "banner": "Песочница CRMBanket · временная копия, можно менять",
            }
        )
