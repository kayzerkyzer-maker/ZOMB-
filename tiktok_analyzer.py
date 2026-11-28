#!/usr/bin/env python3
import argparse
import html
import json
import re
import sys
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

consent_store = {}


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
        r'<script[^>]+(?:id="__UNIVERSAL_DATA_FOR_REHYDRATION__"|id="SIGI_STATE")[^>]*>(.*?)</script>',
        source,
        flags=re.I | re.S,
    )
    parsed = None
    for candidate in candidates:
        try:
            parsed = json.loads(html.unescape(candidate))
            break
        except json.JSONDecodeError:
            continue

    if parsed is None:
        raise RuntimeError("Profil verisi okunamadi; hesap gizli olabilir veya TikTok erisimi engelliyor.")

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


def analyze(username):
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
    print("\033[1;96m" + "=" * 52)
    print("  ZOMBI  // TIKTOK OSINT")
    print("=" * 52 + "\033[0m")
    print(f"\033[1;95m@{profile['username']}\033[0m")
    print("-" * 52)
    print(f"Profil adi       : {safe_text(profile['display_name']) or 'Bilinmiyor'}")
    print(f"Hesap acilis     : {profile['created_at'] or 'TikTok tarafindan acik verilmemis'}")
    print(f"Takipci          : {human_number(profile['followers'])}")
    print(f"Takip edilen     : {human_number(profile['following'])}")
    print(f"Gonderi          : {human_number(profile['posts'])}")
    print(f"Sayfadaki gonderi: {human_number(profile['posts_in_page'])}")
    print(f"Son etkinlik     : {profile['latest_post'] or 'Bulunamadi'}")
    print(f"Begeniler        : {human_number(profile['likes'])}")
    print(f"Bolge            : {profile['account_region']}")
    print(f"Paylasim isareti : {profile['publishing_platform']}")
    print(f"Giris platformu  : {profile['login_platform']}")
    print(f"Not              : {profile['platform_detail']}")
    print(f"Ad degistirme    : {profile['username_history']}")
    print(f"Kullanici onayi : {profile.get('consent_status', 'Bilgi paylasilmadi')}")
    print(f"Kullanici cihazi: {profile.get('consented_device', 'Kullanici tarafindan girilmedi')}")
    print(f"Oturum ozeti    : {profile.get('consented_session', 'Kullanici tarafindan girilmedi')}")
    print(f"Kaynak           : {profile['source']}")
    print("=" * 52)


def print_terminal_ui():
    if sys.stdout.isatty():
        print("\033[2J\033[H", end="")
    print("\033[1;35m")
    print("  ______  ______  __  __  ____  _____")
    print(r" |___  / |  _  \|  \/  ||  _ \|_   _|")
    print("    / /  | | | || .  . || |_) | | |")
    print(r"   / /   | | | || |\/| ||  _ <  | |")
    print("  / /__  | |_| || |  | || |_) |_| |_")
    print(" /_____  |____/ |_|  |_||____/_____|")
    print("\033[1;96m")
    print("          <<   Z O M B I   >>")
    print("     [ TERMUX // TIKTOK ANALIZ ]")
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
            try:
                self.send_json(200, analyze(username))
            except (ValueError, RuntimeError, urllib.error.URLError) as exc:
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
    parser = argparse.ArgumentParser(description="TikTok herkese acik profil analizi")
    parser.add_argument("username", nargs="?", help="TikTok kullanici adi")
    parser.add_argument("--serve", action="store_true", help="Web arayuzunu baslat")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--device", help="Kullanici acik riza ile paylastigi cihaz adi")
    parser.add_argument("--session", help="Kullanici acik riza ile paylastigi oturum ozeti")
    args = parser.parse_args()

    if args.serve:
        serve(args.port)
        return
    username = args.username
    while True:
        print_terminal_ui()
        if not username:
            username = input("\033[1;95mTikTok kullanici adi (@ olmadan): \033[1;96m").strip()
        try:
            if args.device or args.session:
                consent_store[clean_username(username)] = {
                    "device": args.device or "",
                    "session": args.session or "",
                }
            print_terminal(analyze(username))
        except (ValueError, RuntimeError, urllib.error.URLError) as exc:
            print("\033[1;91mHata: " + str(exc) + "\033[0m")

        if args.username or not sys.stdin.isatty():
            break
        choice = input("\n\033[1;96m[1] Yeni hesap sorgula   [0] Cikis: \033[0m").strip()
        if choice != "1":
            break
        username = ""


if __name__ == "__main__":
    main()
