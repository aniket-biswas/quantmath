from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("sprint/", views.mode_setup, {"mode": "sprint"}, name="sprint_setup"),
    path("drill/<str:mode>/", views.mode_setup, name="mode_setup"),
    path("focus/<str:tag>/", views.focus, name="focus"),
    path("daily/", views.daily, name="daily"),
    path("play/<int:pk>/", views.play, name="play"),
    path("play/<int:pk>/submit/", views.submit, name="submit"),
    path("play/<int:pk>/again/", views.again, name="again"),
    path("play/<int:pk>/quote/", views.mm_quote, name="mm_quote"),
    path("results/<int:pk>/", views.results, name="results"),
    path("stats/", views.stats, name="stats"),
    path("history/", views.history, name="history"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("learn/", views.learn_index, name="learn"),
    path("learn/<slug:slug>/", views.learn_detail, name="learn_detail"),
]
