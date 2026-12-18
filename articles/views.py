
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.db.models import Q

from .models import Article
from .forms import ArticleForm


def is_admin(user):
    """
    Memeriksa hak akses Admin.
    """
    return user.is_authenticated and (
        user.is_staff or user.is_superuser
    )


def article_list(request):
    """
    Daftar artikel untuk pengelolaan melalui Dashboard.

    Admin:
    - Dapat melihat seluruh artikel.

    Pengguna biasa:
    - Hanya dapat melihat artikel miliknya.
    """

    if not request.user.is_authenticated:
        return redirect("accounts:login")

    user = request.user

    if is_admin(user):
        articles = Article.objects.select_related(
            "category",
            "author"
        ).all()
    else:
        articles = Article.objects.select_related(
            "category",
            "author"
        ).filter(author=user)

    # Pencarian artikel
    keyword = request.GET.get("q", "").strip()

    if keyword:
        articles = articles.filter(
            Q(title__icontains=keyword)
            | Q(content__icontains=keyword)
            | Q(category__name__icontains=keyword)
        )

    # Filter status artikel
    status = request.GET.get("status", "").strip()

    if status in ["draft", "published"]:
        articles = articles.filter(status=status)

    # Pagination
    paginator = Paginator(articles.order_by("-created_at"), 10)

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "keyword": keyword,
        "selected_status": status,
        "is_admin": is_admin(user),
    }

    return render(
        request,
        "articles/article_list.html",
        context
    )


def article_detail(request, slug):
    """
    Detail artikel.

    Artikel Published:
    - Bisa dibaca semua pengunjung.

    Artikel Draft:
    - Hanya bisa dibaca pemilik atau Admin.
    """

    article = get_object_or_404(
        Article.objects.select_related(
            "category",
            "author"
        ),
        slug=slug
    )

    if article.status == "draft":

        if not request.user.is_authenticated:
            return redirect(
                f"/accounts/login/?next={request.path}"
            )

        if (
            article.author != request.user
            and not is_admin(request.user)
        ):
            raise PermissionDenied(
                "Anda tidak memiliki izin melihat artikel ini."
            )

    return render(
        request,
        "articles/article_detail.html",
        {
            "article": article,
            "is_admin": is_admin(request.user),
        }
    )


@login_required
def article_create(request):
    """
    Membuat artikel baru.

    Pengguna biasa:
    - Artikel otomatis berstatus Draft.

    Admin:
    - Dapat memilih Draft atau Published.
    """

    if request.method == "POST":

        form = ArticleForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            article = form.save(commit=False)
            article.author = request.user

            # Pengguna biasa tidak boleh menerbitkan artikel.
            if not is_admin(request.user):
                article.status = "draft"

            article.save()

            messages.success(
                request,
                "Artikel berhasil ditambahkan."
            )

            return redirect("articles:list")

        messages.error(
            request,
            "Artikel gagal ditambahkan. Periksa kembali formulir."
        )

    else:
        form = ArticleForm()

    context = {
        "form": form,
        "page_title": "Tambah Artikel",
        "button_text": "Simpan Artikel",
        "is_admin": is_admin(request.user),
    }

    return render(
        request,
        "articles/article_form.html",
        context
    )


@login_required
def article_update(request, slug):
    """
    Memperbarui artikel.

    Admin:
    - Dapat mengedit seluruh artikel.

    Pengguna biasa:
    - Hanya dapat mengedit artikel miliknya.
    - Tidak dapat mengubah status menjadi Published.
    """

    article = get_object_or_404(
        Article.objects.select_related("author"),
        slug=slug
    )

    if (
        article.author != request.user
        and not is_admin(request.user)
    ):
        raise PermissionDenied(
            "Anda tidak memiliki izin mengedit artikel ini."
        )

    old_status = article.status

    if request.method == "POST":

        form = ArticleForm(
            request.POST,
            request.FILES,
            instance=article
        )

        if form.is_valid():

            updated_article = form.save(commit=False)

            # Pertahankan status Draft bagi pengguna biasa.
            if not is_admin(request.user):
                updated_article.status = old_status

            updated_article.save()

            messages.success(
                request,
                "Artikel berhasil diperbarui."
            )

            return redirect("articles:list")

        messages.error(
            request,
            "Artikel gagal diperbarui. Periksa kembali formulir."
        )

    else:
        form = ArticleForm(instance=article)

    context = {
        "form": form,
        "article": article,
        "page_title": "Edit Artikel",
        "button_text": "Simpan Perubahan",
        "is_admin": is_admin(request.user),
    }

    return render(
        request,
        "articles/article_form.html",
        context
    )


@login_required
def article_delete(request, slug):
    """
    Menghapus artikel.

    Admin:
    - Dapat menghapus seluruh artikel.

    Pengguna biasa:
    - Hanya dapat menghapus artikel miliknya.
    """

    article = get_object_or_404(
        Article,
        slug=slug
    )

    if (
        article.author != request.user
        and not is_admin(request.user)
    ):
        raise PermissionDenied(
            "Anda tidak memiliki izin menghapus artikel ini."
        )

    if request.method == "POST":

        title = article.title

        article.delete()

        messages.success(
            request,
            f'Artikel "{title}" berhasil dihapus.'
        )

        return redirect("articles:list")

    return render(
        request,
        "articles/article_confirm_delete.html",
        {
            "article": article,
            "is_admin": is_admin(request.user),
        }
    )
