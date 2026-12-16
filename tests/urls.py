"""URLconf de testes isolados para registrar vettryx_ui, vettryx_ui_showcase e i18n."""

from django.urls import include, path

urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),
    path("showcase/", include("vettryx_ui_showcase.urls")),
    path("", include("vettryx_ui_core.urls")),
]
