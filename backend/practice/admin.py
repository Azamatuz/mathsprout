from django.contrib import admin

from .models import Answer, Worksheet


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    readonly_fields = ("index", "given", "expected", "is_correct", "skipped", "feedback")
    can_delete = False


@admin.register(Worksheet)
class WorksheetAdmin(admin.ModelAdmin):
    list_display = ("code", "owner", "child", "mode", "country", "created_at", "score_correct", "score_total", "duration_seconds")
    list_filter = ("mode", "country", "skill_id")
    search_fields = ("skill_id", "seed")
    readonly_fields = ("id", "created_at")
    inlines = [AnswerInline]
