import json
from base64 import urlsafe_b64encode
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import Client, RequestFactory, TestCase, override_settings

from vettryx_ui_core.models import PushSubscription
from vettryx_ui_core.push import send_push_to_user


@override_settings(VETTRYX_UI_PWA_ENABLED=True)
class PushTests(TestCase):
    endpoint = "https://fcm.googleapis.com/fcm/send/test"
    route = "/pwa/push/subscribe/"
    key = "/pwa/push/public-key/"

    def setUp(self):
        self.user = get_user_model().objects.create_user(username="ana")
        self.data = {"endpoint": self.endpoint, "keys": {"auth": "a" * 22, "p256dh": "B" * 87}}

    @override_settings(VETTRYX_UI_PWA_OFFLINE_ENABLED=False)
    def test_push_banner_and_worker_without_offline_cache(self):
        request = RequestFactory().get("/")
        request.user = self.user
        template = "vettryx_ui/js_includes.html"
        with self.settings(VETTRYX_PWA_VAPID_PUBLIC_KEY=" "):
            self.assertNotIn("data-vx-push-banner", render_to_string(template, request=request))
            self.assertEqual(self.client.get("/sw.js").status_code, 404)
        with self.settings(VETTRYX_PWA_VAPID_PUBLIC_KEY="configured"):
            page = render_to_string(template, request=request)
            self.assertIn("data-vx-push-banner hidden", page)
            self.assertIn('data-sw-url="/sw.js"', page)
            self.assertContains(self.client.get("/sw.js"), '"offlineEnabled": false')
            request.user = SimpleNamespace(is_authenticated=False)
            self.assertNotIn("data-vx-push-banner", render_to_string(template, request=request))

    def test_manifest(self):
        url = "/manifest.webmanifest"
        original = json.loads(self.client.get(url).content)
        self.assertNotIn("shortcuts", original)
        self.assertNotIn("share_target", original)
        shortcuts = [{"name": "Novo", "url": "/novo/"}]
        target = {"action": "/receber/", "params": {"text": "texto"}}
        with self.settings(VETTRYX_UI_PWA_SHORTCUTS=shortcuts, VETTRYX_UI_PWA_SHARE_TARGET=target):
            manifest = json.loads(self.client.get(url).content)
        self.assertEqual(manifest["shortcuts"], shortcuts)
        self.assertEqual(manifest["share_target"], target)

    def test_auth_and_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get(self.key).status_code, 302)
        client.force_login(self.user)
        self.assertEqual(client.post(self.route).status_code, 403)
        response = client.get(self.key)
        self.assertIn("no-store", response["Cache-Control"])
        for _ in range(2):
            result = client.post(
                self.route,
                self.data,
                content_type="application/json",
                HTTP_X_CSRFTOKEN=response.json()["csrfToken"],
            )
            self.assertEqual(result.status_code, 200)
        self.assertEqual(PushSubscription.objects.get().user, self.user)

    def test_mobile_subscription(self):
        self.client.force_login(self.user)
        endpoint = self.endpoint + "aZ_9-" * 500
        keys = {
            "p256dh": urlsafe_b64encode(b"\x04" + b"\xfb\xff" * 32).decode(),
            "auth": urlsafe_b64encode(b"\xff\xfb" * 8).decode(),
        }
        for suffix in ("padded", "unpadded"):
            agent = f"Mozilla/5.0 (Linux; Android 14) {suffix} " + "Mobile Safari " * 60
            if suffix == "unpadded":
                keys = {name: value.rstrip("=") for name, value in keys.items()}
            response = self.client.post(
                self.route,
                {"endpoint": endpoint, "keys": keys, "expirationTime": None},
                content_type="application/json",
                HTTP_USER_AGENT=agent,
            )
            self.assertEqual(response.status_code, 200)
            sub = PushSubscription.objects.get()
            self.assertEqual(sub.endpoint, endpoint)
            self.assertEqual(sub.user_agent, agent[:512])
            self.assertEqual((sub.p256dh, sub.auth), (keys["p256dh"], keys["auth"]))

    def test_invalid_mobile_fields(self):
        self.client.force_login(self.user)
        for field in ("p256dh", "auth", "endpoint"):
            data = self.data.copy()
            if field == "endpoint":
                data[field] = self.endpoint + "a" * 4096
            else:
                data["keys"] = {**self.data["keys"], field: "!"}
            response = self.client.post(self.route, data, content_type="application/json")
            self.assertEqual(response.status_code, 400)
            self.assertIn(field, response.json()["error"].lower())
        self.assertFalse(PushSubscription.objects.exists())

    def test_ownership_and_provider(self):
        self.client.force_login(self.user)
        post = self.client.post
        mime = "application/json"
        bad = dict(self.data, endpoint="https://localhost/private")
        self.assertEqual(post(self.route, bad, content_type=mime).status_code, 400)
        post(self.route, self.data, content_type=mime)
        other = get_user_model().objects.create_user(username="leo")
        self.client.force_login(other)
        self.assertEqual(post(self.route, self.data, content_type=mime).status_code, 409)
        remove = "/pwa/push/unsubscribe/"
        post(remove, self.data, content_type=mime)
        self.assertTrue(PushSubscription.objects.get().is_active)
        self.client.force_login(self.user)
        post(remove, self.data, content_type=mime)
        self.assertFalse(PushSubscription.objects.get().is_active)

    @override_settings(VETTRYX_PWA_VAPID_PRIVATE_KEY="test", VETTRYX_PWA_VAPID_SUBJECT="test")
    def test_delivery(self):
        class Expired(Exception):
            response = SimpleNamespace(status_code=410)

        self.client.force_login(self.user)
        self.client.post(self.route, self.data, content_type="application/json")
        provider = SimpleNamespace(webpush=Mock(), WebPushException=Expired)
        with patch.dict("sys.modules", pywebpush=provider):
            self.assertEqual(send_push_to_user(self.user, "Olá", "Teste", badge_count=2), 1)
            self.assertEqual(
                json.loads(provider.webpush.call_args.kwargs["data"])["badge_count"], 2
            )
            provider.webpush.side_effect = Expired()
            self.assertEqual(send_push_to_user(self.user, "Olá", "Teste"), 0)
        self.assertFalse(PushSubscription.objects.get().is_active)
