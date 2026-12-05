from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """QuantMath user. A custom model from day one makes later changes painless."""

    email = models.EmailField("email address", unique=True)
    public_profile = models.BooleanField(
        default=True, help_text="Show me on leaderboards and make my profile page visible to others.")

    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return self.username
