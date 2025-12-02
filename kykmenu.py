import os
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import locale
import asyncio
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Site URL'si (Eskişehir için)
SITE_URL = "https://kykyemek.com/eskisehir-kyk-yemek-listesi/"

# Türkçe Tarih Ayarları
TR_AYLAR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}
TR_GUNLER = {
    0: "Pazartesi", 1: "Salı", 2: "Çarşamba", 3: "Perşembe", 4: "Cuma", 5: "Cumartesi", 6: "Pazar"
}

def get_todays_date_string():
    """
    Sitenin kullandığı tarih formatını oluşturur.
    Örn: '1 Aralık 2025' veya '01 Aralık 2025' (Siteye göre esnetilmeli)
    kykyemek.com genelde '1 Aralık 2025' formatını kullanır.
    """
    now = datetime.now()
    gun = now.day
    ay = TR_AYLAR[now.month]
    yil = now.year
    # Not: Bu site bazen günü yazıyor bazen yazmıyor, sadece tarihi aramak daha güvenli.
    return f"{gun} {ay} {yil}"

def scrape_menu():
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        response = requests.get(SITE_URL, headers=headers)
        
        if response.status_code != 200:
            return f"Siteye ulaşılamadı. Kod: {response.status_code}"

        soup = BeautifulSoup(response.content, 'html.parser')

        # Tarihi oluştur
        target_date = get_todays_date_string()
        print(f"Aranan Tarih: {target_date}")

        # Tüm metni satır satır alıyoruz (En basit ve hatasız yöntem)
        # HTML tagleriyle uğraşmak yerine gördüğü metni okuyoruz.
        lines = soup.get_text(separator="\n").splitlines()
        
        menu_found = False
        captured_menu = []
        capture_count = 0
        
        # Satırları gez
        for i, line in enumerate(lines):
            clean_line = line.strip()
            
            # Tarihi bulduk mu?
            if target_date in clean_line:
                # Tarih bulundu, sonraki satırları okumaya başla
                menu_found = True
                captured_menu.append(f"📅 *{clean_line}*") # Başlık olarak ekle
                continue
            
            if menu_found:
                # Boş satırları atla
                if not clean_line:
                    continue
                
                # Durma koşulları (Başka bir tarih veya gereksiz bilgi görünce dur)
                # Eğer satırda başka bir yıl (örn 2025) varsa muhtemelen bir sonraki güne geçtik.
                if any(ay in clean_line for ay in TR_AYLAR.values()) and str(datetime.now().year) in clean_line:
                    break
                
                # Genelde menü 5-10 satır sürer. 
                # Gereksiz "Yorum yap", "Puan ver" gibi metinleri filtrele.
                keywords_to_ignore = ["kalori", "puan", "yorum", "listesi", "kyk", "yemek"]
                
                # Çok kısa satırları veya anahtar kelimeleri ele (Yemek ismi genelde temizdir)
                if len(clean_line) > 3 and not any(k in clean_line.lower() for k in keywords_to_ignore):
                    captured_menu.append(f"• {clean_line}")
                    capture_count += 1
                
                # 15 satırdan fazla çektiysek muhtemelen menü bitmiştir, durdur.
                if capture_count > 12:
                    break
        
        if not menu_found:
            return f"📅 {target_date} tarihi için sitede bir eşleşme bulunamadı.\n(Format değişmiş olabilir)"
        
        if len(captured_menu) <= 1:
            return "Tarih bulundu ama yemekler çekilemedi."

        return "\n".join(captured_menu)

    except Exception as e:
        return f"Scraping Hatası: {str(e)}"

async def main():
    if not TOKEN or not CHAT_ID:
        print("HATA: Secrets eksik!")
        return

    bot = Bot(token=TOKEN)
    mesaj = scrape_menu()
    print(mesaj)
    
    await bot.send_message(chat_id=CHAT_ID, text=mesaj, parse_mode="Markdown")

if __name__ == "__main__":
    asyncio.run(main())
