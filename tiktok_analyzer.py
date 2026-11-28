#!/usr/bin/env python3
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import textwrap
import urllib.request
import urllib.parse
import urllib.error
import webbrowser
from urllib.request import HTTPRedirectHandler
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from html.parser import HTMLParser
from pathlib import Path

consent_store = {}
MAX_VIDEO_BYTES = 250 * 1024 * 1024


def downloads_directory():
    termux_downloads = Path.home() / "storage" / "downloads"
    if termux_downloads.is_dir():
        return termux_downloads
    return Path(__file__).with_name("downloads")


def valid_tiktok_url(value):
    parsed = urllib.parse.urlsplit(value.strip())
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and (
        host == "tiktok.com"
        or host.endswith(".tiktok.com")
        or host == "tiktokcdn.com"
        or host.endswith(".tiktokcdn.com")
        or host == "tiktokv.com"
        or host.endswith(".tiktokv.com")
    )


class TikTokRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, new_url):
        if not valid_tiktok_url(new_url):
            raise urllib.error.HTTPError(
                new_url, code, "TikTok disi yonlendirme reddedildi", headers, fp
            )
        return super().redirect_request(req, fp, code, msg, headers, new_url)


def download_authorized_video(url):
    if not valid_tiktok_url(url):
        raise ValueError("Yalnizca HTTPS TikTok/TikTok CDN baglantilari kabul edilir.")

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0", "Accept": "video/mp4,*/*;q=0.8"},
    )
    opener = urllib.request.build_opener(TikTokRedirectHandler())
    with opener.open(request, timeout=30) as response:
        content_type = response.headers.get_content_type()
        if content_type != "video/mp4":
            raise ValueError(
                "Bu dogrudan indirilebilir video degil. TikTok paylasim sayfasini indiremiyorum; "
                "TikTok'taki resmi 'Videoyu kaydet' secenegini kullanin."
            )
        length = response.headers.get("Content-Length")
        if length and int(length) > MAX_VIDEO_BYTES:
            raise ValueError("Video 250 MB sinirini asiyor.")

        filename = Path(urllib.parse.unquote(urllib.parse.urlsplit(response.geturl()).path)).name
        if not filename.lower().endswith(".mp4"):
            filename = "tiktok_video.mp4"
        filename = re.sub(r"[^A-Za-z0-9._-]", "_", filename)
        directory = downloads_directory()
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / filename
        suffix = 1
        while destination.exists():
            destination = directory / f"{Path(filename).stem}_{suffix}.mp4"
            suffix += 1

        received = 0
        try:
            with destination.open("wb") as output:
                while True:
                    chunk = response.read(64 * 1024)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > MAX_VIDEO_BYTES:
                        raise ValueError("Video 250 MB sinirini asiyor.")
                    output.write(chunk)
        except (OSError, ValueError):
            destination.unlink(missing_ok=True)
            raise
    return destination


def save_tiktok_link(url):
    if not valid_tiktok_url(url):
        raise ValueError("Gecerli bir HTTPS TikTok video baglantisi girin.")
    directory = downloads_directory()
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "tiktok_video_link.txt"
    suffix = 1
    while destination.exists():
        destination = directory / f"tiktok_video_link_{suffix}.txt"
        suffix += 1
    destination.write_text(url.strip() + "\n", encoding="utf-8")
    return destination


def open_tiktok_link(url):
    if not valid_tiktok_url(url):
        raise ValueError("Gecerli bir HTTPS TikTok video baglantisi girin.")
    try:
        subprocess.run(["termux-open-url", url], check=True)
        return
    except FileNotFoundError:
        if not webbrowser.open(url):
            raise RuntimeError("Baglanti acilamadi; URL'yi tarayiciya elle yapistirin.")
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Termux baglanti acicisi basarisiz oldu.") from exc


def video_menu():
    while True:
        print("\n\033[1;96mVIDEO ISLEMLERI\033[0m")
        print("[1] TikTok baglantisini ac (resmi indirme secenegi)")
        print("[2] Izinli, dogrudan MP4 baglantisini indir")
        print("[3] TikTok baglantisini Downloads'a kaydet")
        print("[0] Ana menu")
        choice = input("Secim: ").strip()
        if choice == "0":
            return
        if choice not in {"1", "2", "3"}:
            print("\033[1;91mGecersiz secim.\033[0m")
            continue
        url = input("TikTok video baglantisi: ").strip()
        if input("Bu videoyu indirme/kaydetme izniniz var mi? (e/h): ").strip().lower() != "e":
            print("Islem iptal edildi; yalnizca izinli videolarla devam edin.")
            continue
        try:
            if choice == "1":
                open_tiktok_link(url)
                print("TikTok acildi. Varsa uygulamadaki resmi 'Videoyu kaydet' secenegini kullanin.")
            elif choice == "2":
                saved = download_authorized_video(url)
                print("Video kaydedildi: " + str(saved))
            else:
                saved = save_tiktok_link(url)
                print("Baglanti kaydedildi: " + str(saved))
        except (ValueError, RuntimeError, OSError, urllib.error.URLError) as exc:
            print("\033[1;91mHata: " + str(exc) + "\033[0m")


def clean_username(value):
    value = value.strip().replace("@", "")
    value = value.split("/")[-1].split("?")[0]
    if not value or re.search(r"\s", value) or "/" in value:
        raise ValueError("Gecersiz TikTok kullanici adi")
    return value


def fetch_profile(username):
    url = "https://www.tiktok.com/@" + urllib.parse.quote(username)
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
            "Accept-Language": "tr-TR,tr;q=0.9",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read().decode("utf-8", errors="replace")


def describe_fetch_error(platform, error):
    reason = getattr(error, "reason", error)
    if isinstance(reason, TimeoutError):
        return f"{platform} yaniti zaman asimina ugradi. Biraz sonra tekrar deneyin."
    if isinstance(error, urllib.error.HTTPError):
        if error.code in (403, 429):
            return f"{platform} herkese acik profil istegini sinirladi (HTTP {error.code}). Daha sonra tekrar deneyin."
        return f"{platform} profil istegi basarisiz oldu (HTTP {error.code})."
    return f"{platform} profiline baglanilamadi: {reason}"


def clean_instagram_username(value):
    value = value.strip()
    if value.startswith("https://") or value.startswith("http://"):
        parsed = urllib.parse.urlsplit(value)
        if parsed.hostname not in {"instagram.com", "www.instagram.com"}:
            raise ValueError("Instagram profil baglantisi olmali")
        value = parsed.path.strip("/").split("/")[0]
    value = value.lstrip("@").rstrip("/")
    if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", value):
        raise ValueError("Gecersiz Instagram kullanici adi")
    return value


class InstagramMetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return
        attributes = dict(attrs)
        key = attributes.get("property") or attributes.get("name")
        content = attributes.get("content")
        if key and content:
            self.meta[key.lower()] = content


def fetch_instagram_profile(username):
    url = "https://www.instagram.com/{}/".format(urllib.parse.quote(username))
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_social_count(value):
    value = value.strip().replace(",", "")
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([KMB])?", value, re.I)
    if not match:
        return None
    amount = float(match.group(1))
    multiplier = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}
    amount *= multiplier.get((match.group(2) or "").upper(), 1)
    return int(amount)


def extract_instagram_profile(source, username):
    parser = InstagramMetaParser()
    parser.feed(source)
    title = html.unescape(parser.meta.get("og:title", ""))
    description = html.unescape(parser.meta.get("og:description", ""))
    if not title and not description:
        raise RuntimeError(
            "Instagram bu profil icin herkese acik meta verisi sunmadi. Giris isteyebilir veya istegi sinirlamis olabilir."
        )
    if title.strip().lower() == "instagram" and not description:
        raise RuntimeError(
            "Instagram genel/giris sayfasi dondurdu; bu profili herkese acik veriden analiz edemiyorum."
        )

    counts = re.search(
        r"([\d.,]+\s*[KMB]?)\s+Followers?,\s*"
        r"([\d.,]+\s*[KMB]?)\s+Following,\s*"
        r"([\d.,]+\s*[KMB]?)\s+Posts?",
        description,
        flags=re.I,
    )
    followers = parse_social_count(counts.group(1)) if counts else None
    following = parse_social_count(counts.group(2)) if counts else None
    posts = parse_social_count(counts.group(3)) if counts else None

    display_name = ""
    name_match = re.search(r"from\s+(.+?)\s+\(@?[\w.]+\)", description, flags=re.I)
    if name_match:
        display_name = name_match.group(1).strip()
    elif title and title.lower() != "instagram":
        display_name = re.sub(r"\s*\(@?[\w.]+\).*", "", title).strip()

    return {
        "platform": "Instagram",
        "username": username,
        "display_name": display_name,
        "created_at": None,
        "followers": followers,
        "following": following,
        "posts": posts,
        "posts_in_page": None,
        "latest_post": None,
        "likes": None,
        "account_region": "Herkese acik profil verisinde yok",
        "publishing_platform": "Herkese acik profil verisinde yok",
        "login_platform": "Giris cihaz bilgisi herkese acik degil",
        "platform_detail": (
            "Yalnizca Instagram'in herkese acik HTML meta bilgileri okundu. "
            "Giris gerektiren veya gizli profil verileri alinmadi."
        ),
        "username_history": "Instagram gecmis kullanici adlarini bu acik profil verisinde sunmuyor.",
        "consent_status": "Riza/onayli oturum verisi yok",
        "consented_device": "Kullanici tarafindan girilmedi",
        "consented_session": "Kullanici tarafindan girilmedi",
        "source": "https://www.instagram.com/{}/".format(username),
        "verified": bool(title or description),
    }


def find_object(data, wanted_keys):
    found = {}
    if isinstance(data, dict):
        for key, value in data.items():
            if key in wanted_keys:
                found.setdefault(key, value)
            found.update({k: v for k, v in find_object(value, wanted_keys).items() if k not in found})
    elif isinstance(data, list):
        for item in data:
            found.update({k: v for k, v in find_object(item, wanted_keys).items() if k not in found})
    return found


def collect_objects(data, wanted_keys):
    found = []
    if isinstance(data, dict):
        if wanted_keys.intersection(data.keys()):
            found.append(data)
        for value in data.values():
            found.extend(collect_objects(value, wanted_keys))
    elif isinstance(data, list):
        for item in data:
            found.extend(collect_objects(item, wanted_keys))
    return found


def timestamp_text(value):
    try:
        return datetime.fromtimestamp(int(value), timezone.utc).isoformat()
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def extract_profile(source, username):
    candidates = re.findall(
        r"<script\b(?=[^>]*\bid\s*=\s*['\"]"
        r"(__UNIVERSAL_DATA_FOR_REHYDRATION__|SIGI_STATE|__NEXT_DATA__)"
        r"['\"])[^>]*>(.*?)</script>",
        source,
        flags=re.I | re.S,
    )
    parsed = None
    for _script_id, candidate in candidates:
        try:
            parsed = json.loads(html.unescape(candidate))
            break
        except json.JSONDecodeError:
            continue

    if parsed is None:
        lowered = source.lower()
        if any(marker in lowered for marker in ("please wait", "captcha", "verify to continue", "security check")):
            raise RuntimeError(
                "TikTok erisim dogrulamasi/koruma sayfasi dondurdu; profil verisi bu istekte sunulmadi. "
                "Daha sonra tekrar deneyin veya profili TikTok uygulamasinda acin."
            )
        raise RuntimeError(
            "TikTok herkese acik profil verisini bu istekte sunmadi. Hesap gizli olabilir, "
            "sayfa giris isteyebilir veya TikTok erisimi sinirlamis olabilir."
        )

    keys = {
        "uniqueId", "nickname", "nickName", "createTime", "followerCount",
        "followingCount", "heartCount", "videoCount", "diggCount",
        "region", "authorRegion", "locationCreated", "uploadApp", "uploadSource",
        "sourceType", "uploadedFromDevice",
    }
    values = find_object(parsed, keys)

    post_objects = collect_objects(parsed, {"createTime", "diggCount", "playCount", "commentCount", "shareCount"})
    unique_posts = {}
    for item in post_objects:
        item_id = item.get("id") or item.get("videoId")
        marker = str(item_id) if item_id else json.dumps(item, ensure_ascii=False, sort_keys=True)
        unique_posts[marker] = item

    post_times = []
    post_signals = set()
    for item in unique_posts.values():
        post_time = timestamp_text(item.get("createTime"))
        if post_time:
            post_times.append(post_time)
        for key in ("uploadApp", "uploadSource", "sourceType", "uploadedFromDevice"):
            value = item.get(key)
            if value not in (None, "", 0):
                post_signals.add(str(value))

    latest_post = max(post_times) if post_times else None
    post_count_in_data = len(unique_posts)

    unique_id = values.get("uniqueId")
    display_name = values.get("nickname") or values.get("nickName")
    follower_count = values.get("followerCount")
    following_count = values.get("followingCount")
    video_count = values.get("videoCount")
    like_count = values.get("heartCount") or values.get("diggCount")

    publishing_signals = []
    publishing_signals.extend(sorted(post_signals))
    for key in ("uploadApp", "uploadSource", "sourceType", "uploadedFromDevice"):
        value = values.get(key)
        if value not in (None, "", 0):
            publishing_signals.append(f"{key}: {value}")
    publishing_platform = ", ".join(publishing_signals) if publishing_signals else "Herkese acik gonderi verilerinde bulunmuyor"

    account_region = values.get("authorRegion") or values.get("region") or values.get("locationCreated")
    if isinstance(account_region, dict):
        account_region = account_region.get("name") or account_region.get("code")
    login_platform = "Hesaba hangi cihazdan girildigi TikTok'un herkese acik verilerinde saglanmiyor"
    platform_detail = (
        "Bu panel giris gecmisini degil, yalnizca paylasim verilerinde gorulebilen "
        "uygulama/cihaz isaretlerini gosterir."
    )

    create_time = values.get("createTime")
    created_at = None
    if isinstance(create_time, (int, float, str)):
        try:
            created_at = datetime.fromtimestamp(int(create_time), timezone.utc).isoformat()
        except (ValueError, OverflowError, OSError):
            created_at = None

    return {
        "platform": "TikTok",
        "username": unique_id or username,
        "display_name": display_name or "",
        "created_at": created_at,
        "followers": follower_count,
        "following": following_count,
        "posts": video_count,
        "likes": like_count,
        "latest_post": latest_post,
        "posts_in_page": post_count_in_data,
        "activity_signal": "Son acik gonderi: " + latest_post if latest_post else "Acik gonderi zamani bulunamadi",
        "account_region": account_region or "Bilinmiyor",
        "publishing_platform": publishing_platform,
        "login_platform": login_platform,
        "platform_detail": platform_detail,
        "username_history": "TikTok'un herkese acik profil verilerinde gecmis ad degisiklikleri saglanmiyor.",
        "source": "https://www.tiktok.com/@{}".format(username),
        "verified": bool(unique_id or follower_count is not None or video_count is not None),
    }


def analyze_tiktok(username):
    username = clean_username(username)
    source = fetch_profile(username)
    profile = extract_profile(source, username)
    consent = consent_store.get(username)
    if consent:
        profile["consent_status"] = "Kullanici acik riza verdi"
        profile["consented_device"] = consent.get("device") or "Girilmedi"
        profile["consented_session"] = consent.get("session") or "Girilmedi"
    else:
        profile["consent_status"] = "Riza/onayli veri yok"
        profile["consented_device"] = "Kullanici tarafindan girilmedi"
        profile["consented_session"] = "Kullanici tarafindan girilmedi"
    return profile


def analyze_instagram(username):
    username = clean_instagram_username(username)
    source = fetch_instagram_profile(username)
    return extract_instagram_profile(source, username)


def analyze(username, platform="tiktok"):
    if platform == "instagram":
        return analyze_instagram(username)
    if platform == "tiktok":
        return analyze_tiktok(username)
    raise ValueError("Desteklenmeyen platform")


def human_number(value):
    if value is None:
        return "Bilinmiyor"
    try:
        return f"{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return str(value)


def safe_text(value):
    text = str(value or "")
    return text.encode("utf-8", errors="replace").decode("utf-8", errors="replace")


def print_terminal(profile):
    width = max(36, min(shutil.get_terminal_size((80, 24)).columns - 2, 100))
    label_width = 20
    value_width = max(14, width - label_width - 3)
    border = "=" * width
    print("\033[1;96m" + border)
    print("  ZOMBI  // {} ANALIZ".format(profile["platform"].upper()))
    print(border + "\033[0m")
    print(f"\033[1;95m@{profile['username']}\033[0m")
    print("-" * width)

    fields = [
        ("Profil adi", safe_text(profile["display_name"]) or "Bilinmiyor"),
        ("Hesap acilis", profile["created_at"] or "Herkese acik veride yok"),
        ("Takipci", human_number(profile["followers"])),
        ("Takip edilen", human_number(profile["following"])),
        ("Gonderi", human_number(profile["posts"])),
        ("Sayfadaki gonderi", human_number(profile["posts_in_page"])),
        ("Son etkinlik", profile["latest_post"] or "Bulunamadi"),
        ("Begeniler", human_number(profile["likes"])),
        ("Bolge", profile["account_region"]),
        ("Paylasim isareti", profile["publishing_platform"]),
        ("Giris platformu", profile["login_platform"]),
        ("Not", profile["platform_detail"]),
        ("Ad degistirme", profile["username_history"]),
        ("Kullanici onayi", profile.get("consent_status", "Bilgi paylasilmadi")),
        ("Kullanici cihazi", profile.get("consented_device", "Kullanici tarafindan girilmedi")),
        ("Oturum ozeti", profile.get("consented_session", "Kullanici tarafindan girilmedi")),
        ("Kaynak", profile["source"]),
    ]
    for label, value in fields:
        lines = textwrap.wrap(
            safe_text(value),
            width=value_width,
            break_long_words=True,
            break_on_hyphens=True,
        ) or [""]
        print("{:<{}}: {}".format(label, label_width, lines[0]))
        for line in lines[1:]:
            print("{}{}".format(" " * (label_width + 2), line))
    print(border)


def print_terminal_ui():
    if sys.stdout.isatty():
        print("\033[2J\033[H", end="")
    print("\033[1;31m")
    print(r"        .-=========-.")
    print(r"        \'-=======-'/")
    print(r"        _|   _   |_")
    print(r"       ((|  (.)  |))")
    print(r"        \|   ^   |/")
    print(r"         \  '-'  /")
    print(r"          `-----`")
    print("\033[1;35m")
    print("  ______  ______  __  __  ____  _____")
    print(r" |___  / |  _  \|  \/  ||  _ \|_   _|")
    print("    / /  | | | || .  . || |_) | | |")
    print(r"   / /   | | | || |\/| ||  _ <  | |")
    print("  / /__  | |_| || |  | || |_) |_| |_")
    print(" /_____  |____/ |_|  |_||____/_____|")
    print("\033[1;96m")
    print("          <<   Z O M B I   >>")
    print("     [ TERMUX // SOSYAL PROFIL ANALIZI ]")
    print("\033[0m")


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/consent":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            username = clean_username(payload.get("username", ""))
            consent_store[username] = {
                "device": str(payload.get("device", "")).strip(),
                "session": str(payload.get("session", "")).strip(),
            }
            self.send_json(200, {"status": "Riza/onayli veri kaydedildi"})
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json(400, {"error": str(exc)})

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/analyze":
            params = urllib.parse.parse_qs(parsed.query)
            username = params.get("username", [""])[0]
            platform = params.get("platform", ["tiktok"])[0]
            try:
                self.send_json(200, analyze(username, platform))
            except urllib.error.URLError as exc:
                self.send_json(502, {"error": describe_fetch_error(platform.title(), exc)})
            except (ValueError, RuntimeError, TimeoutError) as exc:
                self.send_json(400, {"error": str(exc)})
            return
        if parsed.path == "/" or parsed.path == "/index.html":
            path = Path(__file__).with_name("index.html")
            try:
                body = path.read_bytes()
            except FileNotFoundError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, format, *args):
        return


def serve(port):
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"ZOMBI web arayuzu: http://127.0.0.1:{port}")
    server.serve_forever()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError):
            pass
    parser = argparse.ArgumentParser(description="Herkese acik TikTok/Instagram profil analizi")
    parser.add_argument("username", nargs="?", help="TikTok kullanici adi")
    parser.add_argument("--platform", choices=("tiktok", "instagram"), default="tiktok")
    parser.add_argument("--serve", action="store_true", help="Web arayuzunu baslat")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--device", help="Kullanici acik riza ile paylastigi cihaz adi")
    parser.add_argument("--session", help="Kullanici acik riza ile paylastigi oturum ozeti")
    args = parser.parse_args()

    if args.serve:
        serve(args.port)
        return
    if args.username:
        print_terminal_ui()
        try:
            if args.device or args.session:
                consent_store[clean_username(args.username)] = {
                    "device": args.device or "",
                    "session": args.session or "",
                }
            print_terminal(analyze(args.username, args.platform))
        except urllib.error.URLError as exc:
            print("\033[1;91mHata: " + describe_fetch_error(args.platform.title(), exc) + "\033[0m")
        except (ValueError, RuntimeError, TimeoutError) as exc:
            print("\033[1;91mHata: " + str(exc) + "\033[0m")
        return

    while True:
        print_terminal_ui()
        print("[1] TikTok profil analizi")
        print("[2] Instagram profil analizi")
        print("[3] TikTok video islemleri")
        print("[0] Cikis")
        choice = input("\033[1;96mSecim: \033[0m").strip()
        if choice == "0":
            break
        if choice == "3":
            video_menu()
            continue
        if choice not in {"1", "2"}:
            print("\033[1;91mGecersiz secim.\033[0m")
            continue

        platform = "tiktok" if choice == "1" else "instagram"
        username = input("\033[1;95m{} kullanici adi: \033[1;96m".format(platform.title())).strip()
        try:
            if platform == "tiktok" and (args.device or args.session):
                consent_store[clean_username(username)] = {
                    "device": args.device or "",
                    "session": args.session or "",
                }
            print_terminal(analyze(username, platform))
        except urllib.error.URLError as exc:
            print("\033[1;91mHata: " + describe_fetch_error(platform.title(), exc) + "\033[0m")
        except (ValueError, RuntimeError, TimeoutError) as exc:
            print("\033[1;91mHata: " + str(exc) + "\033[0m")
        if sys.stdin.isatty():
            input("\n\033[1;96mSonucu gormek icin Enter'a basin; ana menuye donulur.\033[0m")


if __name__ == "__main__":
    main()
