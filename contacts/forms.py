
from django import forms
from .models import ContactMessage


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage

        fields = [
            "name",
            "email",
            "subject",
            "message",
        ]

        labels = {
            "name": "Nama Lengkap",
            "email": "Alamat Email",
            "subject": "Subjek Pesan",
            "message": "Isi Pesan",
        }

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan nama lengkap",
                "autocomplete": "name",
            }),

            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "contoh@email.com",
                "autocomplete": "email",
            }),

            "subject": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Tuliskan subjek pesan",
            }),

            "message": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Tuliskan pesan atau pertanyaan Anda...",
                "rows": 5,
            }),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if len(name) < 2:
            raise forms.ValidationError(
                "Nama minimal terdiri dari 2 karakter."
            )

        return name

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean_subject(self):
        subject = self.cleaned_data["subject"].strip()

        if len(subject) < 3:
            raise forms.ValidationError(
                "Subjek pesan minimal terdiri dari 3 karakter."
            )

        return subject

    def clean_message(self):
        message = self.cleaned_data["message"].strip()

        if len(message) < 10:
            raise forms.ValidationError(
                "Isi pesan minimal terdiri dari 10 karakter."
            )

        return message
