from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("register/", views.register, name="register"),
    path("add/", views.add_habit, name="add_habit"),
    path("toggle/<int:habit_id>/", views.toggle, name="toggle"),
    path("stats/", views.stats, name="stats"),
    path("achievements/", views.achievements, name="achievements"),
    path("habits/<int:habit_id>/delete/", views.delete_habit, name="delete_habit"),
    path('games/', views.games, name='games'),

]
