import datetime

from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .models import Habit, HabitRecord


def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("index")
    else:
        form = UserCreationForm()
    return render(request, "registration/register.html", {"form": form})


def get_achievements(habits):
    """Возвращает список достигнутых ачивок."""
    if not habits:
        return []
    earned = [{'id': 'first_habit', 'emoji': '🌱', 'title': 'Первая привычка'}]

    if len(habits) >= 5:
        earned.append({'id': 'collector', 'emoji': '📚', 'title': 'Коллекционер: 5 привычек'})

    if all(h.is_done_today() for h in habits):
        earned.append({'id': 'perfect_day', 'emoji': '✅', 'title': 'Идеальный день: все отмечено!'})

    if all(h.streak() >= 7 for h in habits):
        earned.append({'id': 'week_streak', 'emoji': '🏆', 'title': 'Неделя без пропусков!'})

    return earned


ALL_ACHIEVEMENTS = [
    {'id': 'first_habit', 'emoji': '🌱', 'title': 'Первая привычка',
     'hint': 'Добавьте свою первую привычку'},
    {'id': 'collector', 'emoji': '📚', 'title': 'Коллекционер: 5 привычек',
     'hint': 'Создайте 5 привычек'},
    {'id': 'perfect_day', 'emoji': '✅', 'title': 'Идеальный день',
     'hint': 'Отметьте все привычки за один день'},
    {'id': 'week_streak', 'emoji': '🏆', 'title': 'Неделя без пропусков',
     'hint': 'Продержите все привычки 7 дней подряд'},
]

QUOTES = [
    "Маленькие шаги каждый день — большой путь за год.",
    "Не бей рекорды — просто не прерывай цепочку.",
    "Дисциплина — это выбор между тем, что ты хочешь сейчас, и тем, что хочешь больше всего.",
    "Ты не обязан быть идеальным, ты обязан быть постоянным.",
    "Сложное становится лёгким, если делать его каждый день.",
    "Привычка — это самопомощь, растянутая во времени.",
    "Даже 5 минут сегодня лучше, чем час завтра.",
    "Твой прогресс — это не линия вверх, а узор из попыток.",
    "Лучший момент начать был вчера. Второй лучший — сейчас.",
    "Сначала мы строим привычки, потом привычки строят нас.",
]
@login_required
def index(request):
    habits = Habit.objects.filter(user=request.user, is_active=True)
    today = timezone.localdate()

    hour = timezone.localtime().hour
    if 5 <= hour < 12:
        greeting = "Доброе утро"
    elif 12 <= hour < 18:
        greeting = "Добрый день"
    elif 18 <= hour < 23:
        greeting = "Добрый вечер"
    else:
        greeting = "Тихой ночи"

    quote = QUOTES[today.timetuple().tm_yday % len(QUOTES)]

    week_start = today - datetime.timedelta(days=today.weekday())
    week_done = HabitRecord.objects.filter(habit__user=request.user, date__gte=week_start).count()

    earned = get_achievements(habits)
    shown = request.session.get('shown_achievements', [])
    new_achv = [a for a in earned if a['id'] not in shown]
    if new_achv:
        request.session['shown_achievements'] = shown + [a['id'] for a in new_achv]
        request.session.modified = True

    return render(request, "habits/index.html", {
        "habits": habits,
        "today": today,
        "week_done": week_done,
        "achievements": new_achv,
        "greeting": greeting,
        "quote": quote,
    })

