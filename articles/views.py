from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ArticleForm
from .models import Article


def is_admin(user):
    """Periksa apakah pengguna merupakan staff atau superuser."""
    return user.is_authenticated and (
        user.is_staff or user.is_superuser
    )


@login_required
def article_list(request):
    """
    Dashboard artikel:
    - Admin melihat semua artikel.
    - Pengguna biasa melihat artikelnya sendiri.
    """
    user = request.user

    articles = Article.objects.select_related("category", "author")

    if not is_admin(user):
        articles = articles.filter(author=user)

    keyword = request.GET.get("q", "").strip()
    if keyword:
        articles = articles.filter(
            Q(title__icontains=keyword)
            | Q(summary__icontains=keyword)
            | Q(content__icontains=keyword)
            | Q(category__name__icontains=keyword)
        )

    status = request.GET.get("status", "").strip()
    if status in {
        Article.Status.DRAFT,
        Article.Status.PUBLISHED,
    }:
        articles = articles.filter(status=status)

    paginator = Paginator(articles.order_by("-created_at"), 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "articles/article_list.html",
        {
            "page_obj": page_obj,
            "articles": page_obj,
            "keyword": keyword,
            "query": keyword,
            "selected_status": status,
            "is_admin": is_admin(user),
        },
    )


def article_detail(request, slug):
    """Artikel terbit dapat dibaca umum; draft hanya pemilik atau admin."""
    article = get_object_or_404(
        Article.objects.select_related("category", "author"),
        slug=slug,
    )

    if (
        article.status == Article.Status.DRAFT
        and article.author_id != getattr(request.user, "pk", None)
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
        },
    )


@login_required
def article_create(request):
    admin_user = is_admin(request.user)

    if request.method == "POST":
        form = ArticleForm(
            request.POST,
            request.FILES,
            is_admin_user=admin_user,
        )

        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user

            if not admin_user:
                article.status = Article.Status.DRAFT

            article.save()
            messages.success(request, "Artikel berhasil ditambahkan.")
            return redirect("articles:list")

        messages.error(
            request,
            "Artikel gagal ditambahkan. Periksa kembali formulir.",
        )
    else:
        form = ArticleForm(is_admin_user=admin_user)

    return render(
        request,
        "articles/article_form.html",
        {
            "form": form,
            "page_title": "Tambah Artikel",
            "button_text": "Simpan Artikel",
            "is_admin": admin_user,
        },
    )


@login_required
def article_update(request, slug):
    article = get_object_or_404(
        Article.objects.select_related("author"),
        slug=slug,
    )

    admin_user = is_admin(request.user)

    if article.author_id != request.user.pk and not admin_user:
        raise PermissionDenied(
            "Anda tidak memiliki izin mengedit artikel ini."
        )

    old_status = article.status

    if request.method == "POST":
        form = ArticleForm(
            request.POST,
            request.FILES,
            instance=article,
            is_admin_user=admin_user,
        )

        if form.is_valid():
            updated_article = form.save(commit=False)

            # Pengguna biasa tidak dapat mengubah status artikel.
            if not admin_user:
                updated_article.status = old_status

            updated_article.save()
            messages.success(request, "Artikel berhasil diperbarui.")
            return redirect("articles:list")

        messages.error(
            request,
            "Artikel gagal diperbarui. Periksa kembali formulir.",
        )
    else:
        form = ArticleForm(
            instance=article,
            is_admin_user=admin_user,
        )

    return render(
        request,
        "articles/article_form.html",
        {
            "form": form,
            "article": article,
            "page_title": "Edit Artikel",
            "button_text": "Simpan Perubahan",
            "is_admin": admin_user,
        },
    )


@login_required
def article_delete(request, slug):
    article = get_object_or_404(Article, slug=slug)
    admin_user = is_admin(request.user)

    if article.author_id != request.user.pk and not admin_user:
        raise PermissionDenied(
            "Anda tidak memiliki izin menghapus artikel ini."
        )

    if request.method == "POST":
        title = article.title
        article.delete()

        messages.success(
            request,
            f'Artikel "{title}" berhasil dihapus.',
        )
        return redirect("articles:list")

    return render(
        request,
        "articles/article_confirm_delete.html",
        {
            "article": article,
            "is_admin": admin_user,
        },
    )