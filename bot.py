import json, os, asyncio, datetime, random, hashlib
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatPermissions
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")

def load(f, d):
    if os.path.exists(f):
        try:
            with open(f) as x: return json.load(x)
        except: return d
    return d
def save(f, data):
    with open(f, "w") as x: json.dump(data, x, indent=2)

DATA = load("data.json", {
    "propose": {"s1": None, "s2": None, "text": "She Rejected You 💔"},
    "kiss": {"s1": None, "s2": None, "text": "She Kissed You 😘"},
    "slap": {"s1": None, "s2": None, "text": "Slapped You 😂"},
    "hug": {"s1": None, "s2": None, "text": "Hugged You 🤗"},
    "call": {"p1": None, "msg2": "She Rejected Your Call 💔", "s3": None, "msg4": "She Blocked You For 5 Min 🚫"},
    "welcome": {"photo": None, "caption": "Welcome {name} to {group} ❤️", "owner": "https://t.me/owner"},
    "rules": "Abhi Rules set nahi huye. Admin /SetRules se set kare.",
    "gm": None, "gn": None, "qr": None, "social": None,
    "warns": {}, "chats": [], "group_count": {}
})
def save_data(): save("data.json", DATA)

CALL_COUNT = {}
BLOCKED = {}

async def is_admin(update):
    m = await update.effective_chat.get_member(update.effective_user.id)
    return m.status in ["creator", "administrator"]

def mention(user):
    return f"@{user.username}" if user.username else f"[{user.first_name}](tg://user?id={user.id})"

def count_group(chat_id):
    DATA["group_count"][str(chat_id)] = DATA["group_count"].get(str(chat_id), 0) + 1
    save_data()

# ---------- START ----------
async def start(update, context):
    if str(update.effective_chat.id) not in DATA["chats"]:
        DATA["chats"].append(str(update.effective_chat.id)); save_data()
    await update.message.reply_text(
        "👋 *CreationAnime Group Bot* ✨\n\n"
        "Fun: /Propose /Kiss /Slap /Hug /Call /Love /Truth /Dare\n"
        "Group: /Setphoto /Setcap /Setowner /SetGm /Gm /SetGn /Gn /Qr /Social /Rules /Id /Group /Pin\n"
        "Admin: /Pset /Kset /Sset /Hset /Cset /SQr /Setso /SetRules /Bcast /Warn /Unwarn /Ban /Unban /Mute /Unmute",
        parse_mode="Markdown")

# ---------- FUN SYSTEM - Propose / Kiss / Slap / Hug ----------
async def set_fun(update, context, key, name):
    if not await is_admin(update):
        await update.message.reply_text("❌ Sirf Admin!"); return
    if update.message.reply_to_message and update.message.reply_to_message.sticker:
        if context.args and context.args[0] in ["1", "2"]:
            DATA[key][f"s{context.args[0]}"] = update.message.reply_to_message.sticker.file_id; save_data()
            await update.message.reply_text(f"✅ {name} Sticker {context.args[0]} set!"); return
    if context.args:
        DATA[key]["text"] = " ".join(context.args); save_data()
        await update.message.reply_text(f"✅ {name} Text: {DATA[key]['text']}"); return
    await update.message.reply_text(f"Use: /{name}set 1 /{name}set 2 /{name}set Tumhara Text")

async def do_fun(update, context, key):
    count_group(update.effective_chat.id)
    d = DATA[key]
    if not d["s1"] or not d["s2"]:
        await update.message.reply_text("❌ Admin ne set nahi kiya"); return
    m1 = await update.message.reply_sticker(d["s1"])
    await asyncio.sleep(3)
    try: await m1.delete()
    except: pass
    await update.message.reply_sticker(d["s2"])
    target = ""
    if update.message.reply_to_message:
        target = f" to {mention(update.message.reply_to_message.from_user)}"
    await update.message.reply_text(f"{mention(update.effective_user)}{target} {d['text']}", parse_mode="Markdown")

async def pset(update, context): await set_fun(update, context, "propose", "P")
async def propose(update, context): await do_fun(update, context, "propose")
async def kset(update, context): await set_fun(update, context, "kiss", "K")
async def kiss(update, context): await do_fun(update, context, "kiss")
async def sset(update, context): await set_fun(update, context, "slap", "S")
async def slap(update, context): await do_fun(update, context, "slap")
async def hset(update, context): await set_fun(update, context, "hug", "H")
async def hug(update, context): await do_fun(update, context, "hug")

