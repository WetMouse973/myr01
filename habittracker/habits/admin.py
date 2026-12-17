from django.contrib import admin
from .models import Habit, HabitRecord

admin.site.register(Habit)
admin.site.register(HabitRecord)
