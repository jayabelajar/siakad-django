from django.db import models
from accounts.models import Prodi, Dosen, Mahasiswa

class Semester(models.Model):
    tahun_ajaran = models.CharField(max_length=20)  # contoh: 2025/2026
    ganjil = models.BooleanField(default=True)      # True=Ganjil, False=Genap
    aktif = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.tahun_ajaran} - {'Ganjil' if self.ganjil else 'Genap'}"

class MataKuliah(models.Model):
    kode = models.CharField(max_length=20, unique=True)
    nama = models.CharField(max_length=120)
    sks = models.PositiveSmallIntegerField()
    prodi = models.ForeignKey(Prodi, on_delete=models.PROTECT)

    def __str__(self):
        return f"{self.kode} - {self.nama}"

class KelasKuliah(models.Model):
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT)
    matkul = models.ForeignKey(MataKuliah, on_delete=models.PROTECT)
    dosen = models.ForeignKey(Dosen, on_delete=models.PROTECT)
    nama_kelas = models.CharField(max_length=10, default="A")
    kuota = models.PositiveSmallIntegerField(default=40)

    class Meta:
        unique_together = ("semester", "matkul", "nama_kelas")

    def __str__(self):
        return f"{self.semester} | {self.matkul.kode} | Kelas {self.nama_kelas}"

    @property
    def terisi(self):
        # jumlah mahasiswa yang sudah mengambil kelas ini
        return self.krs_items.count()

    @property
    def sisa_kuota(self):
        sisa = self.kuota - self.terisi
        return sisa if sisa > 0 else 0


class KRS(models.Model):
    mahasiswa = models.ForeignKey(Mahasiswa, on_delete=models.CASCADE)
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT)
    dibuat_pada = models.DateTimeField(auto_now_add=True)
    batas_sks = models.PositiveSmallIntegerField(default=24)

    class Meta:
        unique_together = ("mahasiswa", "semester")

    def __str__(self):
        return f"KRS {self.mahasiswa.nim} - {self.semester}"

    @property
    def total_sks(self):
        items = self.items.select_related("kelas__matkul").all()
        return sum(it.kelas.matkul.sks for it in items)


class KRSDItem(models.Model):
    krs = models.ForeignKey(KRS, on_delete=models.CASCADE, related_name="items")
    kelas = models.ForeignKey(KelasKuliah, on_delete=models.PROTECT, related_name="krs_items")
    diambil_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("krs", "kelas")

    def __str__(self):
        return f"{self.krs.mahasiswa.nim} ambil {self.kelas}"

class Nilai(models.Model):
    item = models.OneToOneField(KRSDItem, on_delete=models.CASCADE, related_name="nilai")
    nilai_angka = models.FloatField(null=True, blank=True)   # 0-100
    nilai_huruf = models.CharField(max_length=2, null=True, blank=True)  # A,B,C,D,E
    bobot = models.FloatField(null=True, blank=True)         # 4,3,2,1,0

    def __str__(self):
        return f"Nilai {self.item.krs.mahasiswa.nim} - {self.item.kelas.matkul.kode}"