# ---------- LOVE / TRUTH / DARE ----------
async def love(update, context):
    count_group(update.effective_chat.id)
    if not update.message.reply_to_message:
        await update.message.reply_text("Kisi pe reply karke /Love likho ❤️"); return
    u1 = update.effective_user.username or update.effective_user.first_name
    u2 = update.message.reply_to_message.from_user.username or update.message.reply_to_message.from_user.first_name
    h = hashlib.md5(f"{u1}{u2}".encode()).hexdigest()
    pct = int(h[:2], 16) % 101
    await update.message.reply_text(f"❤️ {mention(update.effective_user)} + {mention(update.message.reply_to_message.from_user)}\nLove = *{pct}%* {'🔥 Perfect Match!' if pct>80 else '😅 Thoda Try Karo'}", parse_mode="Markdown")

TRUTHS = ["Tumhara crush kaun hai? 😏", "Last baar kab roye the?", "Sabse embarrassing moment kya tha?", "Kisi ko stalk kiya hai? 👀", "Phone ka last search kya tha?"]
DARES = ["Group me 'I Love You' likho 😂", "Apni DP 1 ghante ke liye change karo", "Kisi ko propose karo /Propose se", "10 baar 'Mujhe Pyaar Ho Gaya' likho", "Apna crush ka naam batao"]
async def truth(update, context): await update.message.reply_text(f"🙈 Truth: {random.choice(TRUTHS)}")
async def dare(update, context): await update.message.reply_text(f"🔥 Dare: {random.choice(DARES)}")

# ---------- CALL ----------
async def cset(update, context):
    if not await is_admin(update): await update.message.reply_text("❌ Sirf Admin!"); return
    if update.message.reply_to_message and update.message.reply_to_message.photo and context.args and context.args[0] == "1":
        DATA["call"]["p1"] = update.message.reply_to_message.photo[-1].file_id; save_data()
        await update.message.reply_text("✅ Call Photo 1 set!"); return
    if context.args:
        DATA["call"]["msg2"] = " ".join(context.args); save_data()
        await update.message.reply_text(f"✅ Call Msg: {DATA['call']['msg2']}"); return
    await update.message.reply_text("Use: Photo pe reply /Cset 1 | /Cset She Rejected Your Call")
async def cgset(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message and update.message.reply_to_message.sticker:
        DATA["call"]["s3"] = update.message.reply_to_message.sticker.file_id; save_data()
        await update.message.reply_text("✅ Call Block Sticker (3) set!")
async def cbset(update, context):
    if not await is_admin(update): return
    if context.args:
        DATA["call"]["msg4"] = " ".join(context.args); save_data()
        await update.message.reply_text(f"✅ Block Msg (4): {DATA['call']['msg4']}")
async def call_cmd(update, context):
    count_group(update.effective_chat.id)
    uid = update.effective_user.id; now = datetime.datetime.now()
    if uid in BLOCKED and now < BLOCKED[uid]:
        await update.message.reply_text("🚫 Tum 5 min ke liye block ho!"); return
    CALL_COUNT.setdefault(uid, []).append(now)
    CALL_COUNT[uid] = [t for t in CALL_COUNT[uid] if (now - t).seconds < 60]
    if len(CALL_COUNT[uid]) >= 5:
        CALL_COUNT[uid] = []
        BLOCKED[uid] = now + datetime.timedelta(minutes=5)
        if DATA["call"]["s3"]: await update.message.reply_sticker(DATA["call"]["s3"])
        await update.message.reply_text(f"{mention(update.effective_user)} {DATA['call']['msg4']}", parse_mode="Markdown")
        return
    if DATA["call"]["p1"]:
        m1 = await update.message.reply_photo(DATA["call"]["p1"])
        await asyncio.sleep(3)
        try: await m1.delete()
        except: pass
    await update.message.reply_text(f"{mention(update.effective_user)} {DATA['call']['msg2']}", parse_mode="Markdown")

# ---------- WELCOME / RULES / ID / PIN ----------
async def setphoto(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message and update.message.reply_to_message.photo:
        DATA["welcome"]["photo"] = update.message.reply_to_message.photo[-1].file_id; save_data()
        await update.message.reply_text("✅ Welcome Photo set!")
async def setcap(update, context):
    if not await is_admin(update): return
    DATA["welcome"]["caption"] = " ".join(context.args); save_data()
    await update.message.reply_text(f"✅ Caption: {DATA['welcome']['caption']}")
async def setowner(update, context):
    if not await is_admin(update): return
    DATA["welcome"]["owner"] = " ".join(context.args); save_data()
    await update.message.reply_text(f"✅ Owner Link: {DATA['welcome']['owner']}")
async def welcome_new(update, context):
    for m in update.message.new_chat_members:
        w = DATA["welcome"]
        cap = w["caption"].replace("{name}", m.first_name).replace("{group}", update.effective_chat.title or "Group")
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("👑 Owner", url=w["owner"])], [InlineKeyboardButton("🏆 Group", callback_data="top_groups")]])
        if w["photo"]: await update.message.reply_photo(w["photo"], caption=cap, reply_markup=kb)
        else: await update.message.reply_text(cap, reply_markup=kb)
