from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from accounts.decorators import is_account_verified

@login_required
@is_account_verified
def dashboard(request):
    """Minimal dashboard page for the SaaS template."""
    return render(request, "dashboard.html", {})
