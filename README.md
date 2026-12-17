# KYK Menu Tracker Bot

An automated Telegram bot that tracks and sends daily KYK dormitory dining menus via GitHub Actions.

## Features

- Fetches daily KYK menu data automatically
- Sends formatted menu updates to configured Telegram chats
- Runs on a schedule using GitHub Actions

## Tech Stack

- Python
- Telegram Bot API
- GitHub Actions

## Setup

1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Set the required environment variables (or GitHub Secrets):
   - `TELEGRAM_TOKEN`: Your Telegram Bot API token
   - `TELEGRAM_CHAT_ID`: Target chat ID(s), comma-separated
3. Run the script:
   ```bash
   python kykmenu.py
   ```