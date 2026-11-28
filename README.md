# ZOMBI TikTok Analiz

## Termux kurulum

```bash
pkg install -y git python
git clone https://github.com/kayzerkyzer-maker/ZOMB-.git
cd ZOMB-
python tiktok_analyzer.py
```

Kullanıcı adını `@` olmadan girin.

## Masaustu GUI

Windows'ta Python kuruluysa depo klasorunden:

```bash
python zombi_gui.py
```

Termux terminal modu icin:

```bash
python tiktok_analyzer.py
```

TikTok uygulamasinda hangi cihazin oturum actigini herkese acik profil verisiyle tespit etmek
mumkun degildir. Arac IP logger, sahte link veya gizli cihaz/oturum takibi icermez.

## Platform bilgisi

TikTok, giriş yapılan cihazı veya mobil/masaustu oturum geçmişini herkese açmaz. Bu nedenle analiz
salt açık profil ve gönderi verilerinden ödemez. Açık gönderi verilerinde uygulama/cihaz işaretleri
bulunursa gösterilir; aksi halde kesin giriş platformu "belirlenemiyor" biçiminde belirtilir.

## Kullanicidan acik riza alan bilgiler

Web arayuzunde kullanici kendi cihaz adini ve oturum ozeti bilgisini girer. Kullanici girisi olmadan
cihaz, IP veya oturum bilgisi elde edilmez. Bilgiler sunucuya kalici olarak kaydedilmez.

## Resmi OAuth hazirligi

TikTok for Developers hesabindan resmi API uygulamasi olusturup kullanici izni akisini kullanin.
Anahtarlar ortamin degiskenlerine eklenmelidir:

```text
TIKTOK_CLIENT_KEY=...
TIKTOK_CLIENT_SECRET=...
TIKTOK_REDIRECT_URI=http://127.0.0.1:8080/oauth/callback
```

Secrets dosyalara/commite yazilmamalidir. OAuth yalnızca kullanicinin yetkilendirdigi alanlarda
profil verisi alir; gizli oturum veya cihaz gecmisi resmi API ile bile verilmeyebilir.
