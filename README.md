# ZOMBI Sosyal Profil Analizi

## Termux kurulum

```bash
pkg install -y git python
git clone https://github.com/kayzerkyzer-maker/ZOMB-.git
cd ZOMB-
python tiktok_analyzer.py
```

Kullanıcı adını `@` olmadan girin.

## Termux terminal arayuzu

```bash
python tiktok_analyzer.py
```

Terminalde acilan renkli menuyle TikTok/Instagram hesap analizi veya TikTok video islemleri
secilebilir. Masaustu pencereli GUI bulunmaz.
Analiz sonucu ekranda kalir; tum alanlar terminal genisligine gore satirlara bolunur.
Sonuc goruntulendikten sonra Enter'a basarak ana menuye donulur.

Instagram icin menu secenegi `2`'yi ve kullanici adini girin. İsterseniz dogrudan:

```bash
python tiktok_analyzer.py --platform instagram kullanici_adi
```

Instagram sayaclari yalnizca herkese acik HTML metadatasinda bulunuyorsa gosterilir. Instagram
giris ister veya veriyi sunmazsa uygulama bunu acikca bildirir; gizli profil verileri alinmaz.
Hesap acilis tarihi ve isim degisikligi gecmisi bu yontemle elde edilemez.

Platform koruma/giris sayfasi dondururse analiz bunu acik hata olarak bildirir; giris veya koruma
mekanizmasini asmaya calismaz. Tek seferlik `python tiktok_analyzer.py kullanici_adi` komutu,
analiz sonunda ek bir Enter beklemeden kapanir.

## Video islemleri

Ana menude `2` secenegini kullanin:

- TikTok video baglantisini acip, varsa TikTok'un resmi "Videoyu kaydet" secenegini kullanin.
- Yalnizca indirme izniniz olan, dogrudan MP4 TikTok/CDN baglantisi indirilebilir.
- TikTok video baglantisini Downloads klasorune metin dosyasi olarak kaydedebilirsiniz.

Android Downloads klasoru icin Termux'ta bir kez `termux-setup-storage` calistirin.
TikTok'un indirmeyi kapattigi videolarin kisitlamasi asilmaya calisilmaz. Paylasim sayfasi
dogrudan MP4 dosyasi olmadigi icin indirici tarafindan dosya gibi kaydedilmez.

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
