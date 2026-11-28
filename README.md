# ZOMBI TikTok Profil Araci

ZOMBI, TikTok'ta herkese acik profil bilgilerinin terminalde ve web arayuzunde goruntulenmesini saglar.

## Termux'a tek komutla kurulum

```bash
pkg install -y git curl
git clone https://github.com/kayzerkyzer-maker/ZOMB-.git
cd ZOMB-
chmod +x install.sh zombi.sh
./install.sh
```

## Manuel terminal calistirma

```bash
python tiktok_analyzer.py
```

## Kullanici adi girme

Terminal acildiktan sonra:

```text
kullanici_adı
```

`@` isareti kullanilmaz.

## Web arayuzu

```bash
python tiktok_analyzer.py --serve --port 8080
```

Tarayici:

```text
http://127.0.0.1:8080
```

## Guncelleme

```bash
cd ~/ZOMB-
git pull
./zombi.sh
```

Sadece acik profillerdeki mevcut degerleri gorebilir. Hesap acilis tarihi, gizli profil bilgileri ve kullanici adi degisim gecmisi TikTok tarafindan herkese acik olarak saglanmiyorsa kesin tarih olarak gosterilmez.
