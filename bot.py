
import os, json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, ConversationHandler, filters

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))  # Ningalude Telegram user ID
SONGS_FILE = "songs.json"

def load_songs():
    if not os.path.exists(SONGS_FILE):
        return []
    with open(SONGS_FILE, encoding="utf-8") as f:
        return json.load(f)

def save_songs(songs):
    with open(SONGS_FILE, "w", encoding="utf-8") as f:
        json.dump(songs, f, ensure_ascii=False, indent=2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = [[InlineKeyboardButton("💿 Albums", callback_data="albums:0")],[InlineKeyboardButton("🎵 All Songs", callback_data="songs:0")]]
    await update.message.reply_text("🎧 Music Bot\n\nAlbum select cheyyu, aa album-ile songs kaanam 👇", reply_markup=InlineKeyboardMarkup(kb))

async def songs_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    page = int(query.data.split(":")[1])
    songs = load_songs()
    if not songs:
        await query.message.reply_text("Songs onnum add cheythittilla.")
        return
    per_page = 10
    start_i = page * per_page
    page_songs = songs[start_i:start_i+per_page]
    kb = [[InlineKeyboardButton(f"🎵 {s['title']}", callback_data=f"song:{s['id']}")] for s in page_songs]
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"songs:{page-1}"))
    if start_i + per_page < len(songs):
        nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"songs:{page+1}"))
    if nav:
        kb.append(nav)
    await query.message.reply_text(f"🎵 Songs ({len(songs)})\nOro song click cheythal Download link kittum 👇", reply_markup=InlineKeyboardMarkup(kb))


def album_list():
    seen=[]
    for s in load_songs():
        a=(s.get("album") or "Unknown Album").strip()
        if a.lower() not in [x.lower() for x in seen]:
            seen.append(a)
    return seen

async def albums(update, context):
    query=update.callback_query; await query.answer()
    page=int(query.data.split(":")[1]); albs=album_list()
    if not albs:
        await query.message.reply_text("Albums onnum illa. Admin audio upload cheythal album automatic aayi varum."); return
    per=10; chunk=albs[page*per:(page+1)*per]
    kb=[[InlineKeyboardButton(f"💿 {a}", callback_data=f"album:{page*per+i}")] for i,a in enumerate(chunk)]
    nav=[]
    if page>0: nav.append(InlineKeyboardButton("⬅️ Prev",callback_data=f"albums:{page-1}"))
    if (page+1)*per < len(albs): nav.append(InlineKeyboardButton("Next ➡️",callback_data=f"albums:{page+1}"))
    if nav: kb.append(nav)
    await query.message.reply_text(f"💿 Albums ({len(albs)})\nAlbum click cheyyu 👇",reply_markup=InlineKeyboardMarkup(kb))

async def album_songs(update, context):
    query=update.callback_query; await query.answer()
    idx=int(query.data.split(":")[1]); albs=album_list()
    if idx>=len(albs):
        await query.message.reply_text("Album kandilla."); return
    album=albs[idx]
    songs=[s for s in load_songs() if (s.get("album") or "Unknown Album").strip().lower()==album.lower()]
    kb=[[InlineKeyboardButton(f"🎵 {s['title']}",callback_data=f"song:{s['id']}")] for s in songs]
    kb.append([InlineKeyboardButton("⬅️ Back to Albums",callback_data="albums:0")])
    await query.message.reply_text(f"💿 {album}\n🎵 Songs ({len(songs)})\nSong click cheythal Download kittum 👇",reply_markup=InlineKeyboardMarkup(kb))

async def song_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    song_id = int(query.data.split(":")[1])
    song = next((s for s in load_songs() if s["id"] == song_id), None)
    if not song:
        await query.message.reply_text("Song kandilla.")
        return
    caption = (f"🎵 *{song['title']}*\n"
               f"🎬 Album/Movie: {song.get('album','-')}\n"
               f"🎤 Artist: {song.get('artist','-')}\n"
               f"🎼 Music Director: {song.get('music','-')}")
    if song.get("file_id"):
        kb = [[InlineKeyboardButton("⬇️ Download Song", callback_data=f"download:{song['id']}")],[InlineKeyboardButton("⬅️ Back to Albums", callback_data="albums:0")]]
    else:
        kb = [[InlineKeyboardButton("⬇️ Download Song", url=song["download_url"])],[InlineKeyboardButton("⬅️ Back to Albums", callback_data="albums:0")]]
    if song.get("image_url"):
        await query.message.reply_photo(photo=song["image_url"], caption=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))
    else:
        await query.message.reply_text(caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))


TITLE, ALBUM, ARTIST, MUSIC, IMAGE = range(5)
async def upload_cmd(update, context):
    if ADMIN_ID and update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("🔒 Only for Admin"); return
    context.user_data["pending"]={}; context.user_data["step"]="audio"
    await update.message.reply_text("🎵 Song upload cheyyan audio file ayachu thaa:")

