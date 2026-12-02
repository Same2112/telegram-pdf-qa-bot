import sqlite3
import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)
DB_PATH = "bot_database.db"


class Database:
    def __init__(self):
        self.conn = None
        self.init_db()

    def init_db(self):
        try:
            self.conn = sqlite3.connect(DB_PATH)
            cursor = self.conn.cursor()

            cursor.execute('''
            CREATE TABLE IF NOT EXISTS unanswered_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )''')

            cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT,
                is_helpful BOOLEAN,
                found_in_kb BOOLEAN,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )''')

            self.conn.commit()
        except Exception as e:
            logger.error(f"Ошибка при инициализации базы данных: {e}")
        finally:
            self.close_connection()

    def get_connection(self):
        if not self.conn:
            self.conn = sqlite3.connect(DB_PATH)
        return self.conn

    def close_connection(self):
        if self.conn:
            self.conn.close()
            self.conn = None

    def save_conversation(self, user_id, question, answer=None, found_in_kb=None):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''INSERT INTO conversation_history 
                   (user_id, question, answer, found_in_kb) 
                   VALUES (?, ?, ?, ?)''',
                (user_id, question, answer, found_in_kb)
            )
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            logger.error(f"Ошибка при сохранении диалога: {e}")
            return None

    def update_feedback(self, record_id, is_helpful):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''UPDATE conversation_history 
                   SET is_helpful = ?
                   WHERE id = ?''',
                (is_helpful, record_id)
            )
            conn.commit()
        except Exception as e:
            logger.error(f"Ошибка при обновлении feedback: {e}")

    def save_unanswered_question(self, question):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO unanswered_questions (question) VALUES (?)",
                (question,)
            )
            conn.commit()
            logger.info(f"Сохранен неотвеченный вопрос: {question}")
        except Exception as e:
            logger.error(f"Ошибка при сохранении вопроса: {e}")

    def get_last_unrated_message(self, user_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                '''SELECT id FROM conversation_history 
                   WHERE user_id = ? AND is_helpful IS NULL
                   ORDER BY timestamp DESC LIMIT 1''',
                (user_id,)
            )
            return cursor.fetchone()
        except Exception as e:
            logger.error(f"Ошибка при получении последнего сообщения: {e}")
            return None