from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Habit(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="habits")
    title = models.CharField(max_length=100, verbose_name="Название")
    color = models.CharField(max_length=7, default="#A8C3A0", verbose_name="Цвет")
    created_at = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    def is_done_today(self):
        return HabitRecord.objects.filter(habit=self, date=timezone.localdate()).exists()

    def streak(self):
        """Сколько последних дней подряд у привычки есть отметка."""
        dates = set(self.records.values_list('date', flat=True))
        today = timezone.localdate()
        # если сегодня ещё не отмечено — считаем со вчера, чтобы серия не сгорала среди дня
        start = today if today in dates else today - timezone.timedelta(days=1)
        count = 0
        d = start
        while d in dates:
            count += 1
            d -= timezone.timedelta(days=1)
        return count


class HabitRecord(models.Model):
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name="records")
    date = models.DateField()

    class Meta:
        unique_together = ("habit", "date")
        ordering = ["-date"]

    def __str__(self):
        return f"{self.habit.title} — {self.date}"
