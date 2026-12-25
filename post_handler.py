import re
import sqlite3
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Settings:
    token: str
    channel: str
    text: str
    keyboard: list[list[dict[str, str]]]


def config(env):
    def required(key):
        value = env.get(key, "").strip()
        if not value:
            raise ValueError(f"Заполните {key} в .env")
        return value

    def button(text, key):
        url = required(key)
        try:
            parsed = urlsplit(url)
            parsed.port
            if parsed.scheme == "https" and parsed.hostname:
                return {"text": text, "url": url}
        except ValueError:
            pass
        raise ValueError(f"Проверьте {key}")

    token = env.get("BOT_TOKEN", "").strip() or env.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ValueError("Укажите BOT_TOKEN или TELEGRAM_BOT_TOKEN")
    channel = required("CHANNEL_ID")
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
        raise ValueError("Проверьте токен Telegram (BOT_TOKEN или TELEGRAM_BOT_TOKEN)")
    if not re.fullmatch(r"-100[0-9]+", channel):
        raise ValueError("Проверьте CHANNEL_ID")

    # Чтобы вернуть сайт и контакты, раскомментируйте эти три строки
    # и обе кнопки ниже. Для них нужен SITE_URL.
    # site = button("Сайт", "SITE_URL")
    # parsed = urlsplit(site["url"])
    # contacts = parsed._replace(path=parsed.path.rstrip("/") + "/contacts", query="", fragment="")
    return Settings(token, channel, required("MESSAGE_TEXT"), [
        [
            # site,
            button("ВКонтакте", "VK_URL"),
        ],
        [
            button("Ютуб", "YOUTUBE_URL"),
            # {"text": "Контакты", "url": contacts.geturl()},
        ],
    ])


class PostHandler:
    def __init__(self, settings, send, file="comments.sqlite"):
        self.settings = settings
        self.send = send
        self.db = sqlite3.connect(file)
        try:
            self.db.execute("CREATE TABLE IF NOT EXISTS posts (id TEXT PRIMARY KEY)")
        except sqlite3.Error:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def __call__(self, update):
        message = update.get("message")
        if not message or not message.get("is_automatic_forward"):
            return
        sender = message.get("sender_chat") or {}
        if str(sender.get("id")) != self.settings.channel:
            return

        chat_id = message["chat"]["id"]
        message_id = message["message_id"]
        album = message.get("media_group_id")
        post_id = f"album-{album}" if album else message_id
        key = f"{self.settings.channel}/{chat_id}/{post_id}"
        if self.db.execute("SELECT 1 FROM posts WHERE id = ?", (key,)).fetchone():
            return

        self.send({
            "chat_id": chat_id,
            "text": self.settings.text,
            "reply_parameters": {
                "message_id": message_id,
                "allow_sending_without_reply": False,
            },
            "reply_markup": {"inline_keyboard": self.settings.keyboard},
        })
        with self.db:
            self.db.execute("INSERT INTO posts VALUES (?)", (key,))
