# 103-maktab elektron kutubxonasi — Telegram bot

Bot o‘quvchi, ota-ona va o‘qituvchilarga kitoblar katalogini ko‘rish, qidirish va PDF olish imkonini beradi. Administrator va kutubxonachi PDF kitob qo‘sha oladi.

## Imkoniyatlar
- Darsliklar, badiiy adabiyot, bolalar adabiyoti, metodik qo‘llanmalar va boshqa kitoblar bo‘limlari.
- Kitob nomi yoki muallifi bo‘yicha qidirish (`/search`).
- PDF faylni Telegram orqali foydalanuvchiga yuborish.
- Administrator/kutubxonachi uchun kitob qo‘shish va statistika.
- SQLite katalog bazasi va yuklab olishlar hisobi.

## GitHub'ga yuklash
1. GitHub'da repository oching (masalan, `103-maktab-elektron-kutubxona`).
2. **Add file → Upload files** ni bosing.
3. ZIPni avval kompyuterda oching. Ichidagi `bot.py`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md` fayllarini va papkalarni yuklash oynasiga sudrab olib boring.
4. **Commit changes** tugmasini bosing.
5. `.env` faylini va bot tokenini GitHub'ga hech qachon yuklamang.

> GitHub kodlarni saqlaydi, lekin botni o‘zi 24/7 ishga tushirmaydi. Doimiy ishlashi uchun alohida hosting va maxfiy environment variables kerak bo‘ladi.

## Windows kompyuterda ishga tushirish
1. Python 3.11+ o‘rnating: https://www.python.org/downloads/ (o‘rnatishda **Add Python to PATH** ni belgilang).
2. Loyiha papkasida terminal oching.
3. Quyidagilarni bajaring:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

4. `.env` faylini Notepad bilan oching va `TELEGRAM_BOT_TOKEN`, `ADMIN_IDS`, `LIBRARIAN_IDS` qiymatlarini kiriting.
5. Ishga tushiring:

```powershell
py bot.py
```

Agar PowerShell virtual muhitni faollashtirishga ruxsat bermasa, faollashtirish bosqichini tashlab, `\.venv\Scripts\python.exe -m pip install -r requirements.txt` va `\.venv\Scripts\python.exe bot.py` buyrug‘idan foydalaning.

## Bot buyruqlari
- `/start` — asosiy menyu.
- `/help` — foydalanish bo‘yicha yordam.
- `/myid` — Telegram ID raqamini ko‘rish.
- `/search kitob nomi` — kitob qidirish.
- `/addbook` — administrator/kutubxonachi uchun PDF qo‘shish.
- `/stats` — xodimlar uchun statistika.
- `/cancel` — PDF qo‘shish jarayonini bekor qilish.

## PDF kitob qo‘shish
1. Ruxsatli xodim botga `/addbook` yuboradi.
2. PDFni Telegram'da **File/Document** sifatida yuboradi (rasm sifatida emas).
3. Caption/izohga quyidagicha yozadi:

```text
Nomi: O‘zbekiston tarixi
Muallif: Muallif nomi
Bo‘lim: textbooks
Sinf: 7-sinf
```

Bo‘lim kodlari: `textbooks`, `fiction`, `children`, `method`, `other`.

## Xavfsizlik va muhim eslatmalar
- Bot tokenini faqat `.env` yoki hostingning maxfiy Environment Variables bo‘limida saqlang.
- `ADMIN_IDS` va `LIBRARIAN_IDS` ga tegishli foydalanuvchilarning Telegram ID raqamlarini kiriting. IDni botda `/myid` bilan bilish mumkin.
- Kitoblarni faqat qonuniy tarqatishga ruxsat berilgan PDF manbalaridan joylang.
- Bot hozircha bitta jarayon va lokal SQLite bazasi bilan ishlaydi. Hostingga ko‘chirganda doimiy disk kerak; aks holda baza yo‘qolishi mumkin.
- Bir vaqtning o‘zida bir nechta server nusxasini ishga tushirmang (polling to‘qnashuvi yuz berishi mumkin).
