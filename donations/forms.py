from django import forms

from programs.models import Program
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
                "autocomplete": "name",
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

    def __init__(self, *args, allow_status=False, **kwargs):

        super().__init__(*args, **kwargs)

        # Status tidak dapat dipilih ketika mencatat donasi baru.
        # Hanya pengguna yang berhak melakukan verifikasi
        # yang dapat mengubah status melalui form edit.
        if not allow_status:
            self.fields.pop("status", None)

        self.fields["donor_name"].required = True
        self.fields["amount"].required = True
        self.fields["donation_date"].required = True
        self.fields["method"].required = True
        self.fields["program"].required = True
        self.fields["notes"].required = False

        self.fields["program"].queryset = (
            Program.objects.order_by("-year", "name")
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


class DonationFilterForm(forms.Form):

    search = forms.CharField(
        required=False,
        max_length=150,
        label="Pencarian",
        widget=forms.TextInput(attrs={
            "class": "filter-control",
            "placeholder": "Cari nama donatur atau program...",
        })
    )

    method = forms.ChoiceField(
        required=False,
        label="Metode Donasi",
        choices=[
            ("", "Semua Metode"),
            *Donation.METHOD_CHOICES,
        ],
        widget=forms.Select(attrs={
            "class": "filter-control",
        })
    )

    status = forms.ChoiceField(
        required=False,
        label="Status Donasi",
        choices=[
            ("", "Semua Status"),
            *Donation.STATUS_CHOICES,
        ],
        widget=forms.Select(attrs={
            "class": "filter-control",
        })
    )

    program = forms.ModelChoiceField(
        queryset=Program.objects.none(),
        required=False,
        label="Program",
        empty_label="Semua Program",
        widget=forms.Select(attrs={
            "class": "filter-control",
        })
    )

    date_from = forms.DateField(
        required=False,
        label="Tanggal Mulai",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(attrs={
            "class": "filter-control",
            "type": "date",
        })
    )

    date_to = forms.DateField(
        required=False,
        label="Tanggal Akhir",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(attrs={
            "class": "filter-control",
            "type": "date",
        })
    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["program"].queryset = (
            Program.objects.order_by("-year", "name")
        )

    def clean_search(self):

        return self.cleaned_data.get("search", "").strip()

    def clean(self):

        cleaned_data = super().clean()

        date_from = cleaned_data.get("date_from")
        date_to = cleaned_data.get("date_to")

        if date_from and date_to and date_from > date_to:
            self.add_error(
                "date_to",
                "Tanggal akhir tidak boleh lebih awal dari tanggal mulai."
            )

        return cleaned_data