from django.contrib import admin
from .models import Semester, MataKuliah, KelasKuliah, KRS, KRSDItem, Nilai

admin.site.register(Semester)
admin.site.register(MataKuliah)
admin.site.register(KelasKuliah)
admin.site.register(KRS)
admin.site.register(KRSDItem)
admin.site.register(Nilai)
