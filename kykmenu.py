import os
import requests
import asyncio
from datetime import datetime
from telegram import Bot

# --- AYARLAR ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Linkler (Örn: Eskişehir için cityId=26)
URL_KAHVALTI = "https://kykyemekliste.com/yurt-tunnel/menu/liste?cityId=26&mealType=0"
URL_AKSAM = "https://kykyemekliste.com/yurt-tunnel/menu/liste?cityId=26&mealType=1"

# Türkçe Tarih Yardımcıları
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

def format_menu_item(yemek_adi, kalori):
    """
    Yemek adını ve (varsa) kalorisini Telegram için şık formata sokar.
    Örn: "• Mercimek Çorba (140 kcal)"
    """
    if not yemek_adi:
        return None
        
    yemek_temiz = str(yemek_adi).strip().replace("*", "").replace("_", "")
    kalori_temiz = str(kalori).strip().replace("*", "").replace("_", "")
    
    if kalori_temiz:
        return f"• {yemek_temiz} _{({kalori_temiz} kcal)}_"
    else:
        return f"• {yemek_temiz}"

def parse_menu_from_url(session, url, search_date, label="Menü"):
    print(f"⏳ {label} verisi çekiliyor... (Aranan: {search_date})")
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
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
            
            # Aradığımız tarih bu blokta mı?
            if search_date in api_tarih:
                
                # --- YENİ JSON YAPISINA GÖRE PARSING ---
                # Sırasıyla 1., 2., 3., 4. yemekleri ve kalorilerini alıyoruz
                
                y1 = format_menu_item(gunluk_veri.get("first"), gunluk_veri.get("firstCalories"))
                if y1: menu_items.append(y1)
                
                y2 = format_menu_item(gunluk_veri.get("second"), gunluk_veri.get("secondCalories"))
                if y2: menu_items.append(y2)
                
                y3 = format_menu_item(gunluk_veri.get("third"), gunluk_veri.get("thirdCalories"))
                if y3: menu_items.append(y3)
                
                y4 = format_menu_item(gunluk_veri.get("fourth"), gunluk_veri.get("fourthCalories"))
                if y4: menu_items.append(y4)
                
                # Toplam Kalori (İsteğe Bağlı)
                toplam_kalori = gunluk_veri.get("totalCalories")
                if toplam_kalori:
                    menu_items.append(f"\n⚡ *Toplam:* {toplam_kalori} kcal")
                    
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

    bugun_api_str = get_api_search_date()
    guzel_baslik = get_nice_title()
    
    print(f"Bot Çalışıyor... API'de aranacak tarih: {bugun_api_str}")

    menu_kahvalti = parse_menu_from_url(session, URL_KAHVALTI, bugun_api_str, "Kahvaltı")
    menu_aksam = parse_menu_from_url(session, URL_AKSAM, bugun_api_str, "Akşam Yemeği")
    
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