async def audio_received(update, context):
    if context.user_data.get("step") != "audio":
        await update.message.reply_text("Song upload cheyyan /upload command ayakkuka."); return
    if ADMIN_ID and update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("🔒 Only for Admin"); return
    audio = update.message.audio or update.message.document
    context.user_data["pending"] = {"file_id": audio.file_id}
    await update.message.reply_text("🎵 Audio kitti!\n\nSong Title ayachu thaa:"); return TITLE
async def get_title(update, context):
    context.user_data["pending"]["title"]=update.message.text.strip(); await update.message.reply_text("🎬 Album/Movie name ayachu thaa:"); return ALBUM
async def get_album(update, context):
    pending=context.user_data.pop("pending"); context.user_data.pop("step",None)
    pending["album"]=update.message.text.strip(); pending["artist"]=""; pending["music"]=""; pending["image_url"]=""; pending["download_url"]=""
    songs=load_songs(); pending["id"]=max([s["id"] for s in songs],default=0)+1; songs.append(pending); save_songs(songs)
    await update.message.reply_text(f"✅ Song add cheythu: {pending['title']}\n💿 Album: {pending['album']}\n\n/start click cheythu Albums nokku")
async def get_artist(update, context):
    context.user_data["pending"]["artist"]=update.message.text.strip(); await update.message.reply_text("🎼 Music Director name ayachu thaa:"); return MUSIC
async def get_music(update, context):
    context.user_data["pending"]["music"]=update.message.text.strip(); await update.message.reply_text("🖼️ Image Link ayachu thaa. Illenkil 'skip' ayachu thaa:"); return IMAGE
async def get_image(update, context):
    text=update.message.text.strip(); pending=context.user_data.pop("pending")
    pending["image_url"]="" if text.lower()=="skip" else text; pending["download_url"]=""
    songs=load_songs(); pending["id"]=max([s["id"] for s in songs],default=0)+1; songs.append(pending); save_songs(songs)
    await update.message.reply_text(f"✅ Song add cheythu: {pending['title']}"); return ConversationHandler.END
async def cancel(update, context):
    context.user_data.pop("pending",None); await update.message.reply_text("Cancel cheythu."); return ConversationHandler.END
async def download_song(update, context):
    query=update.callback_query; await query.answer("Song ayakkunnu...")
    song=next((s for s in load_songs() if s["id"]==int(query.data.split(":")[1])),None)
    if song and song.get("file_id"):
        await query.message.reply_audio(audio=song["file_id"],title=song["title"],performer=song.get("artist",""),caption=f"🎵 {song['title']}")

# Admin mathram: /addsong Title | Album | Artist | Music Director | Image Link | Download Link
async def addsong(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if ADMIN_ID and update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("Admin mathrame song add cheyyan pattu.")
        return
    text = update.message.text.replace("/addsong", "", 1).strip()
    parts = [p.strip() for p in text.split("|")]
    if len(parts) != 6:
        await update.message.reply_text("Format:\n/addsong Title | Album | Artist | Music Director | Image Link | Download Link")
        return
    songs = load_songs()
    new_id = max([s["id"] for s in songs], default=0) + 1
    songs.append({"id": new_id, "title": parts[0], "album": parts[1], "artist": parts[2], "music": parts[3], "image_url": parts[4], "download_url": parts[5]})
    save_songs(songs)
    await update.message.reply_text(f"✅ Song add cheythu: {parts[0]}")

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Ningalude Telegram ID: {update.effective_user.id}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("songs", start))
    app.add_handler(CommandHandler("addsong", addsong))
    app.add_handler(CommandHandler("upload", upload_cmd))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CallbackQueryHandler(albums, pattern=r"^albums:"))
    app.add_handler(CallbackQueryHandler(album_songs, pattern=r"^album:"))
    app.add_handler(CallbackQueryHandler(songs_list, pattern=r"^songs:"))
    app.add_handler(CallbackQueryHandler(song_detail, pattern=r"^song:"))
    app.add_handler(CallbackQueryHandler(download_song, pattern=r"^download:"))
    app.add_handler(ConversationHandler(entry_points=[MessageHandler(filters.AUDIO | filters.Document.AUDIO, audio_received)],states={TITLE:[MessageHandler(filters.TEXT & ~filters.COMMAND,get_title)],ALBUM:[MessageHandler(filters.TEXT & ~filters.COMMAND,get_album)],ARTIST:[MessageHandler(filters.TEXT & ~filters.COMMAND,get_artist)],MUSIC:[MessageHandler(filters.TEXT & ~filters.COMMAND,get_music)],IMAGE:[MessageHandler(filters.TEXT & ~filters.COMMAND,get_image)]},fallbacks=[CommandHandler("cancel",cancel)]))
    port = int(os.getenv("PORT", "10000"))
    external_url = os.getenv("RENDER_EXTERNAL_URL", "")
    print("Bot running...")
    if external_url:
        app.run_webhook(listen="0.0.0.0", port=port, url_path=BOT_TOKEN,
                        webhook_url=f"{external_url}/{BOT_TOKEN}", drop_pending_updates=True)
    else:
        app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
