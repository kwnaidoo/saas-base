from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from .forms import ContactForm
from .models import ContactForm as ContactFormModel


def contact_view(request):
    intial_data = {}
    if request.user and request.user.is_authenticated:
        intial_data["full_name"] = (
            request.user.first_name + " " + request.user.last_name
        )
        intial_data["email_address"] = request.user.username

    form = ContactForm(intial_data)
    return render(request, "contact.html", {"form": form})


@require_http_methods(["POST"])
def contact_submit(request):
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            ContactFormModel.sendEmailNotify(form)
            return JsonResponse(
                {"success": True, "message": "Your message has been sent successfully!"}
            )
        else:
            return JsonResponse({"success": False, "errors": form.errors})

    return JsonResponse({"success": False, "message": "Invalid request"}, status=400)
