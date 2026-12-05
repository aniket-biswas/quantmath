from django.urls import path

from . import views

urlpatterns = [
    path("u/<str:username>/", views.profile, name="profile"),
    path("welcome/", views.welcome, name="welcome"),
    path("settings/", views.settings_view, name="settings"),
    path("settings/delete/", views.delete_account, name="delete_account"),
]
