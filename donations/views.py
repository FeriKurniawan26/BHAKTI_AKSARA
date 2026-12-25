from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from django.shortcuts import render, redirect, get_object_or_404

from .models import Donation
from .forms import DonationForm, DonationFilterForm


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
    Menampilkan daftar donasi dengan pencarian,
    filter, pagination, dan ringkasan transaksi.
    """

    donations = (
        Donation.objects
        .select_related("program", "recorded_by")
        .all()
        .order_by("-donation_date", "-created_at")
    )

    filter_form = DonationFilterForm(request.GET or None)

    # Terapkan filter hanya jika seluruh input valid.
    if filter_form.is_bound:

        if filter_form.is_valid():

            filters = filter_form.cleaned_data

            search = filters.get("search")

            if search:
                donations = donations.filter(
                    Q(donor_name__icontains=search)
                    | Q(program__name__icontains=search)
                )

            method = filters.get("method")

            if method:
                donations = donations.filter(method=method)

            status = filters.get("status")

            if status:
                donations = donations.filter(status=status)

            program = filters.get("program")

            if program:
                donations = donations.filter(program=program)

            date_from = filters.get("date_from")

            if date_from:
                donations = donations.filter(
                    donation_date__gte=date_from
                )

            date_to = filters.get("date_to")

            if date_to:
                donations = donations.filter(
                    donation_date__lte=date_to
                )

        else:
            messages.warning(
                request,
                "Filter tidak valid. Periksa kembali pilihan filter Anda."
            )

    # Ringkasan dihitung langsung menggunakan database.
    # Ringkasan mengikuti hasil pencarian dan filter.
    summary = donations.aggregate(
        total_donations=Count("pk"),
        total_amount=Sum("amount"),
        verified_donations=Count(
            "pk",
            filter=Q(status="verified")
        ),
        received_donations=Count(
            "pk",
            filter=Q(status="received")
        ),
    )

    # Pagination: 10 transaksi per halaman.
    paginator = Paginator(donations, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    # Mempertahankan filter saat pengguna pindah halaman.
    query_params = request.GET.copy()
    query_params.pop("page", None)

    context = {
        "donations": page_obj.object_list,
        "page_obj": page_obj,
        "filter_form": filter_form,
        "search": filter_form["search"].value() or "",
        "querystring": query_params.urlencode(),

        "total_donations": summary["total_donations"],
        "total_amount": summary["total_amount"] or 0,
        "verified_donations": summary["verified_donations"],
        "received_donations": summary["received_donations"],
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
    Petugas pencatat diambil otomatis dari akun login.
    Status awal selalu Diterima.
    """

    if request.method == "POST":

        form = DonationForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            donation = form.save(commit=False)

            donation.recorded_by = request.user

            # Status awal menggunakan default model: received.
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
    Pengubahan status memerlukan izin verifikasi khusus.
    """

    donation = get_object_or_404(
        Donation.objects.select_related("program"),
        pk=pk
    )

    can_verify = (
        request.user.is_superuser
        or request.user.has_perm("donations.verify_donation")
    )

    if request.method == "POST":

        form = DonationForm(
            request.POST,
            request.FILES,
            instance=donation,
            allow_status=can_verify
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
            instance=donation,
            allow_status=can_verify
        )

    return render(
        request,
        "donations/donation_form.html",
        {
            "form": form,
            "donation": donation,
            "page_title": "Edit Data Donasi",
            "button_text": "Simpan Perubahan",
            "can_verify": can_verify,
        }
    )


@permission_required("donations.delete_donation")
def donation_delete(request, pk):
    """
    Menghapus data donasi setelah konfirmasi melalui POST.
    """

    donation = get_object_or_404(
        Donation.objects.select_related("program"),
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