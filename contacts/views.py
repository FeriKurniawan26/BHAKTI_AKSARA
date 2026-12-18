
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import ContactMessage
from .forms import ContactForm


# ==========================================================
# DEKORATOR KHUSUS ADMIN
# ==========================================================

def admin_required(view_func):
    """
    Membatasi halaman pengelolaan pesan hanya untuk Admin.
    Pengguna biasa tidak dapat mengakses halaman ini.
    """

    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not (
            request.user.is_staff
            or request.user.is_superuser
        ):
            raise PermissionDenied(
                "Anda tidak memiliki izin untuk mengakses halaman ini."
            )

        return view_func(request, *args, **kwargs)

    return wrapper


# ==========================================================
# FORMULIR KONTAK PUBLIK
# ==========================================================

def contact_create(request):
    """
    Menampilkan formulir kontak dan menyimpan pesan pengunjung.
    Pengunjung tidak perlu login.
    """

    if request.method == "POST":
        form = ContactForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Pesan Anda berhasil dikirim. Terima kasih telah menghubungi kami."
            )

            return redirect("contacts:create")

        messages.error(
            request,
            "Pesan belum berhasil dikirim. Silakan periksa kembali formulir."
        )

    else:
        form = ContactForm()

    return render(
        request,
        "contacts/contact_form.html",
        {
            "form": form,
        }
    )


# ==========================================================
# DAFTAR PESAN MASUK (ADMIN)
# ==========================================================

@admin_required
def contact_list(request):
    """
    Menampilkan seluruh pesan yang masuk.
    Hanya Admin yang dapat mengaksesnya.
    """

    contact_messages = ContactMessage.objects.all().order_by(
        "-created_at"
    )

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        contact_messages = contact_messages.filter(
            Q(name__icontains=search)
            | Q(email__icontains=search)
            | Q(subject__icontains=search)
        )

    if status == "unread":
        contact_messages = contact_messages.filter(
            is_read=False
        )

    elif status == "read":
        contact_messages = contact_messages.filter(
            is_read=True
        )

    context = {
        "contact_messages": contact_messages,
        "search": search,
        "selected_status": status,
        "total_messages": ContactMessage.objects.count(),
        "unread_messages": ContactMessage.objects.filter(
            is_read=False
        ).count(),
    }

    return render(
        request,
        "contacts/contact_list.html",
        context
    )


# ==========================================================
# DETAIL PESAN (ADMIN)
# ==========================================================

@admin_required
def contact_detail(request, pk):
    """
    Menampilkan detail pesan dan otomatis menandai pesan
    sebagai sudah dibaca.
    """

    contact_message = get_object_or_404(
        ContactMessage,
        pk=pk
    )

    if not contact_message.is_read:
        contact_message.is_read = True

        contact_message.save(
            update_fields=["is_read"]
        )

    return render(
        request,
        "contacts/contact_detail.html",
        {
            "contact_message": contact_message,
        }
    )


# ==========================================================
# UBAH STATUS PESAN (ADMIN)
# ==========================================================

@admin_required
@require_POST
def contact_toggle_read(request, pk):
    """
    Mengubah status pesan antara sudah dibaca dan belum dibaca.
    """

    contact_message = get_object_or_404(
        ContactMessage,
        pk=pk
    )

    contact_message.is_read = not contact_message.is_read

    contact_message.save(
        update_fields=["is_read"]
    )

    if contact_message.is_read:
        messages.success(
            request,
            "Pesan berhasil ditandai sudah dibaca."
        )

    else:
        messages.success(
            request,
            "Pesan berhasil ditandai belum dibaca."
        )

    return redirect("contacts:list")


# ==========================================================
# HAPUS PESAN DENGAN KONFIRMASI (ADMIN)
# ==========================================================

@admin_required
def contact_delete(request, pk):
    """
    GET  : Menampilkan halaman konfirmasi penghapusan.
    POST : Menghapus pesan setelah Admin mengonfirmasi.
    """

    contact_message = get_object_or_404(
        ContactMessage,
        pk=pk
    )

    if request.method == "POST":

        contact_message.delete()

        messages.success(
            request,
            "Pesan berhasil dihapus."
        )

        return redirect("contacts:list")

    return render(
        request,
        "contacts/contact_confirm_delete.html",
        {
            "contact_message": contact_message,
        }
    )
