
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from django import forms
from django.core.exceptions import ValidationError

from .models import Program


MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_IMAGE_FORMATS = {
    "JPEG",
    "PNG",
    "WEBP",
}

ALLOWED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
}


class ProgramForm(forms.ModelForm):

    class Meta:
        model = Program

        fields = [
            "name",
            "description",
            "target",
            "year",
            "status",
            "image",
        ]

        labels = {
            "name": "Nama Program",
            "description": "Deskripsi Program",
            "target": "Target Program",
            "year": "Tahun Pelaksanaan",
            "status": "Status Program",
            "image": "Gambar Program",
        }

        help_texts = {
            "image": (
                "Opsional. Format gambar: JPG, JPEG, PNG, dan WebP. "
                "Ukuran maksimal 10 MB."
            ),
            "year": "Masukkan tahun pelaksanaan antara 2000–2100.",
        }

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan nama program",
                "maxlength": 200,
            }),

            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 6,
                "placeholder": "Jelaskan program kegiatan...",
            }),

            "target": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan target program",
                "maxlength": 200,
            }),

            "year": forms.NumberInput(attrs={
                "class": "form-control",
                "min": 2000,
                "max": 2100,
            }),

            "status": forms.Select(attrs={
                "class": "form-select",
            }),

            "image": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".jpg,.jpeg,.png,.webp",
            }),
        }

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip()

        if len(name) < 3:
            raise forms.ValidationError(
                "Nama program minimal 3 karakter."
            )

        if len(name) > 200:
            raise forms.ValidationError(
                "Nama program maksimal 200 karakter."
            )

        return name

    def clean_description(self):
        description = self.cleaned_data.get(
            "description", ""
        ).strip()

        if len(description) < 10:
            raise forms.ValidationError(
                "Deskripsi program minimal 10 karakter."
            )

        return description

    def clean_target(self):
        target = self.cleaned_data.get(
            "target", ""
        ).strip()

        return target

    def clean_year(self):
        year = self.cleaned_data.get("year")

        if year is None:
            raise forms.ValidationError(
                "Tahun pelaksanaan wajib diisi."
            )

        if year < 2000 or year > 2100:
            raise forms.ValidationError(
                "Tahun pelaksanaan harus antara 2000–2100."
            )

        return year

    def clean_image(self):
        image_file = self.cleaned_data.get("image")

        # Gambar bersifat opsional.
        # Jika tidak ada unggahan baru, pertahankan gambar lama.
        if not image_file:
            if (
                self.instance
                and self.instance.pk
                and self.instance.image
            ):
                return self.instance.image

            return None

        # Validasi ukuran gambar.
        if image_file.size > MAX_IMAGE_SIZE:
            raise forms.ValidationError(
                "Ukuran gambar maksimal 10 MB."
            )

        # Validasi ekstensi gambar.
        extension = Path(image_file.name).suffix.lower()

        if extension not in ALLOWED_IMAGE_EXTENSIONS:
            raise forms.ValidationError(
                "Format gambar harus JPG, JPEG, PNG, atau WebP."
            )

        try:
            # Membaca format gambar berdasarkan isi file.
            image = Image.open(image_file)

            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise forms.ValidationError(
                    "Format gambar tidak didukung."
                )

            # Memeriksa integritas file gambar.
            image.verify()

            # Membuka kembali gambar untuk memastikan
            # seluruh data gambar dapat dibaca.
            image_file.seek(0)

            image = Image.open(image_file)
            image.load()

        except ValidationError:
            raise

        except (
            UnidentifiedImageError,
            OSError,
            SyntaxError,
            ValueError,
        ):
            raise forms.ValidationError(
                "File gambar tidak valid, rusak, atau tidak dapat dibaca."
            )

        finally:
            image_file.seek(0)

        return image_file
