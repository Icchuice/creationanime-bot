import json, os, random, datetime, re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
QR_FILE = "payment_qr.jpg"

# ---- PLANS ----
PLANS = {
    "basic": {"name": "BASIC", "price": 39, "stars": 100, "limit": 20, "credits": 0, "max_char": 10},
    "pro": {"name": "PRO", "price": 69, "stars": 175, "limit": 150, "credits": 100, "max_char": 30},
    "ultra": {"name": "ULTRA", "price": 99, "stars": 250, "limit": 500, "credits": 300, "max_char": 999},
}
FREE_LIMIT = 5
FREE_CHAR = 3

def load(f, d):
    if os.path.exists(f):
        with open(f) as x: return json.load(x)
    return d
def save(f, data):
    with open(f, "w") as x: json.dump(data, x, indent=2)

def get_user(uid):
    db = load("users.json", {})
    uid = str(uid); today = datetime.date.today().isoformat()
    if uid not in db:
        db[uid] = {"name": "", "premium": None, "expiry": None, "used": 0, "last_date": today, "credits": 5, "total_videos": 0, "banned": False, "mode": "fast", "atype": "Anime", "voice": "Off", "music": "Off", "chars": {}}
        save("users.json", db)
    if db[uid]["last_date"] != today:
        db[uid]["used"] = 0; db[uid]["last_date"] = today; save("users.json", db)
    if db[uid].get("expiry") and db[uid]["expiry"] < today:
        db[uid]["premium"] = None; db[uid]["expiry"] = None; save("users.json", db)
    return db[uid]

def get_limit(uid):
    u = get_user(uid)
    if uid == ADMIN_ID: return 9999
    if u["premium"] in PLANS: return PLANS[u["premium"]]["limit"]
    return FREE_LIMIT

def get_max_char(uid):
    if uid == ADMIN_ID: return 9999
    u = get_user(uid)
    if u["premium"] in PLANS: return PLANS[u["premium"]]["max_char"]
    return FREE_CHAR

PENDING = {}  # payment pending
USER_STATE = {}

# ---- AI VIDEO GENERATE (Yahan API lagana hai) ----
async def generate_video(photo_file_id, prompt, mode, atype):
    # TODO: Yahan Replicate / Kling / Runway API key dalna hai
    # Abhi demo ke liye same photo ko video jaisa bhej rahe hai
    return photo_file_id

# ---- START ----
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    if context.args and context.args[0].startswith("ref_"):
        ref = context.args[0].replace("ref_", "")
        if ref != str(uid):
            db = load("users.json", {})
            if ref in db:
                db[ref]["credits"] = db[ref].get("credits", 0) + 2
                save("users.json", db)
                try: await context.bot.send_message(int(ref), "🎁 Referral! +2 Credits mile! (Dost ne join kiya)")
                except: pass
    u = get_user(uid)
    if u.get("banned"):
        await update.message.reply_text("❌ Tum ban ho."); return
    u["name"] = update.message.from_user.first_name; save("users.json", load("users.json", {}))
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎬 /Animated - Photo se Video", callback_data="help_animated")],
        [InlineKeyboardButton("🖼️ /Gallery", callback_data="gallery"), InlineKeyboardButton("👤 /Profile", callback_data="profile")],
        [InlineKeyboardButton("⭐ /Premium", callback_data="show_plans"), InlineKeyboardButton("📖 /Topic", callback_data="topic")],
        [InlineKeyboardButton("⚙️ /Modes  /AType  /Voice  /Music", callback_data="settings")],
    ])
    await update.message.reply_text(
        "👋 *Welcome to CreationAnime* ✨\n*Photo se Anime Video banao, bas ek command me.*\n\n📸 Photo bhejo -> Uspe reply karke likho:\n`/Animated Hawa me baal ur raha hai`\n\nRoz 1 Free Video sabko milega 🎁",
        parse_mode="Markdown", reply_markup=kb)

