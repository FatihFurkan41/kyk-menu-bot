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

# Türkçe Tarih Yardımcıları (Gösterim İçin)
TR_AYLAR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}
TR_GUNLER = {
    0: "Pazartesi", 1: "Salı", 2: "Çarşamba", 3: "Perşembe", 4: "Cuma", 5: "Cumartesi", 6: "Pazar"
}

def get_api_search_date():
    """
    API'de aramak için '2026-09-21' (YYYY-MM-DD) formatını döndürür.
    """
    return datetime.now().strftime("%Y-%m-%d")

def get_nice_title():
    """
    Telegram mesajının tepesinde şık görünmesi için: '21 Eylül 2026 Pazartesi'
    """
    now = datetime.now()
    gun = now.day
    ay = TR_AYLAR[now.month]
    yil = now.year
    haftanin_gunu = TR_GUNLER[now.weekday()]
    return f"{gun} {ay} {yil} {haftanin_gunu}"

def parse_menu_from_url(session, url, search_date, label="Menü"):
    print(f"⏳ {label} verisi çekiliyor... (Aranan: {search_date})")
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
        }
        
        response = session.get(url, headers=headers, timeout=20)
        
        if response.status_code != 200:
            print(f"❌ {label} Erişim Hatası: {response.status_code}")
            return "Sunucu hatası."

        try:
            json_data = response.json()
        except:
            print(f"❌ {label} JSON okunamadı.")
            return "Veri okunamadı."
            
        if not isinstance(json_data, list):
            return "Beklenmeyen API yanıtı (Liste dönmedi)."

        if not json_data:
            return "Liste boş."
        
        menu_items = []
        
        # Liste içinde bugünün tarihini (Örn: "2026-09-21") bul
        for gunluk_veri in json_data:
            api_tarih = gunluk_veri.get("date", "")
            
            # API'den gelen "2026-09-21T00:00:00" içinde "2026-09-21" geçiyorsa:
            if search_date in api_tarih:
                yemekler = gunluk_veri.get("menu", [])
                kalori = gunluk_veri.get("calories", "")
                
                # Yemekleri formatla
                for yemek in yemekler:
                    temiz_yemek = str(yemek).strip().replace("*", "").replace("_", "")
                    if temiz_yemek:
                        menu_items.append(f"• {temiz_yemek}")
                
                if kalori:
                    menu_items.append(f"_{kalori}_")
                    
                break # Bugünü bulduk, döngüden çık
        
        if not menu_items:
            print(f"⚠️ {label} için {search_date} tarihi bulunamadı.")
            return "Bu öğün için liste henüz girilmemiş."
            
        print(f"✅ {label} başarıyla alındı.")
        return "\n".join(menu_items)

    except Exception as e:
        print(f"❌ {label} Hatası: {str(e)}")
        return f"Hata: {str(e)}"

async def main():
    chat_id_gizli_veri = os.environ.get("TELEGRAM_CHAT_ID")
    
    if not TOKEN or not chat_id_gizli_veri:
        print("HATA: Token veya ChatID eksik.")
        return

    HEDEF_ID_LISTESI = [cid.strip() for cid in chat_id_gizli_veri.split(",") if cid.strip()]

    bot = Bot(token=TOKEN)
    session = requests.Session()

    # 1. API'de aranacak tarih: "2026-09-21"
    bugun_api_str = get_api_search_date()
    # 2. Mesajda gösterilecek başlık: "21 Eylül 2026 Pazartesi"
    guzel_baslik = get_nice_title()
    
    print(f"Bot Çalışıyor... API'de aranacak tarih: {bugun_api_str}")

    menu_kahvalti = parse_menu_from_url(session, URL_KAHVALTI, bugun_api_str, "Kahvaltı")
    menu_aksam = parse_menu_from_url(session, URL_AKSAM, bugun_api_str, "Akşam Yemeği")
    
    # Mesajı Birleştirme
    final_mesaj = f"🌟 *{guzel_baslik}* 🌟\n"
    final_mesaj += "➖➖➖➖➖➖➖➖➖➖\n\n"

    final_mesaj += "🍳 *KAHVALTI MENÜSÜ*\n"
    final_mesaj += f"{menu_kahvalti}\n\n"
    
    final_mesaj += "🥘 *AKŞAM YEMEĞİ*\n"
    final_mesaj += f"{menu_aksam}\n\n"

    final_mesaj += "Afiyet olsun! 🍞"
    
    if len(final_mesaj) > 4096:
        print("⚠️ Mesaj çok uzun, kısaltılıyor...")
        final_mesaj = final_mesaj[:4000] + "\n\n...(Mesaj çok uzundu, kesildi)..."
    
    print(f"📤 Telegram'a gönderiliyor... (Toplam {len(HEDEF_ID_LISTESI)} hedef)")
    
    for hedef_id in HEDEF_ID_LISTESI:
        try:
            await bot.send_message(chat_id=hedef_id, text=final_mesaj, parse_mode="Markdown")
            print(f"✅ Başarıyla gönderildi -> {hedef_id}")
            await asyncio.sleep(0.5) 
        except Exception as e:
            print(f"❌ Gönderim Hatası ({hedef_id}): {e}")

if __name__ == "__main__":
    asyncio.run(main())
