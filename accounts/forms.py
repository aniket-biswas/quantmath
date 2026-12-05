from django import forms

from .models import User


class PrivacyForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("public_profile",)
        labels = {"public_profile": "Show me on leaderboards and make my profile public"}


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
