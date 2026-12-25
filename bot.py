import json
import logging
import os
import sqlite3
import threading
import time
from contextlib import closing
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from dotenv import load_dotenv

from health import health_server
from post_handler import PostHandler, config


class TelegramError(Exception):
    def __init__(self, method, description, status, delay=None):
        super().__init__(f"{method} — {description}")
        self.status = status
        self.delay = delay


def telegram_api(token, method, body):
    request = Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        response = urlopen(request, timeout=45)
    except HTTPError as error:
        response = error

    with response:
        status = response.code
        try:
            data = json.load(response)
        except (ValueError, UnicodeError) as error:
            raise TelegramError(method, "Некорректный ответ Telegram", status) from error
    if not data["ok"]:
        raise TelegramError(
            method, data["description"], data["error_code"],
            data.get("parameters", {}).get("retry_after"),
        )
    return data["result"]


def poll(token, handle):
    request = {"timeout": 30, "allowed_updates": ["message"]}
    while True:
        try:
            for update in telegram_api(token, "getUpdates", request):
                try:
                    handle(update)
                except TelegramError as error:
                    if error.status not in (400, 403):
                        raise
                    logging.error("Пропущено сообщение %s: %s",
                                  update.get("message", {}).get("message_id"), error)
                request["offset"] = update["update_id"] + 1
        except TelegramError as error:
            if error.status in (401, 404, 409):
                raise
            logging.error("%s", error)
            time.sleep(error.delay or 5)
        except OSError as error:
            logging.error("Ошибка соединения с Telegram (%s)", type(error).__name__)
            time.sleep(5)


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    load_dotenv(".env", encoding="utf-8-sig", interpolate=False)
    try:
        settings = config(os.environ)
        port = int(os.environ.get("PORT") or "10000")

        def send_message(body):
            return telegram_api(settings.token, "sendMessage", body)

        with closing(PostHandler(settings, send_message)) as handle:
            with health_server("0.0.0.0", port) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    logging.info("Запускаю бота для канала %s", settings.channel)
                    poll(settings.token, handle)
                finally:
                    server.shutdown()
                    thread.join()
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError, sqlite3.Error, TelegramError) as error:
        logging.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
