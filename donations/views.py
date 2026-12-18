
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404

from .models import Donation
from .forms import DonationForm


def permission_required(permission):
    """
    Membatasi akses berdasarkan permission Django.
    Superuser otomatis mendapatkan seluruh akses.
    """

    def decorator(view_func):

        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            user = request.user

            if not (
                user.is_superuser
                or user.has_perm(permission)
            ):
                raise PermissionDenied(
                    "Anda tidak memiliki izin untuk mengakses halaman ini."
                )

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


@permission_required("donations.view_donation")
def donation_list(request):
    """
    Menampilkan seluruh data donasi.
    Hanya pengguna dengan izin melihat donasi yang dapat mengaksesnya.
    """

    donations = (
        Donation.objects
        .select_related("program", "recorded_by")
        .all()
        .order_by("-donation_date", "-created_at")
    )

    # Pencarian berdasarkan nama donatur atau nama program
    search = request.GET.get("search", "").strip()

    if search:
        donations = donations.filter(
            Q(donor_name__icontains=search) |
            Q(program__name__icontains=search)
        )

    # Menghitung jumlah transaksi
    total_donations = donations.count()

    # Menghitung total nominal donasi
    total_amount = sum(
        donation.amount for donation in donations
    )

    context = {
        "donations": donations,
        "search": search,
        "total_donations": total_donations,
        "total_amount": total_amount,
    }

    return render(
        request,
        "donations/donation_list.html",
        context
    )


@permission_required("donations.add_donation")
def donation_create(request):
    """
    Menambahkan data donasi baru.
    Petugas pencatat diambil otomatis dari akun yang login.
    """

    if request.method == "POST":
        form = DonationForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():
            donation = form.save(commit=False)
            donation.recorded_by = request.user
            donation.save()

            messages.success(
                request,
                "Data donasi berhasil ditambahkan."
            )

            return redirect("donations:list")

        messages.error(
            request,
            "Data donasi belum berhasil disimpan. Periksa kembali formulir."
        )

    else:
        form = DonationForm()

    return render(
        request,
        "donations/donation_form.html",
        {
            "form": form,
            "page_title": "Tambah Data Donasi",
            "button_text": "Simpan Donasi",
        }
    )


@permission_required("donations.change_donation")
def donation_update(request, pk):
    """
    Mengubah data donasi yang sudah tersimpan.
    """

    donation = get_object_or_404(
        Donation,
        pk=pk
    )

    if request.method == "POST":
        form = DonationForm(
            request.POST,
            request.FILES,
            instance=donation
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Data donasi berhasil diperbarui."
            )

            return redirect("donations:list")

        messages.error(
            request,
            "Data donasi belum berhasil diperbarui. Periksa kembali formulir."
        )

    else:
        form = DonationForm(
            instance=donation
        )

    return render(
        request,
        "donations/donation_form.html",
        {
            "form": form,
            "donation": donation,
            "page_title": "Edit Data Donasi",
            "button_text": "Simpan Perubahan",
        }
    )


@permission_required("donations.delete_donation")
def donation_delete(request, pk):
    """
    Menghapus data donasi setelah konfirmasi melalui POST.
    """

    donation = get_object_or_404(
        Donation,
        pk=pk
    )

    if request.method == "POST":
        donation.delete()

        messages.success(
            request,
            "Data donasi berhasil dihapus."
        )

        return redirect("donations:list")

    return render(
        request,
        "donations/donation_confirm_delete.html",
        {
            "donation": donation,
        }
    )
