import os

from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()

POLL_SECONDS = 120
DB_PATH = "jobs_seen.db"
MAX_SEND = max(1, int(os.getenv("MAX_SEND", "1")))

GITHUB_API = "https://api.github.com"

ROLE_ID_LOVES = int(os.getenv("ROLE_ID_LOVES_NOTIFICATIONS", "0"))

SIMPLIFY_CHANNEL_ID = int(os.getenv("SIMPLIFY_CHANNEL_ID", os.getenv("CHANNEL_ID", "0")))
SIMPLIFY_ROLE_ID = int(os.getenv("ROLE_ID_JOB_SIMPLIFY", "0"))
