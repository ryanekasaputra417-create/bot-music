import os
import asyncio
import subprocess
import random
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.enums import ParseMode
from aiogram.types.input_file import FSInputFile
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.bot import DefaultBotProperties

# ====== TOKEN LANGSUNG DI KODE ======
TOKEN = "8164043631:AAGXBHW6ThXqMYaTzztbJL2QPnwHDTqXwic"

# ====== INIT BOT ======
bot = Bot(
    token=TOKEN,
    session=AiohttpSession(),
    default=DefaultBotProperties(
        parse_mode=ParseMode.HTML,
        protect_content=True
    )
)
dp = Dispatcher()

# ====== CACHE FOLDER ======
CACHE_DIR = "cache"
os.makedirs(CACHE_DIR, exist_ok=True)

# ====== LEADERBOARD / GAME ======
leaderboard = {}   # user_id: score
user_quiz = {}     # user_id: angka tebak

# ======================
# START
# ======================
@dp.message(F.text == "/start")
async def start(msg: Message):
    await msg.answer(
        "🎧 <b>Bot Musik + Game Seru</b>\n\n"
        "Gunakan:\n"
        "<code>/play judul lagu</code> → Kirim audio\n"
        "<code>/game</code> → Tebak angka 1–5\n"
        "<code>/leaderboard</code> → Cek skor\n"
        "\n⚠️ Lagu maksimal 5 menit / <50MB supaya aman"
    )

# ======================
# PLAY COMMAND (CACHE & CEPAT)
# ======================
async def download_audio(query: str, filepath: str):
    """Download audio pakai yt-dlp <5 menit, convert 64K"""
    cmd = [
        "yt-dlp",
        "-x",
        "--audio-format", "mp3",
        "--audio-quality", "64K",
        "--max-filesize", "50M",  # batasi ukuran
        "-o", filepath,
        f"ytsearch1:{query}"
    ]
    await asyncio.to_thread(subprocess.run, cmd, check=True)

@dp.message(F.text.startswith("/play "))
async def play(msg: Message):
    query = msg.text.replace("/play", "").strip()
    if not query:
        await msg.answer("❌ Masukkan judul lagunya.")
        return

    safe_name = query.replace(" ", "_") + ".mp3"
    filepath = os.path.join(CACHE_DIR, safe_name)

    # Kirim dari cache kalau ada
    if os.path.exists(filepath):
        await msg.answer_audio(
            audio=FSInputFile(filepath),
            caption=f"🎵 <b>{query}</b> (dari cache)"
        )
        return

    status = await msg.answer("🔎 Nyari dan download lagu...")

    try:
        await download_audio(query, filepath)
    except subprocess.CalledProcessError:
        await status.edit_text("❌ Gagal download lagu (besar / tidak ditemukan).")
        return
    except Exception:
        await status.edit_text("❌ Terjadi kesalahan saat download.")
        return

    if not os.path.exists(filepath):
        await status.edit_text("❌ File tidak ditemukan atau terlalu besar (>50MB).")
        return

    await status.edit_text("📤 Kirim lagu...")
    await msg.answer_audio(
        audio=FSInputFile(filepath),
        caption=f"🎵 <b>{query}</b>"
    )

# ======================
# GAME SERU (TEBAK ANGKA + SCORE)
# ======================
@dp.message(F.text == "/game")
async def game_start(msg: Message):
    num = random.randint(1, 5)
    user_quiz[msg.from_user.id] = num
    await msg.answer("🎲 Tebak angka yang aku pikir 1–5!")

@dp.message(F.text.regexp(r"^[1-5]$"))
async def game_answer(msg: Message):
    uid = msg.from_user.id
    if uid not in user_quiz:
        return

    guess = int(msg.text)
    correct = user_quiz[uid]

    if guess == correct:
        await msg.answer(f"🎉 BENAR! Angka {correct}")
        leaderboard[uid] = leaderboard.get(uid, 0) + 1
    else:
        await msg.answer(f"❌ Salah. Angka yang benar {correct}")

    del user_quiz[uid]

# ======================
# LEADERBOARD
# ======================
@dp.message(F.text == "/leaderboard")
async def show_leaderboard(msg: Message):
    if not leaderboard:
        await msg.answer("🏆 Belum ada skor.")
        return
    sorted_lb = sorted(leaderboard.items(), key=lambda x: x[1], reverse=True)
    text = "🏆 <b>Leaderboard</b>\n\n"
    for i, (uid, score) in enumerate(sorted_lb[:10], 1):
        text += f"{i}. User {uid}: {score} poin\n"
    await msg.answer(text)

# ======================
# CLEANUP CACHE (AUTO DELETE LAMA)
# ======================
async def cleanup_cache():
    while True:
        files = sorted(
            [os.path.join(CACHE_DIR, f) for f in os.listdir(CACHE_DIR)],
            key=os.path.getmtime
        )
        # simpan 10 file terakhir, hapus sisanya
        for f in files[:-10]:
            os.remove(f)
        await asyncio.sleep(3600)  # cek setiap 1 jam

# ======================
# MAIN
# ======================
async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    print("BOT FINAL SAFE STARTED (MUSIK <50MB + GAME SERU)")
    # jalankan cleanup cache di background
    asyncio.create_task(cleanup_cache())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
