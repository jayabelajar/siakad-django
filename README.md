# Sistem Informasi Akademik (SIAKAD)

Aplikasi Sistem Informasi Akademik berbasis Django dengan multi-role pengguna: Admin, Dosen, dan Mahasiswa. 
Digunakan untuk mengelola proses akademik seperti KRS, input nilai, serta KHS dengan perhitungan IPS dan IPK.

## Fitur
- Admin: kelola data prodi, dosen, mahasiswa, mata kuliah, kelas, dan semester
- Mahasiswa: dashboard, pengisian KRS, melihat KHS, IPS dan IPK
- Dosen: dashboard, melihat kelas yang diampu, input nilai mahasiswa

## Teknologi
- Python
- Django
- SQLite
- HTML (Django Template)

## Cara Menjalankan
pip install django
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver

Akses:
- Admin: http://127.0.0.1:8000/admin
- Mahasiswa: http://127.0.0.1:8000/mhs
- Dosen: http://127.0.0.1:8000/dosen

## Dummy Data (Opsional)
python manage.py seed

## Catatan
Project ini masih dapat dikembangkan lebih lanjut sesuai kebutuhan akademik:3