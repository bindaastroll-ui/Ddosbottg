import os
import telebot
from flask import Flask, request
from openai import OpenAI

# 1. Fetch Environment Variables
# These will be pulled from Render's Environment Variables dashboard
BOT_TOKEN = os.getenv("BOT_TOKEN")
HF_TOKEN = os.getenv("HF_TOKEN")
# Render automatically injects this environment variable (e.g., https://your-app.onrender.com)
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL") 

if not BOT_TOKEN or not HF_TOKEN:
    raise ValueError("BOT_TOKEN and HF_TOKEN environment variables must be set.")

# 2. Initialize Flask, Telegram Bot, and OpenAI Client
app = Flask(__name__)
bot = telebot.TeleBot(BOT_TOKEN)

# HuggingFace API connection using the OpenAI Python SDK
client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN,
)

# 3. Telegram Bot Message Handlers
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Hello! I am a bot powered by DeepSeek-R1. Send me a message to get started.")

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    try:
        # Show typing status in Telegram while waiting for the AI response
        bot.send_chat_action(message.chat.id, 'typing')
        
        # Call the HuggingFace / OpenAI API
        chat_completion = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-R1:novita",
            messages=[
                {
                    "role": "user",
                    "content": message.text, # Pass the user's Telegram message to the AI
                },
            ],
        )
        
        # Extract and send the AI's response back to the user
        response_text = chat_completion.choices[0].message.content
        bot.reply_to(message, response_text)
        
    except Exception as e:
        bot.reply_to(message, f"An error occurred: {e}")

# 4. Flask Routes for Telegram Webhook
# Telegram will send POST requests to this secret URL whenever your bot gets a message
@app.route(f'/{BOT_TOKEN}', methods=['POST'])
def receive_update():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

# A simple route to check if your Render app is alive
@app.route('/')
def index():
    return "Bot is successfully running and connected to Render!", 200

# Automatically link Telegram to your Render URL when the app starts
if RENDER_EXTERNAL_URL:
    bot.remove_webhook()
    bot.set_webhook(url=f"{RENDER_EXTERNAL_URL}/{BOT_TOKEN}")

if __name__ == "__main__":
    # This runs when testing locally (Render will use gunicorn instead)
    app.run(host="0.0.0.0", port=int(os.environ.get('PORT', 5000)))
