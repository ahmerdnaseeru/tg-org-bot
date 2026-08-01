import logging
import time
import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest # FOR RAILWAY TIMEOUT FIX

TOKEN = "8954093371:AAHIQ7KZnI_xCrtHGjuj1JnXRPuBx-2ZlKU" # IMPORTANT: Use Railway Environment Variable
ADMIN_ID = int(os.environ.get("ADMIN_ID", 8826062913))

OPAY_NAME = "Ahmad Nasir Habib"
OPAY_NUMBER = "9120241895"

NAIRA_PRICES = {"coins_100": 1000, "coins_500": 4500, "cp_500": 2500, "cp_1000": 4800}
COIN_SHOP = {
    "cp_100": {"coins": 1000, "name": "100 CP"},
    "cp_500": {"coins": 4500, "name": "500 CP"},
    "cp_1000": {"coins": 8500, "name": "1000 CP"},
    "account": {"coins": 5000, "name": "CODM Account"},
    "gift": {"coins": 1500, "name": "Gifting Service"}
}

DATA_FILE = "database.json"
users = {}
orders = {}
order_count = 0
maintenance = False

def load_data():
    global users, orders, order_count
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            users = data.get("users", {})
            orders = data.get("orders", {})
            order_count = data.get("order_count", 0)

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump({"users": users, "orders": orders, "order_count": order_count}, f)

load_data() # Load on start

logging.basicConfig(format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🪙 Buy Coins with Naira", callback_data='buy_naira')],
        [InlineKeyboardButton("🛒 Coin Shop", callback_data='coin_shop')],
        [InlineKeyboardButton("💎 Buy CP Direct", callback_data='buy_cp')],
        [InlineKeyboardButton("🎁 Gifting Service", callback_data='buy_gift')],
        [InlineKeyboardButton("💰 Wallet | 👥 Refer | 🎁 Bonus", callback_data='extras')],
        [InlineKeyboardButton("📜 History | ❓ Support", callback_data='info')]
    ])

def coin_shop_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("100 CP = 1000 coins", callback_data='shop_cp_100')],
        [InlineKeyboardButton("500 CP = 4500 coins", callback_data='shop_cp_500')],
        [InlineKeyboardButton("1000 CP = 8500 coins", callback_data='shop_cp_1000')],
        [InlineKeyboardButton("🎮 CODM Account = 5000 coins", callback_data='shop_account')],
        [InlineKeyboardButton("🎁 Gifting = 1500 coins", callback_data='shop_gift')],
        [InlineKeyboardButton("⬅️ Back to Menu", callback_data='back_menu')]
    ])

