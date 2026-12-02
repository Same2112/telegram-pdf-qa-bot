import logging
import os
import nest_asyncio
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    CallbackQueryHandler
)
from PyPDF2 import PdfReader
from database import Database
from gigachat_integration import GigaChatIntegration

nest_asyncio.apply()
load_dotenv()

TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
PDF_PATH = "knowledge_base.pdf"

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class TelegramBot:
    def __init__(self):
        self.db = Database()
        self.gigachat = GigaChatIntegration()
        self.knowledge_text = self.load_knowledge_base()
        self.application = Application.builder().token(TELEGRAM_TOKEN).build()

        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        self.application.add_handler(CallbackQueryHandler(self.handle_feedback))

    def load_knowledge_base(self):
        if not os.path.exists(PDF_PATH):
            logger.warning(f"Файл {PDF_PATH} не найден!")
            return ""

        try:
            reader = PdfReader(PDF_PATH)
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
            return text
        except Exception as e:
            logger.error(f"Ошибка чтения PDF: {e}")
            return ""

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "Привет! Я бот, который отвечает на вопросы только из моей базы знаний.\n"
            f"Размер базы знаний: {len(self.knowledge_text)} символов\n\n"
            "Задайте вопрос, и я постараюсь найти ответ в моей базе знаний."
        )

    async def handle_feedback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        user_id = query.from_user.id
        is_helpful = True if query.data == 'helpful_yes' else False

        last_message = self.db.get_last_unrated_message(user_id)
        if last_message:
            record_id = last_message[0]
            self.db.update_feedback(record_id, is_helpful)

        await query.edit_message_text(text="Спасибо за ваш отзыв! Мы учтём его для улучшения бота.")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.message.from_user.id
        question = update.message.text.strip()

        if not question:
            await update.message.reply_text("Пожалуйста, задайте вопрос.")
            return

        if not self.knowledge_text:
            await update.message.reply_text("Извините, база знаний в настоящее время недоступна.")
            self.db.save_conversation(user_id, question, "База знаний недоступна", False)
            return

        await update.message.reply_text("Ищу ответ в базе знаний...")

        answer = await self.gigachat.ask_with_context(question, self.knowledge_text)
        found_in_kb = answer and answer.lower().strip() != "не найдено"

        if found_in_kb:
            record_id = self.db.save_conversation(user_id, question, answer, True)
            await update.message.reply_text(f"Ответ из базы знаний:\n\n{answer}")

            keyboard = [
                [InlineKeyboardButton("👍 Полезно", callback_data='helpful_yes'),
                 InlineKeyboardButton("👎 Не полезно", callback_data='helpful_no')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            context.user_data['last_record_id'] = record_id
            await update.message.reply_text("Этот ответ был полезен?", reply_markup=reply_markup)
        else:
            self.db.save_unanswered_question(question)
            self.db.save_conversation(user_id, question, "Ответ не найден в базе знаний", False)
            await update.message.reply_text(
                "Извините, у меня нет информации по этому вопросу в моей базе знаний. "
                "Я сохраню ваш вопрос и добавлю ответ в будущем."
            )

    def run(self):
        try:
            self.application.run_polling()
        except Exception as e:
            logger.error(f"Ошибка в работе бота: {e}")
        finally:
            logger.info("Бот остановлен")


if __name__ == '__main__':
    bot = TelegramBot()
    bot.run()