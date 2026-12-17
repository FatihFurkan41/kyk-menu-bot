import os
import datetime
import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_IDS_RAW = os.environ.get("TELEGRAM_CHAT_ID", "")
CHAT_IDS = [cid.strip() for cid in CHAT_IDS_RAW.split(",") if cid.strip()]

CITY_ID = 26  # Eskişehir
BASE_URL = "https://kykyemekliste.com/yurt-tunnel/menu/liste"

HEADERS = {
    "accept": "*/*",
    "accept-language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    "referer": "https://kykyemekliste.com/",
    "sec-ch-ua": '"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
}

def fetch_today_menu(meal_type, target_date):
    params = {"cityId": CITY_ID, "mealType": meal_type}
    resp = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    for item in data:
        if item.get("date") == target_date:
            return item
    return None

def format_meal_section(title, item):
    if not item:
        return f"*{title}*\n• Menü bilgisi bulunamadı.\n"

    lines = [f"*{title}*"]
    fields = [
        ("first", "firstCalories"),
        ("second", "secondCalories"),
        ("third", "thirdCalories"),
        ("fourth", "fourthCalories"),
    ]
    for food_key, cal_key in fields:
        food = (item.get(food_key) or "").strip()
        cal = (item.get(cal_key) or "").strip()
        if food:
            if cal:
                lines.append(f"• {food} _({cal} kcal)_")
            else:
                lines.append(f"• {food}")

    total_cal = item.get("totalCalories")
    if total_cal:
        lines.append(f"🔥 *Toplam:* {total_cal} kcal")

    return "\n".join(lines) + "\n"

def send_telegram_message(text):
    if not TOKEN or not CHAT_IDS:
        print("❌ HATA: TELEGRAM_TOKEN veya TELEGRAM_CHAT_ID ortam değişkeni eksik!")
        return

    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    for chat_id in CHAT_IDS:
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown"
        }
        r = requests.post(url, json=payload, timeout=15)
        if r.status_code == 200:
            print(f"✅ KYK menüsü gönderildi: {chat_id}")
        else:
            print(f"❌ Gönderim hatası ({chat_id}): {r.text}")

def main():
    now = datetime.datetime.now()
    target_date = now.strftime("%Y-%m-%d")
    display_date = now.strftime("%d.%m.%Y")

    print(f"Tarih kontrol ediliyor: {target_date}")

    try:
        breakfast = fetch_today_menu(0, target_date)
        dinner = fetch_today_menu(1, target_date)
    except Exception as e:
        print(f"❌ API bağlantı hatası: {e}")
        return

    if not breakfast and not dinner:
        print("⚠️ Bugün için KYK menü kaydı bulunamadı.")
        return

    message = (
        f"🍽 *ESKİŞEHİR KYK YEMEK MENÜSÜ*\n"
        f"📅 *Tarih:* {display_date}\n\n"
        f"{format_meal_section('🍳 KAHVALTI', breakfast)}\n"
        f"{format_meal_section('🍲 AKŞAM YEMEĞİ', dinner)}"
    )

    send_telegram_message(message)

if __name__ == "__main__":
    main()
