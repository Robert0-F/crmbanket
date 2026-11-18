"""Optional webhook endpoint for deploy (documented in README)."""

import json
import logging

from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from telegram_bot.services import process_text

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def telegram_webhook(request):
    if not settings.TELEGRAM_BOT_TOKEN:
        return HttpResponseForbidden("Bot not configured")
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "detail": "bad json"}, status=400)

    message = payload.get("message") or payload.get("edited_message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = message.get("text")
    allowed = settings.TELEGRAM_ALLOWED_CHAT_IDS
    if allowed and str(chat_id) not in {str(x) for x in allowed}:
        return JsonResponse({"ok": True})

    if text and chat_id is not None:
        try:
            reply = process_text(
                text,
                chat_id=str(chat_id),
                message_id=str(message.get("message_id", "")),
            )
            # Fire-and-forget style: caller can use Bot API separately;
            # for MVP webhook we return reply text for debugging.
            return JsonResponse({"ok": True, "reply": reply})
        except Exception:
            logger.exception("webhook process failed")
            return JsonResponse({"ok": False}, status=500)
    return JsonResponse({"ok": True})
