DIABLO - TikTok Profil Araci
============================

Bu arac yalnizca herkese acik TikTok profil bilgilerini gosterir.
Gizli hesap verilerine, sifrelere veya ozel verilere erismez.
TikTok'un uzerinde gostermedigi hesap acilis tarihi ve kullanici adi
degisim gecmisi kesin olarak getirilemez.

TERMUX'TA CALISTIRMA
---------------------

1) Gerekli paketleri kur:
   pkg update && pkg upgrade -y
   pkg install python git -y

2) Dosyalari Termux'a aktar veya kodu telefonuna yukle.
   DOSYA_DIZINI icinde:
   cd DOSYA_DIZINI

3) Girdi alanli terminal aracini baslat:
   python tiktok_analyzer.py

4) Kullanici adini @ isareti olmadan gir:
   kullanici_adı

5) Tek seferlik analiz icin:
   python tiktok_analyzer.py kullanici_adı

6) Telefon tarayicisinda web arayuzu:
   python tiktok_analyzer.py --serve --port 8080

   Ardindan Termux'ta "localhost" yerine asagidaki adresi ac:
   http://127.0.0.1:8080

DIABLO-nu Windows masa ustunde baslatmak icin:
   DIABLO-TikTok.bat
