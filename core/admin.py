from django.contrib import admin

# Register your models here.

from django.contrib import admin
from .models import WishMap, WishCard, GoalStep

admin.site.register(WishMap)
admin.site.register(WishCard)
admin.site.register(GoalStep)