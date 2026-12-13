"""Daily reminders for the 2027 goals mini app.

Runs from GitHub Actions. Needs two repository secrets:
  BOT_TOKEN - token from @BotFather
  CHAT_ID   - your Telegram user id (the bot can only message you after you press Start)
Usage: python scripts/remind.py morning|evening
"""
import datetime as dt
import json
import os
import sys
import urllib.request

APP_URL = "https://urazovvlv.github.io/goals-2027/"
TZ = dt.timezone(dt.timedelta(hours=5))  # Tashkent
YEAR = 2027

# Same checkpoints as the app's defaults (the bot cannot read the app's storage).
CHECKPOINTS = [
    ("2027-01-10", "IELTS exam"),
    ("2027-01-31", "Ko'mak questions answered"),
    ("2027-02-28", "Bank debt paid off, Ko'mak application submitted"),
    ("2027-03-31", "Q1: weight ~70.5 kg"),
    ("2027-05-31", "Grit opening"),
    ("2027-06-30", "Q2: weight ~73 kg, graduation"),
    ("2027-09-30", "Q3: ~75.5 kg, Grit ≥ $2,000 check"),
    ("2027-12-31", "Year end: 78 kg, Grit $3,000"),
]

HAFTA = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def year_line(today: dt.date) -> str:
    start, end = dt.date(YEAR, 1, 1), dt.date(YEAR, 12, 31)
    if today < start:
        return f"<b>{(start - today).days}</b> days until 2027 — preparation time."
    if today > end:
        return "2027 is complete. Review your results!"
    n = (today - start).days + 1
    return f"<b>Day {n}</b> of 2027 · {(end - today).days} days left."


def next_checkpoint(today: dt.date) -> str:
    for d, title in CHECKPOINTS:
        day = dt.date.fromisoformat(d)
        if day >= today:
            left = (day - today).days
            when = "today" if left == 0 else f"{left} days left"
            return f"🎯 Next checkpoint: <b>{title}</b> ({when})"
    return ""


def build(kind: str, today: dt.date) -> str:
    wd = today.weekday()  # Mon=0
    lines = []
    if kind == "morning":
        lines.append(f"☀️ <b>Good morning!</b> {HAFTA[wd]}")
        lines.append(year_line(today))
        if wd == 4:
            lines.append("🕌 Today is <b>Friday</b> — don't miss the Friday prayer.")
        if wd == 6:
            lines.append("⚖️ Sunday: <b>weigh yourself</b> this morning and log it in the app.")
        if today.day == 1:
            lines.append("💰 New month: log last month's <b>income</b> (Grit, targeting).")
        cp = next_checkpoint(today)
        if cp:
            lines.append(cp)
        lines.append("\nToday's intention: all 5 prayers, some reading, and one step toward your goals.")
    else:
        lines.append("🌙 <b>End of the day</b>")
        lines.append("Check off today's prayers, gym, reading, Qur'an and language practice.")
        if wd == 6:
            lines.append("\n📋 Week review: where did you move forward, and where did you fall behind?")
        lines.append("\nTomorrow is a new day. Rest well 🤍")
    return "\n".join(lines)


def send(text: str, kind: str = "evening") -> None:
    token = os.environ["BOT_TOKEN"].strip()
    chat_id = os.environ["CHAT_ID"].strip()
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
        "reply_markup": {"inline_keyboard": [[{"text": "📱 Open the app", "web_app": {"url": APP_URL}}]]
                         + ([[{"text": "✨ Daily vision", "web_app": {"url": APP_URL + "?open=vision"}}]] if kind == "morning" else [])},
    }
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        body = json.loads(r.read())
        if not body.get("ok"):
            raise SystemExit(f"Telegram error: {body}")
    print("sent")


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "morning"
    today = dt.datetime.now(TZ).date()
    text = build(kind, today)
    if os.environ.get("DRY_RUN"):
        print(text)
    else:
        send(text, kind)
