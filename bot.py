import os
import json
import logging
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# الإعدادات وتسجيل الأحداث
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8734917516:AAGPOKvCI57OODnLRVwNjj-xQB0RGsMl0cs")
DATA_FILE = "data.json"

# تحميل وقراءة البيانات
def load_data():
    if not os.path.exists(DATA_FILE):
        return {
            "balance": 0.0,
            "expenses": [],
            "debts_to_me": [],
            "debts_on_me": [],
            "wishlist": []
        }
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            data.setdefault("balance", 0.0)
            data.setdefault("expenses", [])
            data.setdefault("debts_to_me", [])
            data.setdefault("debts_on_me", [])
            data.setdefault("wishlist", [])
            return data
    except Exception as e:
        logging.error(f"Error loading data: {e}")
        return {
            "balance": 0.0,
            "expenses": [],
            "debts_to_me": [],
            "debts_on_me": [],
            "wishlist": []
        }

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# لوحة المفاتيح الرئيسية
def get_main_keyboard():
    keyboard = [
        ["💰 الرصيد الحالي", "➕ إضافة مصروف"],
        ["📊 سجل المصاريف", "🛍️ ما أريد شراؤه"],
        ["📥 ديون لي (أطلبها)", "📤 ديون عليّ (مطلوبة مني)"],
        ["ℹ️ المساعدة والتعليمات"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# أمر البداية /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_text = (
        "👋 مرحباً بك في بوت إدارة المصاريف والديون الشخصية!\n\n"
        "استخدم الأزرار بالأسفل للتنقل السريع، أو اكتب الأوامر المباشرة:\n\n"
        "💵 *الرصيد والمصاريف:*\n"
        "• `/balance 1000` لضبط الرصيد\n"
        "• `/add_expense 50 غداء` لإضافة مصروف\n"
        "• `/expenses` لعرض سجل المصاريف\n\n"
        "📥 *ديون لي (عند الآخرين):*\n"
        "• `/add_debt_to_me أحمد 200 سلفة`\n"
        "• `/debts_to_me` لعرض القائمة\n"
        "• `/pay_debt_to_me 1` لتسديد دين بالرقم\n\n"
        "📤 *ديون عليّ (للآخرين):*\n"
        "• `/add_debt_on_me محمد 500 إيجار`\n"
        "• `/debts_on_me` لعرض القائمة\n"
        "• `/pay_debt_on_me 1` لسداد دين بالرقم\n\n"
        "🛍️ *قائمة المشتريات المستقبلية:*\n"
        "• `/add_wish لابتوب جديد 15000`\n"
        "• `/wishlist` لعرض القائمة والمجموع\n"
        "• `/del_wish 1` لحذف بند تم شراؤه"
    )
    await update.message.reply_text(
        welcome_text,
        reply_markup=get_main_keyboard(),
        parse_mode="Markdown"
    )

# الرصيد
async def balance_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if context.args:
        try:
            new_balance = float(context.args[0])
            data["balance"] = new_balance
            save_data(data)
            await update.message.reply_text(f"✅ تم تعديل الرصيد الحالي بنجاح إلى: *{new_balance:,.2f}*", parse_mode="Markdown")
            return
        except ValueError:
            await update.message.reply_text("⚠️ يرجى إدخال رقم صحيح، مثال:\n`/balance 1500`", parse_mode="Markdown")
            return

    await update.message.reply_text(f"💰 رصيدك الحالي هو: *{data['balance']:,.2f}*", parse_mode="Markdown")

# إضافة وعرض المصاريف
async def add_expense_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if len(context.args) < 2:
        await update.message.reply_text("⚠️ طريقة الاستخدام:\n`/add_expense المبلغ الوصف`\nمثال: `/add_expense 45 سوبرماركت`", parse_mode="Markdown")
        return

    try:
        amount = float(context.args[0])
        description = " ".join(context.args[1:])
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        data["expenses"].append({
            "amount": amount,
            "description": description,
            "date": date_str
        })
        data["balance"] -= amount
        save_data(data)

        await update.message.reply_text(
            f"✅ تم تسجيل المصروف: *{amount:,.2f}* ({description})\n"
            f"💰 الرصيد المتبقي: *{data['balance']:,.2f}*",
            parse_mode="Markdown"
        )
    except ValueError:
        await update.message.reply_text("⚠️ يرجى إدخال مبلغ صحيح في البداية.")

async def expenses_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data["expenses"]:
        await update.message.reply_text("📊 سجل المصاريف فارغ حتى الآن.")
        return

    text = "📊 *آخر المصاريف المسجلة:*\n\n"
    total = 0.0
    for i, exp in enumerate(reversed(data["expenses"][-15:]), 1):
        text += f"{i}. *{exp['amount']:,.2f}* — {exp['description']} _({exp['date']})_\n"
        total += exp["amount"]

    text += f"\n💵 إجمالي آخر المصاريف المعروضة: *{total:,.2f}*"
    await update.message.reply_text(text, parse_mode="Markdown")

# 1. ديون لي (أطلبها من الناس)
async def add_debt_to_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if len(context.args) < 2:
        await update.message.reply_text("⚠️ طريقة الاستخدام:\n`/add_debt_to_me الاسم المبلغ تفاصيل`\nمثال: `/add_debt_to_me أحمد 300 سلفة`", parse_mode="Markdown")
        return

    try:
        person = context.args[0]
        amount = float(context.args[1])
        details = " ".join(context.args[2:]) if len(context.args) > 2 else "بدون تفاصيل"
        date_str = datetime.now().strftime("%Y-%m-%d")

        data["debts_to_me"].append({
            "person": person,
            "amount": amount,
            "details": details,
            "date": date_str
        })
        save_data(data)

        await update.message.reply_text(f"✅ تم تسجيل دين لك على *{person}* بمبلغ: *{amount:,.2f}*", parse_mode="Markdown")
    except ValueError:
        await update.message.reply_text("⚠️ يرجى التأكد من كتابة المبلغ كرقم صحيح.")

async def list_debts_to_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data["debts_to_me"]:
        await update.message.reply_text("📥 ليس لديك أي ديون مسجلة عند الآخرين.")
        return

    text = "📥 *قائمة الديون التي تطلبها من الناس:*\n\n"
    total = 0.0
    for i, item in enumerate(data["debts_to_me"], 1):
        text += f"*{i}.* على `{item['person']}`: *{item['amount']:,.2f}* — {item['details']} _({item['date']})_\n"
        total += item["amount"]

    text += f"\n💰 *إجمالي ديونك عند الناس:* `{total:,.2f}`\n"
    text += "💡 لتسديد دين وحذفه: `/pay_debt_to_me رقم_الدين`"
    await update.message.reply_text(text, parse_mode="Markdown")

async def pay_debt_to_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not context.args:
        await update.message.reply_text("⚠️ حدد رقم الدين المراد تسديده، مثال:\n`/pay_debt_to_me 1`", parse_mode="Markdown")
        return

    try:
        idx = int(context.args[0]) - 1
        if 0 <= idx < len(data["debts_to_me"]):
            removed = data["debts_to_me"].pop(idx)
            save_data(data)
            await update.message.reply_text(f"🎉 تم تسديد وشطب دين *{removed['person']}* بقيمة *{removed['amount']:,.2f}* بنجاح!", parse_mode="Markdown")
        else:
            await update.message.reply_text("❌ رقم الدين غير موجود في القائمة.")
    except ValueError:
        await update.message.reply_text("⚠️ يرجى كتابة رقم صحيح.")

# 2. ديون عليّ (مطلوبة مني للناس)
async def add_debt_on_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if len(context.args) < 2:
        await update.message.reply_text("⚠️ طريقة الاستخدام:\n`/add_debt_on_me الاسم المبلغ تفاصيل`\nمثال: `/add_debt_on_me محمود 500 قسط`", parse_mode="Markdown")
        return

    try:
        person = context.args[0]
        amount = float(context.args[1])
        details = " ".join(context.args[2:]) if len(context.args) > 2 else "بدون تفاصيل"
        date_str = datetime.now().strftime("%Y-%m-%d")

        data["debts_on_me"].append({
            "person": person,
            "amount": amount,
            "details": details,
            "date": date_str
        })
        save_data(data)

        await update.message.reply_text(f"✅ تم تسجيل دين عليك لصالح *{person}* بمبلغ: *{amount:,.2f}*", parse_mode="Markdown")
    except ValueError:
        await update.message.reply_text("⚠️ يرجى التأكد من كتابة المبلغ كرقم صحيح.")

async def list_debts_on_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data["debts_on_me"]:
        await update.message.reply_text("📤 ليس عليك أي ديون مسجلة للآخرين، ما شاء الله!")
        return

    text = "📤 *قائمة الديون المطلوبة منك للناس:*\n\n"
    total = 0.0
    for i, item in enumerate(data["debts_on_me"], 1):
        text += f"*{i}.* لصالح `{item['person']}`: *{item['amount']:,.2f}* — {item['details']} _({item['date']})_\n"
        total += item["amount"]

    text += f"\n⚠️ *إجمالي الديون المطلوبة منك:* `{total:,.2f}`\n"
    text += "💡 لسداد دين وشطبه: `/pay_debt_on_me رقم_الدين`"
    await update.message.reply_text(text, parse_mode="Markdown")

async def pay_debt_on_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not context.args:
        await update.message.reply_text("⚠️ حدد رقم الدين المراد سداده، مثال:\n`/pay_debt_on_me 1`", parse_mode="Markdown")
        return

    try:
        idx = int(context.args[0]) - 1
        if 0 <= idx < len(data["debts_on_me"]):
            removed = data["debts_on_me"].pop(idx)
            save_data(data)
            await update.message.reply_text(f"✅ تم سداد وشطب دين *{removed['person']}* بقيمة *{removed['amount']:,.2f}* بنجاح!", parse_mode="Markdown")
        else:
            await update.message.reply_text("❌ رقم الدين غير موجود في القائمة.")
    except ValueError:
        await update.message.reply_text("⚠️ يرجى كتابة رقم صحيح.")

# 3. قائمة ما أريد شراؤه مستقبلاً (Wishlist)
async def add_wish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not context.args:
        await update.message.reply_text("⚠️ طريقة الاستخدام:\n`/add_wish اسم الغرض السعر_التقريبي`\nمثال: `/add_wish سماعة بلوتوث 800`", parse_mode="Markdown")
        return

    # استخراج السعر لو كتبه في النهاية
    args = list(context.args)
    price = 0.0
    try:
        price = float(args[-1])
        item_name = " ".join(args[:-1])
    except ValueError:
        item_name = " ".join(args)

    if not item_name:
        item_name = f"غرض بسعر {price:,.2f}"

    data["wishlist"].append({
        "item": item_name,
        "price": price,
        "date": datetime.now().strftime("%Y-%m-%d")
    })
    save_data(data)

    price_str = f" بسعر تقديري *{price:,.2f}*" if price > 0 else ""
    await update.message.reply_text(f"🛍️ تم إضافة *{item_name}*{price_str} إلى قائمة المشتريات المستقبلية!", parse_mode="Markdown")

async def list_wishlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data["wishlist"]:
        await update.message.reply_text("🛍️ قائمة المشتريات المستقبلية فارغة.\nأضف أغراضك عبر: `/add_wish اسم_الغرض السعر`", parse_mode="Markdown")
        return

    text = "🛍️ *قائمة ما تريد شراؤه مستقبلاً:*\n\n"
    total = 0.0
    for i, item in enumerate(data["wishlist"], 1):
        price_val = item.get("price", 0.0)
        total += price_val
        p_txt = f"— *{price_val:,.2f}*" if price_val > 0 else ""
        text += f"*{i}.* {item['item']} {p_txt}\n"

    if total > 0:
        text += f"\n📊 *إجمالي المبلغ التقديري المطلوب:* `{total:,.2f}`\n"
    text += "💡 لحذف غرض بعد شرائه: `/del_wish الرقم`"
    await update.message.reply_text(text, parse_mode="Markdown")

async def del_wish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not context.args:
        await update.message.reply_text("⚠️ حدد رقم الغرض لحذفه، مثال:\n`/del_wish 1`", parse_mode="Markdown")
        return

    try:
        idx = int(context.args[0]) - 1
        if 0 <= idx < len(data["wishlist"]):
            removed = data["wishlist"].pop(idx)
            save_data(data)
            await update.message.reply_text(f"🗑️ تم حذف *{removed['item']}* من قائمة المشتريات المستقبلية!", parse_mode="Markdown")
        else:
            await update.message.reply_text("❌ الرقم غير موجود في القائمة.")
    except ValueError:
        await update.message.reply_text("⚠️ يرجى كتابة رقم صحيح.")

# معالج ضغطات أزرار الكيبورد
async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "💰 الرصيد الحالي":
        await balance_cmd(update, context)
    elif text == "➕ إضافة مصروف":
        await update.message.reply_text("📝 لإضافة مصروف اكتب:\n`/add_expense المبلغ الوصف`\nمثال: `/add_expense 30 قهوة`", parse_mode="Markdown")
    elif text == "📊 سجل المصاريف":
        await expenses_cmd(update, context)
    elif text == "📥 ديون لي (أطلبها)":
        await list_debts_to_me(update, context)
    elif text == "📤 ديون عليّ (مطلوبة مني)":
        await list_debts_on_me(update, context)
    elif text == "🛍️ ما أريد شراؤه":
        await list_wishlist(update, context)
    elif text == "ℹ️ المساعدة والتعليمات":
        await start(update, context)

# نقطة الانطلاق الرئيسية
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    # الأوامر الأساسية
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", start))
    app.add_handler(CommandHandler("balance", balance_cmd))
    app.add_handler(CommandHandler("add_expense", add_expense_cmd))
    app.add_handler(CommandHandler("expenses", expenses_cmd))

    # أوامر ديون لي
    app.add_handler(CommandHandler("add_debt_to_me", add_debt_to_me))
    app.add_handler(CommandHandler("debts_to_me", list_debts_to_me))
    app.add_handler(CommandHandler("pay_debt_to_me", pay_debt_to_me))

    # أوامر ديون عليّ
    app.add_handler(CommandHandler("add_debt_on_me", add_debt_on_me))
    app.add_handler(CommandHandler("debts_on_me", list_debts_on_me))
    app.add_handler(CommandHandler("pay_debt_on_me", pay_debt_on_me))

    # أوامر قائمة الأمنيات/المشتريات
    app.add_handler(CommandHandler("add_wish", add_wish))
    app.add_handler(CommandHandler("wishlist", list_wishlist))
    app.add_handler(CommandHandler("del_wish", del_wish))

    # معالج النصوص والأزرار
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_buttons))

    print("🤖 البوت يعمل بنجاح...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
