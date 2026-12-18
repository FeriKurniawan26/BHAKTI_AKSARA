
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class RegisterForm(UserCreationForm):

    username = forms.CharField(
        max_length=150,
        required=True,
        label="Username",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Buat username",
            "autocomplete": "username",
        })
    )

    first_name = forms.CharField(
        max_length=150,
        required=False,
        label="Nama Depan",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Masukkan nama depan",
            "autocomplete": "given-name",
        })
    )

    last_name = forms.CharField(
        max_length=150,
        required=False,
        label="Nama Belakang",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Masukkan nama belakang",
            "autocomplete": "family-name",
        })
    )

    email = forms.EmailField(
        required=True,
        label="Email",
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Masukkan alamat email",
            "autocomplete": "email",
        })
    )

    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Buat password",
            "autocomplete": "new-password",
        })
    )

    password2 = forms.CharField(
        label="Konfirmasi Password",
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Ulangi password",
            "autocomplete": "new-password",
        })
    )

    class Meta(UserCreationForm.Meta):
        model = User

        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "password1",
            "password2",
        )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()

        if User.objects.filter(
            username__iexact=username
        ).exists():
            raise forms.ValidationError(
                "Username tersebut sudah digunakan."
            )

        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(
            email__iexact=email
        ).exists():
            raise forms.ValidationError(
                "Email tersebut sudah digunakan."
            )

        return email
