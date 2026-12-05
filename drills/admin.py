from django.contrib import admin

from .models import Attempt, DrillSession


class AttemptInline(admin.TabularInline):
    model = Attempt
    extra = 0
    fields = ("index", "prompt", "correct_answer", "given_answer", "is_correct", "time_ms", "error_type")
    readonly_fields = fields
    can_delete = False


@admin.register(DrillSession)
class DrillSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "mode", "score", "accuracy", "status", "is_valid", "started_at")
    list_filter = ("mode", "status", "is_valid")
    exclude = ("questions",)
    inlines = [AttemptInline]


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("prompt", "given_answer", "correct_answer", "is_correct", "time_ms", "skill", "error_type")
    list_filter = ("skill", "is_correct", "error_type")
