from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class QuantMathUserAdmin(UserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "target_role", "date_joined", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name", "organisation")
    fieldsets = UserAdmin.fieldsets + (
        ("QuantMath profile", {"fields": ("target_role", "organisation", "graduation_year", "country",
                                          "show_real_name", "public_profile")}),
    )