# ---- /ANIMATED ----
async def animated(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    u = get_user(uid)
    if u.get("banned"): return
    if not update.message.reply_to_message or not update.message.reply_to_message.photo:
        await update.message.reply_text("❌ *Pehle kisi photo pe reply karo*\n\nPhoto bhejo -> Photo pe reply karke `/Animated tumhara prompt` likho", parse_mode="Markdown"); return
    prompt = " ".join(context.args)
    if not prompt:
        await update.message.reply_text("Prompt likho. Example:\n`/Animated Ram hawa me baal udd raha hai`", parse_mode="Markdown"); return
    limit = get_limit(uid)
    if u["used"] >= limit:
        await update.message.reply_text(f"😅 Limit khatam! Aaj ka {limit} video ho gaya.\n⭐ Premium lo ya kal try karo.", parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⭐ Premium - 39₹ se", callback_data="show_plans")]])); return
    # Character Name Detect - Ram, Sita etc.
    chars = u.get("chars", {})
    found_chars = []
    for name in chars:
        if re.search(rf"\b{name}\b", prompt, re.IGNORECASE):
            found_chars.append(name)
    if found_chars:
        await update.message.reply_text(f"🎭 Character mile: {', '.join(found_chars)} ✅ Unka face use ho raha hai...")
    photo_id = update.message.reply_to_message.photo[-1].file_id
    msg = await update.message.reply_text(f"🎬 Video ban raha hai...\nPrompt: {prompt}\nMode: {u['mode']} | Type: {u['atype']} | Voice: {u['voice']} | Music: {u['music']}\nThoda wait karo ⏳")
    # Generate
    video_file = await generate_video(photo_id, prompt, u["mode"], u["atype"])
    # Save usage
    db = load("users.json", {}); db[str(uid)]["used"] += 1; db[str(uid)]["total_videos"] += 1; save("users.json", db)
    # Watermark logic
    wm = "" if u["premium"] or uid == ADMIN_ID else "\n💧 Watermark: Made by CreationAnime"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("💾 Save", callback_data=f"save_{msg.message_id}"), InlineKeyboardButton("⬇️ Download", callback_data=f"dl_{msg.message_id}")],
        [InlineKeyboardButton("🔄 Re-Try (1 Credit)", callback_data=f"retry_{msg.message_id}")],
    ])
    # Save last video info for buttons
    USER_STATE[f"vid_{msg.message_id}"] = {"photo_id": photo_id, "prompt": prompt, "uid": uid}
    await update.message.reply_photo(photo=video_file, caption=f"✅ *Video Ready!* 🎬\nPrompt: {prompt}\nCharacters: {', '.join(found_chars) or 'None'}{wm}\n\nBache: {limit - u['used'] - 1} / {limit}", parse_mode="Markdown", reply_markup=kb)
    await msg.delete()

async def video_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    action, mid = q.data.split("_")[0], q.data.split("_")[1]
    info = USER_STATE.get(f"vid_{mid}")
    if not info: await q.message.reply_text("Session expire ho gaya. Dobara /Animated karo."); return
    uid = q.from_user.id
    if action == "save":
        gal = load("gallery.json", {}); gal.setdefault(str(uid), []).append(info); save("gallery.json", gal)
        await q.message.reply_text("💾 Gallery me save ho gaya! /Gallery me dekho.")
    elif action == "dl":
        await q.message.reply_photo(photo=info["photo_id"], caption="⬇️ Download - Tumhara Video File")
    elif action == "retry":
        db = load("users.json", {}); u = db[str(uid)]
        if u.get("credits", 0) < 1 and uid != ADMIN_ID:
            await q.message.reply_text("❌ Credit nahi hai. Referral se +2 Credits lo ya Premium lo."); return
        if uid != ADMIN_ID: db[str(uid)]["credits"] -= 1; save("users.json", db)
        await q.message.reply_text(f"🔄 Re-Try ho raha hai...\nPrompt: {info['prompt']}")
        await q.message.reply_photo(photo=info["photo_id"], caption=f"✅ Re-Try Ready! Prompt: {info['prompt']}")

