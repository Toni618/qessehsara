from django.contrib import admin

from .models import Story


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ("title", "genre", "status", "source", "created_at")
    list_filter = ("genre", "status", "source")
    search_fields = ("title",)
