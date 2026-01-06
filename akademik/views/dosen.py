from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Prefetch

from akademik.models import KRSDItem, KelasKuliah, Nilai
from .common import (
    get_semester_aktif,
    get_dosen,
    require_role,
    konversi_nilai,
)


@require_role("dosen")
def dashboard_dosen(request):
    dosen = get_dosen(request)
    semester = get_semester_aktif()
    if not semester:
        return render(request, "shared/info.html", {"msg": "Belum ada semester aktif."})

    kelas_qs = (
        KelasKuliah.objects
        .filter(semester=semester, dosen=dosen)
        .select_related("matkul")
        .prefetch_related(Prefetch(
            "krs_items",
            queryset=KRSDItem.objects.select_related("nilai"),
            to_attr="prefetched_items",
        ))
    )

    kelas_all = list(kelas_qs.order_by("-id"))
    total_kelas_diampu = len(kelas_all)

    total_mahasiswa = (
        KRSDItem.objects
        .filter(kelas__in=kelas_qs)
        .values_list("krs__mahasiswa_id", flat=True)
        .distinct()
        .count()
    )

    total_kelas_belum_dinilai = 0
    kelas_terbaru = []

    for kelas in kelas_all:
        items = getattr(kelas, "prefetched_items", [])

        terisi = len(items)
        nilai_terisi = 0
        for it in items:
            n = getattr(it, "nilai", None)
            if n:
                nilai_terisi += 1

        if terisi > 0 and nilai_terisi < terisi:
            total_kelas_belum_dinilai += 1

        persen_nilai_terisi = round((nilai_terisi / terisi * 100), 2) if terisi else 0.0

        if len(kelas_terbaru) < 5:
            kelas_terbaru.append({
                "id": kelas.id,
                "kode": kelas.matkul.kode,
                "nama_matkul": kelas.matkul.nama,
                "nama_kelas": kelas.nama_kelas,
                "kuota": kelas.kuota,
                "terisi": terisi,
                "persen_nilai_terisi": persen_nilai_terisi,
            })

    return render(request, "dosen/dashboard.html", {
        "dosen": dosen,
        "semester": semester,
        "total_kelas_diampu": total_kelas_diampu,
        "total_mahasiswa": total_mahasiswa,
        "total_kelas_belum_dinilai": total_kelas_belum_dinilai,
        "kelas_terbaru": kelas_terbaru,
    })


@require_role("dosen")
def dosen_kelas_saya(request):
    semester = get_semester_aktif()
    if not semester:
        return render(request, "shared/info.html", {"msg": "Belum ada semester aktif."})

    dosen = get_dosen(request)
    kelas_list = (
        KelasKuliah.objects
        .filter(semester=semester, dosen=dosen)
        .select_related("matkul")
        .order_by("matkul__kode", "nama_kelas")
    )
    return render(request, "dosen/kelas_list.html", {
        "semester": semester,
        "dosen": dosen,
        "kelas_list": kelas_list
    })


@require_role("dosen")
def dosen_input_nilai(request, kelas_id):
    dosen = get_dosen(request)
    kelas = get_object_or_404(KelasKuliah, id=kelas_id, dosen=dosen)

    items = (
        KRSDItem.objects
        .filter(kelas=kelas)
        .select_related("krs__mahasiswa__user", "kelas__matkul", "nilai")
        .order_by("krs__mahasiswa__nim")
    )

    if request.method == "POST":
        for it in items:
            key = f"nilai_{it.id}"
            val = request.POST.get(key, "").strip()
            if val == "":
                continue

            try:
                angka = float(val)
            except ValueError:
                continue

            angka = max(0, min(100, angka))
            huruf, bobot = konversi_nilai(angka)

            obj, _ = Nilai.objects.get_or_create(item=it)
            obj.nilai_angka = angka
            obj.nilai_huruf = huruf
            obj.bobot = bobot
            obj.save()

        return redirect("dosen_input_nilai", kelas_id=kelas.id)

    return render(request, "dosen/nilai_form.html", {
        "dosen": dosen,
        "kelas": kelas,
        "items": items,
    })