def admin_menu(): return InlineKeyboardMarkup([ [InlineKeyboardButton("📊 Stats", callback_data='admin_stats')], [InlineKeyboardButton("📦 Pending Orders", callback_data='admin_orders')], [InlineKeyboardButton("👥 All Users", callback_data='admin_users')], [InlineKeyboardButton("🔧 Toggle Maintenance", callback_data='admin_maint')], [InlineKeyboardButton("⬅️ Back", callback_data='back_menu')] ])
def back_button(): return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back to Menu", callback_data='back_menu')]])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    if user_id not in users:
        users[user_id] = {"coins": 0, "referrals": 0, "last_bonus": 0, "history": [], "waiting_uid": None, "uid": None}
        if context.args:
            ref_id = str(context.args[0])
            if ref_id in users and ref_id!= user_id:
                users[ref_id]["coins"] += 50
                users[ref_id]["referrals"] += 1
                await context.bot.send_message(int(ref_id), "🎉 Someone joined with your link! +50 coins")
        save_data()

    welcome = f"🔥 **WELCOME TO AHMAD CODM STORE** 🔥\n\nBuy Coins, CP, Accounts & Gifts Instantly!\n\n💰 Your Coins: {users[user_id]['coins']}"
    await update.message.reply_text(welcome, parse_mode="Markdown", reply_markup=main_menu())

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id!= ADMIN_ID: return
    await update.message.reply_text("👑 **ADMIN PANEL** 👑", parse_mode="Markdown", reply_markup=admin_menu())

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global order_count, maintenance
    query = update.callback_query
    await query.answer()
    user_id = str(query.from_user.id)
    data = query.data

    if data == 'buy_naira':
        text = f"🪙 **Buy Coins with Naira**\n\n100 Coins = ₦1000\n500 Coins = ₦4500\nStep 1: Pay to:\n**Opay: {OPAY_NAME}**\n**{OPAY_NUMBER}**\nStep 2: Send screenshot 👇"
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=back_button())

    elif data == 'coin_shop':
        coins = users[user_id]["coins"]
        await query.edit_message_text(f"🛒 **COIN SHOP** 🛒\n\nYour Coins: {coins}\nSpend coins to get items instantly!", parse_mode="Markdown", reply_markup=coin_shop_menu())

    elif data.startswith('shop_'):
        item_key = data.replace('shop_', '')
        item = COIN_SHOP[item_key]
        if users[user_id]["coins"] < item["coins"]:
            await query.edit_message_text(f"❌ Not enough coins!\nNeed: {item['coins']}\nYou have: {users[user_id]['coins']}", reply_markup=coin_shop_menu())
        else:
            users[user_id]["waiting_uid"] = item_key
            await query.edit_message_text(f"✅ **{item['name']}**\n\nStep 1: Send your CODM UID 👇\nCost: {item['coins']} coins", reply_markup=back_button())

    elif data == 'buy_cp':
        users[user_id]["waiting_uid"] = "cp_direct"
        await query.edit_message_text("💎 **Buy CP with Naira**\n\n500 CP = ₦2500\n1000 CP = ₦4800\nStep 1: Send your CODM UID first 👇", reply_markup=back_button())

    elif data == 'buy_gift':
        users[user_id]["waiting_uid"] = "gift_direct"
        await query.edit_message_text("🎁 **Gifting Service = ₦1500**\n\nStep 1: Send your CODM UID first 👇", reply_markup=back_button())

    elif data == 'extras':
        coins = users[user_id]["coins"]
        ref = users[user_id]["referrals"]
        ref_link = f"https://t.me/{context.bot.username}?start={user_id}"
        text = f"💰 **YOUR WALLET** 💰\nCoins: {coins}\nUID: {users[user_id]['uid'] or 'Not set'}\nReferrals: {ref}\n\n👥 **Referral Link:**\n`{ref_link}`\n\nEarn 50 coins per friend!"
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎁 Claim Daily Bonus +20", callback_data='daily')], [InlineKeyboardButton("⬅️ Back to Menu", callback_data='back_menu')]]))

    elif data == 'daily':
        if time.time() - users[user_id]["last_bonus"] < 86400:
            await query.edit_message_text("❌ You already claimed today. Come back tomorrow!", reply_markup=back_button())
        else:
            users[user_id]["coins"] += 20
            users[user_id]["last_bonus"] = time.time()
            save_data()
            await query.edit_message_text("🎉 Claimed Daily Bonus!\n+20 coins added", reply_markup=back_button())

    elif data == 'info':
        hist = "\n".join(users[user_id]["history"][-5:]) if users[user_id]["history"] else "No orders yet"
        await query.edit_message_text(f"📜 **Last 5 Orders:**\n{hist}\n\n❓ Contact Admin: @ahmerdnaseeru", parse_mode="Markdown", reply_markup=back_button())

    elif data == 'admin_stats': await query.edit_message_text(f"📊 **STATS**\nUsers: {len(users)}\nOrders: {order_count}", reply_markup=admin_menu())
    elif data == 'admin_orders':
        pending = [f"#{k}: {v['item']} | UID:{v.get('uid','None')}" for k,v in orders.items() if v['status']=='pending']
        text = "\n".join(pending) if pending else "No pending orders"
        await query.edit_message_text(f"📦 **Pending Orders:**\n{text}", reply_markup=admin_menu())
    elif data == 'admin_users': await query.edit_message_text(f"👥 Total Users: {len(users)}", reply_markup=admin_menu())
    elif data == 'admin_maint': maintenance = not maintenance; await query.edit_message_text(f"Maintenance: {maintenance}", reply_markup=admin_menu())
    elif data == 'back_menu':
        welcome = f"🔥 **WELCOME TO AHMAD CODM STORE** 🔥\n\n💰 Your Coins: {users[user_id]['coins']}"
        await query.edit_message_text(welcome, parse_mode="Markdown", reply_markup=main_menu())

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    text = update.message.text

    if users[user_id].get("waiting_uid"):
        item_key = users[user_id]["waiting_uid"]
        users[user_id]["uid"] = text
        users[user_id]["waiting_uid"] = None
        save_data()

        if item_key in COIN_SHOP:
            item = COIN_SHOP[item_key]
            users[user_id]["coins"] -= item["coins"]
            order_count += 1
            orders[str(order_count)] = {"user": user_id, "item": item["name"], "status": "pending", "uid": text}
            users[user_id]["history"].append(f"Order #{order_count}: {item['name']} -{item['coins']} coins")
            save_data()
            await update.message.reply_text(f"✅ Order Placed!\nItem: {item['name']}\nUID: {text}\nCost: {item['coins']} coins\nAdmin will deliver soon.", reply_markup=back_button())
            await context.bot.send_message(ADMIN_ID, f"🛒 **NEW COIN ORDER #{order_count}**\nUser: {user_id}\nUID: {text}\nItem: {item['name']}\n/approve {order_count} 0")

        else:
            await update.message.reply_text(f"✅ UID Saved: {text}\n\nStep 2: Pay to Opay and send screenshot 👇", reply_markup=back_button())
        return

    await update.message.reply_text("Send /start to use menu")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    global order_count
    order_count += 1
    item = "Naira Payment"
    orders[str(order_count)] = {"user": user_id, "item": item, "status": "pending", "uid": users[user_id]["uid"]}
    save_data()
    await update.message.reply_text("✅ Payment + UID received! Admin will confirm and add coins.", reply_markup=back_button())
    photo = update.message.photo[-1].file_id
    await context.bot.send_photo(ADMIN_ID, photo, caption=f"💰 **PAYMENT #{order_count}**\nUser: {user_id}\nUID: {users[user_id]['uid']}\n/approve {order_count} 100")

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id!= ADMIN_ID: return
    try:
        order_id = str(context.args[0])
        coins = int(context.args[1])
        user_id = orders[order_id]["user"]
        users[user_id]["coins"] += coins
        orders[order_id]["status"] = "approved"
        users[user_id]["history"].append(f"Order #{order_id}: +{coins} coins")
        save_data()
        await context.bot.send_message(int(user_id), f"✅ **Payment Approved!**\n+{coins} coins added to wallet", reply_markup=back_button())
        await update.message.reply_text(f"✅ Approved Order #{order_id}", reply_markup=admin_menu())
    except: await update.message.reply_text("Usage: /approve order_id coins")

def main():
    req = HTTPXRequest(connect_timeout=20, read_timeout=20) # FIX FOR RAILWAY
    app = Application.builder().token(TOKEN).request(req).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("approve", approve))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot V5 FINAL running on Railway... NO WAHALA")
    app.run_polling()

if __name__ == '__main__': main()
