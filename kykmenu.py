import os
import requests
import asyncio
from bs4 import BeautifulSoup
from datetime import datetime
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Senin bulduğun URL (HTML parçasını JSON içinde döndürüyor)
API_URL = "https://kykyemek.com/Menu/GetDailyMenu/Eski%C5%9Fehir?city=Eski%C5%9Fehir&mealType=false&monthShift=0"

# Türkçe Tarih Yardımcıları
TR_AYLAR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}

def get_today_search_string():
    """
    Bugünün tarihini site formatında oluşturur.
    Örn: '2 Aralık 2025'
    """
    now = datetime.now()
    gun = now.day
    ay = TR_AYLAR[now.month]
    yil = now.year
    return f"{gun} {ay} {yil}"

def fetch_menu_html_json():
    try:
        # Header Spoofing
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://kykyemek.com/eskisehir-kyk-yemek-listesi/',
            'X-Requested-With': 'XMLHttpRequest',
            'Accept': '*/*',
        }
        
        session = requests.Session()
        session.get("https://kykyemek.com/eskisehir-kyk-yemek-listesi/", headers=headers)
        
        response = session.get(API_URL, headers=headers)
        
        if response.status_code != 200:
            return f"Hata! Sunucu kodu: {response.status_code}"

        try:
            json_data = response.json()
        except:
            return "Veri JSON formatında gelmedi."
            
        html_content = json_data.get('html', '')
        if not html_content:
            return "JSON döndü ama içinde 'html' verisi yok."

        # HTML'i Parse Et
        soup = BeautifulSoup(html_content, 'html.parser')
        satirlar = soup.get_text(separator="\n").splitlines()
        
        # --- ANA FİLTRELEME MANTIĞI ---
        bugun_str = get_today_search_string() # Örn: "2 Aralık 2025"
        print(f"Aranan Tarih: {bugun_str}")
        
        menu_items = []
        yakalama_basladi = False
        bulunan_tarih_basligi = ""
        
        for satir in satirlar:
            temiz = satir.strip()
            if len(temiz) < 2: continue
            
            # 1. Eğer henüz bugünü bulamadıysak, bugünün tarihini ara
            if not yakalama_basladi:
                if bugun_str in temiz:
                    yakalama_basladi = True
                    bulunan_tarih_basligi = temiz # Örn: "2 Aralık 2025 Salı"
                    continue # Tarihi menüye ekleme, başlık yapacağız
            
            # 2. Eğer yakalama başladıysa (Bugünün menüsü içindeyiz)
            else:
                # Durma Kontrolü: Eğer satır BAŞKA bir tarih içeriyorsa dur.
                # (İçinde ay isimlerinden biri ve yıl geçiyorsa yeni bir tarihtir)
                if any(ay in temiz for ay in TR_AYLAR.values()) and "2025" in temiz:
                    break # Yarının tarihine geldik, döngüyü bitir.
                
                # Gereksizleri filtrele
                yasakli = ["reklam", "banner", "indir", "yükle", "kapat", "google", "kalori"]
                if any(y in temiz.lower() for y in yasakli):
                    continue
                
                menu_items.append(f"• {temiz}")

        if not yakalama_basladi:
            return f"📅 {bugun_str} tarihi için listede menü bulunamadı."
            
        if not menu_items:
            return f"📅 {bugun_str} bulundu ama altında yemek yazmıyor."

        # Mesajı Oluştur (Tarih daha belirgin)
        # Tarihi büyük başlık yapıyoruz
        ozet_menu = "\n".join(menu_items)
        
        final_mesaj = (
            f"🌟 *{bulunan_tarih_basligi}* 🌟\n"  # Tarih Kalın ve Yıldızlı
            f"➖➖➖➖➖➖➖➖➖➖\n\n"       # Ayırıcı Çizgi
            f"{ozet_menu}\n\n"
            f"Afiyet olsun! 🍞"
        )
        
        return final_mesaj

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
