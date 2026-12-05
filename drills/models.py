from django.conf import settings
from django.db import models


class DrillSession(models.Model):
    """One run of a mode (e.g. a 120-second Speed Sprint)."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        ABANDONED = "abandoned", "Abandoned"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="drill_sessions")
    mode = models.CharField(max_length=32, default="sprint")
    config = models.JSONField(default=dict)          # ops, preset, duration
    seed = models.BigIntegerField()
    questions = models.JSONField(default=list)       # the generated set, answers included (server keeps the truth)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    duration_s = models.PositiveIntegerField(default=120)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    variant = models.CharField(max_length=80, blank=True, db_index=True)  # mode + settings, for "same kind" comparisons
    score = models.IntegerField(default=0)            # can be negative in tests with negative marking
    attempted = models.PositiveIntegerField(default=0)
    accuracy = models.FloatField(default=0)          # 0–100
    avg_time_ms = models.PositiveIntegerField(default=0)

    is_valid = models.BooleanField(default=True)     # False → excluded from leaderboards
    flags = models.JSONField(default=list, blank=True)
    meta = models.JSONField(default=dict, blank=True)  # mode-specific state, e.g. the market-making game

    class Meta:
        ordering = ["-started_at"]
        indexes = [models.Index(fields=["user", "mode", "status"])]

    def __str__(self):
        return f"{self.user} · {self.mode} · {self.score}"

    @property
    def mode_spec(self):
        from .modes import MODES
        return MODES.get(self.mode)

    @property
    def label(self):
        spec = self.mode_spec
        return spec.label(self.config) if spec else self.mode

    @property
    def question_count(self):
        return self.config.get("count")


class Attempt(models.Model):
    """One answered (or skipped) question. This table drives all analytics."""

    session = models.ForeignKey(DrillSession, on_delete=models.CASCADE, related_name="attempts")
    index = models.PositiveIntegerField()
    skill = models.CharField(max_length=32, db_index=True)
    op = models.CharField(max_length=8)
    prompt = models.CharField(max_length=64)
    correct_answer = models.CharField(max_length=32)
    given_answer = models.CharField(max_length=32, blank=True)
    is_correct = models.BooleanField()
    skipped = models.BooleanField(default=False)
    time_ms = models.PositiveIntegerField()
    error_type = models.CharField(max_length=20, blank=True)
    used_hint = models.BooleanField(default=False)
    trick = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["session", "index"]
        constraints = [models.UniqueConstraint(fields=["session", "index"], name="unique_attempt_per_index")]

    def __str__(self):
        return f"{self.prompt} = {self.given_answer or '—'} ({'✓' if self.is_correct else '✗'})"
