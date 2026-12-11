"""Tell the owner who pressed Start in the bot.

Runs from GitHub Actions. The repo is public, so this script never prints
names or IDs to the log; it only sends them privately to CHAT_ID.
Telegram keeps unread updates for 24 hours; reading them with an offset
marks them as read, so no state file is needed.
"""
import datetime as dt
import html
import json
import os
import urllib.parse
import urllib.request

TOKEN = os.environ["BOT_TOKEN"].strip()
OWNER = int(os.environ["CHAT_ID"].strip())
TZ = dt.timezone(dt.timedelta(hours=5))  # Tashkent
API = f"https://api.telegram.org/bot{TOKEN}/"


def call(method, **params):
    data = json.dumps(params).encode()
    req = urllib.request.Request(API + method, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}")


def main():
    res = call("getUpdates", timeout=0, allowed_updates=["message"])
    if not res.get("ok"):
        print("getUpdates failed:", res.get("error_code"), res.get("description", "")[:80])
        raise SystemExit(1)
    updates = res.get("result", [])
    seen, starts = set(), []
    for u in updates:
        m = u.get("message") or {}
        text = (m.get("text") or "").strip()
        user = m.get("from") or {}
        uid = user.get("id")
        if not text.startswith("/start") or not uid or uid == OWNER or uid in seen:
            continue
        seen.add(uid)
        starts.append((m.get("date", 0), user))
    if updates:
        call("getUpdates", offset=updates[-1]["update_id"] + 1, timeout=0)
    print(f"updates: {len(updates)}, new starts: {len(starts)}")
    if not starts:
        return
    lines = ["👤 <b>New people pressed Start</b>" if len(starts) > 1 else "👤 <b>Someone pressed Start</b>"]
    for ts, user in sorted(starts, key=lambda x: x[0]):
        name = " ".join(x for x in [user.get("first_name"), user.get("last_name")] if x) or "No name"
        when = dt.datetime.fromtimestamp(ts, TZ).strftime("%b %d, %H:%M")
        uname = f" (@{html.escape(user['username'])})" if user.get("username") else ""
        lines.append(f"• {html.escape(name)}{uname} · ID <code>{user['id']}</code> · {when}")
    lines.append("\nThey only see the locked screen; your goals stay private.")
    out = call("sendMessage", chat_id=OWNER, text="\n".join(lines), parse_mode="HTML")
    if not out.get("ok"):
        print("sendMessage failed:", out.get("error_code"))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
