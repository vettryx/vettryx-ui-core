"""Rotas do pacote vettryx_ui_core sob o namespace 'vettryx_ui'."""

from django.urls import path

from vettryx_ui_core import push
from vettryx_ui_core.views import (
    BrandThemeAssetDeleteAPIView,
    BrandThemeResetView,
    BrandThemeUpdateView,
    ThemeCSSView,
    ThemePaletteAPIView,
    pwa_icon,
    pwa_manifest,
    pwa_offline,
    pwa_service_worker,
)

app_name = "vettryx_ui"

urlpatterns = [
    path("pwa/push/public-key/", push.public_key, name="push_public_key"),
    path("pwa/push/subscribe/", push.subscription, name="push_subscribe"),
    path("pwa/push/unsubscribe/", push.subscription, {"remove": True}, name="push_unsubscribe"),
    path("manifest.webmanifest", pwa_manifest, name="pwa_manifest"),
    path("pwa/icons/<int:size>.png", pwa_icon, name="pwa_icon"),
    path(
        "pwa/icons/maskable-512.png",
        pwa_icon,
        {"size": 512, "maskable": True},
        name="pwa_icon_maskable",
    ),
    path("sw.js", pwa_service_worker, name="pwa_service_worker"),
    path("offline/", pwa_offline, name="pwa_offline"),
    path("theme.css", ThemeCSSView.as_view(), name="theme_css"),
    path("api/v1/theme/", ThemePaletteAPIView.as_view(), name="theme_api"),
    path("api/theme/palette/", ThemePaletteAPIView.as_view(), name="theme_palette_api"),
    path("settings/theme/", BrandThemeUpdateView.as_view(), name="theme_settings"),
    path("settings/theme/reset/", BrandThemeResetView.as_view(), name="theme_reset"),
    path(
        "settings/theme/assets/delete/",
        BrandThemeAssetDeleteAPIView.as_view(),
        name="theme_asset_delete_json",
    ),
    path(
        "settings/theme/assets/<str:asset_field>/delete/",
        BrandThemeAssetDeleteAPIView.as_view(),
        name="theme_asset_delete",
    ),
]
