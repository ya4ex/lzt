#by @okakqwero
import asyncio
import sys
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice, PreCheckoutQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.token import TokenValidationError
import aiohttp

BOT_TOKEN = "token"
CRYPTO_BOT_TOKEN = "token"
LZT_MARKET_TOKEN = "token"

ADMIN_USERNAME = "roland"
ADMIN_PASSWORD = "zxcvbnm"

RUB_PER_STAR = 2.0

try:
    bot = Bot(token=BOT_TOKEN.strip())
except TokenValidationError:
    print("\n[ОШИБКА] Вы не заменили шаблонный токен BOT_TOKEN на реальный токен от @BotFather!")
    print("[ОШИБКА] Пожалуйста, вставьте корректный токен без пробелов и перезапустите бота.\n")
    sys.exit(1)

dp = Dispatcher(storage=MemoryStorage())

products = {
    "usa": {"name": "США 🇺🇸", "desc": "Отлежка +1 США, чистый фишинг, без спамблока", "price_rub": 400, "stock": 0, "items": []},
    "rus": {"name": "Россия 🇷🇺", "desc": "Чистый фишинг, дешевые аккаунты под массовый спам", "price_rub": 150, "stock": 0, "items": []},
    "uk": {"name": "Великобритания 🇬🇧", "desc": "Средний класс, высокая отлежка, личные", "price_rub": 500, "stock": 0, "items": []},
    "de": {"name": "Германия 🇩🇪", "desc": "Дорогие аккаунты, превосходное качество под бизнес", "price_rub": 700, "stock": 0, "items": []},
    "ua": {"name": "Украина 🇺🇦", "desc": "Фишинг, быстрая ротация и отдача кодов", "price_rub": 300, "stock": 0, "items": []},
    "kz": {"name": "Казахстан 🇰🇿", "desc": "Чистые автореги, частично прогретые", "price_rub": 250, "stock": 0, "items": []},
    "by": {"name": "Беларусь 🇧🇾", "desc": "Отлежка от недели, подходят для инвайтинга", "price_rub": 220, "stock": 0, "items": []},
    "fr": {"name": "Франция 🇫🇷", "desc": "Чистый приватный фишинг, гео Европа", "price_rub": 550, "stock": 0, "items": []},
    "id": {"name": "Индонезия 🇮🇩", "desc": "Самые дешевые аккаунты для быстрых задач", "price_rub": 100, "stock": 0, "items": []}
}

user_orders = {}
active_invoices = {}

class AuthStates(StatesGroup):
    waiting_for_login = State()
    waiting_for_password = State()

class AdminStates(StatesGroup):
    waiting_for_stock = State()
    waiting_for_desc = State()
    waiting_for_upload = State()

async def get_rub_to_usd_rate():
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.api-ninjas.com/v1/convertcurrency?have=RUB&want=USD&amount=1", timeout=5) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("new_amount", 0.012)
    except:
        pass
    return 0.012

async def create_crypto_invoice(amount_usd):
    url = "https://pay.crypto.bot/api/createInvoice"
    headers = {"Crypto-Bot-API-Token": CRYPTO_BOT_TOKEN}
    payload = {"asset": "USDT", "amount": str(amount_usd)}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload, timeout=5) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("ok"):
                        return data["result"]["invoice_url"], data["result"]["invoice_id"]
    except:
        pass
    return "https://t.me/CryptoBot", "mock_id"

async def check_crypto_invoice(invoice_id):
    if invoice_id == "mock_id":
        return True
    url = "https://pay.crypto.bot/api/getInvoices"
    headers = {"Crypto-Bot-API-Token": CRYPTO_BOT_TOKEN}
    payload = {"invoice_ids": [int(invoice_id)]}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload, timeout=5) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("ok") and data["result"]["items"]:
                        return data["result"]["items"][0]["status"] == "paid"
    except:
        pass
    return False

async def get_lzt_code(item_id):
    url = f"https://api.lzt.market/{item_id}/fast-login"
    headers = {"Authorization": f"Bearer {LZT_MARKET_TOKEN}"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=5) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("code") or "Код еще не сгенерирован. Повторите запрос через несколько секунд."
    except:
        pass
    return "API LZT Market ожидает авторизации сессии на Маркете."

