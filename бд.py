
TOKEN = "6976164022:AAGHgvYsiEPPdH9q8rloO5stCZa2LmaxlRs"
import telebot
from telebot import types
import sqlite3
import os
from tkinter import Tk, filedialog
from cryptography.fernet import Fernet

DB_NAME = "media.db"
KEY_FILE = "secret.key"

# === Шифрование ===
if os.path.exists(KEY_FILE):
    with open(KEY_FILE, "rb") as f:
        key = f.read()
else:
    key = Fernet.generate_key()
    with open(KEY_FILE, "wb") as f:
        f.write(key)

cipher = Fernet(key)

# === База данных ===
conn = sqlite3.connect(DB_NAME, check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT,
    data BLOB
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT,
    data BLOB
)
""")
conn.commit()

# === Функции ===
def save_file_to_db(file_path):
    with open(file_path, "rb") as f:
        file_data = f.read()
    encrypted = cipher.encrypt(file_data)

    if file_path.lower().endswith((".mp4", ".mov", ".avi", ".mkv")):
        cursor.execute("INSERT INTO videos (filename, data) VALUES (?, ?)",
                       (os.path.basename(file_path), encrypted))
    else:
        cursor.execute("INSERT INTO photos (filename, data) VALUES (?, ?)",
                       (os.path.basename(file_path), encrypted))
    conn.commit()

def select_and_save_files():
    root = Tk()
    root.withdraw()
    paths = filedialog.askopenfilenames(
        title="Выберите файлы",
        filetypes=[("Медиа", "*.jpg;*.jpeg;*.png;*.gif;*.bmp;*.mp4;*.mov;*.avi;*.mkv"),
                   ("Все файлы", "*.*")]
    )
    for p in paths:
        save_file_to_db(p)
    print(f"Сохранено файлов: {len(paths)}")

# === Бот ===
bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=["send_video"])
def send_video(message):
    args = message.text.split()
    if len(args) < 2 or not args[1].isdigit():
        bot.reply_to(message, "Используй: /send_video <id>")
        return

    file_id = int(args[1])
    cursor.execute("SELECT filename, data FROM videos WHERE id=?", (file_id,))
    row = cursor.fetchone()

    if not row:
        bot.reply_to(message, "Видео не найдено")
        return

    filename, encrypted_data = row
    decrypted = cipher.decrypt(encrypted_data)

    temp_path = f"temp_{filename}"
    try:
        with open(temp_path, "wb") as f:
            f.write(decrypted)
        with open(temp_path, "rb") as video_file:
            bot.send_video(message.chat.id, video_file, protect_content=True)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@bot.message_handler(commands=["send_photo"])
def send_photo(message):
    args = message.text.split()
    if len(args) < 2 or not args[1].isdigit():
        bot.reply_to(message, "Используй: /send_photo <id>")
        return

    file_id = int(args[1])
    cursor.execute("SELECT filename, data FROM photos WHERE id=?", (file_id,))
    row = cursor.fetchone()

    if not row:
        bot.reply_to(message, "Фото не найдено")
        return

    filename, encrypted_data = row
    decrypted = cipher.decrypt(encrypted_data)

    temp_path = f"temp_{filename}"
    try:
        with open(temp_path, "wb") as f:
            f.write(decrypted)
        with open(temp_path, "rb") as photo_file:
            bot.send_photo(message.chat.id, photo_file, protect_content=True)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@bot.message_handler(commands=["list_videos"])
def list_videos(message):
    cursor.execute("SELECT id, filename FROM videos")
    rows = cursor.fetchall()
    if not rows:
        bot.reply_to(message, "Видео нет")
        return
    text = "\n".join(f"{r[0]} — {r[1]}" for r in rows)
    bot.reply_to(message, f"🎬 Видео:\n{text}")

@bot.message_handler(commands=["list_photos"])
def list_photos(message):
    cursor.execute("SELECT id, filename FROM photos")
    rows = cursor.fetchall()
    if not rows:
        bot.reply_to(message, "Фото нет")
        return
    text = "\n".join(f"{r[0]} — {r[1]}" for r in rows)
    bot.reply_to(message, f"🖼 Фото:\n{text}")

@bot.message_handler(commands=['start', 'send'])
def send_welcome(message):
    """Отправляет приветственное сообщение с кнопками выбора."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    item1 = types.InlineKeyboardButton("🎬 Видео", callback_data='list_videos_inline')
    item2 = types.InlineKeyboardButton("🖼 Фото", callback_data='list_photos_inline')
    markup.add(item1, item2)
    bot.send_message(message.chat.id, "Что вы хотите отправить?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback_inline(call):
    """Обрабатывает нажатия на inline-кнопки."""
    try:
        # Показать список видео
        if call.data == 'list_videos_inline':
            cursor.execute("SELECT id, filename FROM videos")
            rows = cursor.fetchall()
            if not rows:
                bot.answer_callback_query(call.id, "Видео нет в базе данных.")
                return

            markup = types.InlineKeyboardMarkup()
            for row in rows:
                button = types.InlineKeyboardButton(f"{row[0]} — {row[1]}", callback_data=f"send_video_id:{row[0]}")
                markup.add(button)
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                                  text="Выберите видео для отправки:", reply_markup=markup)

        # Показать список фото
        elif call.data == 'list_photos_inline':
            cursor.execute("SELECT id, filename FROM photos")
            rows = cursor.fetchall()
            if not rows:
                bot.answer_callback_query(call.id, "Фото нет в базе данных.")
                return

            markup = types.InlineKeyboardMarkup()
            for row in rows:
                button = types.InlineKeyboardButton(f"{row[0]} — {row[1]}", callback_data=f"send_photo_id:{row[0]}")
                markup.add(button)
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                                  text="Выберите фото для отправки:", reply_markup=markup)

        # Отправить выбранное видео
        elif call.data.startswith('send_video_id:'):
            file_id = int(call.data.split(':')[1])
            cursor.execute("SELECT filename, data FROM videos WHERE id=?", (file_id,))
            row = cursor.fetchone()
            if not row:
                bot.answer_callback_query(call.id, "Видео не найдено")
                return

            filename, encrypted_data = row
            decrypted = cipher.decrypt(encrypted_data)
            temp_path = f"temp_callback_{filename}"
            try:
                with open(temp_path, "wb") as f:
                    f.write(decrypted)
                with open(temp_path, "rb") as video_file:
                    bot.send_video(call.message.chat.id, video_file, protect_content=True)
                bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="✅ Видео отправлено.", reply_markup=None)
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

        # Отправить выбранное фото
        elif call.data.startswith('send_photo_id:'):
            file_id = int(call.data.split(':')[1])
            cursor.execute("SELECT filename, data FROM photos WHERE id=?", (file_id,))
            row = cursor.fetchone()
            if not row:
                bot.answer_callback_query(call.id, "Фото не найдено")
                return

            filename, encrypted_data = row
            decrypted = cipher.decrypt(encrypted_data)
            temp_path = f"temp_callback_{filename}"
            try:
                with open(temp_path, "wb") as f:
                    f.write(decrypted)
                with open(temp_path, "rb") as photo_file:
                    bot.send_photo(call.message.chat.id, photo_file, protect_content=True)
                bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="✅ Фото отправлено.", reply_markup=None)
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

    except Exception as e:
        print(f"Ошибка в обработчике callback: {e}")
        bot.answer_callback_query(call.id, "Произошла ошибка")

if __name__ == "__main__":
    select_and_save_files()
    bot.infinity_polling()