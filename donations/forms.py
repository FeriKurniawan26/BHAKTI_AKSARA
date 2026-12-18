
from django import forms
from .models import Donation


class DonationForm(forms.ModelForm):
    class Meta:
        model = Donation

        fields = [
            "donor_name",
            "amount",
            "donation_date",
            "method",
            "program",
            "status",
            "notes",
        ]

        labels = {
            "donor_name": "Nama Donatur",
            "amount": "Nominal Donasi (Rp)",
            "donation_date": "Tanggal Donasi",
            "method": "Metode Donasi",
            "program": "Program Tujuan",
            "status": "Status Donasi",
            "notes": "Catatan",
        }

        widgets = {
            "donor_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan nama donatur",
            }),

            "amount": forms.NumberInput(attrs={
                "class": "form-control",
                "placeholder": "Contoh: 100000",
                "min": "1",
                "step": "1",
            }),

            "donation_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),

            "method": forms.Select(attrs={
                "class": "form-control",
            }),

            "program": forms.Select(attrs={
                "class": "form-control",
            }),

            "status": forms.Select(attrs={
                "class": "form-control",
            }),

            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Tambahkan catatan jika diperlukan",
                "rows": 4,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["donor_name"].required = True
        self.fields["amount"].required = True
        self.fields["donation_date"].required = True
        self.fields["method"].required = True
        self.fields["program"].required = True
        self.fields["status"].required = True
        self.fields["notes"].required = False

        self.fields["program"].queryset = (
            self.fields["program"].queryset.order_by("-year", "name")
        )

    def clean_donor_name(self):
        donor_name = self.cleaned_data["donor_name"].strip()

        if len(donor_name) < 2:
            raise forms.ValidationError(
                "Nama donatur minimal terdiri dari 2 karakter."
            )

        return donor_name

    def clean_amount(self):
        amount = self.cleaned_data["amount"]

        if amount <= 0:
            raise forms.ValidationError(
                "Nominal donasi harus lebih besar dari Rp0."
            )

        return amount

    def clean_notes(self):
        return self.cleaned_data.get("notes", "").strip()
