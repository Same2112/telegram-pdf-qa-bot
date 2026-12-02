import requests
import logging
import os
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)
GIGACHAT_API_KEY = os.getenv('GIGACHAT_API_KEY')


class GigaChatIntegration:
    def __init__(self):
        self.token = None

    def get_token(self):
        url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        headers = {
            'Authorization': f'Bearer {GIGACHAT_API_KEY}',
            'RqUID': '6f0b1291-c7f3-43c6-bb2e-9f3efb2dc98e',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        data = {'scope': 'GIGACHAT_API_PERS'}

        try:
            response = requests.post(url, headers=headers, data=data, verify=False)
            if response.status_code == 200:
                self.token = response.json().get('access_token')
                return self.token
            logger.error(f"Ошибка получения токена: {response.status_code}")
            return None
        except Exception as e:
            logger.error(f"Ошибка при запросе токена: {e}")
            return None

    async def ask_with_context(self, question, context):
        if not self.token:
            self.get_token()
            if not self.token:
                return None

        url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
        headers = {
            'Authorization': f'Bearer {self.token}',
            'Content-Type': 'application/json'
        }

        messages = [
            {
                "role": "system",
                "content": "Ты помощник, который отвечает только на вопросы, ответы на которые есть в предоставленном контексте. "
                           "Если ответа нет в контексте, отвечай строго 'не найдено' без дополнительных объяснений."
            },
            {
                "role": "user",
                "content": f"Контекст: {context}\n\nВопрос: {question}"
            }
        ]

        payload = {
            "model": "GigaChat",
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 3000
        }

        try:
            response = requests.post(url, headers=headers, json=payload, verify=False)
            response.raise_for_status()
            return response.json()['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"Ошибка GigaChat: {e}")
            return None