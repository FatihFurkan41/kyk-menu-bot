import os
import requests
import json
import asyncio
from datetime import datetime
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Senin bulduğun özel API URL'si
API_URL = "https://kykyemek.com/Menu/GetDailyMenu/Eski%C5%9Fehir?city=Eski%C5%9Fehir&mealType=false&monthShift=0"

def get_todays_date_string():
    """
    Tarihi kontrol etmek için (Örn: 27)
    """
    return str(datetime.now().day)

def fetch_menu_from_api():
    try:
        # --- GÜVENLİK DUVARINI AŞMA BÖLÜMÜ ---
        # Tarayıcının gönderdiği başlıkların aynısını gönderiyoruz.
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://kykyemek.com/eskisehir-kyk-yemek-listesi/', # Çok Önemli: "Ben siteden geldim" diyor.
            'X-Requested-With': 'XMLHttpRequest', # Çok Önemli: "Bu bir AJAX isteğidir" diyor.
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Accept-Language': 'tr-TR,tr;q=0.9',
        }
        
        # Requests Session kullanarak Cookie'leri otomatik yönetelim
        session = requests.Session()
        
        # 1. Adım: Önce ana sayfaya git ki "Cookie" alalım (Ziyaretçi damgası)
        session.get("https://kykyemek.com/eskisehir-kyk-yemek-listesi/", headers=headers)
        
        # 2. Adım: Şimdi API'ye elimizdeki Cookie ve Header ile istek atalım
        response = session.get(API_URL, headers=headers)
        
        if response.status_code != 200:
            return f"Erişim Reddedildi! Kod: {response.status_code}\n(Header ayarları sunucu tarafından engelleniyor olabilir.)"

        # Gelen veri JSON formatındadır
        try:
            data = response.json()
        except:
            return "Veri çekildi ama JSON formatında değil. API yapısı değişmiş olabilir."

        # --- VERİYİ AYIKLAMA (PARSING) ---
        # Gelen JSON'un yapısı genelde şöyledir:
        # { "Success": true, "Data": [ { "Day": "1", "FoodList": [...] }, ... ] }
        # Veya direkt liste olabilir. Aşağıda genel bir tarama yapıyoruz.
        
        bugunun_gunu = get_todays_date_string()
        print(f"Aranan Gün: {bugunun_gunu}")
        
        menu_text = ""
        
        # Eğer data direkt bir listeyse
        liste = data if isinstance(data, list) else data.get("Data", [])
        
        if not liste:
            # Belki yapı farklıdır, tüm JSON'u string olarak inceleyelim (Debug için)
            return f"API yanıtı beklendiği gibi değil. Yanıt başı: {str(data)[:100]}"

        for gun_verisi in liste:
            # API'de gün genelde "Day" veya "Tarih" key'i ile gelir. 
            # Örnek: "Day": "2" veya "Date": "02.12.2025"
            # Bu kısım JSON yapısına göre küçük bir ayar gerektirebilir.
            
            # Tahmini key'leri kontrol edelim
            api_gun = str(gun_verisi.get("Day", gun_verisi.get("Gun", "")))
            
            # Gelen gün "2" ise ve bugün ayın 2'siyse:
            if api_gun == bugunun_gunu or ("." in api_gun and api_gun.startswith(f"{bugunun_gunu}.")):
                
                # Yemek listesini al
                yemekler = gun_verisi.get("FoodList", gun_verisi.get("Yemekler", []))
                
                if isinstance(yemekler, str): # Bazen string olarak gelir "Yemek1, Yemek2"
                     menu_text = yemekler.replace(",", "\n• ")
                elif isinstance(yemekler, list): # Liste ise
                    menu_text = "\n".join([f"• {y['Name']}" if isinstance(y, dict) else f"• {y}" for y in yemekler])
                
                break # Bugünü bulduk, döngüden çık
        
        if not menu_text:
            return f"📅 Ayın {bugunun_gunu}. günü için menü bulunamadı veya tarih eşleşmedi."
            
        return f"🥘 *Eskişehir KYK Menüsü (Bugün)*\n\n{menu_text}"

    except Exception as e:
        return f"Bot Hatası: {str(e)}"

async def main():
    if not TOKEN or not CHAT_ID:
        print("HATA: Token veya ChatID eksik!")
        return

    bot = Bot(token=TOKEN)
    mesaj = fetch_menu_from_api()
    print(mesaj)
    
    await bot.send_message(chat_id=CHAT_ID, text=mesaj, parse_mode="Markdown")

if __name__ == "__main__":
    asyncio.run(main())
