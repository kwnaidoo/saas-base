from django import forms

from .models import ContactForm as ContactModel


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactModel
        fields = ["full_name", "email_address", "contact_number", "message"]
        widgets = {
            "full_name": forms.TextInput(
                attrs={
                    "class": "w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-blue-500 focus:border-blue-500",
                    "placeholder": "Your full name",
                }
            ),
            "email_address": forms.EmailInput(
                attrs={
                    "class": "w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-blue-500 focus:border-blue-500",
                    "placeholder": "Your email address",
                }
            ),
            "contact_number": forms.TextInput(
                attrs={
                    "class": "w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-blue-500 focus:border-blue-500",
                    "placeholder": "Your contact number (optional)",
                }
            ),
            "message": forms.Textarea(
                attrs={
                    "class": "w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-blue-500 focus:border-blue-500",
                    "rows": 4,
                    "placeholder": "Your message",
                }
            ),
        }