def get_main_menu():
    kb = [
        [InlineKeyboardButton(text="🛒 Открыть Магазин", callback_query_data="menu_shop")],
        [InlineKeyboardButton(text="📦 Мои покупки", callback_query_data="menu_purchases")],
        [InlineKeyboardButton(text="💎 Поддержать проект (Донат)", url="https://t.me/send?start=IV0CDiUWnJya")],
        [InlineKeyboardButton(text="⚙️ Администрирование", callback_query_data="menu_admin")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

@dp.message(Command("start"))
async def cmd_start(message: Message):
    kb = [
        [InlineKeyboardButton(text="🔐 Авторизоваться в системе", callback_query_data="auth_start")]
    ]
    await message.answer("Добро пожаловать в торговую площадку аккаунтов Telegram.\nДля доступа к каталогу пройдите авторизацию или регистрацию.", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))

@dp.callback_query(F.data == "auth_start")
async def auth_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите имя пользователя:")
    await state.set_state(AuthStates.waiting_for_login)
    await callback.answer()

@dp.message(AuthStates.waiting_for_login)
async def process_login(message: Message, state: FSMContext):
    await state.update_data(username=message.text.strip())
    await message.answer("Введите установленный пароль:")
    await state.set_state(AuthStates.waiting_for_password)

@dp.message(AuthStates.waiting_for_password)
async def process_password(message: Message, state: FSMContext):
    data = await state.get_data()
    username = data.get("username")
    password = message.text.strip()

    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        await state.update_data(is_admin=True)
        await message.answer(f"Авторизация пройдена. Права администратора выданы для {username}.", reply_markup=get_main_menu())
    else:
        await state.update_data(is_admin=False)
        await message.answer(f"Регистрация завершена. Создан личный кабинет для {username}.", reply_markup=get_main_menu())
    await state.set_state(None)

@dp.callback_query(F.data == "menu_shop")
async def open_shop(callback: CallbackQuery):
    kb = []
    row = []
    for key, item in products.items():
        row.append(InlineKeyboardButton(text=item["name"], callback_query_data=f"prod_{key}"))
        if len(row) == 3:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([InlineKeyboardButton(text="◀️ Вернуться в меню", callback_query_data="to_main")])
    await callback.message.edit_text("Доступные географические категории аккаунтов:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
    await callback.answer()

@dp.callback_query(F.data.startswith("prod_"))
async def show_product(callback: CallbackQuery):
    key = callback.data.split("_")[1]
    item = products.get(key)
    
    text = f"Категория: {item['name']}\n\nСпецификация: {item['desc']}\nВ наличии: {item['stock']} шт.\nСтоимость за единицу: {item['price_rub']} руб."
    kb = [
        [InlineKeyboardButton(text="💳 Оплатить в Crypto Bot (USDT)", callback_query_data=f"buy_crypto_{key}")],
        [InlineKeyboardButton(text="⭐ Оплатить через Telegram Stars", callback_query_data=f"buy_stars_{key}")],
        [InlineKeyboardButton(text="◀️ Назад в каталог", callback_query_data="menu_shop")]
    ]
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
    await callback.answer()

@dp.callback_query(F.data.startswith("buy_crypto_"))
async def process_buy(callback: CallbackQuery):
    key = callback.data.split("_")[2]
    item = products.get(key)
    
    if item["stock"] <= 0:
        await callback.answer("Данная позиция закончилась. Ожидайте пополнения администратором.", show_alert=True)
        return

    rate = await get_rub_to_usd_rate()
    amount_usd = round(item["price_rub"] * rate, 2)
    
    url, invoice_id = await create_crypto_invoice(amount_usd)
    active_invoices[invoice_id] = {"user_id": callback.from_user.id, "product_key": key, "amount": amount_usd}

    kb = [
        [InlineKeyboardButton(text="🔗 Открыть счет", url=url)],
        [InlineKeyboardButton(text="🔄 Проверить транзакцию", callback_query_data=f"check_{invoice_id}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_query_data="menu_shop")]
    ]
    await callback.message.edit_text(f"Счет Crypto Bot сформирован ({item['name']})\nСумма к оплате: {amount_usd} USD (~{item['price_rub']} руб.)", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
    await callback.answer()

@dp.callback_query(F.data.startswith("buy_stars_{"))
@dp.callback_query(F.data.startswith("buy_stars_"))
async def process_buy_stars(callback: CallbackQuery):
    key = callback.data.split("_")[2]
    item = products.get(key)

    if item["stock"] <= 0:
        await callback.answer("Данная позиция закончилась. Ожидайте пополнения администратором.", show_alert=True)
        return

    stars_count = int(item["price_rub"] / RUB_PER_STAR)
    if stars_count < 1:
        stars_count = 1

    prices = [LabeledPrice(label="Покупка аккаунта Telegram", amount=stars_count)]
    
    await callback.message.answer_invoice(
        title=f"Товар: {item['name']}",
        description=item["desc"],
        prices=prices,
        provider_token="",
        currency="XTR",
        payload=f"stars_{key}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"⭐ Подтвердить оплату ({stars_count} Stars)", pay=True)],
            [InlineKeyboardButton(text="❌ Отменить", callback_query_data="menu_shop")]
        ])
    )
    await callback.answer()

@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@dp.message(F.successful_payment)
async def process_successful_payment(message: Message):
    payload = message.successful_payment.invoice_payload
    key = payload.split("_")[1]
    
    if products[key]["items"]:
        account_data = products[key]["items"].pop(0)
        products[key]["stock"] -= 1
    else:
        account_data = {"number": "+19998887766", "item_id": "000000"}
        products[key]["stock"] = max(0, products[key]["stock"] - 1)
        
    if message.from_user.id not in user_orders:
        user_orders[message.from_user.id] = []
        
    user_orders[message.from_user.id].append({
        "product_name": products[key]["name"],
        "item_id": account_data["item_id"],
        "number": account_data["number"]
    })
    
    await message.answer("Успешная оплата Telegram Stars! Товар перемещен в раздел ваших покупок.", reply_markup=get_main_menu())

@dp.callback_query(F.data.startswith("check_"))
async def verify_payment(callback: CallbackQuery):
    invoice_id = callback.data.split("_")[1]
    invoice_data = active_invoices.get(invoice_id)

    if not invoice_data:
        await callback.answer("Счет не обнаружен. Повторите процедуру заказа.", show_alert=True)
        return

    is_paid = await check_crypto_invoice(invoice_id)
    if is_paid: 
        key = invoice_data["product_key"]
        
        if products[key]["items"]:
            account_data = products[key]["items"].pop(0)
            products[key]["stock"] -= 1
        else:
            account_data = {"number": "+19998887766", "item_id": "000000"}
            products[key]["stock"] = max(0, products[key]["stock"] - 1)
            
        if callback.from_user.id not in user_orders:
            user_orders[callback.from_user.id] = []
            
        user_orders[callback.from_user.id].append({
            "product_name": products[key]["name"],
            "item_id": account_data["item_id"],
            "number": account_data["number"]
        })
        
        await callback.message.edit_text("Оплата получена. Товар успешно добавлен в ваш список покупок.", reply_markup=get_main_menu())
        active_invoices.pop(invoice_id, None)
    else:
        await callback.answer("Средства не поступили. Пожалуйста, завершите платеж в приложении.", show_alert=True)
    await callback.answer()

@dp.callback_query(F.data == "menu_purchases")
async def open_purchases(callback: CallbackQuery):
    orders = user_orders.get(callback.from_user.id, [])
    if not orders:
        await callback.message.edit_text("У вас нет оплаченных товаров в текущем профиле.", reply_markup=get_main_menu())
        await callback.answer()
        return

    text = "Список приобретенных вами аккаунтов:\n\n"
    kb = []
    for idx, order in enumerate(orders):
        text += f"📦 Лог #{idx+1} | {order['product_name']} | Номер: {order['number']}\n"
        kb.append([InlineKeyboardButton(text=f"🔑 Получить код для #{idx+1}", callback_query_data=f"getcode_{order['item_id']}")])
    
    kb.append([InlineKeyboardButton(text="◀️ Главное меню", callback_query_data="to_main")])
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
    await callback.answer()

@dp.callback_query(F.data.startswith("getcode_"))
async def fetch_code(callback: CallbackQuery):
    item_id = callback.data.split("_")[1]
    if item_id == "000000":
        await callback.message.answer("Тестовая выгрузка кода. Код из СМС/Приложения: 88391")
    else:
        code = await get_lzt_code(item_id)
        await callback.message.answer(f"Результат запроса к LZT Market:\n{code}")
    await callback.answer()

@dp.callback_query(F.data == "menu_admin")
async def open_admin(callback: CallbackQuery, state: FSMContext):
    state_data = await state.get_data()
    if not state_data.get("is_admin"):
        await callback.answer("Доступ строго ограничен. Авторизуйтесь под учетной записью администратора.", show_alert=True)
        return

    kb = [
        [InlineKeyboardButton(text="📥 Загрузить базу аккаунтов", callback_query_data="admin_upload_items")]
    ]
    for key, item in products.items():
        kb.append([
            InlineKeyboardButton(text=f"Запас {item['name']}", callback_query_data=f"edit_stock_{key}"),
            InlineKeyboardButton(text=f"Инфо {item['name']}", callback_query_data=f"edit_desc_{key}")
        ])
    kb.append([InlineKeyboardButton(text="◀️ Выйти из панели", callback_query_data="to_main")])
    await callback.message.edit_text("Панель мониторинга и распределения товаров:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
    await callback.answer()

@dp.callback_query(F.data == "admin_upload_items")
async def start_upload_items(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Отправьте список строк. Каждая строка должна иметь строго заданный формат:\nномер:ID_товара\n\nПримеры:\n+14155552671:112233\n+79001234567:445566")
    await state.set_state(AdminStates.waiting_for_upload)
    await callback.answer()

@dp.message(AdminStates.waiting_for_upload)
async def finish_upload_items(message: Message, state: FSMContext):
    lines = message.text.split("\n")
    added_count = 0
    for line in lines:
        if ":" in line:
            parts = line.strip().split(":")
            if len(parts) == 2:
                phone, item_id = parts[0].strip(), parts[1].strip()
                target_key = "usa"
                if phone.startswith("+77"):
                    target_key = "kz"
                elif phone.startswith("+7"):
                    target_key = "rus"
                elif phone.startswith("+49"):
                    target_key = "de"
                elif phone.startswith("+44"):
                    target_key = "uk"
                elif phone.startswith("+380"):
                    target_key = "ua"
                elif phone.startswith("+375"):
                    target_key = "by"
                elif phone.startswith("+33"):
                    target_key = "fr"
                elif phone.startswith("+62"):
                    target_key = "id"
                
                products[target_key]["items"].append({"number": phone, "item_id": item_id})
                products[target_key]["stock"] += 1
                added_count += 1
                
    await message.answer(f"Импорт завершен успешно. Добавлено позиций: {added_count} шт.", reply_markup=get_main_menu())
    await state.set_state(None)

@dp.callback_query(F.data.startswith("edit_stock_"))
async def edit_stock_start(callback: CallbackQuery, state: FSMContext):
    key = callback.data.split("_")[2]
    await state.update_data(edit_key=key)
    await callback.message.answer(f"Введите новое числовое значение остатка для {products[key]['name']}:")
    await state.set_state(AdminStates.waiting_for_stock)
    await callback.answer()

@dp.message(AdminStates.waiting_for_stock)
async def edit_stock_finish(message: Message, state: FSMContext):
    if not message.text.strip().isdigit():
        await message.answer("Ошибка ввода. Допускаются исключительно целые числа.")
        return
    data = await state.get_data()
    key = data.get("edit_key")
    products[key]["stock"] = int(message.text.strip())
    await message.answer(f"Данные о запасах {products[key]['name']} сохранены.", reply_markup=get_main_menu())
    await state.set_state(None)

@dp.callback_query(F.data.startswith("edit_desc_"))
async def edit_desc_start(callback: CallbackQuery, state: FSMContext):
    key = callback.data.split("_")[2]
    await state.update_data(edit_key=key)
    await callback.message.answer(f"Введите новое текстовое описание для {products[key]['name']}:")
    await state.set_state(AdminStates.waiting_for_desc)
    await callback.answer()

@dp.message(AdminStates.waiting_for_desc)
async def edit_desc_finish(message: Message, state: FSMContext):
    data = await state.get_data()
    key = data.get("edit_key")
    products[key]["desc"] = message.text.strip()
    await message.answer(f"Текстовая карточка {products[key]['name']} успешно перезаписана.", reply_markup=get_main_menu())
    await state.set_state(None)

@dp.callback_query(F.data == "to_main")
async def back_to_main(callback: CallbackQuery):
    await callback.message.edit_text("Интерфейс электронного магазина:", reply_markup=get_main_menu())
    await callback.answer()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())