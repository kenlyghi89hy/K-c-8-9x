#!/usr/bin/env python3
"""Bot Facebook Messenger dùng AI API làm bộ não.

Chạy:  python3 bot.py
Cấu hình qua biến môi trường (xem .env.example):
  PAGE_ACCESS_TOKEN  mã truy cập Fanpage (Meta for Developers)
  VERIFY_TOKEN       chuỗi tự đặt, dùng khi khai báo webhook với Meta
  AI_PROVIDER        openai | gemini | claude
  AI_API_KEY         khóa API của nhà cung cấp AI
  AI_MODEL           (tùy chọn) tên model; để trống dùng mặc định
  PORT               cổng HTTP (mặc định 8080)
Kiến thức/giọng điệu của bot nằm trong file knowledge.md cùng thư mục.
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm gì.
"""
import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PAGE_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "doi-chuoi-nay")
AI_PROVIDER = os.environ.get("AI_PROVIDER", "gemini").lower()
AI_API_KEY = os.environ.get("AI_API_KEY", "")
AI_MODEL = os.environ.get("AI_MODEL", "")
PORT = int(os.environ.get("PORT", "8080"))

DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "gemini": "gemini-3.5-flash-lite",
    "claude": "claude-haiku-4-5",
}

_here = os.path.dirname(os.path.abspath(__file__))
try:
    with open(os.path.join(_here, "knowledge.md"), encoding="utf-8") as f:
        SYSTEM_PROMPT = f.read()
except FileNotFoundError:
    SYSTEM_PROMPT = "Bạn là trợ lý bán hàng thân thiện, trả lời ngắn gọn bằng tiếng Việt."

# Lịch sử hội thoại theo từng khách (giữ 12 tin gần nhất)
HISTORY = {}


def http_post_json(url, payload, headers=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def ask_ai(user_id, text):
    history = HISTORY.setdefault(user_id, [])
    history.append({"role": "user", "content": text})
    history = history[-12:]
    HISTORY[user_id] = history
    model = AI_MODEL or DEFAULT_MODELS.get(AI_PROVIDER, "")
    try:
        if AI_PROVIDER == "openai":
            data = http_post_json(
                "https://api.openai.com/v1/chat/completions",
                {"model": model,
                 "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + history},
                {"Authorization": f"Bearer {AI_API_KEY}"},
            )
            reply = data["choices"][0]["message"]["content"]
        elif AI_PROVIDER == "claude":
            data = http_post_json(
                "https://api.anthropic.com/v1/messages",
                {"model": model, "max_tokens": 1024,
                 "system": SYSTEM_PROMPT, "messages": history},
                {"x-api-key": AI_API_KEY, "anthropic-version": "2023-06-01"},
            )
            reply = "".join(b.get("text", "") for b in data.get("content", []))
        else:  # gemini
            contents = [
                {"role": "model" if m["role"] == "assistant" else "user",
                 "parts": [{"text": m["content"]}]}
                for m in history
            ]
            data = http_post_json(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                {"system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                 "contents": contents},
                {"x-goog-api-key": AI_API_KEY},
            )
            reply = data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:  # noqa: BLE001 - bot phải luôn trả lời khách
        print("AI error:", e)
        reply = "Dạ shop đang bận một chút, anh/chị chờ em kiểm tra rồi nhắn lại ngay nhé ạ."
    history.append({"role": "assistant", "content": reply})
    return reply


def send_message(recipient_id, text):
    # Messenger giới hạn 2000 ký tự/tin
    for i in range(0, len(text), 1900):
        http_post_json(
            f"https://graph.facebook.com/v21.0/me/messages?access_token={PAGE_TOKEN}",
            {"recipient": {"id": recipient_id},
             "messaging_type": "RESPONSE",
             "message": {"text": text[i:i + 1900]}},
        )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        # Meta kiểm tra webhook bằng GET kèm hub.challenge
        q = parse_qs(urlparse(self.path).query)
        if q.get("hub.mode", [""])[0] == "subscribe" and \
                q.get("hub.verify_token", [""])[0] == VERIFY_TOKEN:
            body = q.get("hub.challenge", [""])[0].encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Bot dang chay.")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"EVENT_RECEIVED")
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            return
        for entry in data.get("entry", []):
            for event in entry.get("messaging", []):
                sender = event.get("sender", {}).get("id")
                message = event.get("message", {})
                text = message.get("text")
                if sender and text and not message.get("is_echo"):
                    reply = ask_ai(sender, text)
                    try:
                        send_message(sender, reply)
                    except Exception as e:  # noqa: BLE001
                        print("Send error:", e)


if __name__ == "__main__":
    print(f"Bot Messenger chạy ở cổng {PORT}, AI: {AI_PROVIDER}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
