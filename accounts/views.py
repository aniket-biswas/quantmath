from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from drills.analytics import public_profile_stats

from .forms import DeleteAccountForm, ProfileForm, SettingsForm
from .models import User


def profile(request, username):
    person = get_object_or_404(User, username=username, is_active=True)
    is_me = request.user.is_authenticated and request.user.pk == person.pk
    if not person.public_profile and not is_me:
        raise Http404
    return render(request, "accounts/profile.html", {"person": person, "is_me": is_me, "p": public_profile_stats(person)})


@login_required
def welcome(request):
    """Shown right after sign-up (and linked from the home page until a name is set)."""
    form = ProfileForm(request.POST if request.method == "POST" else None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Welcome to QuantMath, {request.user.first_name}!")
        return redirect("home")
    return render(request, "accounts/welcome.html", {"form": form})


@login_required
def settings_view(request):
    form = SettingsForm(request.POST if request.method == "POST" else None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Settings saved.")
        return redirect("settings")
    return render(request, "accounts/settings.html", {"form": form, "delete_form": DeleteAccountForm(user=request.user)})


@login_required
@require_POST
def delete_account(request):
    form = DeleteAccountForm(request.POST, user=request.user)
    if not form.is_valid():
        return render(request, "accounts/settings.html",
                      {"form": SettingsForm(instance=request.user), "delete_form": form}, status=400)
    user = request.user
    logout(request)
    user.delete()  # cascades to sessions and attempts
    messages.success(request, "Your account and all your practice data have been deleted.")
    return redirect("home")
