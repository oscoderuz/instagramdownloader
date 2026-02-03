import asyncio
import logging
import os
import re
import shutil
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile
import instaloader

# ---------------- SOZLAMALAR ----------------
# Bu yerga BotFather bergan tokenni yozing
BOT_TOKEN = "7580621894:AAFSMhbAA5JKSb10gpBrdB5mmnLbRhsOUks"

# Loglarni sozlash
logging.basicConfig(level=logging.INFO)

# Bot va Dispatcher obyektlarini yaratish
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Instaloader ni ishga tushirish
L = instaloader.Instaloader()

# Papka yaratish (yuklangan fayllar uchun)
DOWNLOAD_PATH = "downloads"
if not os.path.exists(DOWNLOAD_PATH):
    os.makedirs(DOWNLOAD_PATH)

# ---------------- YORDAMCHI FUNKSIYALAR ----------------

def extract_shortcode(url):
    """Instagram havolasidan shortcode ni ajratib oladi."""
    pattern = r'(?:https?:\/\/)?(?:www\.)?instagram\.com\/(?:p|reel|tv)\/([a-zA-Z0-9_-]+)'
    match = re.search(pattern, url)
    if match:
        return match.group(1)
    return None

def download_instagram_post(shortcode):
    """Postni yuklab olish va fayl yo'lini qaytarish funksiyasi."""
    try:
        post = instaloader.Post.from_shortcode(L.context, shortcode)
        
        # Yuklash uchun vaqtincha papka nomi (shortcode bilan)
        target_dir = os.path.join(DOWNLOAD_PATH, shortcode)
        
        # Postni yuklash
        L.download_post(post, target=target_dir)
        
        # Yuklangan faylni topish (video yoki rasm)
        files = os.listdir(target_dir)
        media_path = None
        media_type = None # 'video' yoki 'photo'
        
        # Eng katta faylni (asosiy media) qidiramiz
        for file in files:
            if file.endswith('.mp4'):
                media_path = os.path.join(target_dir, file)
                media_type = 'video'
                break
            elif file.endswith('.jpg') and not media_path:
                media_path = os.path.join(target_dir, file)
                media_type = 'photo'
        
        return media_path, media_type, target_dir
        
    except Exception as e:
        logging.error(f"Xatolik: {e}")
        return None, None, None

# ---------------- HANDLERLAR ----------------

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Salom! Men Instagram Downloader botman.\n\n"
        "Menga Instagram post yoki Reels havolasini yuboring, "
        "men uni yuklab beraman."
    )

@dp.message(F.text.contains("instagram.com"))
async def instagram_handler(message: types.Message):
    url = message.text
    shortcode = extract_shortcode(url)
    
    if not shortcode:
        await message.answer("❌ Havola noto'g'ri yoki men uni taniy olmadim.")
        return

    wait_msg = await message.answer("⏳ Yuklanmoqda, iltimos kuting...")

    try:
        # Instaloader blokirovka qiluvchi kod bo'lgani uchun uni alohida oqimda bajaramiz
        loop = asyncio.get_event_loop()
        media_path, media_type, target_dir = await loop.run_in_executor(
            None, download_instagram_post, shortcode
        )

        if media_path and os.path.exists(media_path):
            file = FSInputFile(media_path)
            
            caption = "📥 Yuklab berildi: @SizningBotingiz"
            
            if media_type == 'video':
                await message.answer_video(video=file, caption=caption)
            elif media_type == 'photo':
                await message.answer_photo(photo=file, caption=caption)
            
            await wait_msg.delete()
            
            # Tozalash: Yuklangan fayl va papkani o'chirib tashlaymiz
            try:
                shutil.rmtree(target_dir)
            except Exception as e:
                logging.error(f"Faylni o'chirishda xatolik: {e}")
                
        else:
            await wait_msg.edit_text("❌ Kechirasiz, bu postni yuklay olmadim. Profil yopiq (private) bo'lishi mumkin.")
            # Bo'sh papkani o'chirish
            if target_dir and os.path.exists(target_dir):
                shutil.rmtree(target_dir)

    except Exception as e:
        await wait_msg.edit_text(f"❌ Tizim xatoligi yuz berdi: {e}")
        logging.error(e)

# ---------------- MAIN ----------------

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())