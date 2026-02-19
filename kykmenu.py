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
ANA_SAYFA_URL = "https://kykyemek.com/eskisehir-kyk-yemek-listesi/"

# Türkçe Tarih Yardımcıları
TR_AYLAR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}

def get_today_search_string():
    """
    Örn: '2 Aralık 2025' veya '2 Ocak 2026'
    """
    now = datetime.now()
    gun = now.day
    ay = TR_AYLAR[now.month]
    yil = now.year
    return f"{gun} {ay} {yil}"

def parse_menu_from_url(session, url, search_date, label="Menü"):
    """
    Verilen URL'den HTML çeker, parse eder ve search_date'e göre menüyü döndürür.
    """
    print(f"⏳ {label} verisi çekiliyor...")
    try:
        # Access Denied hatasını aşmak için güçlendirilmiş headerlar
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': ANA_SAYFA_URL, # Referans sayfa eklendi
            'X-Requested-With': 'XMLHttpRequest',
            'Accept': '*/*',
            'Accept-Language': 'tr-TR,tr;q=0.9',
        }
        
        # Timeout eklendi (20 saniye)
        response = session.get(url, headers=headers, timeout=20)
        
        if response.status_code != 200:
            print(f"❌ {label} Erişim Hatası: {response.status_code}")
            return None, "Sunucu hatası."

        try:
            json_data = response.json()
        except:
            print(f"❌ {label} JSON okunamadı.")
            return None, "Veri okunamadı."
            
        html_content = json_data.get('html', '')
        if not html_content:
            return None, "Liste boş."

        soup = BeautifulSoup(html_content, 'html.parser')
        satirlar = soup.get_text(separator="\n").splitlines()
        
        menu_items = []
        yakalama_basladi = False
        tam_tarih_basligi = ""
        
        # --- DİNAMİK YIL TESPİTİ (Fix) ---
        # "2025" yerine o anki yılı (2026 vb.) alıyoruz.
        current_year = str(datetime.now().year)
        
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
                # Başka bir tarihe geçtiysek dur (Dinamik Yıl Kontrolü)
                if any(ay in temiz for ay in TR_AYLAR.values()) and current_year in temiz:
                    break 
                
                # Gereksizleri filtrele
                yasakli = ["reklam", "banner", "indir", "yükle", "kapat", "google", "kalori"]
                if any(y in temiz.lower() for y in yasakli):
                    continue
                
                menu_items.append(f"• {temiz}")
        
        if not yakalama_basladi:
            print(f"⚠️ {label} tarihi bulunamadı.")
            return None, "Bu öğün için liste henüz girilmemiş."
            
        print(f"✅ {label} başarıyla alındı.")
        return tam_tarih_basligi, "\n".join(menu_items)

    except Exception as e:
        print(f"❌ {label} Hatası: {str(e)}")
        return None, f"Hata: {str(e)}"

async def main():
    # Secret'tan gelen virgüllü metni alıyoruz
    chat_id_gizli_veri = os.environ.get("TELEGRAM_CHAT_ID")
    
    if not TOKEN or not chat_id_gizli_veri:
        print("HATA: Token veya ChatID eksik.")
        return

    # Virgüllerden bölüp bir listeye çeviriyoruz (Boşlukları temizleyerek)
    HEDEF_ID_LISTESI = [cid.strip() for cid in chat_id_gizli_veri.split(",") if cid.strip()]

    bot = Bot(token=TOKEN)
    
    session = requests.Session()
    print("🍪 Siteye giriş yapılıyor...")
    try:
        session.get(ANA_SAYFA_URL, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
    except Exception as e:
        print(f"⚠️ Ana sayfaya bağlanırken hata: {e}")

    bugun_str = get_today_search_string()
    print(f"Bot Çalışıyor... Aranan: {bugun_str}")

    baslik_k, menu_kahvalti = parse_menu_from_url(session, URL_KAHVALTI, bugun_str, "Kahvaltı")
    baslik_a, menu_aksam = parse_menu_from_url(session, URL_AKSAM, bugun_str, "Akşam")
    
    ana_baslik = baslik_k if baslik_k else (baslik_a if baslik_a else f"{bugun_str}")

    final_mesaj = f"🌟 *{ana_baslik}* 🌟\n"
    final_mesaj += "➖➖➖➖➖➖➖➖➖➖\n\n"

    final_mesaj += "🍳 *KAHVALTI MENÜSÜ*\n"
    final_mesaj += f"{menu_kahvalti}\n\n"
    
    final_mesaj += "🥘 *AKŞAM YEMEĞİ*\n"
    final_mesaj += f"{menu_aksam}\n\n"

    final_mesaj += "Afiyet olsun! 🍞"
    
    if len(final_mesaj) > 4096:
        print("⚠️ Mesaj çok uzun, kısaltılıyor...")
        final_mesaj = final_mesaj[:4000] + "\n\n...(Mesaj çok uzundu, kesildi)..."
    
    print(f"📤 Telegram'a gönderiliyor... (Toplam {len(HEDEF_ID_LISTESI)} hedef bulundu)")
    
    # --- ÇOKLU GÖNDERİM DÖNGÜSÜ ---
    for hedef_id in HEDEF_ID_LISTESI:
        try:
            await bot.send_message(chat_id=hedef_id, text=final_mesaj, parse_mode="Markdown")
            print(f"✅ Başarıyla gönderildi -> {hedef_id}")
            # Telegram'ın spam korumasına takılmamak için her mesaj arasına çok kısa bir bekleme koyuyoruz
            await asyncio.sleep(0.5) 
        except Exception as e:
            print(f"❌ Gönderim Hatası ({hedef_id}): {e}")

if __name__ == "__main__":
    asyncio.run(main())
