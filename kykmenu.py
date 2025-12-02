import os
import requests
import asyncio
from bs4 import BeautifulSoup
from datetime import datetime
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Linkler
URL_KAHVALTI = "https://kykyemek.com/Menu/GetDailyMenu/Eski%C5%9Fehir?city=Eski%C5%9Fehir&mealType=false&monthShift=0"
URL_AKSAM = "https://kykyemek.com/Menu/GetDailyMenu/Eski%C5%9Fehir?city=Eski%C5%9Fehir&mealType=true&monthShift=0"

# Türkçe Tarih Yardımcıları
TR_AYLAR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}

def get_today_search_string():
    """
    Örn: '2 Aralık 2025'
    """
    now = datetime.now()
    gun = now.day
    ay = TR_AYLAR[now.month]
    yil = now.year
    return f"{gun} {ay} {yil}"

def parse_menu_from_url(session, url, search_date):
    """
    Verilen URL'den HTML çeker, parse eder ve search_date'e göre menüyü döndürür.
    Döndürdüğü: (Tam Tarih Başlığı, Menü İçeriği Stringi)
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://kykyemek.com/eskisehir-kyk-yemek-listesi/',
            'X-Requested-With': 'XMLHttpRequest',
            'Accept': '*/*',
        }
        
        response = session.get(url, headers=headers)
        if response.status_code != 200:
            return None, "Sunucu hatası."

        try:
            json_data = response.json()
        except:
            return None, "Veri okunamadı."
            
        html_content = json_data.get('html', '')
        if not html_content:
            return None, "Liste boş."

        soup = BeautifulSoup(html_content, 'html.parser')
        satirlar = soup.get_text(separator="\n").splitlines()
        
        menu_items = []
        yakalama_basladi = False
        tam_tarih_basligi = ""
        
        for satir in satirlar:
            temiz = satir.strip()
            if len(temiz) < 2: continue
            
            # Telegram Markdown Hack (Yıldız temizliği)
            temiz = temiz.replace("*", "").replace("_", "") 
            
            # 1. Tarihi Ara
            if not yakalama_basladi:
                if search_date in temiz:
                    yakalama_basladi = True
                    tam_tarih_basligi = temiz
                    continue 
            
            # 2. Menüyü Al
            else:
                # Başka bir tarihe geçtiysek dur
                if any(ay in temiz for ay in TR_AYLAR.values()) and "2025" in temiz:
                    break 
                
                # Gereksizleri filtrele
                yasakli = ["reklam", "banner", "indir", "yükle", "kapat", "google", "kalori"]
                if any(y in temiz.lower() for y in yasakli):
                    continue
                
                menu_items.append(f"• {temiz}")
        
        if not yakalama_basladi:
            return None, "Bu öğün için liste henüz girilmemiş."
            
        return tam_tarih_basligi, "\n".join(menu_items)

    except Exception as e:
        return None, f"Hata: {str(e)}"

async def main():
    if not TOKEN or not CHAT_ID:
        print("HATA: Token/ChatID eksik.")
        return

    bot = Bot(token=TOKEN)
    
    # Ortak session (Cookie yönetimi için)
    session = requests.Session()
    # Ana sayfaya bir kere değip cookie alalım
    try:
        session.get("https://kykyemek.com/eskisehir-kyk-yemek-listesi/", headers={'User-Agent': 'Mozilla/5.0'})
    except:
        pass

    bugun_str = get_today_search_string()
    print(f"Bot Çalışıyor... Aranan: {bugun_str}")

    # 1. Kahvaltıyı Çek
    baslik_k, menu_kahvalti = parse_menu_from_url(session, URL_KAHVALTI, bugun_str)
    
    # 2. Akşam Yemeğini Çek
    baslik_a, menu_aksam = parse_menu_from_url(session, URL_AKSAM, bugun_str)
    
    # Başlık Belirleme (Hangisi doluysa onun başlığını alalım)
    ana_baslik = baslik_k if baslik_k else (baslik_a if baslik_a else f"{bugun_str} (Başlık Bulunamadı)")

    # Mesajı Birleştirme
    final_mesaj = f"🌟 *{ana_baslik}* 🌟\n"
    final_mesaj += "➖➖➖➖➖➖➖➖➖➖\n\n"

    # Kahvaltı Bloğu
    final_mesaj += "🍳 *KAHVALTI MENÜSÜ*\n"
    final_mesaj += f"{menu_kahvalti}\n\n"
    
    # Akşam Bloğu
    final_mesaj += "🥘 *AKŞAM YEMEĞİ*\n"
    final_mesaj += f"{menu_aksam}\n\n"

    final_mesaj += "Afiyet olsun! 🍞"
    
    print(final_mesaj) # Konsolda kontrol
    
    await bot.send_message(chat_id=CHAT_ID, text=final_mesaj, parse_mode="Markdown")

if __name__ == "__main__":
    asyncio.run(main())