async def setrules(update, context):
    if not await is_admin(update): return
    DATA["rules"] = " ".join(context.args); save_data()
    await update.message.reply_text("✅ Rules set ho gaye!")
async def rules(update, context): await update.message.reply_text(f"📜 *Rules:*\n\n{DATA['rules']}", parse_mode="Markdown")
async def id_cmd(update, context):
    if update.message.reply_to_message:
        u = update.message.reply_to_message.from_user
        await update.message.reply_text(f"👤 {u.first_name}\nID: `{u.id}`\nUsername: @{u.username or 'None'}", parse_mode="Markdown")
    else:
        u = update.effective_user
        await update.message.reply_text(f"Tumhara ID: `{u.id}`", parse_mode="Markdown")
async def pin_cmd(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message:
        await context.bot.pin_chat_message(update.effective_chat.id, update.message.reply_to_message.message_id)
        await update.message.reply_text("📌 Pin ho gaya!")

# ---------- TOP 5 GROUP ----------
async def group_cmd(update, context):
    top = sorted(DATA["group_count"].items(), key=lambda x: x[1], reverse=True)[:5]
    if not top: await update.message.reply_text("Abhi koi group data nahi hai."); return
    kb = []
    for gid, cnt in top:
        try:
            chat = await context.bot.get_chat(int(gid))
            kb.append([InlineKeyboardButton(f"{chat.title} - {cnt} uses", url=f"https://t.me/{chat.username}" if chat.username else "https://t.me/")])
        except: pass
    await update.message.reply_text("🏆 *Top 5 Groups:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))
async def top_groups_cb(update, context):
    q = update.callback_query; await q.answer()
    top = sorted(DATA["group_count"].items(), key=lambda x: x[1], reverse=True)[:5]
    kb = []
    for gid, cnt in top:
        try:
            chat = await context.bot.get_chat(int(gid))
            kb.append([InlineKeyboardButton(f"{chat.title} - {cnt}", url=f"https://t.me/{chat.username}" if chat.username else "https://t.me/")])
        except: pass
    await q.message.reply_text("🏆 Top 5 Groups:", reply_markup=InlineKeyboardMarkup(kb))

# ---------- GM / GN / QR / SOCIAL ----------
async def set_gm(update, context):
    if not await is_admin(update):
        await update.message.reply_text("❌ Sirf Admin!"); return
    if update.message.reply_to_message and update.message.reply_to_message.photo:
        DATA["gm"] = update.message.reply_to_message.photo[-1].file_id; save_data()
        await update.message.reply_text("✅ GM Photo save ho gaya!")
    else: await update.message.reply_text("❌ Photo pe reply karke /SetGm likho")
async def gm(update, context):
    if DATA["gm"]: await update.message.reply_photo(DATA["gm"], caption="Good Morning ❤️☀️")
    else: await update.message.reply_text("Good Morning ❤️☀️")
async def set_gn(update, context):
    if not await is_admin(update):
        await update.message.reply_text("❌ Sirf Admin!"); return
    if update.message.reply_to_message and update.message.reply_to_message.photo:
        DATA["gn"] = update.message.reply_to_message.photo[-1].file_id; save_data()
        await update.message.reply_text("✅ GN Photo save ho gaya!")
    else: await update.message.reply_text("❌ Photo pe reply karke /SetGn likho")
async def gn(update, context):
    if DATA["gn"]: await update.message.reply_photo(DATA["gn"], caption="Good Night 😴❤️")
    else: await update.message.reply_text("Good Night 😴❤️")
async def sqr(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message and update.message.reply_to_message.photo:
        DATA["qr"] = update.message.reply_to_message.photo[-1].file_id; save_data()
        await update.message.reply_text("✅ QR Photo save ho gaya!")
async def qr_cmd(update, context):
    if DATA["qr"]: await update.message.reply_photo(DATA["qr"], caption="📸 Scan Karo")
    else: await update.message.reply_text("❌ QR set nahi hai. /SQr se set karo")
async def setso(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message and update.message.reply_to_message.photo:
        DATA["social"] = update.message.reply_to_message.photo[-1].file_id; save_data()
        await update.message.reply_text("✅ Social Photo set!")
async def social(update, context):
    if DATA["social"]: await update.message.reply_photo(DATA["social"], caption="Follow Us ❤️")
    else: await update.message.reply_text("❌ /Setso se photo set karo")

# ---------- BCAST ----------
async def bcast(update, context):
    if not await is_admin(update): await update.message.reply_text("❌ Sirf Admin!"); return
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ Kisi msg/photo/video pe reply karke /Bcast likho"); return
    orig = update.message.reply_to_message; sent = 0
    for cid in DATA["chats"]:
        try:
            if orig.photo: await context.bot.send_photo(cid, orig.photo[-1].file_id, caption=orig.caption)
            elif orig.video: await context.bot.send_video(cid, orig.video.file_id, caption=orig.caption)
            elif orig.sticker: await context.bot.send_sticker(cid, orig.sticker.file_id)
            elif orig.text: await context.bot.send_message(cid, orig.text)
            sent += 1
        except: pass
    await update.message.reply_text(f"✅ Broadcast {sent} jagah gaya!")

# ---------- MANAGE ----------
async def warn_cmd(update, context):
    if not await is_admin(update): return
    if not update.message.reply_to_message: await update.message.reply_text("Kisi pe reply karke /Warn likho"); return
    uid = str(update.message.reply_to_message.from_user.id)
    DATA["warns"][uid] = DATA["warns"].get(uid, 0) + 1; save_data()
    w = DATA["warns"][uid]
    if w >= 3:
        try: await context.bot.restrict_chat_member(update.effective_chat.id, int(uid), permissions=ChatPermissions(can_send_messages=False))
        except: pass
        await update.message.reply_text(f"⚠️ {mention(update.message.reply_to_message.from_user)} ko 3 Warn - Auto Mute!", parse_mode="Markdown")
    else: await update.message.reply_text(f"⚠️ Warn {w}/3 - {mention(update.message.reply_to_message.from_user)}", parse_mode="Markdown")
async def unwarn_cmd(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message:
        uid = str(update.message.reply_to_message.from_user.id)
        DATA["warns"][uid] = 0; save_data()
        await update.message.reply_text("✅ Warn clear ho gaya!")
async def ban_cmd(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message:
        await context.bot.ban_chat_member(update.effective_chat.id, update.message.reply_to_message.from_user.id)
        await update.message.reply_text("🚫 Ban ho gaya!")
async def unban_cmd(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message:
        await context.bot.unban_chat_member(update.effective_chat.id, update.message.reply_to_message.from_user.id)
        await update.message.reply_text("✅ Unban ho gaya!")
async def mute_cmd(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message:
        until = datetime.datetime.now() + datetime.timedelta(hours=1)
        await context.bot.restrict_chat_member(update.effective_chat.id, update.message.reply_to_message.from_user.id, permissions=ChatPermissions(can_send_messages=False), until_date=until)
        await update.message.reply_text("🔇 1 ghante ke liye Mute!")
async def unmute_cmd(update, context):
    if not await is_admin(update): return
    if update.message.reply_to_message:
        await context.bot.restrict_chat_member(update.effective_chat.id, update.message.reply_to_message.from_user.id, permissions=ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True))
        await update.message.reply_text("🔊 Unmute ho gaya!")
async def anti_link(update, context):
    if not update.message.text: return
    if "http://" in update.message.text or "https://" in update.message.text or "t.me/" in update.message.text:
        try:
            m = await update.effective_chat.get_member(update.effective_user.id)
            if m.status in ["creator", "administrator"]: return
            await update.message.delete()
            await update.message.reply_text(f"🚫 Link allowed nahi hai {mention(update.effective_user)}", parse_mode="Markdown")
        except: pass
async def track_chat(update, context):
    if str(update.effective_chat.id) not in DATA["chats"]:
        DATA["chats"].append(str(update.effective_chat.id)); save_data()

# ---------- MAIN ----------
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    for cmd, fn in [
        ("start", start),
        ("Propose", propose), ("Pset", pset),
        ("Kiss", kiss), ("Kset", kset),
        ("Slap", slap), ("Sset", sset),
        ("Hug", hug), ("Hset", hset),
        ("Love", love), ("Truth", truth), ("Dare", dare),
        ("Call", call_cmd), ("Cset", cset), ("CGset", cgset), ("CBset", cbset),
        ("Setphoto", setphoto), ("Setcap", setcap), ("Setowner", setowner),
        ("SetRules", setrules), ("Rules", rules), ("Id", id_cmd), ("Pin", pin_cmd),
        ("Group", group_cmd),
        ("SetGm", set_gm), ("Gm", gm), ("GoodMorning", gm),
        ("SetGn", set_gn), ("Gn", gn), ("GoodNight", gn),
        ("SQr", sqr), ("Qr", qr_cmd),
        ("Setso", setso), ("Social", social),
        ("Bcast", bcast), ("Broadcast", bcast),
        ("Warn", warn_cmd), ("Unwarn", unwarn_cmd),
        ("Ban", ban_cmd), ("Unban", unban_cmd),
        ("Mute", mute_cmd), ("Unmute", unmute_cmd),
    ]:
        app.add_handler(CommandHandler(cmd, fn))
    app.add_handler(CallbackQueryHandler(top_groups_cb, pattern="^top_groups$"))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_new))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, anti_link))
    app.add_handler(MessageHandler(filters.ALL, track_chat))
    print("Bot Running...")
    app.run_polling()

if __name__ == "__main__":
    main()
