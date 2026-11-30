"""Public unauthenticated scratchpad endpoint for /robert-2026-11-30."""

from __future__ import annotations

from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from crm.models import Scratchpad

ROBERT_SCRATCHPAD_SLUG = "robert-2026-11-30"
MAX_SCRATCHPAD_BYTES = 2 * 1024 * 1024


def _serialize(pad: Scratchpad | None) -> dict:
    if pad is None:
        return {
            "slug": ROBERT_SCRATCHPAD_SLUG,
            "content": "",
            "updated_at": None,
        }
    return {
        "slug": pad.slug,
        "content": pad.content,
        "updated_at": timezone.localtime(pad.updated_at).isoformat(),
    }


class PublicScratchpadView(APIView):
    """Single-document public scratchpad persisted in SQLite."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        pad = Scratchpad.objects.filter(slug=ROBERT_SCRATCHPAD_SLUG).first()
        return Response(_serialize(pad))

    def put(self, request):
        if not isinstance(request.data, dict) or "content" not in request.data:
            return Response(
                {"detail": "Поле content обязательно."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        content = request.data.get("content")
        if not isinstance(content, str):
            return Response(
                {"detail": "Поле content должно быть строкой."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(content.encode("utf-8")) > MAX_SCRATCHPAD_BYTES:
            return Response(
                {"detail": "Текст слишком большой (максимум 2 МБ)."},
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )
        pad, _ = Scratchpad.objects.update_or_create(
            slug=ROBERT_SCRATCHPAD_SLUG,
            defaults={"content": content},
        )
        return Response(_serialize(pad))

    def post(self, request):
        return self.put(request)
