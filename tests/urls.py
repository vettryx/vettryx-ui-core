"""URLconf de testes isolados para registrar o namespace vettryx_ui."""

from django.urls import include, path

urlpatterns = [
    path("", include("vettryx_ui_core.urls")),
]
