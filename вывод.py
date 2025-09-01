import telebot
import os

# Замените 'YOUR_BOT_TOKEN' на токен вашего бота.
# Вы можете получить его у @BotFather в Telegram.
BOT_TOKEN = '6976164022:AAGHgvYsiEPPdH9q8rloO5stCZa2LmaxlRs'

# Создание экземпляра бота
bot = telebot.TeleBot(BOT_TOKEN)

# Директория для хранения файлов.
# Бот будет сохранять все полученные медиафайлы сюда.
MEDIA_DIR = 'media_files'
if not os.path.exists(MEDIA_DIR):
    os.makedirs(MEDIA_DIR)


# Обработчик команды /start
@bot.message_handler(commands=['start'])
def send_welcome(message):
    """
    Отправляет приветственное сообщение и объясняет, как использовать бота.
    """
    bot.reply_to(message, "Привет! Отправьте мне фото или видео, и я сохраню их. "
                          "Чтобы получить все сохраненные файлы, используйте команду /send_all.")


# Обработчик для фото
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    """
    Сохраняет фото, отправленное пользователем.
    """
    try:
        # Получение ID файла. Бот всегда получает несколько размеров фото,
        # поэтому мы берем самый большой (последний в списке).
        file_id = message.photo[-1].file_id
        # Получение информации о файле
        file_info = bot.get_file(file_id)
        downloaded_file = bot.download_file(file_info.file_path)

        # Создание уникального имени файла
        file_name = f"{file_id}.jpg"
        file_path = os.path.join(MEDIA_DIR, file_name)

        # Запись файла на диск
        with open(file_path, 'wb') as new_file:
            new_file.write(downloaded_file)

        bot.reply_to(message, "Фото успешно сохранено!")
        print(f"Сохранено фото: {file_path}")
    except Exception as e:
        bot.reply_to(message, f"Произошла ошибка при сохранении фото: {e}")
        print(f"Ошибка при сохранении фото: {e}")


# Обработчик для видео
@bot.message_handler(content_types=['video'])
def handle_video(message):
    """
    Сохраняет видео, отправленное пользователем.
    """
    try:
        file_id = message.video.file_id
        file_info = bot.get_file(file_id)
        downloaded_file = bot.download_file(file_info.file_path)

        # Создание уникального имени файла
        file_name = f"{file_id}.mp4"
        file_path = os.path.join(MEDIA_DIR, file_name)

        # Запись файла на диск
        with open(file_path, 'wb') as new_file:
            new_file.write(downloaded_file)

        bot.reply_to(message, "Видео успешно сохранено!")
        print(f"Сохранено видео: {file_path}")
    except Exception as e:
        bot.reply_to(message, f"Произошла ошибка при сохранении видео: {e}")
        print(f"Ошибка при сохранении видео: {e}")


# Обработчик команды /send_all
@bot.message_handler(commands=['send_all'])
def send_all_media(message):
    """
    Отправляет все сохраненные медиафайлы пользователю.
    """
    try:
        # Проверка, есть ли сохраненные файлы
        if not os.listdir(MEDIA_DIR):
            bot.reply_to(message, "Нет сохраненных фото или видео.")
            return

        bot.reply_to(message, "Отправляю все сохраненные медиафайлы...")

        # Отправка фото
        for file_name in os.listdir(MEDIA_DIR):
            file_path = os.path.join(MEDIA_DIR, file_name)

            if file_name.endswith('.jpg'):
                with open(file_path, 'rb') as photo:
                    bot.send_photo(message.chat.id, photo, caption=f"Ваше фото: {file_name}")
            elif file_name.endswith('.mp4'):
                with open(file_path, 'rb') as video:
                    bot.send_video(message.chat.id, video, caption=f"Ваше видео: {file_name}")

        bot.send_message(message.chat.id, "Все файлы отправлены.")
        print("Все файлы отправлены.")
    except Exception as e:
        bot.reply_to(message, f"Произошла ошибка при отправке файлов: {e}")
        print(f"Ошибка при отправке файлов: {e}")


# Запуск бота
print("Бот запущен...")
bot.polling(non_stop=True)
