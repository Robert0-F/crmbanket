"""Demo showcase + sandbox request middleware."""

from __future__ import annotations

from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from rest_framework.authtoken.models import Token

from accounts.roles import is_demo_readonly
from crm.sandbox import activate_sandbox_db, restore_main_db


SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def _bearer_or_token(request) -> str | None:
    auth = request.META.get("HTTP_AUTHORIZATION") or ""
    if auth.lower().startswith("token "):
        return auth[6:].strip()
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


class SandboxDatabaseMiddleware(MiddlewareMixin):
    """
    If X-Sandbox-Token is present and valid, route ORM to that sandbox SQLite.
    Always restores the main DB after the response.
    """

    def process_request(self, request):
        request.sandbox_token = None
        if (request.path or "").startswith("/api/public/scratchpad"):
            return None
        header = (request.META.get("HTTP_X_SANDBOX_TOKEN") or "").strip()
        if not header:
            return None
        # Look up session on the main DB (we have not switched yet).
        from crm.models import SandboxSession

        try:
            session = SandboxSession.objects.get(token=header, wiped_at__isnull=True)
        except SandboxSession.DoesNotExist:
            return JsonResponse(
                {"detail": "Песочница не найдена.", "code": "sandbox_not_found"},
                status=404,
            )
        if not session.is_active:
            return JsonResponse(
                {"detail": "Песочница истекла.", "code": "sandbox_expired"},
                status=410,
            )
        if not session.db_path or not __import__("pathlib").Path(session.db_path).exists():
            return JsonResponse(
                {"detail": "Файл песочницы отсутствует.", "code": "sandbox_missing"},
                status=410,
            )
        activate_sandbox_db(session.db_path, token=session.token)
        request.sandbox_token = session.token
        return None

    def process_response(self, request, response):
        restore_main_db()
        return response

    def process_exception(self, request, exception):
        restore_main_db()
        return None


class DemoReadonlyMiddleware(MiddlewareMixin):
    """Block mutating API calls for demo_readonly users (showcase token)."""

    SKIP_PREFIXES = (
        "/api/demo/session",
        "/api/health",
        "/api/auth/login",
        "/api/auth/logout",
        "/api/public/scratchpad",
    )

    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method in SAFE_METHODS:
            return None
        path = request.path or ""
        if not path.startswith("/api/"):
            return None
        for prefix in self.SKIP_PREFIXES:
            if path.startswith(prefix):
                return None
        # Sandbox is writable — only showcase demo_readonly is blocked.
        if getattr(request, "sandbox_token", None):
            return None

        key = _bearer_or_token(request)
        if not key:
            return None
        try:
            token = Token.objects.select_related("user", "user__profile").get(key=key)
        except Token.DoesNotExist:
            return None
        user = token.user
        if not is_demo_readonly(user):
            return None
        return JsonResponse(
            {
                "detail": "Запись на демо-витрине отключена. Запросите у Роберта персональный ключ или ссылку.",
                "code": "demo_readonly",
            },
            status=403,
        )
