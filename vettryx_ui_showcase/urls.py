"""Rotas do app opcional vettryx_ui_showcase sob o namespace 'vettryx_ui_showcase'."""

from django.urls import path

from vettryx_ui_showcase.views import ShowcaseIndexView

app_name = "vettryx_ui_showcase"

urlpatterns = [
    path("", ShowcaseIndexView.as_view(), name="index"),
]
