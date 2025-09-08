from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from accounts.models import Team, UserProfile


class InviteUserForm(forms.Form):
    first_name = forms.CharField(max_length=100, required=True)
    last_name = forms.CharField(max_length=100, required=True)
    email = forms.EmailField(required=True)


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=100, required=True)
    last_name = forms.CharField(max_length=100, required=True)
    email = forms.EmailField(required=True, disabled=True)
    telephone = forms.CharField(
        max_length=20, required=False, label="Telephone Number (Optional)"
    )

    # Password change fields - optional
    current_password = forms.CharField(
        label="Current Password", widget=forms.PasswordInput, required=False
    )
    new_password1 = forms.CharField(
        label="New Password", widget=forms.PasswordInput, required=False
    )
    new_password2 = forms.CharField(
        label="Confirm New Password", widget=forms.PasswordInput, required=False
    )

    class Meta:
        model = UserProfile
        fields = ["telephone"]

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        if self.user:
            self.fields["first_name"].initial = self.user.first_name
            self.fields["last_name"].initial = self.user.last_name
            self.fields["email"].initial = self.user.email

    def clean(self):
        cleaned_data = super().clean()
        current_password = cleaned_data.get("current_password")
        new_password1 = cleaned_data.get("new_password1")
        new_password2 = cleaned_data.get("new_password2")

        # Validate password change if any password field is filled
        if current_password or new_password1 or new_password2:
            # All password fields must be filled
            if not current_password:
                self.add_error(
                    "current_password",
                    "Current password is required to change password",
                )
            if not new_password1:
                self.add_error("new_password1", "New password is required")
            if not new_password2:
                self.add_error("new_password2", "Password confirmation is required")

            # Validate current password
            if current_password and not self.user.check_password(current_password):
                self.add_error(
                    "current_password", "Your current password was entered incorrectly"
                )

            # Validate password match
            if new_password1 and new_password2 and new_password1 != new_password2:
                self.add_error("new_password2", "The two password fields didn't match")

            # Validate password strength
            if new_password1:
                try:
                    validate_password(new_password1, self.user)
                except forms.ValidationError as error:
                    self.add_error("new_password1", error)

        return cleaned_data

    def save(self, commit=True):
        profile = super().save(commit=False)

        # Update user fields
        user = self.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]

        # Update password if provided
        current_password = self.cleaned_data.get("current_password")
        new_password1 = self.cleaned_data.get("new_password1")
        if current_password and new_password1:
            user.set_password(new_password1)

        if commit:
            user.save()
            profile.save()

        return profile


class CustomPasswordChangeForm(forms.Form):
    current_password = forms.CharField(
        label="Current Password", widget=forms.PasswordInput, required=True
    )
    new_password1 = forms.CharField(
        label="New Password", widget=forms.PasswordInput, required=True
    )
    new_password2 = forms.CharField(
        label="Confirm New Password", widget=forms.PasswordInput, required=True
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        current_password = self.cleaned_data.get("current_password")
        if not self.user.check_password(current_password):
            raise forms.ValidationError(
                "Your current password was entered incorrectly."
            )
        return current_password

    def clean_new_password2(self):
        password1 = self.cleaned_data.get("new_password1")
        password2 = self.cleaned_data.get("new_password2")

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("The two password fields didn't match.")

        validate_password(password2, self.user)

        return password2

    def save(self, commit=True):
        password = self.cleaned_data["new_password1"]
        self.user.set_password(password)
        if commit:
            self.user.save()
            self.user.user_profile.needs_password_change = False
            self.user.user_profile.save()
        return self.user


class TeamBillingForm(forms.ModelForm):
    # Business/Team info
    team_name = forms.CharField(
        max_length=100, required=True, label="Business / Team Name"
    )

    # South African provinces
    PROVINCE_CHOICES = [
        ("", "Select Province"),
        ("Eastern Cape", "Eastern Cape"),
        ("Free State", "Free State"),
        ("Gauteng", "Gauteng"),
        ("KwaZulu-Natal", "KwaZulu-Natal"),
        ("Limpopo", "Limpopo"),
        ("Mpumalanga", "Mpumalanga"),
        ("North West", "North West"),
        ("Northern Cape", "Northern Cape"),
        ("Western Cape", "Western Cape"),
    ]

    # Billing address fields
    address_line1 = forms.CharField(
        max_length=255, required=False, label="Address Line 1"
    )
    address_line2 = forms.CharField(
        max_length=255, required=False, label="Address Line 2"
    )
    city = forms.CharField(max_length=100, required=False)
    state_province = forms.ChoiceField(
        choices=PROVINCE_CHOICES, required=False, label="Province"
    )
    postal_code = forms.CharField(
        max_length=20, required=False, label="Postal/Zip Code"
    )
    country = forms.CharField(
        max_length=100,
        required=False,
        initial="South Africa",
        widget=forms.HiddenInput(),
    )

    class Meta:
        model = Team
        fields = [
            "team_name",
            "address_line1",
            "address_line2",
            "city",
            "state_province",
            "postal_code",
            "country",
        ]