@login_required
def add_habit(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        color = request.POST.get("color", "#A8C3A0")
        if title:
            Habit.objects.create(user=request.user, title=title, color=color)
    return redirect("index")

@login_required
def delete_habit(request, habit_id):
    if request.method == "POST":
        habit = get_object_or_404(Habit, id=habit_id, user=request.user)
        habit.is_active = False
        habit.save()
    return redirect("index")

@login_required
def toggle(request, habit_id):
    habit = get_object_or_404(Habit, id=habit_id, user=request.user)
    record, created = HabitRecord.objects.get_or_create(habit=habit, date=timezone.localdate())
    if not created:
        record.delete()
    return redirect("index")


@login_required
def stats(request):
    habits = list(Habit.objects.filter(user=request.user, is_active=True))
    today = timezone.localdate()
    days = [today - datetime.timedelta(days=i) for i in range(13, -1, -1)]
    labels = [d.strftime("%d.%m") for d in days]
    palette = ["#7FA96B", "#C7B8E0", "#F2C6A7", "#AFC8E0", "#E8A0A8", "#B7D8C4"]

    datasets = []
    heatmap = []
    for i, habit in enumerate(habits):
        records = set(habit.records.values_list("date", flat=True))
        data = [1 if d in records else 0 for d in days]
        color = habit.color or palette[i % len(palette)]
        datasets.append({
            "label": habit.title,
            "color": color,
            "data": data,
        })
        heatmap.append({
            "title": habit.title,
            "color": color,
            "cells": list(zip(data, labels)),
            "count": sum(data),
        })

    week_start = today - datetime.timedelta(days=today.weekday())
    done_today = sum(1 for h in habits if h.is_done_today())
    best_streak = max((h.streak() for h in habits), default=0)

    return render(request, "habits/stats.html", {
        "labels": labels,
        "datasets": datasets,
        "habits": habits,
        "heatmap": heatmap,
        "total_records": sum(h["count"] for h in heatmap),
        "done_today": done_today,
        "best_streak": best_streak,
        "week_done": HabitRecord.objects.filter(
            habit__user=request.user, habit__is_active=True, date__gte=week_start
        ).count(),
    })


@login_required
def achievements(request):
    habits = Habit.objects.filter(user=request.user, is_active=True)
    # ачивки из копилки + текущие (копилка главнее)
    earned_ids = set(request.session.get('earned_achievements', []))
    earned_ids |= {a['id'] for a in get_achievements(habits)}

    achv_list = []
    for a in ALL_ACHIEVEMENTS:
        a = dict(a, earned=a['id'] in earned_ids)
        achv_list.append(a)

    return render(request, "habits/achievements.html", {
        "achv_list": achv_list,
        "earned_count": sum(1 for a in achv_list if a["earned"]),
    })

@login_required
def index(request):
    habits = Habit.objects.filter(user=request.user, is_active=True)
    today = timezone.localdate()

    hour = timezone.localtime().hour
    if 5 <= hour < 12:
        greeting = "Доброе утро"
        emoji = "☀️"
    elif 12 <= hour < 18:
        greeting = "Добрый день"
        emoji = "🌤️"
    elif 18 <= hour < 23:
        greeting = "Добрый вечер"
        emoji = "🌙"
    else:
        greeting = "Тихой ночи"
        emoji = "✨"

    quote = QUOTES[today.timetuple().tm_yday % len(QUOTES)]

    week_start = today - datetime.timedelta(days=today.weekday())
    week_done = HabitRecord.objects.filter(habit__user=request.user, date__gte=week_start).count()

    earned = get_achievements(habits)
    shown = request.session.get('shown_achievements', [])
    new_achv = [a for a in earned if a['id'] not in shown]
    if new_achv:
        request.session['shown_achievements'] = shown + [a['id'] for a in new_achv]
        request.session.modified = True

    # копилка ачивок: однажды заработанные — навсегда
    earned_ids = request.session.get('earned_achievements', [])
    earned_ids += [a['id'] for a in earned if a['id'] not in earned_ids]
    request.session['earned_achievements'] = earned_ids
    request.session.modified = True

    return render(request, "habits/index.html", {
        "habits": habits,
        "today": today,
        "week_done": week_done,
        "achievements": new_achv,
        "greeting": greeting,
        "greeting_emoji": emoji,
        "quote": quote,
    })
def games(request):
    return render(request, 'habits/games.html')
