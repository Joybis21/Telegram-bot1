from flask import Flask
import threading

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is alive"

def run_web():

    app.run(host='0.0.0.0', port=10000)

thread = threading.Thread(target=run_web)
thread.daemon = True
thread.start()

import os
import time
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TELEGRAM_BOT_TOKEN = ("9019485544:AAEZO1N09aHqTX-BQJU6T77iP98lJrV1iA8")
KLING_API_KEY = "api-key-kling-3BOfd1ml3iAh6AUSVD5NHCoGm5aMgyXdju-fzdNxS5E"
KLING_CREATE_URL = "https://api.klingai.com/v1/videos/text2video"
KLING_STATUS_URL = "https://api.klingai.com/v1/videos"


def request_kling_video(prompt: str) -> dict:
    headers = {
        "Authorization": f"Bearer {KLING_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": prompt,
        "duration": "5","model_name": "kling_v3"
    }
    response = requests.post(KLING_CREATE_URL, json=payload, headers=headers, timeout=60)
    response.raise_for_status()
    return response.json()


def get_kling_status(task_id: str) -> dict:
    headers = {
        "Authorization": f"Bearer {KLING_API_KEY}",
        "Content-Type": "application/json",
    }
    response = requests.get(f"{KLING_STATUS_URL}/{task_id}", headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "नमस्ते! वीडियो बनाने के लिए /video <prompt> भेजें।\n"
        "उदाहरण: /video a sun over mountains"
    )


async def generate_video_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = (
        " ".join(context.args).strip()
        if context.args
        else (update.message.text or "").strip()
    )
    if not prompt:
        await update.message.reply_text(
            "Please provide a prompt, e.g. /video a sun over mountains"
        )
        return

    status_msg = await update.message.reply_text(
        "Submitting your video request to Kling AI..."
    )

    try:
        data = request_kling_video(prompt)
        task_id = data.get("data", {}).get("task_id")
        if not task_id:
            await status_msg.edit_text(f"Task ID नहीं मिला: {data}")
            return

        await status_msg.edit_text(f"Request submitted. Task ID: {task_id}\nProcessing...")

        video_url = None
        for _ in range(30):
            time.sleep(10)
            status_data = get_kling_status(task_id)
            task_info = status_data.get("data", {})
            state = task_info.get("task_status")

            if state == "succeed":
                videos = task_info.get("task_result", {}).get("videos", [])
                if videos:
                    video_url = videos[0].get("url")
                break
            if state == "failed":
                await status_msg.edit_text(
                    f"Video generation failed: {task_info.get('task_status_msg', 'Unknown error')}"
                )
                return

        if video_url:
            await update.message.reply_video(video=video_url, caption=prompt)
            await status_msg.delete()
        else:
            await status_msg.edit_text("Timed out waiting for video.")
    except Exception as exc:
        await status_msg.edit_text(f"Error: {exc}")


def main():
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("video", generate_video_handler))
    app.run_polling()


if __name__ == "__main__":
    main()
