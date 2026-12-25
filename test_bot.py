import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from dotenv import dotenv_values

from post_handler import PostHandler, config


class BotTests(unittest.TestCase):
    def setUp(self):
        self.settings = config({
            **dotenv_values(".env.example"),
            "BOT_TOKEN": "12:abc",
            "CHANNEL_ID": "-100123",
        })
        self.message = {
            "chat": {"id": -99},
            "message_id": 7,
            "sender_chat": {"id": -100123},
            "is_automatic_forward": True,
        }

    def test_fadehost_token(self):
        env = {
            **dotenv_values(".env.example"),
            "TELEGRAM_BOT_TOKEN": "12:host",
            "CHANNEL_ID": "-100123",
        }
        self.assertEqual(config(env).token, "12:host")
        env["BOT_TOKEN"] = "12:explicit"
        self.assertEqual(config(env).token, "12:explicit")

    def test_reply_and_buttons(self):
        sent = []
        with closing(PostHandler(self.settings, sent.append, ":memory:")) as handle:
            handle({"message": self.message})
            handle({"message": self.message})
        self.assertEqual(len(sent), 1)
        reply = sent[0]
        self.assertEqual(reply["chat_id"], -99)
        self.assertEqual(reply["reply_parameters"], {
            "message_id": 7, "allow_sending_without_reply": False,
        })
        self.assertEqual(reply["text"], "Полезные ссылки")
        self.assertEqual(reply["reply_markup"]["inline_keyboard"], [
            [
                {"text": "Сайт", "url": "https://detiapofeoza.ru"},
                {"text": "ВКонтакте", "url": "https://vk.ru/childrenofapotheosis"},
            ],
            [
                {"text": "Ютуб", "url": "https://www.youtube.com/@deti_apofeoza"},
            ],
        ])

    def test_ignores_edits_manual_forwards_and_other_channels(self):
        with closing(PostHandler(self.settings, lambda _: self.fail(), ":memory:")) as handle:
            handle({"edited_message": self.message})
            handle({"message": dict(self.message, is_automatic_forward=False)})
            handle({"message": dict(self.message, sender_chat={"id": -100456})})

    def test_album_survives_restart(self):
        sent = []
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "comments.sqlite"
            for message_id in (7, 8):
                with closing(PostHandler(self.settings, sent.append, db)) as handle:
                    handle({"message": dict(self.message, message_id=message_id, media_group_id="123")})
        self.assertEqual(len(sent), 1)

    def test_retry_after_send_failure(self):
        from unittest.mock import Mock

        send = Mock(side_effect=[OSError("offline"), None])
        with closing(PostHandler(self.settings, send, ":memory:")) as handle:
            with self.assertRaisesRegex(OSError, "offline"):
                handle({"message": self.message})
            handle({"message": self.message})
            handle({"message": self.message})
        self.assertEqual(send.call_count, 2)
