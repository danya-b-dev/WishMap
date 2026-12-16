import base64
import json
import os
import re
from io import BytesIO

from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
from PIL import Image

BASE_URL = "https://api.giga.chat/v1"
SCOPE = os.environ.get("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")
TEXT_MODEL = os.environ.get("GIGACHAT_MODEL_TEXT", "GigaChat-3-Ultra")
IMAGE_MODEL = os.environ.get("GIGACHAT_MODEL_IMAGE", "GigaChat-3-Lightning")


def _get_client(model: str) -> GigaChat:
    return GigaChat(
        base_url=BASE_URL,
        credentials=os.environ["GIGACHAT_CREDENTIALS"],
        scope=SCOPE,
        model=model,
        verify_ssl_certs=False,
        timeout=60,
    )


def _extract_json(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    return json.loads(match.group(0) if match else cleaned)


def generate_goal_steps(title: str, description: str = "") -> list[dict]:
    prompt = (
        f"Цель пользователя: «{title}».\n"
        f"Описание: «{description or 'нет'}».\n\n"
        "Предложи от 3 до 5 конкретных первых шагов для достижения этой цели. "
        "Верни ответ СТРОГО в формате JSON без пояснений:\n"
        '{"steps": [{"title": "Текст шага", "days": 3}]}'
        "\nГде days — через сколько дней от сегодняшнего дня лучше выполнить шаг (целое число от 1 до 30)."
    )

    with _get_client(TEXT_MODEL) as giga:
        response = giga.chat(prompt).choices[0].message.content

    data = _extract_json(response)
    steps = []
    for item in data.get("steps", [])[:7]:
        step_title = str(item.get("title", "")).strip()
        if step_title:
            days = max(1, min(90, int(item.get("days", 7))))
            steps.append({"title": step_title[:300], "days": days})
    return steps


def improve_goal_smart(title: str, description: str = "") -> dict:
    prompt = (
        f"Исходная цель: «{title}».\n"
        f"Описание: «{description or 'нет'}».\n\n"
        "Сформулируй эту цель по методике SMART (конкретно, измеримо, достижимо, со сроком). "
        "Верни ответ СТРОГО в формате JSON без пояснений:\n"
        '{"title": "Короткий заголовок до 80 символов", "description": "Развёрнутая SMART-формулировка с измеримым результатом и сроком"}'
    )

    with _get_client(TEXT_MODEL) as giga:
        response = giga.chat(prompt).choices[0].message.content

    data = _extract_json(response)
    return {
        "title": str(data.get("title", title)).strip()[:100],
        "description": str(data.get("description", description)).strip(),
    }


def generate_single_goal_image(goal_text: str, style_index: int = 0) -> str | None:
    """Генерирует 1 картинку в одном из стилей и возвращает data-URL в WebP."""
    styles = [
        (
            "эстетичная предметная фотография (крупный план вещей, символизирующих эту цель, "
            "раскладка на столе или в интерьере, БЕЗ людей в кадре), стиль Pinterest, "
            "мягкий естественный свет, чистый кадр без текста и надписей"
        ),
        (
            "вдохновляющая атмосферная сцена или место, связанное с достижением этой цели, "
            "кинематографичный ракурс, уютная цветовая гамма, без букв и текста на изображении"
        ),
        (
            "современная минималистичная иллюстрация в тёплых тонах, чистые геометрические формы, "
            "символический образ цели без людей и без единой буквы"
        ),
        (
            "художественный кадр в стиле пленочной фотографии, мягкое боке, вдохновляющая "
            "атмосфера мечты, без текста и надписей"
        ),
    ]
    style = styles[style_index % len(styles)]

    with _get_client(IMAGE_MODEL) as giga:
        payload = Chat(
            messages=[
                Messages(
                    role=MessagesRole.SYSTEM,
                    content="Ты художник-иллюстратор для доски желаний. На каждый запрос всегда рисуй картинку без какого-либо текста на ней.",
                ),
                Messages(
                    role=MessagesRole.USER,
                    content=f"Нарисуй визуальный образ цели: «{goal_text}». Стиль: {style}.",
                ),
            ],
            function_call="auto",
        )
        content = giga.chat(payload).choices[0].message.content
        img_match = re.search(r'<img\s+src="([^"]+)"', content)
        if not img_match:
            return None

        file_id = img_match.group(1)
        image_data = giga.get_image(file_id)
        raw_bytes = base64.b64decode(image_data.content)

        img = Image.open(BytesIO(raw_bytes)).convert("RGB")
        img.thumbnail((1024, 1024))
        buf = BytesIO()
        img.save(buf, format="WEBP", quality=85)
        b64_webp = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/webp;base64,{b64_webp}"