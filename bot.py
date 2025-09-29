from aiogram import Bot, Dispatcher, executor, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.dispatcher import FSMContext
import os
import asyncio

API_TOKEN = os.getenv("BOT_TOKEN")
REQUIRED_CHANNEL = "@tea_guard"

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot, storage=MemoryStorage())

# Чайная база данных
TEA_DB = {
    "тегуанинь (улун)": {"ml_per_g": 20, "temp": "90–95°C", "first_infuse_sec": 10, "infuse_increment_sec": 5, "typical_infuses": 6},
    "дань цун (улун)": {"ml_per_g": 18, "temp": "95°C", "first_infuse_sec": 8, "infuse_increment_sec": 6, "typical_infuses": 6},
    "улун (общий)": {"ml_per_g": 20, "temp": "90–95°C", "first_infuse_sec": 12, "infuse_increment_sec": 6, "typical_infuses": 6},
    "белый чай": {"ml_per_g": 20, "temp": "75–85°C", "first_infuse_sec": 60, "infuse_increment_sec": 30, "typical_infuses": 2},
    "жёлтый чай": {"ml_per_g": 20, "temp": "85–90°C", "first_infuse_sec": 45, "infuse_increment_sec": 20, "typical_infuses": 3},
    "красный чай (хун ча)": {"ml_per_g": 20, "temp": "90–95°C", "first_infuse_sec": 45, "infuse_increment_sec": 20, "typical_infuses": 3},
    "зеленый чай (китайский)": {"ml_per_g": 25, "temp": "70–80°C", "first_infuse_sec": 30, "infuse_increment_sec": 15, "typical_infuses": 2},
    "шу пуэр": {"ml_per_g": 20, "temp": "100°C", "first_infuse_sec": 8, "infuse_increment_sec": 8, "typical_infuses": 6},
    "шэн пуэр": {"ml_per_g": 25, "temp": "95–100°C", "first_infuse_sec": 8, "infuse_increment_sec": 8, "typical_infuses": 6},
    "хэйча": {"ml_per_g": 25, "temp": "95–100°C", "first_infuse_sec": 10, "infuse_increment_sec": 8, "typical_infuses": 5},
}

# Варианты посуды
VESSEL_TYPES = ["гайвань", "исинский чайник", "типод", "термос", "стеклянный чайник"]

# Варианты материалов
MATERIALS = ["фарфор", "глина", "стекло", "металл"]

# Машина состояний
class BrewStates(StatesGroup):
    CHOOSING_TEA = State()
    CHOOSING_VESSEL = State()
    CHOOSING_MATERIAL = State()
    ENTERING_VOLUME = State()

# Проверка подписки
async def check_subscription(user_id):
    try:
        member = await bot.get_chat_member(REQUIRED_CHANNEL, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

# /start
@dp.message_handler(commands=["start"])
async def start(message: types.Message):
    subscribed = await check_subscription(message.from_user.id)
    if not subscribed:
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("📢 Подписаться на канал", url=f"https://t.me/{REQUIRED_CHANNEL.replace('@','')}"))
        kb.add(types.InlineKeyboardButton("✅ Проверить подписку", callback_data="check_subs"))
        await message.answer("👋 Привет! Чтобы пользоваться ботом, подпишись на канал @tea_guard", reply_markup=kb)
        return

    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for tea in TEA_DB.keys():
        kb.add(types.KeyboardButton(tea))
    await message.answer("🍵 Выбери сорт чая:", reply_markup=kb)
    await BrewStates.CHOOSING_TEA.set()

# Проверка подписки повторно
@dp.callback_query_handler(lambda c: c.data == "check_subs")
async def recheck(call: types.CallbackQuery):
    subscribed = await check_subscription(call.from_user.id)
    if subscribed:
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
        for tea in TEA_DB.keys():
            kb.add(types.KeyboardButton(tea))
        await call.message.answer("✅ Спасибо за подписку! Теперь выбери сорт чая:", reply_markup=kb)
        await BrewStates.CHOOSING_TEA.set()
    else:
        await call.answer("❌ Подписка не найдена. Попробуй ещё раз.", show_alert=True)

# Выбор чая
@dp.message_handler(state=BrewStates.CHOOSING_TEA)
async def choose_tea(message: types.Message, state: FSMContext):
    tea = message.text.lower()
    if tea not in TEA_DB:
        return await message.answer("❌ Такого чая нет в базе. Выбери из списка.")
    await state.update_data(tea=tea)

    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for v in VESSEL_TYPES:
        kb.add(types.KeyboardButton(v))
    await message.answer("🍶 Выбери посуду:", reply_markup=kb)
    await BrewStates.CHOOSING_VESSEL.set()

# Выбор посуды
@dp.message_handler(state=BrewStates.CHOOSING_VESSEL)
async def choose_vessel(message: types.Message, state: FSMContext):
    vessel = message.text.lower()
    if vessel not in VESSEL_TYPES:
        return await message.answer("❌ Такой посуды нет в списке.")
    await state.update_data(vessel=vessel)

    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for m in MATERIALS:
        kb.add(types.KeyboardButton(m))
    await message.answer("⚱️ Укажи материал посуды:", reply_markup=kb)
    await BrewStates.CHOOSING_MATERIAL.set()

# Выбор материала
@dp.message_handler(state=BrewStates.CHOOSING_MATERIAL)
async def choose_material(message: types.Message, state: FSMContext):
    material = message.text.lower()
    if material not in MATERIALS:
        return await message.answer("❌ Такого материала нет.")
    await state.update_data(material=material)

    await message.answer("📏 Введи объём посуды (в мл):", reply_markup=types.ReplyKeyboardRemove())
    await BrewStates.ENTERING_VOLUME.set()

# Объём и расчёт
@dp.message_handler(state=BrewStates.ENTERING_VOLUME)
async def enter_volume(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❌ Введи число (объём в мл).")
    volume = int(message.text)

    data = await state.get_data()
    tea = data["tea"]
    vessel = data["vessel"]
    material = data["material"]

    recipe = TEA_DB[tea]
    grams = round(volume / recipe["ml_per_g"], 1)

    text = (
        f"🍃 Сорт: {tea.title()}\n"
        f"🍶 Посудa: {vessel} ({material})\n"
        f"📏 Объём: {volume} мл\n"
        f"⚖️ Чая: ~{grams} г\n"
        f"🌡️ Вода: {recipe['temp']}\n\n"
        f"⏳ Первый пролив: {recipe['first_infuse_sec']} сек\n"
        f"➕ Каждый следующий +{recipe['infuse_increment_sec']} сек\n"
        f"♻️ Обычно выдерживает {recipe['typical_infuses']} пролива"
    )

    await message.answer(text)

    # Добавим кнопку для таймера
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("▶ Запустить таймер пролива", callback_data=f"timer:{recipe['first_infuse_sec']}:{recipe['infuse_increment_sec']}:{recipe['typical_infuses']}"))
    await message.answer("Хочешь, я помогу отсчитывать проливы? ⏱", reply_markup=kb)

# Таймер
@dp.callback_query_handler(lambda c: c.data.startswith("timer:"))
async def run_timer(call: types.CallbackQuery):
    _, first, inc, total = call.data.split(":")
    first, inc, total = int(first), int(inc), int(total)

    sec = first
    for i in range(1, total+1):
        await call.message.answer(f"🍵 Пролив {i} – заварка {sec} сек. Ждём...")
        await asyncio.sleep(3)  # ⚠️ для теста поставил 3 сек вместо sec
        await call.message.answer("✅ Сливай настой!")
        sec += inc
