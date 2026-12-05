from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """QuantMath user. Name and profile details are optional except the first name we ask for at sign-up."""

    ROLE_CHOICES = [
        ("", "Prefer not to say"),
        ("trader", "Trader"),
        ("quant_researcher", "Quant researcher"),
        ("quant_dev", "Quant developer"),
        ("analyst", "Analyst"),
        ("student", "Student / just practising"),
        ("other", "Other"),
    ]

    email = models.EmailField("email address", unique=True)
    public_profile = models.BooleanField(
        default=True, help_text="Show me on leaderboards and make my profile page visible to others.")
    show_real_name = models.BooleanField(
        default=True, help_text="Show my name (instead of my username) on leaderboards and my public profile.")
    target_role = models.CharField("target role", max_length=24, blank=True, choices=ROLE_CHOICES)
    organisation = models.CharField("college or company", max_length=120, blank=True)
    graduation_year = models.PositiveSmallIntegerField("graduation year", null=True, blank=True)
    country = models.CharField(max_length=60, blank=True)

    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return self.username

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def display_name(self):
        """What the user sees for themselves: their name, or the username until they add one."""
        return self.full_name or self.username

    @property
    def public_name(self):
        """What other people see on leaderboards and profiles."""
        return self.full_name if (self.show_real_name and self.full_name) else self.username

    @property
    def needs_profile(self):
        return not self.first_name.strip()


def public_name_from_values(username, first_name, last_name, show_real_name):
    """Same rule as User.public_name, for queryset .values() rows."""
    full = f"{first_name or ''} {last_name or ''}".strip()
    return full if (show_real_name and full) else username
