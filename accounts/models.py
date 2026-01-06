from django.db import models
from django.contrib.auth.models import User

class Prodi(models.Model):
    nama = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nama

class Dosen(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    nidn = models.CharField(max_length=30, unique=True)
    prodi = models.ForeignKey(Prodi, on_delete=models.PROTECT)

    def __str__(self):
        return f"{self.nidn} - {self.user.get_full_name() or self.user.username}"

class Mahasiswa(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    nim = models.CharField(max_length=30, unique=True)
    prodi = models.ForeignKey(Prodi, on_delete=models.PROTECT)
    angkatan = models.IntegerField()

    def __str__(self):
        return f"{self.nim} - {self.user.get_full_name() or self.user.username}"
