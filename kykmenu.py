import os
import requests
import asyncio
from datetime import datetime
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Yeni Linkler (JSON Liste dönen API)
URL_KAHVALTI = "https://kykyemekliste.com/yurt-tunnel/menu/liste?cityId=26&mealType=0"
URL_AKSAM = "https://kykyemekliste.com/yurt-tunnel/menu/liste?cityId=26&mealType=1"

# Türkçe Tarih Yardımcıları
TR_AYLAR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}

def get_today_search_string():
    """
    Örn: '21 Eylül 2026'
    """
    now = datetime.now()
    gun = now.day
    ay = TR_AYLAR[now.month]
    yil = now.year
    return f"{gun} {ay} {yil}"

def parse_menu_from_url(session, url, search_date, label="Menü"):
    """
    Yeni API'den gelen tertemiz JSON Listesini parse eder.
    """
    print(f"⏳ {label} verisi çekiliyor...")
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
            'Accept': 'application/json',
        }
        
        response = session.get(url, headers=headers, timeout=20)
        
        if response.status_code != 200:
            print(f"❌ {label} Erişim Hatası: {response.status_code}")
            return None, "Sunucu hatası."

        try:
            json_data = response.json()
        except:
            print(f"❌ {label} JSON okunamadı.")
            return None, "Veri okunamadı."
            
        # Yeni API bir liste dönüyor. Liste değilse hata ver.
        if not isinstance(json_data, list):
            return None, "Beklenmeyen API yanıtı (Liste dönmedi)."

        if not json_data:
            return None, "Liste boş."
        
        menu_items = []
        tam_tarih_basligi = ""
        
        # Liste içinde bugünün tarihini bul
        for gunluk_veri in json_data:
            api_tarih = gunluk_veri.get("date", "")
            
            # Eğer aradığımız "21 Eylül 2026" API'deki "21 Eylül 2026 Pazartesi" içinde varsa:
            if search_date in api_tarih:
                tam_tarih_basligi = api_tarih
                
                # Menü listesini al
                yemekler = gunluk_veri.get("menu", [])
                kalori = gunluk_veri.get("calories", "")
                
                # Yemekleri Telegram formatına uygun hale getir
                for yemek in yemekler:
                    temiz_yemek = str(yemek).strip().replace("*", "").replace("_", "")
                    if temiz_yemek:
                        menu_items.append(f"• {temiz_yemek}")
                
                # Kalori bilgisini ekle
                if kalori:
                    menu_items.append(f"_{kalori}_")
                    
                break # Bugünü bulduk, döngüden çık
        
        if not menu_items:
            print(f"⚠️ {label} tarihi bulunamadı.")
            return None, "Bu öğün için liste henüz girilmemiş."
            
        print(f"✅ {label} başarıyla alındı.")
        return tam_tarih_basligi, "\n".join(menu_items)

    except Exception as e:
        print(f"❌ {label} Hatası: {str(e)}")
        return None, f"Hata: {str(e)}"

async def main():
    chat_id_gizli_veri = os.environ.get("TELEGRAM_CHAT_ID")
    
    if not TOKEN or not chat_id_gizli_veri:
        print("HATA: Token veya ChatID eksik.")
        return

    HEDEF_ID_LISTESI = [cid.strip() for cid in chat_id_gizli_veri.split(",") if cid.strip()]

    bot = Bot(token=TOKEN)
    session = requests.Session()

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
    
    for hedef_id in HEDEF_ID_LISTESI:
        try:
            await bot.send_message(chat_id=hedef_id, text=final_mesaj, parse_mode="Markdown")
            print(f"✅ Başarıyla gönderildi -> {hedef_id}")
            await asyncio.sleep(0.5) 
        except Exception as e:
            print(f"❌ Gönderim Hatası ({hedef_id}): {e}")

if __name__ == "__main__":
    asyncio.run(main())
