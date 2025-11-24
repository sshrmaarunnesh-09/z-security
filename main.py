import logging
import sqlite3
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatPermissions
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext

# ================== CHANGE ONLY THESE 3 LINES ==================
TOKEN = "8377085091:AAFpwy55UHmPCnErzT_3bdKgEYB3QKgUAdM"   # ← Your real bot token
MAIN_GROUP_ID = -1003473321789                            # ← Main study group ID
ADMIN_GROUP_ID = -5083806344                           # ← Admin reports group ID
# ================================================================

BAD_WORDS = ['fuck','chut','bc','mc','gandu','randi','loda','bhosdike','madarchod','behenchod','shit','asshole','cunt','lund','chodu']

DB_NAME = 'study_security.db'   # Replit saves this file permanently forever

logging.basicConfig(level=logging.INFO)

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                 user_id INTEGER PRIMARY KEY,
                 reg_no TEXT UNIQUE NOT NULL,
                 verified INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

# /start in DM
async def start(update: Update, context: CallbackContext):
    await update.message.reply_text(
        "Security Check\n\n"
        "Send your 8-digit coaching registration number only.\n"
        "Example: 20241234\n\n"
        "Exactly 8 numbers, no spaces, no letters."
    )

# Handle reg no in DM
async def handle_reg_no(update: Update, context: CallbackContext):
    user = update.message.from_user
    text = update.message.text.strip()
    
    if not re.fullmatch(r'\d{8}', text):
        await update.message.reply_text("Invalid format!\nSend exactly 8 digits.\nExample: 20241234")
        return
    
    reg_no = text
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE reg_no = ?", (reg_no,))
    if c.fetchone():
        await update.message.reply_text("This reg no is already registered!")
        conn.close()
        return
    
    c.execute("INSERT OR REPLACE INTO users (user_id, reg_no, verified) VALUES (?, ?, 1)", (user.id, reg_no))
    conn.commit()
    conn.close()
    
    await update.message.reply_text("Verified Successfully!\nYou can now send messages & photos in the group")
    
    await context.bot.send_message(ADMIN_GROUP_ID, 
        f"New Verified Student\n"
        f"Name: {user.full_name}\n"
        f"@{user.username if user.username else 'None'}\n"
        f"ID: {user.id}\n"
        f"Reg No: {reg_no}")
    
    # Give limited permissions (text + photos only)
    await context.bot.restrict_chat_member(
        chat_id=MAIN_GROUP_ID,
        user_id=user.id,
        permissions=ChatPermissions(
            can_send_messages=True,
            can_send_media_messages=True,
            can_send_photos=True,
            can_send_videos=False,
            can_send_documents=False,
            can_send_audios=False,
            can_send_voice_notes=False,
            can_send_video_notes=False,
            can_send_polls=False,
            can_send_other_messages=False,
            can_add_web_page_previews=False,
            can_invite_users=True
        )
    )

# New member joins → restrict + DM
async def new_member(update: Update, context: CallbackContext):
    for member in update.message.new_chat_members:
        if member.is_bot: continue
        await context.bot.restrict_chat_member(MAIN_GROUP_ID, member.id, permissions=ChatPermissions())
        keyboard = [[InlineKeyboardButton("Verify Reg No", url=f"t.me/{context.bot.username}")]]
        try:
            await context.bot.send_message(member.id,
                "This is a secure study group\nClick below and send your 8-digit reg no to verify.",
                reply_markup=InlineKeyboardMarkup(keyboard))
        except: pass

# Check every message in main group
async def check_message(update: Update, context: CallbackContext):
    msg = update.message
    if msg.chat_id != MAIN_GROUP_ID or not msg.from_user: return
    
    user_id = msg.from_user.id
    text = (msg.text or msg.caption or "").lower()
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT verified FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    
    if not row or row[0] == 0:
        await msg.delete()
        return
    
    for word in BAD_WORDS:
        if word in text:
            await context.bot.ban_chat_member(MAIN_GROUP_ID, user_id)
            await msg.delete()
            await context.bot.send_message(ADMIN_GROUP_ID,
                f"BANNED for bad word\n"
                f"User: {msg.from_user.full_name} (@{msg.from_user.username})\n"
                f"ID: {user_id}\n"
                f"Message: {msg.text or '[media]'}")
            break

def main():
    init_db()
    app = Application.builder().token(TOKEN).concurrent_updates(True).build()
    
    app.add_handler(CommandHandler("start", start, filters.ChatType.PRIVATE))
    app.add_handler(MessageHandler(filters.TEXT & filters.ChatType.PRIVATE & ~filters.COMMAND, handle_reg_no))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, new_member))
    app.add_handler(MessageHandler(filters.ALL & filters.Chat(MAIN_GROUP_ID), check_message))
    
    print("KOTA STUDY SECURITY BOT IS NOW LIVE 24/7 - DATABASE PERMANENT")
    app.run_polling()

if __name__ == '__main__':
    main()
