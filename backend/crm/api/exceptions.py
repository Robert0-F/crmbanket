from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from rest_framework.exceptions import PermissionDenied

from accounts.permissions import DemoReadonlyGuard
from crm.services.events import EventValidationError
from crm.services.overlap import OverlapError


def russian_exception_handler(exc, context):
    if isinstance(exc, OverlapError):
        return Response(
            {
                "detail": str(exc),
                "code": "overlap",
                "errors": {"starts_at": [str(exc)]},
            },
            status=status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, EventValidationError):
        body = {"detail": exc.detail}
        if exc.code:
            body["code"] = exc.code
        if exc.errors:
            body["errors"] = exc.errors
        return Response(body, status=status.HTTP_400_BAD_REQUEST)

    response = exception_handler(exc, context)
    if response is None:
        return response

    detail = response.data.get("detail") if isinstance(response.data, dict) else None
    mapping = {
        "Authentication credentials were not provided.": "Требуется авторизация.",
        "Invalid token.": "Неверный токен.",
        "Invalid username/password.": "Неверный логин или пароль.",
        "You do not have permission to perform this action.": "Недостаточно прав.",
        "Not found.": "Не найдено.",
        DemoReadonlyGuard.message: DemoReadonlyGuard.message,
    }
    if isinstance(detail, str) and detail in mapping:
        response.data["detail"] = mapping[detail]
    elif isinstance(response.data, dict) and "detail" not in response.data:
        # field errors → wrap with Russian detail
        response.data = {
            "detail": "Ошибка валидации.",
            "errors": response.data,
        }

    # Tag demo showcase write attempts for the frontend CTA.
    if (
        isinstance(exc, PermissionDenied)
        and getattr(exc, "detail", None) == DemoReadonlyGuard.message
    ):
        if isinstance(response.data, dict):
            response.data["code"] = DemoReadonlyGuard.code
            response.data["detail"] = DemoReadonlyGuard.message

    return response
