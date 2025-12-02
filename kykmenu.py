import os
import requests
import asyncio
from bs4 import BeautifulSoup # HTML parçalamak için şart
from datetime import datetime
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Senin bulduğun URL (Bu URL HTML parçasını JSON içinde döndürüyor)
API_URL = "https://kykyemek.com/Menu/GetDailyMenu/Eski%C5%9Fehir?city=Eski%C5%9Fehir&mealType=false&monthShift=0"

def fetch_menu_html_json():
    try:
        # Header Spoofing (Yine gerekli, yoksa 403 yeriz)
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://kykyemek.com/eskisehir-kyk-yemek-listesi/',
            'X-Requested-With': 'XMLHttpRequest',
            'Accept': '*/*',
        }
        
        session = requests.Session()
        # Önce ana sayfaya değip cookie alalım
        session.get("https://kykyemek.com/eskisehir-kyk-yemek-listesi/", headers=headers)
        
        # API isteği
        response = session.get(API_URL, headers=headers)
        
        if response.status_code != 200:
            return f"Hata! Sunucu kodu: {response.status_code}"

        # 1. Aşama: JSON'u aç
        try:
            json_data = response.json()
        except:
            return "Veri JSON formatında gelmedi."
            
        # 2. Aşama: JSON içindeki HTML kodunu al
        html_content = json_data.get('html', '')
        
        if not html_content:
            return "JSON döndü ama içinde 'html' verisi yok."

        # 3. Aşama: HTML'i Parse Et (Reklamları temizle)
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # HTML içindeki sadece metinleri al, satır satır böl
        satirlar = soup.get_text(separator="\n").splitlines()
        
        menu_items = []
        
        # Filtreleme Döngüsü
        for satir in satirlar:
            temiz = satir.strip()
            
            # Boş veya çok kısa satırları atla
            if len(temiz) < 3: continue
            
            # Reklam veya gereksiz UI metinlerini filtrele
            yasakli = ["reklam", "banner", "indir", "yükle", "kapat", "google"]
            if any(y in temiz.lower() for y in yasakli):
                continue
            
            menu_items.append(f"• {temiz}")

        if not menu_items:
            return "Menü HTML'i çekildi ama yemek isimleri ayrıştırılamadı."
            
        # İlk 15 satırı al (Fazlası genelde footer vs. olur)
        ozet_menu = "\n".join(menu_items[:15])
        
        bugun = datetime.now().strftime("%d %B %Y")
        return f"🥘 *Eskişehir KYK - {bugun}*\n\n{ozet_menu}"

    except Exception as e:
        return f"Bot Hatası: {str(e)}"

async def main():
    if not TOKEN or not CHAT_ID:
        print("HATA: Token/ChatID eksik.")
        return

    bot = Bot(token=TOKEN)
    mesaj = fetch_menu_html_json()
    print(mesaj)
    
    await bot.send_message(chat_id=CHAT_ID, text=mesaj, parse_mode="Markdown")

if __name__ == "__main__":
    asyncio.run(main())
