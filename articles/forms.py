from django import forms

from .models import Article


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = [
            "title",
            "summary",
            "category",
            "content",
            "image",
            "status",
        ]

        labels = {
            "title": "Judul Artikel",
            "summary": "Ringkasan Artikel",
            "category": "Kategori Artikel",
            "content": "Isi Artikel",
            "image": "Gambar Sampul",
            "status": "Status Artikel",
        }

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Masukkan judul artikel",
                }
            ),
            "summary": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Ringkasan singkat (opsional)",
                }
            ),
            "category": forms.Select(
                attrs={"class": "form-select"}
            ),
            "content": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "placeholder": "Tuliskan isi artikel di sini...",
                    "rows": 10,
                }
            ),
            "image": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                    "accept": "image/*",
                }
            ),
            "status": forms.Select(
                attrs={"class": "form-select"}
            ),
        }

    def __init__(self, *args, **kwargs):
        self.is_admin_user = kwargs.pop("is_admin_user", False)
        super().__init__(*args, **kwargs)

        if not self.is_admin_user:
            self.fields.pop("status")

        self.fields["category"].queryset = (
            self.fields["category"].queryset.order_by("name")
        )

        self.fields["title"].required = True
        self.fields["summary"].required = False
        self.fields["category"].required = True
        self.fields["content"].required = True
        self.fields["image"].required = False

    def clean_title(self):
        title = self.cleaned_data["title"].strip()

        if len(title) < 5:
            raise forms.ValidationError(
                "Judul artikel minimal 5 karakter."
            )

        return title

    def clean_content(self):
        content = self.cleaned_data["content"].strip()

        if len(content) < 20:
            raise forms.ValidationError(
                "Isi artikel minimal 20 karakter."
            )

        return content

    def clean_status(self):
        status = self.cleaned_data.get("status", Article.Status.DRAFT)

        if not self.is_admin_user:
            return Article.Status.DRAFT

        return status