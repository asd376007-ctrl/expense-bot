# -*- coding: utf-8 -*-
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import json
import os
from datetime import datetime

# ========== التوكن ==========
import os
TOKEN = os.environ.get("8734917516:AAFkqA0MLDX6QDSte1rveE5be43Bv10Rm8g")  # ←←← غير السطر ده بالتوكن بتاعك

DATA_FILE = "data.json"
SUPPORTED_CURRENCIES = ["EGP", "USD", "SAR", "EUR", "AED", "KWD", "QAR", "GBP"]

# ========== دوال البيانات ==========
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def get_user_data(user_id):
    data = load_data()
    user_id = str(user_id)
    if user_id not in data:
        data[user_id] = {
            "balance": 0,
            "currency": "EGP",
            "expenses": [],
            "debts": [],
            "waiting_for": None,
            "unlocked": False
        }
        save_data(data)
    if "unlocked" not in data[user_id]:
        data[user_id]["unlocked"] = False
        save_data(data)
    return data[user_id]

def update_user_data(user_id, user_data):
    data = load_data()
    data[str(user_id)] = user_data
    save_data(data)

# ========== لوحة الأزرار ==========
def main_keyboard():
    keyboard = [
        [KeyboardButton("💰 المبلغ الرئيسي"), KeyboardButton("🛒 إضافة مصروف")],
        [KeyboardButton("📊 عرض الرصيد"), KeyboardButton("📜 سجل المصروفات")],
        [KeyboardButton("💳 الديون"), KeyboardButton("💱 تغيير العملة")],
        [KeyboardButton("🗑️ مسح كل البيانات")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# ========== أوامر ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pass

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text.strip()
    user_data = get_user_data(user_id)

    # ========== فتح البوت ==========
    if text == "افتح مصاريفي":
        user_data["unlocked"] = True
        update_user_data(user_id, user_data)
        await update.message.reply_text(
            f"أهلاً يا {update.effective_user.first_name} 👋\n\n"
            "تم فتح بوت المصاريف بنجاح.\n"
            "استخدم الأزرار تحت للتحكم.\n\n"
            "عشان تقفل البوت ابعت: اقفل مصاريفي",
            reply_markup=main_keyboard()
        )
        return

    # ========== قفل البوت ==========
    if text == "اقفل مصاريفي":
        user_data["unlocked"] = False
        user_data["waiting_for"] = None
        update_user_data(user_id, user_data)
        await update.message.reply_text(
            "تم قفل البوت.\n"
            "عشان تفتحه تاني ابعت: افتح مصاريفي"
        )
        return

    # ========== لو البوت مقفول مش هيرد ==========
    if user_data.get("unlocked") != True:
        return

    # ========== الأزرار الرئيسية ==========
    main_buttons = [
        "💰 المبلغ الرئيسي", "🛒 إضافة مصروف", "📊 عرض الرصيد",
        "📜 سجل المصروفات", "💳 الديون", "💱 تغيير العملة", "🗑️ مسح كل البيانات"
    ]

    if text in main_buttons:
        user_data["waiting_for"] = None
        update_user_data(user_id, user_data)

        if text == "💰 المبلغ الرئيسي":
            user_data["waiting_for"] = "set_balance"
            update_user_data(user_id, user_data)
            await update.message.reply_text(
                f"اكتب المبلغ الرئيسي الجديد (بالعملة الحالية: {user_data['currency']}):\nمثال: 5000"
            )
            return

        elif text == "🛒 إضافة مصروف":
            user_data["waiting_for"] = "add_expense"
            update_user_data(user_id, user_data)
            await update.message.reply_text(
                "اكتب المصروف بالشكل ده:\n\n"
                "• اسم المبلغ\nمثال: أكل 75\n\n"
                "• أو اسم المبلغ العملة\nمثال: أكل 20 USD\n\n"
                f"العملة الافتراضية: {user_data['currency']}"
            )
            return

        elif text == "📊 عرض الرصيد":
            balance = user_data["balance"]
            currency = user_data["currency"]
            expenses_count = len(user_data["expenses"])
            debts_count = len(user_data["debts"])

            debts_summary = {}
            for d in user_data["debts"]:
                cur = d.get("currency", currency)
                debts_summary[cur] = debts_summary.get(cur, 0) + d["amount"]

            msg = f"💰 **المبلغ الرئيسي:** {balance:.2f} {currency}\n\n"
            msg += f"📜 عدد المصروفات: {expenses_count}\n"
            msg += f"💳 عدد الديون: {debts_count}\n"
            if debts_summary:
                msg += "\nإجمالي الديون:\n"
                for cur, total in debts_summary.items():
                    msg += f"• {total:.2f} {cur}\n"
            await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=main_keyboard())
            return

        elif text == "📜 سجل المصروفات":
            expenses = user_data["expenses"]
            if not expenses:
                await update.message.reply_text("مفيش مصروفات مسجلة لسه.", reply_markup=main_keyboard())
                return
            recent = expenses[-15:]
            msg = "📜 **آخر المصروفات:**\n\n"
            for exp in reversed(recent):
                msg += f"• {exp['name']} → {exp['amount']:.2f} {exp['currency']}\n  📅 {exp['date']}\n\n"
            await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=main_keyboard())
            return

        elif text == "💳 الديون":
            keyboard = [
                [InlineKeyboardButton("➕ إضافة دين جديد", callback_data="add_debt")],
                [InlineKeyboardButton("📋 عرض كل الديون", callback_data="list_debts")],
                [InlineKeyboardButton("🗑️ مسح كل الديون", callback_data="clear_debts")]
            ]
            await update.message.reply_text("قسم الديون:", reply_markup=InlineKeyboardMarkup(keyboard))
            return

        elif text == "💱 تغيير العملة":
            user_data["waiting_for"] = "change_currency"
            update_user_data(user_id, user_data)
            await update.message.reply_text(
                f"العملة الحالية: **{user_data['currency']}**\n\n"
                f"اكتب رمز العملة:\n{', '.join(SUPPORTED_CURRENCIES)}",
                parse_mode="Markdown"
            )
            return

        elif text == "🗑️ مسح كل البيانات":
            keyboard = [
                [InlineKeyboardButton("✅ نعم، امسح كل حاجة", callback_data="confirm_clear")],
                [InlineKeyboardButton("❌ لا، رجوع", callback_data="cancel_clear")]
            ]
            await update.message.reply_text(
                "⚠️ هل أنت متأكد؟ سيتم مسح كل البيانات.",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return

    # ========== إدخال البيانات ==========
    if user_data["waiting_for"] == "set_balance":
        try:
            amount = float(text.replace(",", "."))
            user_data["balance"] = amount
            user_data["waiting_for"] = None
            update_user_data(user_id, user_data)
            await update.message.reply_text(
                f"✅ تم تعيين المبلغ الرئيسي إلى: **{amount:.2f} {user_data['currency']}**",
                parse_mode="Markdown",
                reply_markup=main_keyboard()
            )
        except:
            await update.message.reply_text("❌ اكتب رقم صحيح (مثال: 5000)")
        return

    if user_data["waiting_for"] == "add_expense":
        try:
            parts = text.split()
            if len(parts) < 2:
                raise ValueError
            currency = user_data["currency"]
            if parts[-1].upper() in SUPPORTED_CURRENCIES:
                currency = parts[-1].upper()
                amount = float(parts[-2].replace(",", "."))
                name = " ".join(parts[:-2])
            else:
                amount = float(parts[-1].replace(",", "."))
                name = " ".join(parts[:-1])
            if amount <= 0:
                await update.message.reply_text("❌ المبلغ لازم يكون أكبر من صفر")
                return
            if currency == user_data["currency"]:
                user_data["balance"] -= amount
            expense = {
                "name": name,
                "amount": amount,
                "currency": currency,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            user_data["expenses"].append(expense)
            user_data["waiting_for"] = None
            update_user_data(user_id, user_data)
            msg = f"✅ تم تسجيل المصروف:\n📌 {name}\n💰 {amount:.2f} {currency}\n📅 {expense['date']}\n\n"
            if currency == user_data["currency"]:
                msg += f"الرصيد الحالي: {user_data['balance']:.2f} {user_data['currency']}"
            else:
                msg += "⚠️ عملة مختلفة، لم يتم الخصم من الرصيد."
            await update.message.reply_text(msg, reply_markup=main_keyboard())
        except:
            await update.message.reply_text(
                "❌ الصيغة غلط.\nاكتب: اسم المبلغ\nمثال: أكل 75\nأو: أكل 20 USD"
            )
        return

    if user_data["waiting_for"] == "add_debt":
        try:
            parts = text.replace("-", " ").split()
            if len(parts) < 2:
                raise ValueError
            currency = user_data["currency"]
            if parts[-1].upper() in SUPPORTED_CURRENCIES:
                currency = parts[-1].upper()
                amount = float(parts[-2].replace(",", "."))
                name = " ".join(parts[:-2])
            else:
                amount = float(parts[-1].replace(",", "."))
                name = " ".join(parts[:-1])
            debt = {
                "name": name,
                "amount": amount,
                "currency": currency,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            user_data["debts"].append(debt)
            user_data["waiting_for"] = None
            update_user_data(user_id, user_data)
            await update.message.reply_text(
                f"✅ تم إضافة دين:\n👤 {name}\n💰 {amount:.2f} {currency}\n📅 {debt['date']}",
                reply_markup=main_keyboard()
            )
        except:
            await update.message.reply_text("❌ اكتب: اسم الشخص والمبلغ\nمثال: أحمد 150")
        return

    if user_data["waiting_for"] == "change_currency":
        currency = text.upper().strip()
        if currency in SUPPORTED_CURRENCIES:
            user_data["currency"] = currency
            user_data["waiting_for"] = None
            update_user_data(user_id, user_data)
            await update.message.reply_text(
                f"✅ تم تغيير العملة إلى: **{currency}**",
                parse_mode="Markdown",
                reply_markup=main_keyboard()
            )
        else:
            await update.message.reply_text(
                f"❌ العملة مش مدعومة.\nالمتاح: {', '.join(SUPPORTED_CURRENCIES)}"
            )
        return

    # رسالة افتراضية بعد الفتح
    await update.message.reply_text("استخدم الأزرار الموجودة تحت.", reply_markup=main_keyboard())

# ========== الأزرار المضمنة ==========
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    user_data = get_user_data(user_id)
    data = query.data

    if data == "add_debt":
        user_data["waiting_for"] = "add_debt"
        update_user_data(user_id, user_data)
        await query.edit_message_text("اكتب اسم الشخص والمبلغ:\nمثال: أحمد 150\nأو: سارة 200 USD")

    elif data == "list_debts":
        if not user_data["debts"]:
            await query.edit_message_text("مفيش ديون مسجلة حالياً.")
            return
        text = "📋 **قائمة الديون:**\n\n"
        for i, debt in enumerate(user_data["debts"], 1):
            text += f"{i}. {debt['name']} → {debt['amount']:.2f} {debt.get('currency', 'EGP')}\n"
            text += f"   📅 {debt.get('date', '-')}\n\n"
        await query.edit_message_text(text, parse_mode="Markdown")

    elif data == "clear_debts":
        user_data["debts"] = []
        update_user_data(user_id, user_data)
        await query.edit_message_text("✅ تم مسح كل الديون.")

    elif data == "confirm_clear":
        user_data["balance"] = 0
        user_data["expenses"] = []
        user_data["debts"] = []
        user_data["waiting_for"] = None
        update_user_data(user_id, user_data)
        await query.edit_message_text("✅ تم مسح كل البيانات بنجاح.")

    elif data == "cancel_clear":
        await query.edit_message_text("تم الإلغاء.")

# ========== تشغيل البوت ==========
def main():
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO
    )
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("البوت شغال الآن...")
    app.run_polling()

if __name__ == "__main__":
    main()
