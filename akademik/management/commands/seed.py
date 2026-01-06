import random

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Prodi, Dosen, Mahasiswa
from akademik.models import (
    Semester,
    MataKuliah,
    KelasKuliah,
    KRS,
    KRSDItem,
    Nilai,
)


def konversi_nilai(angka: float):
    if angka >= 85:
        return "A", 4.0
    if angka >= 75:
        return "B", 3.0
    if angka >= 65:
        return "C", 2.0
    if angka >= 50:
        return "D", 1.0
    return "E", 0.0


class Command(BaseCommand):
    help = "Seed dummy data untuk demo SIAKAD (dashboard mhs/dosen, KRS, nilai, KHS)"

    @transaction.atomic
    def handle(self, *args, **options):
        prodi, _ = Prodi.objects.get_or_create(nama="Teknik Informatika")

        semester, _ = Semester.objects.get_or_create(
            tahun_ajaran="2025/2026",
            ganjil=True,
            defaults={"aktif": True},
        )
        if not semester.aktif:
            semester.aktif = True
            semester.save(update_fields=["aktif"])

        # Dosen
        dosen_objs = []
        for idx in range(1, 4):
            username = f"dosen{idx}"
            nidn = f"{idx:03d}"
            user, _ = User.objects.get_or_create(username=username, defaults={"first_name": f"Dosen {idx}"})
            user.set_password("dosen123")
            user.save()
            dosen, _ = Dosen.objects.get_or_create(user=user, defaults={"nidn": nidn, "prodi": prodi})
            dosen_objs.append(dosen)

        # Mahasiswa
        mhs_objs = []
        for idx in range(1, 11):
            username = f"mhs{idx}"
            nim = f"2025{idx:03d}"
            user, _ = User.objects.get_or_create(username=username, defaults={"first_name": f"Mahasiswa {idx}"})
            user.set_password("mhs123")
            user.save()
            mhs, _ = Mahasiswa.objects.get_or_create(
                user=user,
                defaults={"nim": nim, "prodi": prodi, "angkatan": 2025},
            )
            mhs_objs.append(mhs)

        # Mata Kuliah
        matkul_specs = [
            ("IF101", "Algoritma & Pemrograman", 3),
            ("IF102", "Basis Data", 3),
            ("IF103", "Pemrograman Web", 3),
            ("IF104", "Struktur Data", 3),
            ("IF105", "Sistem Operasi", 3),
            ("IF106", "Rekayasa Perangkat Lunak", 3),
        ]
        matkul_objs = []
        for kode, nama, sks in matkul_specs:
            mk, _ = MataKuliah.objects.get_or_create(
                kode=kode,
                defaults={"nama": nama, "sks": sks, "prodi": prodi},
            )
            matkul_objs.append(mk)

        # KelasKuliah (satu kelas per matkul)
        kelas_objs = []
        for idx, mk in enumerate(matkul_objs):
            dosen = dosen_objs[idx % len(dosen_objs)]
            kelas, _ = KelasKuliah.objects.get_or_create(
                semester=semester,
                matkul=mk,
                nama_kelas="A",
                defaults={
                    "dosen": dosen,
                    "kuota": 5,
                },
            )
            # jika get_or_create menemukan kelas lama, pastikan dosen/kuota sesuai kebutuhan demo
            if kelas.dosen != dosen or kelas.kuota != 5:
                kelas.dosen = dosen
                kelas.kuota = 5
                kelas.save(update_fields=["dosen", "kuota"])
            kelas_objs.append(kelas)

        # KRS per mahasiswa
        krs_objs = []
        for mhs in mhs_objs:
            krs, _ = KRS.objects.get_or_create(mahasiswa=mhs, semester=semester, defaults={"batas_sks": 24})
            krs_objs.append(krs)

        # Hitung slot tersisa per kelas
        slots = {kelas.id: max(kelas.kuota - kelas.krs_items.count(), 0) for kelas in kelas_objs}

        # Tambah KRSDItem (acak 4-5 kelas, hormati kuota)
        item_objs = []
        for krs in krs_objs:
            available_kelas = [k for k in kelas_objs if slots.get(k.id, 0) > 0]
            if not available_kelas:
                continue

            target = random.randint(4, 5)
            sample_size = min(target, len(available_kelas))
            chosen = random.sample(available_kelas, sample_size)

            for kelas in chosen:
                if slots.get(kelas.id, 0) <= 0:
                    continue
                item, created = KRSDItem.objects.get_or_create(krs=krs, kelas=kelas)
                if created:
                    slots[kelas.id] = slots.get(kelas.id, 0) - 1
                    item_objs.append(item)

        # Isi nilai untuk ~70% item
        nilai_count_target = int(len(item_objs) * 0.7)
        nilai_targets = random.sample(item_objs, nilai_count_target) if nilai_count_target > 0 else []

        nilai_objs = []
        for it in nilai_targets:
            angka = random.randint(60, 95)
            huruf, bobot = konversi_nilai(angka)
            nilai, _ = Nilai.objects.get_or_create(item=it, defaults={"nilai_angka": angka, "nilai_huruf": huruf, "bobot": bobot})
            # jika sudah ada, pastikan isi sesuai angka baru untuk variasi
            nilai.nilai_angka = angka
            nilai.nilai_huruf = huruf
            nilai.bobot = bobot
            nilai.save()
            nilai_objs.append(nilai)

        # Ringkasan
        self.stdout.write(self.style.SUCCESS("Seeding selesai."))
        self.stdout.write(f"Dosen       : {Dosen.objects.count()}")
        self.stdout.write(f"Mahasiswa   : {Mahasiswa.objects.count()}")
        self.stdout.write(f"Mata Kuliah : {MataKuliah.objects.count()}")
        self.stdout.write(f"Kelas       : {KelasKuliah.objects.count()}")
        self.stdout.write(f"KRS         : {KRS.objects.count()}")
        self.stdout.write(f"KRSDItem    : {KRSDItem.objects.count()}")
        self.stdout.write(f"Nilai       : {Nilai.objects.count()}")
