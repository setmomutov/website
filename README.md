# Oliy Ta'lim Muassasasi Fakulteti Veb-Portali

Python (Django 6.1), Tailwind CSS v4, HTMX, Alpine.js hamda PostgreSQL/SQLite asosida qurilgan to'liq dinamik (Full-Stack) fakultet veb-portali.

## Asosiy imkoniyatlar

- **Yagona dizayn tizimi:** `#0F2942` (to'q ko'k), `#FFFFFF` (oq), `#F8FAFC` (och kulrang fon) va `#D97706` (oltin/sariq aksent) ranglar palitrasi, to'liq mobil moslashuvchan interfeys.
- **Top-bar, Navbar va Footer:** Bosh universitet havolasi, **HEMIS tizimi** tugmasi, **UZ / RU / EN** til almashtirgichi, 8 ta asosiy bo'lim (`/`, `/about`, `/departments`, `/programs`, `/students`, `/science`, `/news`, `/contact`), dekanat telefoni va rasmiy Telegram kanal tugmasi.
- **Barcha kontent bazadan o'qiladi:** Sahifalarda qotirilgan (hardcoded) matnlar yo'q — statistika, rahbariyat, kafedralar, o'qituvchilar, ta'lim yo'nalishlari, talabalar hayoti, ilmiy faoliyat va yangiliklar to'liq ma'lumotlar bazasidan boshqariladi.
- **Qulay Admin Panel (Django Unfold):** Kod yozmasdan yangilik, professor-o'qituvchi, rasm va PDF hujjatlarni (dars jadvali, sillabus, o'quv rejasi, nizom) yuklash va tahrirlash imkoniyati.
- **HTMX + Alpine.js:** Sahifani qayta yuklamasdan qidiruv, filtrlash, mobil menyu va onlayn murojaat yuborish.

## Ishga tushirish

1. Virtual muhitni faollashtiring va kutubxonalarni o'rnating:
   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. `.env` faylini sozlang (PostgreSQL uchun `DB_ENGINE=postgresql` va `DB_PASSWORD` qiymatini kiriting; mahalliy sinov uchun `DB_ENGINE=sqlite` qoldirilgan).
3. Ma'lumotlar bazasi migratsiyalarini va boshlang'ich o'zbekcha namuna ma'lumotlarni yuklang:
   ```powershell
   python manage.py migrate
   python manage.py seed_data
   ```
4. Admin panelga kirish uchun superuser yarating:
   ```powershell
   python manage.py createsuperuser
   ```
5. Serverni ishga tushiring:
   ```powershell
   python manage.py runserver
   ```
   Portal: `http://127.0.0.1:8000/` · Admin panel: `http://127.0.0.1:8000/admin/`
