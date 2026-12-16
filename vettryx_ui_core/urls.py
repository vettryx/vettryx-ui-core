"""Rotas do pacote vettryx_ui_core sob o namespace 'vettryx_ui'."""

from django.urls import path

from vettryx_ui_core.views import (
    BrandThemeAssetDeleteAPIView,
    BrandThemeResetView,
    BrandThemeUpdateView,
    ThemeCSSView,
    ThemePaletteAPIView,
)

app_name = "vettryx_ui"

urlpatterns = [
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