# ---- GALLERY / PROFILE ----
async def gallery(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query if update.callback_query else None
    uid = update.effective_user.id
    gal = load("gallery.json", {}).get(str(uid), [])
    txt = "🖼️ *Gallery*\n\n" + ("\n".join([f"{i+1}. {g['prompt'][:40]}" for i, g in enumerate(gal)]) if gal else "Abhi khali hai. Video ke niche Save dabao.")
    if q: await q.edit_message_text(txt, parse_mode="Markdown")
    else: await update.message.reply_text(txt, parse_mode="Markdown")

async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id; u = get_user(uid)
    txt = f"👤 *Profile*\n\nNaam: {update.effective_user.first_name}\nID: `{uid}`\nPlan: {u['premium'] or 'Free'}\nExpiry: {u.get('expiry') or '-'}\nAaj Bache: {get_limit(uid)-u['used']} / {get_limit(uid)}\nCredits: {u['credits']}\nTotal Videos: {u['total_videos']}\nCharacters: {len(u.get('chars', {}))}"
    if update.callback_query: await update.callback_query.edit_message_text(txt, parse_mode="Markdown")
    else: await update.message.reply_text(txt, parse_mode="Markdown")

# ---- TOPIC / STORY ----
TOPICS = ["Ramayan - Vanvas", "Ek Robot Dost", "School ka Last Day", "Jungle me Chhupa Khazana", "Time Travel Wala Ladka"]
async def topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = InlineKeyboardMarkup([[InlineKeyboardButton(t, callback_data=f"topic_{i}")] for i, t in enumerate(TOPICS)])
    if update.callback_query: await update.callback_query.edit_message_text("📖 *Topic Choose Karo:*", parse_mode="Markdown", reply_markup=kb)
    else: await update.message.reply_text("📖 *Topic Choose Karo:*", parse_mode="Markdown", reply_markup=kb)
async def topic_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer(); idx = int(q.data.replace("topic_", "")); t = TOPICS[idx]
    await q.edit_message_text(f"📖 *{t}*\n\nStory: Ek din {t} me ek ladka nikalta hai...\n\n*3 Prompts:*\n1. {t} - starting scene, morning light\n2. {t} - middle twist, rain + action\n3. {t} - happy ending, sunset\n\nInko /Animated me use karo!", parse_mode="Markdown")

async def story(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📚 *Story Mode*\n\n/Topic se topic lo, fir 3 parts me banao:\nPart 1: /Animated ... starting\nPart 2: /Animated ... middle\nPart 3: /Animated ... ending\n\nHar Part = 5 Credits (Free me 1 Part free)", parse_mode="Markdown")

# ---- MODES / ATYPE / VOICE / MUSIC ----
async def modes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id; db = load("users.json", {})
    if context.args and context.args[0] in ["1", "2"]:
        if context.args[0] == "1" and not db[str(uid)].get("premium") and uid != ADMIN_ID:
            await update.message.reply_text("❌ Super Mod sirf Premium ke liye hai."); return
        db[str(uid)]["mode"] = "super" if context.args[0]=="1" else "fast"; save("users.json", db)
        await update.message.reply_text(f"✅ Mode set: {db[str(uid)]['mode']}"); return
    await update.message.reply_text("⚙️ *Modes*\n`/Modes 1` - Super Mod - 10 sec, 1080p, Slow, Premium Only\n`/Modes 2` - Fast Mod - 5 sec, 720p, Fast", parse_mode="Markdown")
async def atype(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args: await update.message.reply_text("`/AType 2D` / `/AType 3D` / `/AType Anime` / `/AType Realistic`", parse_mode="Markdown"); return
    db = load("users.json", {}); db[str(update.message.from_user.id)]["atype"] = " ".join(context.args); save("users.json", db)
    await update.message.reply_text(f"✅ Animation Type: {' '.join(context.args)}")
async def voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args: await update.message.reply_text("`/Voice Girl` / `/Voice Boy` / `/Voice Off`"); return
    db = load("users.json", {}); db[str(update.message.from_user.id)]["voice"] = " ".join(context.args); save("users.json", db)
    await update.message.reply_text(f"✅ Voice: {' '.join(context.args)}")
async def music(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args: await update.message.reply_text("`/Music Sad` / `/Music Funny` / `/Music Action` / `/Music Off`"); return
    db = load("users.json", {}); db[str(update.message.from_user.id)]["music"] = " ".join(context.args); save("users.json", db)
    await update.message.reply_text(f"✅ Music: {' '.join(context.args)}")

# ---- CHARACTER ----
async def character(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id; db = load("users.json", {}); u = db[str(uid)]
    if not context.args:
        chars = u.get("chars", {})
        txt = "🎭 *Tumhare Characters:*\n" + ("\n".join(chars.keys()) if chars else "Koi nahi. Photo pe reply karke `/Character Ram` likho.")
        await update.message.reply_text(txt, parse_mode="Markdown"); return
    if context.args[0].lower() == "delete" and len(context.args) > 1:
        name = context.args[1]; u["chars"].pop(name, None); u["chars"].pop(name.lower(), None); save("users.json", db)
        await update.message.reply_text(f"🗑️ {name} delete ho gaya."); return
    if context.args[0].lower() == "clear":
        u["chars"] = {}; save("users.json", db); await update.message.reply_text("🗑️ Saare characters clear."); return
    # Save
    if not update.message.reply_to_message or not update.message.reply_to_message.photo:
        await update.message.reply_text("❌ Photo pe reply karke likho: `/Character Ram`", parse_mode="Markdown"); return
    name = context.args[0]
    if len(u.get("chars", {})) >= get_max_char(uid):
        await update.message.reply_text(f"❌ Limit full! Max {get_max_char(uid)} character. Premium lo."); return
    u["chars"][name] = update.message.reply_to_message.photo[-1].file_id; save("users.json", db)
    await update.message.reply_text(f"✅ *{name} save ho gaya!*\nAb jab bhi prompt me {name} likhoge, yahi face use hoga.", parse_mode="Markdown")

# ---- REMIX / BATCH ----
async def remix(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.reply_to_message:
        await update.message.reply_text("Video pe reply karke /Remix likho."); return
    await update.message.reply_text("🔄 Remix ban raha hai... same photo ka naya version.")
async def batch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📦 *Batch Mode*\n3 photo ek saath bhejo, fir `/Animated` likho - 3 video ek saath banenge.\nExtra Batch = 2 Credits.", parse_mode="Markdown")

# ---- PREMIUM + PAYMENT ----
async def show_plans(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔹 BASIC 39₹ - UPI", callback_data="buy_basic_upi"), InlineKeyboardButton("⭐ BASIC 100 Stars", callback_data="buy_basic_stars")],
        [InlineKeyboardButton("🔥 PRO 69₹ - UPI", callback_data="buy_pro_upi"), InlineKeyboardButton("⭐ PRO 175 Stars", callback_data="buy_pro_stars")],
        [InlineKeyboardButton("👑 ULTRA 99₹ - UPI", callback_data="buy_ultra_upi"), InlineKeyboardButton("⭐ ULTRA 250 Stars", callback_data="buy_ultra_stars")],
    ])
    txt = "⭐ *PREMIUM PLANS*\n\n🔹 BASIC 39₹ - 20/Day, 0 Credits, No Watermark\n🔥 PRO 69₹ - 150/Day, 100 Credits, Voice+Music\n👑 ULTRA 99₹ - 500/Day, 300 Credits, Sab Unlimited\n\nUPI ya Stars se pay karo 👇"
    if update.callback_query: await update.callback_query.edit_message_text(txt, parse_mode="Markdown", reply_markup=kb)
    else: await update.message.reply_text(txt, parse_mode="Markdown", reply_markup=kb)

async def buy_upi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    plan_key = q.data.replace("buy_", "").replace("_upi", ""); plan = PLANS[plan_key]
    PENDING[q.from_user.id] = {"plan": plan_key, "step": "screenshot"}
    await q.message.reply_photo(photo=open(QR_FILE, "rb"), caption=f"💳 *{plan['name']} - {plan['price']}₹*\n\n1. Is QR pe {plan['price']}₹ pay karo\n2. Screenshot bhejo\n3. Phir UTR bhejo\n\n⚠️ Exact amount bhejna.", parse_mode="Markdown")
    await q.message.reply_text("📸 Ab payment ka *Screenshot* bhejo:", parse_mode="Markdown")

async def buy_stars(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    plan_key = q.data.replace("buy_", "").replace("_stars", ""); plan = PLANS[plan_key]
    await context.bot.send_invoice(chat_id=q.from_user.id, title=f"CreationAnime {plan['name']}", description=f"{plan['name']} Premium - {plan['limit']} Clips/Day, 30 Days", payload=f"premium_{plan_key}", provider_token="", currency="XTR", prices=[{"label": plan['name'], "amount": plan["stars"]}])
    await q.message.reply_text("⭐ Stars Invoice bhej diya, pay karo.")

async def precheckout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.pre_checkout_query.answer(ok=True)
async def successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    plan_key = update.message.successful_payment.invoice_payload.replace("premium_", "")
    plan = PLANS[plan_key]; uid = update.message.from_user.id
    expiry = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
    db = load("users.json", {}); db[str(uid)]["premium"] = plan_key; db[str(uid)]["expiry"] = expiry; db[str(uid)]["credits"] += plan["credits"]; save("users.json", db)
    await update.message.reply_text(f"🎉 Stars Payment Success! {plan['name']} ON ho gaya ✅")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    if uid in PENDING and PENDING[uid]["step"] == "screenshot":
        PENDING[uid]["photo_id"] = update.message.photo[-1].file_id; PENDING[uid]["step"] = "utr"
        await update.message.reply_text("✅ Screenshot mil gaya! Ab *UTR Number* bhejo:", parse_mode="Markdown"); return

async def handle_text_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    if uid in PENDING and PENDING[uid]["step"] == "utr":
        utr = update.message.text.strip(); plan = PLANS[PENDING[uid]["plan"]]
        kb = [[InlineKeyboardButton("✅ Approve", callback_data=f"approve_{uid}_{PENDING[uid]['plan']}"), InlineKeyboardButton("❌ Reject", callback_data=f"reject_{uid}")]]
        await context.bot.send_photo(ADMIN_ID, photo=PENDING[uid]["photo_id"], caption=f"🔔 *NEW PAYMENT*\n\n👤 {update.message.from_user.first_name} (@{update.message.from_user.username})\n🆔 `{uid}`\n📦 {plan['name']} - {plan['price']}₹\n🧾 UTR: `{utr}`", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))
        PENDING[uid]["step"] = "waiting"; await update.message.reply_text("⏳ Check ho raha hai... Approve hote hi Premium ON.")
        return True
    return False

async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer(); data = q.data.split("_"); action = data[0]; tid = int(data[1])
    if action == "approve":
        plan = PLANS[data[2]]; expiry = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
        db = load("users.json", {}); db[str(tid)]["premium"] = data[2]; db[str(tid)]["expiry"] = expiry; db[str(tid)]["credits"] += plan["credits"]; save("users.json", db)
        await context.bot.send_message(tid, f"🎉 *{plan['name']} Premium ON!* ✅\nValid till: {expiry}\nCredits: +{plan['credits']}", parse_mode="Markdown")
        await q.edit_message_caption("✅ APPROVED")
    else:
        await context.bot.send_message(tid, "❌ Payment reject ho gaya."); await q.edit_message_caption("❌ REJECTED")
    PENDING.pop(tid, None)

# ---- ADMIN ----
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID: return
    await update.message.reply_text("👑 *Admin Panel*\n\n`/GiveCredits [id] [amount]`\n`/AddPremium [id] [basic/pro/ultra]`\n`/Ban [id]`\n`/Broadcast` - uske baad msg bhejo", parse_mode="Markdown")

async def give_credits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID: return
    if len(context.args) < 2:
        await update.message.reply_text("Use: `/GiveCredits 123456 100`", parse_mode="Markdown"); return
    db = load("users.json", {})
    uid = context.args[0]
    if uid not in db:
        await update.message.reply_text("❌ User nahi mila."); return
    db[uid]["credits"] = db[uid].get("credits", 0) + int(context.args[1])
    save("users.json", db)
    await update.message.reply_text(f"✅ {context.args[1]} Credits de diye ID: {uid}")
    try: await context.bot.send_message(int(uid), f"🎁 Admin ne tumhe {context.args[1]} Credits diye! 🔥")
    except: pass

async def add_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID: return
    if len(context.args) < 2:
        await update.message.reply_text("Use: `/AddPremium 123456 pro`", parse_mode="Markdown"); return
    uid, plan_key = context.args[0], context.args[1].lower()
    if plan_key not in PLANS:
        await update.message.reply_text("Plan galat hai. basic / pro / ultra likho."); return
    db = load("users.json", {})
    if uid not in db:
        await update.message.reply_text("❌ User nahi mila."); return
    expiry = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
    db[uid]["premium"] = plan_key
    db[uid]["expiry"] = expiry
    db[uid]["credits"] = db[uid].get("credits", 0) + PLANS[plan_key]["credits"]
    save("users.json", db)
    await update.message.reply_text(f"✅ {PLANS[plan_key]['name']} Premium de diya ID: {uid} | Till: {expiry}")
    try: await context.bot.send_message(int(uid), f"🎉 Admin ne tumhe *{PLANS[plan_key]['name']} Premium* de diya! ✅\nValid till: {expiry}", parse_mode="Markdown")
    except: pass

async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID: return
    if len(context.args) < 1:
        await update.message.reply_text("Use: `/Ban 123456`", parse_mode="Markdown"); return
    uid = context.args[0]
    db = load("users.json", {})
    if uid not in db:
        await update.message.reply_text("❌ User nahi mila."); return
    db[uid]["banned"] = True
    save("users.json", db)
    await update.message.reply_text(f"🚫 User {uid} Ban ho gaya.")
    try: await context.bot.send_message(int(uid), "🚫 Tumhe Admin ne ban kar diya hai.")
    except: pass

async def unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID: return
    if len(context.args) < 1: return
    uid = context.args[0]
    db = load("users.json", {})
    if uid in db:
        db[uid]["banned"] = False
        save("users.json", db)
        await update.message.reply_text(f"✅ User {uid} Unban ho gaya.")

async def broadcast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID: return
    USER_STATE["broadcast"] = True
    await update.message.reply_text("📣 Ab Broadcast wala msg bhejo, sab users ko jayega.")

# ---- TEXT HANDLER (Payment UTR + Broadcast) ----
async def handle_all_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    # Broadcast mode
    if USER_STATE.get("broadcast") and uid == ADMIN_ID:
        USER_STATE["broadcast"] = False
        db = load("users.json", {})
        sent = 0
        for target in db:
            try:
                await context.bot.send_message(int(target), f"📣 *Announcement:*\n\n{update.message.text}", parse_mode="Markdown")
                sent += 1
            except: pass
        await update.message.reply_text(f"✅ Broadcast {sent} users ko gaya.")
        return
    # Payment UTR
    if await handle_text_payment(update, context):
        return

# ---- MAIN - SAB HANDLERS ----
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Basic Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("Animated", animated))
    app.add_handler(CommandHandler("Gallery", gallery))
    app.add_handler(CommandHandler("Profile", profile))
    app.add_handler(CommandHandler("Topic", topic))
    app.add_handler(CommandHandler("Story", story))
    app.add_handler(CommandHandler("Modes", modes))
    app.add_handler(CommandHandler("AType", atype))
    app.add_handler(CommandHandler("Character", character))
    app.add_handler(CommandHandler("Voice", voice))
    app.add_handler(CommandHandler("Music", music))
    app.add_handler(CommandHandler("Remix", remix))
    app.add_handler(CommandHandler("Batch", batch))
    app.add_handler(CommandHandler("Premium", show_plans))

    # Admin Commands
    app.add_handler(CommandHandler("Admin", admin))
    app.add_handler(CommandHandler("GiveCredits", give_credits))
    app.add_handler(CommandHandler("AddPremium", add_premium))
    app.add_handler(CommandHandler("Ban", ban))
    app.add_handler(CommandHandler("Unban", unban))
    app.add_handler(CommandHandler("Broadcast", broadcast_cmd))

    # Buttons / Callback
    app.add_handler(CallbackQueryHandler(topic_detail, pattern="^topic_"))
    app.add_handler(CallbackQueryHandler(show_plans, pattern="^show_plans$"))
    app.add_handler(CallbackQueryHandler(gallery, pattern="^gallery$"))
    app.add_handler(CallbackQueryHandler(profile, pattern="^profile$"))
    app.add_handler(CallbackQueryHandler(buy_upi, pattern="^buy_.*_upi$"))
    app.add_handler(CallbackQueryHandler(buy_stars, pattern="^buy_.*_stars$"))
    app.add_handler(CallbackQueryHandler(admin_action, pattern="^(approve|reject)_"))
    app.add_handler(CallbackQueryHandler(video_buttons, pattern="^(save|dl|retry)_"))
    app.add_handler(CallbackQueryHandler(start, pattern="^help_animated$"))

    # Messages
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_all_text))

    print("Bot Running...")
    app.run_polling()

if __name__ == "__main__":
    main()
