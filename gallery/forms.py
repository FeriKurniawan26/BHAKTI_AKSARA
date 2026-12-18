
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from django import forms
from django.core.exceptions import ValidationError

from .models import Gallery


# =========================================================
# KONFIGURASI UPLOAD
# =========================================================

MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_IMAGE_FORMATS = {
    "JPEG": "JPEG",
    "PNG": "PNG",
    "WEBP": "WebP",
}


# =========================================================
# FORM GALERI
# =========================================================

class GalleryForm(forms.ModelForm):

    class Meta:
        model = Gallery

        fields = [
            "title",
            "image",
            "caption",
            "year",
            "activity",
        ]

        labels = {
            "title": "Judul Dokumentasi",
            "image": "Foto Dokumentasi",
            "caption": "Keterangan Foto",
            "year": "Tahun Kegiatan",
            "activity": "Aktivitas Program",
        }

        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Masukkan judul dokumentasi",
                "maxlength": 200,
            }),

            "image": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".jpg,.jpeg,.png,.webp",
            }),

            "caption": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Tuliskan keterangan dokumentasi...",
            }),

            "year": forms.NumberInput(attrs={
                "class": "form-control",
                "min": 2000,
                "max": 2100,
                "placeholder": "Contoh: 2027",
            }),

            "activity": forms.Select(attrs={
                "class": "form-select",
            }),
        }


    # =====================================================
    # INISIALISASI FORM
    # =====================================================

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["activity"].required = False
        self.fields["caption"].required = False

        self.fields["image"].help_text = (
            "Format yang diperbolehkan: JPG, JPEG, PNG, dan WebP. "
            "Ukuran maksimal 10 MB."
        )

        self.fields["activity"].queryset = (
            self.fields["activity"].queryset
            .select_related("program")
            .order_by("-date")
        )


    # =====================================================
    # VALIDASI JUDUL
    # =====================================================

    def clean_title(self):

        title = self.cleaned_data["title"].strip()

        if len(title) < 3:
            raise forms.ValidationError(
                "Judul dokumentasi minimal 3 karakter."
            )

        if len(title) > 200:
            raise forms.ValidationError(
                "Judul dokumentasi maksimal 200 karakter."
            )

        return title


    # =====================================================
    # VALIDASI GAMBAR
    # =====================================================

    def clean_image(self):

        image_file = self.cleaned_data.get("image")

        # Jika tidak ada file baru, pertahankan gambar lama
        # ketika sedang mengedit dokumentasi.

        if not image_file:
            if self.instance and self.instance.pk and self.instance.image:
                return self.instance.image

            raise forms.ValidationError(
                "Foto dokumentasi wajib diunggah."
            )

        # Periksa ukuran file

        if image_file.size > MAX_IMAGE_SIZE:
            raise forms.ValidationError(
                "Ukuran foto maksimal adalah 10 MB."
            )

        # Periksa ekstensi file

        extension = image_file.name.lower().rsplit(".", 1)

        if len(extension) != 2:
            raise forms.ValidationError(
                "File harus memiliki ekstensi gambar yang valid."
            )

        allowed_extensions = {
            "jpg",
            "jpeg",
            "png",
            "webp",
        }

        if extension[1] not in allowed_extensions:
            raise forms.ValidationError(
                "Format gambar harus JPG, JPEG, PNG, atau WebP."
            )

        # Periksa isi file menggunakan Pillow

        try:

            image_file.seek(0)

            image = Image.open(image_file)

            image_format = image.format

            if image_format not in ALLOWED_IMAGE_FORMATS:
                raise forms.ValidationError(
                    "Isi file tidak sesuai dengan format gambar yang diperbolehkan."
                )

            # Memeriksa integritas file gambar

            image.verify()

            # Periksa ulang setelah verify

            image_file.seek(0)

            image = Image.open(image_file)

            image.load()

            image_file.seek(0)

        except ValidationError:
            raise

        except (
            UnidentifiedImageError,
            OSError,
            SyntaxError,
            ValueError,
        ):
            raise forms.ValidationError(
                "File gambar tidak valid atau rusak. "
                "Silakan pilih gambar lain."
            )

        finally:
            image_file.seek(0)

        return image_file


    # =====================================================
    # VALIDASI KETERANGAN
    # =====================================================

    def clean_caption(self):

        caption = self.cleaned_data.get("caption", "").strip()

        if caption and len(caption) < 5:
            raise forms.ValidationError(
                "Keterangan foto harus minimal 5 karakter."
            )

        return caption


    # =====================================================
    # VALIDASI TAHUN
    # =====================================================

    def clean_year(self):

        year = self.cleaned_data["year"]

        if year < 2000 or year > 2100:
            raise forms.ValidationError(
                "Tahun dokumentasi harus antara 2000 dan 2100."
            )

        return year
