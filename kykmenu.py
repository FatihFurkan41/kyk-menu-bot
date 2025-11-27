import os
import requests
import asyncio
from datetime import datetime
from telegram import Bot

# --- AYARLAR (GitHub Secrets'tan gelecek) ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# --- TARİH FORMATLAMA (SUNUCUDAN BAĞIMSIZ) ---
# GitHub sunucularında Türkçe dil paketi olmayabilir, manuel tanımlıyoruz.
TR_AYLAR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}
TR_GUNLER = {
    0: "Pazartesi", 1: "Salı", 2: "Çarşamba", 3: "Perşembe", 4: "Cuma", 5: "Cumartesi", 6: "Pazar"
}

def get_todays_date_string():
    """
    API'daki tarih formatını oluşturur: '27 Kasım 2025 Perşembe'
    """
    now = datetime.now()
    # API'daki formatta gün başında '0' yok (01 Kasım değil, 1 Kasım)
    gun = now.day 
    ay = TR_AYLAR[now.month]
    yil = now.year
    haftanin_gunu = TR_GUNLER[now.weekday()]
    
    return f"{gun} {ay} {yil} {haftanin_gunu}"

def fetch_menu():
    try:
        # --- SENİN BULDUĞUN CURLCONVERTER KODU ---
        headers = {
            'accept': '*/*',
            'accept-language': 'tr-TR,tr;q=0.7',
            'referer': 'https://www.kykmenusu.com/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            # Diğer headerları basitleştirdim, user-agent yeterli genelde.
        }

        # URL'deki 'Eskisehir' kısmını değiştirmedim. 
        # Eğer hata verirse Türkçe karakterle 'Eskişehir' dene.
        response = requests.get('https://www.kykmenusu.com/api/getMeal/Eskisehir', headers=headers)
        
        if response.status_code != 200:
            return f"API Hatası oluştu! Kod: {response.status_code}"

        data = response.json()
        
        # --- TARİH KONTROLÜ VE AYIKLAMA ---
        target_date = get_todays_date_string()
        print(f"Bugünün Tarihi (Aranan): {target_date}")
        
        breakfast_text = ""
        dinner_text = ""
        
        found = False
        
        for item in data:
            # API'dan gelen tarih ile bugünün tarihi eşleşiyor mu?
            if item.get("date") == target_date:
                found = True
                
                # Yemekleri listele
                yemekler = "\n".join([f"• {y}" for y in item.get("menu", [])])
                kalori = item.get("calories", "")
                
                if item.get("meal_type") == "breakfast":
                    breakfast_text = f"🍳 *KAHVALTI*\n{yemekler}\n_{kalori}_\n"
                elif item.get("meal_type") == "dinner":
                    dinner_text = f"🥘 *AKŞAM YEMEĞİ*\n{yemekler}\n_{kalori}_\n"
        
        if not found:
            return f"📅 {target_date} tarihi için henüz liste yayınlanmamış."
            
        # Mesajı Birleştir
        full_message = f"📢 *Eskişehir KYK - {target_date}*\n\n"
        
        if breakfast_text:
            full_message += breakfast_text + "\n"
        if dinner_text:
            full_message += dinner_text
            
        return full_message

    except Exception as e:
        return f"Bot hatası: {str(e)}"

async def main():
    if not TOKEN or not CHAT_ID:
        print("HATA: GitHub Secrets (Token/ChatID) tanımlanmamış!")
        return

    bot = Bot(token=TOKEN)
    mesaj = fetch_menu()
    
    print(mesaj) # Konsol çıktısı (Loglar için)
    
    # Telegram'a gönder
    await bot.send_message(chat_id=CHAT_ID, text=mesaj, parse_mode="Markdown")

if __name__ == "__main__":
    asyncio.run(main())
