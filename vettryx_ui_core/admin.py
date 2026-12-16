"""Configuração do Django Admin para o vettryx_ui_core."""

from django.contrib import admin

from vettryx_ui_core.models import BrandTheme


@admin.register(BrandTheme)
class BrandThemeAdmin(admin.ModelAdmin):
    """Administração de temas White-Label."""

    list_display = ("name", "default_mode", "is_active", "updated_at")
    list_filter = ("is_active", "default_mode")
    search_fields = ("name", "tagline")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Identidade",
            {
                "fields": ("name", "tagline", "is_active", "default_mode"),
            },
        ),
        (
            "Paleta de Cores (JSON)",
            {
                "fields": ("palette",),
            },
        ),
        (
            "Assets de Marca",
            {
                "fields": ("logo_light", "logo_dark", "favicon"),
            },
        ),
        (
            "Auditoria",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )
