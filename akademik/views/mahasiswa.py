from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Prefetch
from django.template.loader import render_to_string
from django.http import HttpResponse
from io import BytesIO

from akademik.models import KRS, KRSDItem, KelasKuliah, Nilai, Semester
from .common import (
    get_semester_aktif,
    get_mahasiswa,
    require_role,
)


@require_role("mahasiswa")
def dashboard_mahasiswa(request):
    mhs = get_mahasiswa(request)
    semester = get_semester_aktif()
    if not semester:
        return render(request, "shared/info.html", {"msg": "Belum ada semester aktif."})

    krs = (
        KRS.objects
        .filter(mahasiswa=mhs, semester=semester)
        .prefetch_related(Prefetch(
            "items",
            queryset=KRSDItem.objects.select_related("kelas__matkul", "kelas__dosen__user", "nilai"),
            to_attr="prefetched_items",
        ))
        .first()
    )

    items = list(getattr(krs, "prefetched_items", [])) if krs else []

    batas_sks = krs.batas_sks if krs else 24
    jumlah_matkul_diambil = len(items)
    total_sks = sum(it.kelas.matkul.sks for it in items)

    total_items = jumlah_matkul_diambil
    total_sudah_dinilai = 0
    total_bobot_sks = 0.0

    for it in items:
        n = getattr(it, "nilai", None)
        if n and n.bobot is not None:
            total_sudah_dinilai += 1
            sks = it.kelas.matkul.sks
            total_bobot_sks += (n.bobot * sks)

    ips = total_bobot_sks / total_sks if total_sks > 0 else 0.0
    persen_sudah_dinilai = (total_sudah_dinilai / total_items * 100) if total_items > 0 else 0.0

    # IPK akumulatif
    all_items = (
        KRSDItem.objects
        .filter(krs__mahasiswa=mhs)
        .select_related("kelas__matkul", "nilai")
    )

    total_sks_all = 0
    total_bobot_sks_all = 0.0
    for it in all_items:
        n = getattr(it, "nilai", None)
        if n and n.bobot is not None:
            sks = it.kelas.matkul.sks
            total_sks_all += sks
            total_bobot_sks_all += (n.bobot * sks)

    ipk = (total_bobot_sks_all / total_sks_all) if total_sks_all > 0 else 0.0

    matkul_semester_ini = []
    for it in items[:5]:
        n = getattr(it, "nilai", None)

        nilai_display = "-"
        if n:
            if n.nilai_huruf:
                nilai_display = f"{n.nilai_huruf} ({n.nilai_angka})" if n.nilai_angka is not None else n.nilai_huruf
            elif n.nilai_angka is not None:
                nilai_display = n.nilai_angka

        matkul_semester_ini.append({
            "kode": it.kelas.matkul.kode,
            "nama": it.kelas.matkul.nama,
            "sks": it.kelas.matkul.sks,
            "kelas": it.kelas.nama_kelas,
            "dosen": it.kelas.dosen.user.get_full_name() or it.kelas.dosen.user.username,
            "nilai": nilai_display,
        })

    return render(request, "mahasiswa/dashboard.html", {
        "mahasiswa": mhs,
        "semester": semester,
        "batas_sks": batas_sks,
        "total_sks": total_sks,
        "jumlah_matkul_diambil": jumlah_matkul_diambil,
        "total_items": total_items,
        "total_sudah_dinilai": total_sudah_dinilai,
        "persen_sudah_dinilai": round(persen_sudah_dinilai, 2),
        "ips": round(ips, 2),
        "ipk": round(ipk, 2),
        "matkul_semester_ini": matkul_semester_ini,
    })


@require_role("mahasiswa")
def krs_saya(request):
    semester = get_semester_aktif()
    if not semester:
        return render(request, "shared/info.html", {"msg": "Belum ada semester aktif."})

    mhs = get_mahasiswa(request)

    kelas_list = (
        KelasKuliah.objects
        .filter(semester=semester, matkul__prodi=mhs.prodi)
        .select_related("matkul", "dosen__user")
        .order_by("matkul__kode", "nama_kelas")
    )

    krs, _ = KRS.objects.get_or_create(mahasiswa=mhs, semester=semester)

    error = None

    if request.method == "POST":
        kelas_id = request.POST.get("kelas_id")
        kelas = get_object_or_404(KelasKuliah, id=kelas_id, semester=semester)

        if KRSDItem.objects.filter(krs=krs, kelas=kelas).exists():
            return redirect("krs_saya")

        terisi = KRSDItem.objects.filter(kelas=kelas).count()
        if terisi >= kelas.kuota:
            error = "Kuota kelas penuh."

        if not error:
            sks_baru = krs.total_sks + kelas.matkul.sks
            if sks_baru > krs.batas_sks:
                error = f"SKS melebihi batas. Total jadi {sks_baru} SKS, batas {krs.batas_sks} SKS."

        if not error:
            KRSDItem.objects.create(krs=krs, kelas=kelas)
            return redirect("krs_saya")

    items = (
        krs.items.select_related("kelas__matkul", "kelas__dosen__user")
        .all()
        .order_by("kelas__matkul__kode")
    )

    return render(request, "mahasiswa/krs.html", {
        "semester": semester,
        "mahasiswa": mhs,
        "krs": krs,
        "items": items,
        "kelas_list": kelas_list,
        "error": error,
    })


@require_role("mahasiswa")
def krs_hapus_item(request, item_id):
    mhs = get_mahasiswa(request)
    item = get_object_or_404(KRSDItem, id=item_id, krs__mahasiswa=mhs)
    item.delete()
    return redirect("krs_saya")


@require_role("mahasiswa")
def khs_saya(request):
    mhs = get_mahasiswa(request)

    semesters = Semester.objects.all().order_by("-id")

    semester = None
    semester_id = request.GET.get("semester_id")
    if semester_id:
        semester = Semester.objects.filter(id=semester_id).first()

    if not semester:
        semester = get_semester_aktif()
    if not semester:
        return render(request, "shared/info.html", {"msg": "Belum ada semester aktif."})

    krs = KRS.objects.filter(mahasiswa=mhs, semester=semester).first()
    items = []
    ips = 0.0

    if krs:
        items = krs.items.select_related("kelas__matkul", "nilai").all()

        total_sks = 0
        total_bobot_sks = 0.0

        for it in items:
            sks = it.kelas.matkul.sks
            total_sks += sks

            n = getattr(it, "nilai", None)
            if n and n.bobot is not None:
                total_bobot_sks += (n.bobot * sks)

        if total_sks > 0:
            ips = total_bobot_sks / total_sks

    all_items = (
        KRSDItem.objects
        .filter(krs__mahasiswa=mhs)
        .select_related("kelas__matkul", "nilai")
    )

    total_sks_all = 0
    total_bobot_sks_all = 0.0

    for it in all_items:
        n = getattr(it, "nilai", None)
        if n and n.bobot is not None:
            sks = it.kelas.matkul.sks
            total_sks_all += sks
            total_bobot_sks_all += (n.bobot * sks)

    ipk = (total_bobot_sks_all / total_sks_all) if total_sks_all > 0 else 0.0

    return render(request, "mahasiswa/khs.html", {
        "semester": semester,
        "semesters": semesters,
        "mahasiswa": mhs,
        "krs": krs,
        "items": items,
        "ips": round(ips, 2),
        "ipk": round(ipk, 2),
    })


@require_role("mahasiswa")
def khs_print(request):
    mhs = get_mahasiswa(request)

    semester = None
    semester_id = request.GET.get("semester_id")
    if semester_id:
        semester = Semester.objects.filter(id=semester_id).first()
    if not semester:
        semester = get_semester_aktif()
    if not semester:
        return HttpResponse("Belum ada semester aktif.", status=400)

    krs = KRS.objects.filter(mahasiswa=mhs, semester=semester).first()
    items = krs.items.select_related("kelas__matkul", "nilai").all() if krs else []

    # hitung IPS/IPK sederhana untuk tampil di PDF
    total_sks = 0
    total_bobot_sks = 0.0
    for it in items:
        sks = it.kelas.matkul.sks
        total_sks += sks
        n = getattr(it, "nilai", None)
        if n and n.bobot is not None:
            total_bobot_sks += (n.bobot * sks)
    ips = total_bobot_sks / total_sks if total_sks > 0 else 0.0

    all_items = (
        KRSDItem.objects
        .filter(krs__mahasiswa=mhs)
        .select_related("kelas__matkul", "nilai")
    )
    total_sks_all = 0
    total_bobot_sks_all = 0.0
    for it in all_items:
        n = getattr(it, "nilai", None)
        if n and n.bobot is not None:
            sks = it.kelas.matkul.sks
            total_sks_all += sks
            total_bobot_sks_all += (n.bobot * sks)
    ipk = (total_bobot_sks_all / total_sks_all) if total_sks_all > 0 else 0.0

    html = render_to_string("mahasiswa/khs_print.html", {
        "mahasiswa": mhs,
        "semester": semester,
        "items": items,
        "ips": round(ips, 2),
        "ipk": round(ipk, 2),
    })

    try:
        from xhtml2pdf import pisa
    except Exception as exc:
        return HttpResponse(f"xhtml2pdf belum terpasang ({exc}).", status=500)

    pdf_buffer = BytesIO()
    pisa_status = pisa.CreatePDF(html, dest=pdf_buffer, encoding="utf-8")
    if pisa_status.err:
        return HttpResponse("Gagal membuat PDF KHS.", status=500)

    resp = HttpResponse(pdf_buffer.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename=\"khs-{mhs.nim}-{semester}.pdf\"'
    return resp
