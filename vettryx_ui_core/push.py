"""Inscrições e entrega de notificações Web Push."""

import json
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ImproperlyConfigured
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST

from .models import PushSubscription


def valid_endpoint(url):
    # Apenas serviços de push conhecidos podem receber requisições do servidor.
    try:
        parts = urlsplit(url)
        host = parts.netloc
        return (
            len(url) <= PushSubscription._meta.get_field("endpoint").max_length
            and parts.scheme == "https"
            and parts.path.startswith("/")
            and not parts.fragment
            and url.isascii()
            and not re.search(r"[\s\\]", url)
            and (
                host
                in {
                    "fcm.googleapis.com",
                    "updates.push.services.mozilla.com",
                    "web.push.apple.com",
                    "push.services.mozilla.com",
                }
                or re.fullmatch(r"[a-z0-9.-]+\.notify\.windows\.com", host)
            )
        )
    except ValueError:
        return False


@never_cache
@login_required
@require_GET
@csrf_protect
def public_key(request):
    return JsonResponse(
        {
            "publicKey": getattr(settings, "VETTRYX_PWA_VAPID_PUBLIC_KEY", ""),
            "csrfToken": get_token(request),
            "user": str(request.user.pk),
        }
    )


@never_cache
@login_required
@require_POST
@csrf_protect
def subscription(request, *, remove=False):
    try:
        data = json.loads(request.body)
    except (ValueError, RecursionError):
        data = None
    endpoint = data.get("endpoint") if isinstance(data, dict) else None
    if not isinstance(endpoint, str) or not valid_endpoint(endpoint):
        return JsonResponse({"error": "Endpoint inválido."}, status=400)
    if remove:
        PushSubscription.objects.filter(user=request.user, endpoint=endpoint).update(
            is_active=False
        )
    else:
        keys = data.get("keys")
        for key, pattern in (("p256dh", r"[\w-]{87}=?"), ("auth", r"[\w-]{22}={0,2}")):
            value = keys.get(key) if isinstance(keys, dict) else None
            if not isinstance(value, str) or not re.fullmatch(pattern, value, re.ASCII):
                return JsonResponse({"error": f"Chave {key} inválida."}, status=400)
        user_agent = request.headers.get("User-Agent", "")[:512]
        existing, created = PushSubscription.objects.get_or_create(
            endpoint=endpoint,
            defaults={
                "user": request.user,
                "p256dh": keys["p256dh"],
                "auth": keys["auth"],
                "user_agent": user_agent,
                "is_active": True,
            },
        )
        if existing.user_id != request.user.pk:
            return JsonResponse({"error": "Inscrição indisponível."}, status=409)
        if not created:
            existing.p256dh, existing.auth = keys["p256dh"], keys["auth"]
            existing.user_agent = user_agent
            existing.is_active = True
            existing.save(update_fields=["p256dh", "auth", "user_agent", "is_active"])
    return JsonResponse({"ok": True})


def send_push_to_user(user, title, body, url="/", badge_count=None):
    """Retorna o número de entregas aceitas pelo serviço de push."""
    if not getattr(user, "pk", None):
        return 0
    try:
        from pywebpush import WebPushException, webpush
    except ImportError as exc:
        raise ImproperlyConfigured("Instale vettryx-ui-core[push].") from exc
    private = getattr(settings, "VETTRYX_PWA_VAPID_PRIVATE_KEY", "")
    subject = getattr(settings, "VETTRYX_PWA_VAPID_SUBJECT", "")
    if not private or not subject:
        raise ImproperlyConfigured("Configure a chave privada e o assunto VAPID.")
    payload = json.dumps(dict(title=title, body=body, url=url, badge_count=badge_count))
    sent = 0
    for sub in PushSubscription.objects.filter(user=user, is_active=True):
        if not valid_endpoint(sub.endpoint):
            continue
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=payload,
                vapid_private_key=private,
                vapid_claims={"sub": subject},
                timeout=10,
            )
            sent += 1
        except WebPushException as exc:
            if getattr(exc.response, "status_code", None) in (404, 410):
                sub.is_active = False
                sub.save(update_fields=["is_active"])
    return sent
