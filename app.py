#!/usr/bin/env python3
import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# ====================== КОНФИГУРАЦИЯ ======================

TOKEN_ARMGS = os.environ.get("TOKEN_ARMGS")
SREDA_CHAT_1 = os.environ.get("SREDA_CHAT_1")
SREDA_CHAT_2 = os.environ.get("SREDA_CHAT_2")
SREDA_CHAT_3 = os.environ.get("SREDA_CHAT_3")
SREDA_CHAT_4 = os.environ.get("SREDA_CHAT_4")
SREDA_CHAT_5 = os.environ.get("SREDA_CHAT_5")

if not TOKEN_ARMGS:
    raise ValueError("Ошибка: переменная окружения TOKEN_ARMGS не задана!")

CHAT_MAPPING = {
    'default':     'xxxyy@chat.agent',
    'sreda-chat1': SREDA_CHAT_1,
    'sreda-chat2': SREDA_CHAT_2,
    'sreda-chat3': SREDA_CHAT_3,
    'sreda-chat4': SREDA_CHAT_4,
    'sreda-chat5': SREDA_CHAT_5,
}

# if not sreda-chat1:
#     raise ValueError("Ошибка: переменная окружения sreda-chat1 не задана!")

API_URL = "https://api.armgs.team/bot/v1/messages/sendText/"

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

# ====================== ОТПРАВКА СООБЩЕНИЯ ======================
def send_to_armgs(chat_id: str, text: str):
    if not chat_id:
        chat_id = CHAT_MAPPING['default']

    try:
        payload = {
            "token": TOKEN_ARMGS,
            "chatId": chat_id,
            "text": text
        }
        response = requests.get(API_URL, params=payload, timeout=10)
        
        if response.status_code == 200:
            logging.info(f"✅ Сообщение отправлено в {chat_id}")
        else:
            logging.error(f"❌ Ошибка отправки в {chat_id}: {response.status_code} {response.text}")
    except Exception as e:
        logging.error(f"❌ Исключение при отправке в {chat_id}: {e}")


# ====================== WEBHOOK ======================
@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        data = request.json
        requested_chat = request.args.get('chat', 'default')   # из Alertmanager ?chat=team1

        logging.info(f"Webhook received from receiver: {data.get('receiver')}, chat: {requested_chat}")

        for alert in data.get('alerts', []):
            status = alert.get('status')
            labels = alert.get('labels', {})
            annotations = alert.get('annotations', {})

            instance = labels.get('instance', 'N/A')
            summary = annotations.get('summary', 'Нет summary')
            description = annotations.get('description', 'Нет description')
            description_fixed = annotations.get('description_fixed', 'Нет description_fixed')
            # startsAt = alert.get('startsAt', 'Нет startsAt')
            # endsAt = alert.get('endsAt', 'Нет endsAt')
            
            # ← ВСТАВЬТЕ ЭТОТ БЛОК
            startsAt = alert.get('startsAt')
            endsAt = alert.get('endsAt')
            duration_str = "Нет длительности"
            
            if startsAt and endsAt and endsAt != '0001-01-01T00:00:00Z':
                start_time = datetime.fromisoformat(startsAt.replace('Z', '+00:00'))
                end_time = datetime.fromisoformat(endsAt.replace('Z', '+00:00'))
                duration = end_time - start_time
                duration_str = str(duration)  # "0:05:23"
            # Конец блока

            # Определяем chat_id
            chat_id = CHAT_MAPPING.get(requested_chat, CHAT_MAPPING['default'])

            # Формируем текст сообщения
            if status == 'firing':
                text = (
                    f"‼️ Внимание ‼️\n\n"
                    f"---------\n\n"
                    f"{description}"
                )
            else:
                text = (
                    f"✅ Ошибка устранена ✅\n\n"
                    f"---------\n\n"
                    f"{description_fixed}\n\n"
                    f"Продолжительность {duration_str}"
                )

            send_to_armgs(chat_id, text)

        return jsonify({'status': 'success'}), 200

    except Exception as e:
        logging.error(f"Webhook error: {e}", exc_info=True)
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=9095)
