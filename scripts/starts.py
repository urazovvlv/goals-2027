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


def lookup(uid):
    r = call("getChat", chat_id=int(uid))
    if not r.get("ok"):
        print("getChat failed:", r.get("error_code"))
        call("sendMessage", chat_id=OWNER, text=f"Could not look up ID {int(uid)}: Telegram returned no profile.")
        return
    c = r["result"]
    rows = [("First name", c.get("first_name")), ("Last name", c.get("last_name")),
            ("Username", "@" + c["username"] if c.get("username") else None), ("Bio", c.get("bio"))]
    text = [f"🔎 <b>Profile for ID</b> <code>{int(uid)}</code>"]
    text += [f"{k}: {html.escape(str(v))}" for k, v in rows if v]
    if len(text) == 1:
        text.append("No name, username or bio is visible.")
    text.append(f'<a href="tg://user?id={int(uid)}">Open profile</a>')
    call("sendMessage", chat_id=OWNER, text="\n".join(text), parse_mode="HTML")
    print("lookup sent")


def main():
    if os.environ.get("LOOKUP_ID", "").strip():
        lookup(os.environ["LOOKUP_ID"].strip())
        return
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
        lines.append(f"• <a href=\"tg://user?id={user['id']}\">{html.escape(name)}</a>{uname} · ID <code>{user['id']}</code> · {when}")
    lines.append("\nThey only see the locked screen; your goals stay private.")
    out = call("sendMessage", chat_id=OWNER, text="\n".join(lines), parse_mode="HTML")
    if not out.get("ok"):
        print("sendMessage failed:", out.get("error_code"))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
