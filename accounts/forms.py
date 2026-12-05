from datetime import date

from django import forms

from .models import User


class SignupExtraForm(forms.Form):
    """Extra fields on the sign-up page (django-allauth calls signup() after creating the user)."""

    first_name = forms.CharField(max_length=150, label="First name",
                                 widget=forms.TextInput(attrs={"autocomplete": "given-name", "placeholder": "First name"}))
    last_name = forms.CharField(max_length=150, label="Last name", required=False,
                                widget=forms.TextInput(attrs={"autocomplete": "family-name", "placeholder": "Last name (optional)"}))

    def signup(self, request, user):
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data.get("last_name", "").strip()
        user.save(update_fields=["first_name", "last_name"])


class ProfileForm(forms.ModelForm):
    """Name and optional details: used on the welcome page and in settings."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "target_role", "organisation", "graduation_year", "country", "show_real_name")
        labels = {
            "first_name": "First name",
            "last_name": "Last name",
            "show_real_name": "Show my name on leaderboards and my public profile (otherwise your username is shown)",
        }
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "organisation": forms.TextInput(attrs={"placeholder": "e.g. MIT Manipal"}),
            "country": forms.TextInput(attrs={"autocomplete": "country-name", "placeholder": "e.g. India"}),
            "graduation_year": forms.NumberInput(attrs={"placeholder": "e.g. 2027", "min": 1950, "max": 2100}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True

    def clean_graduation_year(self):
        year = self.cleaned_data.get("graduation_year")
        if year is not None and not (1950 <= year <= date.today().year + 10):
            raise forms.ValidationError("Enter a year between 1950 and %d." % (date.today().year + 10))
        return year


class SettingsForm(ProfileForm):
    class Meta(ProfileForm.Meta):
        fields = ProfileForm.Meta.fields + ("public_profile",)
        labels = {**ProfileForm.Meta.labels, "public_profile": "Show me on leaderboards and make my profile public"}


class DeleteAccountForm(forms.Form):
    confirm = forms.CharField(label="Type your username to confirm")

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_confirm(self):
        value = self.cleaned_data["confirm"].strip()
        if value != self.user.username:
            raise forms.ValidationError("That doesn't match your username.")
        return value
