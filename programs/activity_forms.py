from django import forms

from .models import Activity, Program


class ProgramChoiceField(forms.ModelChoiceField):
    """Menampilkan nama program beserta tahun agar mudah dibedakan."""

    def label_from_instance(self, obj):
        return f"{obj.name} ({obj.year})"


class ActivityForm(forms.ModelForm):
    program = ProgramChoiceField(
        queryset=Program.objects.none(),
        empty_label="-- Pilih Program --",
        label="Program Induk",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Activity
        fields = [
            "program",
            "title",
            "date",
            "location",
            "description",
        ]
        labels = {
            "title": "Nama Aktivitas",
            "date": "Tanggal Pelaksanaan",
            "location": "Lokasi Kegiatan",
            "description": "Deskripsi Aktivitas",
        }
        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "maxlength": 200,
                "placeholder": "Contoh: Pembagian Paket Sembako Tahap 1",
            }),
            "date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "class": "form-control",
                    "type": "date",
                },
            ),
            "location": forms.TextInput(attrs={
                "class": "form-control",
                "maxlength": 255,
                "placeholder": "Contoh: Balai Dusun Beluk Kidul",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Tuliskan rangkaian kegiatan, sasaran peserta, atau hasil pelaksanaan...",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["program"].queryset = (
            Program.objects.all().order_by("-year", "name")
        )
        self.fields["date"].help_text = (
            "Pilih tanggal pelaksanaan kegiatan (tahun 2000–2100)."
        )

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise forms.ValidationError("Nama aktivitas minimal 3 karakter.")
        if len(title) > 200:
            raise forms.ValidationError("Nama aktivitas maksimal 200 karakter.")
        return title

    def clean_location(self):
        location = self.cleaned_data["location"].strip()
        if len(location) < 3:
            raise forms.ValidationError("Lokasi kegiatan minimal 3 karakter.")
        if len(location) > 255:
            raise forms.ValidationError("Lokasi kegiatan maksimal 255 karakter.")
        return location

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if len(description) < 10:
            raise forms.ValidationError("Deskripsi aktivitas minimal 10 karakter.")
        return description

    def clean_date(self):
        date_value = self.cleaned_data["date"]
        if date_value.year < 2000 or date_value.year > 2100:
            raise forms.ValidationError(
                "Tahun pelaksanaan aktivitas harus antara 2000 dan 2100."
            )
        return date_value