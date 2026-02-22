import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
import logging
from datetime import datetime
import sqlite3
import os

# Токен вашего бота (получите у @BotFather)
TOKEN = '8360288353:AAHPMnfdpih6qauC4Oo9ksNKrEpMByAlUmE'
ADMIN_ID = 8432075042  # ID админа
GROUP_LINK = "https://t.me/+Iy1mV_wINOI1Yzdh"
SUPPORT_USERNAME = "@phupapops"  # Контакт для вопросов

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Инициализация бота и диспетчера
bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Класс состояний для опроса
class SurveyStates(StatesGroup):
    faceit = State()
    faceit_elo = State()
    premier = State()
    premier_rating = State()
    discord = State()
    hours = State()
    experience = State()

# Класс для хранения данных пользователя
class UserData:
    def __init__(self, user_id, username):
        self.user_id = user_id
        self.username = username
        self.faceit = None
        self.faceit_elo = None
        self.premier = None
        self.premier_rating = None
        self.discord = None
        self.hours = None
        self.experience = None

# Инициализация базы данных
def init_db():
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            completed_survey BOOLEAN DEFAULT 0,
            survey_date TIMESTAMP,
            faceit TEXT,
            faceit_elo TEXT,
            premier TEXT,
            premier_rating TEXT,
            discord TEXT,
            hours TEXT,
            experience TEXT
        )
    ''')
    conn.commit()
    conn.close()

# Проверка, проходил ли пользователь опрос
def has_completed_survey(user_id):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT completed_survey FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result and result[0] == 1

# Сохранение результатов опроса в БД
def save_survey_results(user_data):
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO users 
        (user_id, username, completed_survey, survey_date, faceit, faceit_elo, premier, premier_rating, discord, hours, experience) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        user_data.user_id,
        user_data.username,
        1,
        datetime.now(),
        user_data.faceit,
        user_data.faceit_elo,
        user_data.premier,
        user_data.premier_rating,
        user_data.discord,
        user_data.hours,
        user_data.experience
    ))
    conn.commit()
    conn.close()

# Функция для создания клавиатуры с кнопками Да/Нет
def get_yes_no_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Да"), KeyboardButton(text="Нет")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard

# Команда /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    
    # Проверяем, проходил ли пользователь опрос ранее
    if has_completed_survey(user_id):
        # Получаем информацию о пользователе из БД для отображения даты
        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()
        cursor.execute('SELECT survey_date FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        conn.close()
        
        survey_date = result[0] if result else "неизвестно"
        
        await message.answer(
            f"❌ Вы уже отвечали на вопросы ранее.\n\n"
            f"📅 Дата прохождения опроса: {survey_date}\n\n"
            f"Если у вас есть вопросы или нужно обновить анкету, "
            f"напишите администратору: {SUPPORT_USERNAME}"
        )
        return
    
    # Если пользователь не проходил опрос, начинаем
    username = message.from_user.username or "Нет username"
    
    user_data = UserData(user_id, username)
    await state.update_data(user_data=user_data)
    
    await message.answer(
        "👋 Привет! Для вступления в команду ответьте на несколько вопросов:\n\n"
        "Вопрос 1/7: Есть ли у вас Faceit?",
        reply_markup=get_yes_no_keyboard()
    )
    await state.set_state(SurveyStates.faceit)

# Обработка ответа на вопрос о Faceit
@dp.message(SurveyStates.faceit, F.text.lower().in_(["да", "нет"]))
async def process_faceit(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user_data = data.get('user_data')
    user_data.faceit = message.text
    
    await message.answer(
        "Вопрос 2/7: Сколько у вас elo на Faceit?\n"
        "(Напишите число)",
        reply_markup=types.ReplyKeyboardRemove()
    )
    await state.set_state(SurveyStates.faceit_elo)

@dp.message(SurveyStates.faceit)
async def process_faceit_invalid(message: types.Message):
    await message.answer(
        "Пожалуйста, выберите Да или Нет используя кнопки ниже:",
        reply_markup=get_yes_no_keyboard()
    )

@dp.message(SurveyStates.faceit_elo)
async def process_faceit_elo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user_data = data.get('user_data')
    user_data.faceit_elo = message.text
    
    await message.answer(
        "Вопрос 3/7: Есть ли у вас Premier рейтинг?",
        reply_markup=get_yes_no_keyboard()
    )
    await state.set_state(SurveyStates.premier)

@dp.message(SurveyStates.premier, F.text.lower().in_(["да", "нет"]))
async def process_premier(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user_data = data.get('user_data')
    user_data.premier = message.text
    
    await message.answer(
        "Вопрос 4/7: Сколько у вас Premier рейтинга?\n"
        "(Напишите число)",
        reply_markup=types.ReplyKeyboardRemove()
    )
    await state.set_state(SurveyStates.premier_rating)

@dp.message(SurveyStates.premier)
async def process_premier_invalid(message: types.Message):
    await message.answer(
        "Пожалуйста, выберите Да или Нет используя кнопки ниже:",
        reply_markup=get_yes_no_keyboard()
    )

@dp.message(SurveyStates.premier_rating)
async def process_premier_rating(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user_data = data.get('user_data')
    user_data.premier_rating = message.text
    
    await message.answer(
        "Вопрос 5/7: Есть ли у вас Discord?",
        reply_markup=get_yes_no_keyboard()
    )
    await state.set_state(SurveyStates.discord)

@dp.message(SurveyStates.discord, F.text.lower().in_(["да", "нет"]))
async def process_discord(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user_data = data.get('user_data')
    user_data.discord = message.text
    
    await message.answer(
        "Вопрос 6/7: Сколько у вас наиграно часов в CS2/CS:GO?",
        reply_markup=types.ReplyKeyboardRemove()
    )
    await state.set_state(SurveyStates.hours)

@dp.message(SurveyStates.discord)
async def process_discord_invalid(message: types.Message):
    await message.answer(
        "Пожалуйста, выберите Да или Нет используя кнопки ниже:",
        reply_markup=get_yes_no_keyboard()
    )

@dp.message(SurveyStates.hours)
async def process_hours(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user_data = data.get('user_data')
    user_data.hours = message.text
    
    await message.answer(
        "Вопрос 7/7: Был ли у вас опыт в других командах?\n"
        "(Расскажите подробно)"
    )
    await state.set_state(SurveyStates.experience)

@dp.message(SurveyStates.experience)
async def process_experience(message: types.Message, state: FSMContext):
    data = await state.get_data()
    user_data = data.get('user_data')
    user_data.experience = message.text
    
    # Сохраняем результаты в базу данных
    save_survey_results(user_data)
    
    admin_message = (
        f"📋 Новая заявка от пользователя!\n\n"
        f"🆔 ID: {user_data.user_id}\n"
        f"👤 Username: @{user_data.username}\n"
        f"📅 Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
        f"📝 Ответы на вопросы:\n"
        f"1. Faceit: {user_data.faceit}\n"
        f"2. Faceit ELO: {user_data.faceit_elo}\n"
        f"3. Premier рейтинг: {user_data.premier}\n"
        f"4. Premier рейтинг (число): {user_data.premier_rating}\n"
        f"5. Discord: {user_data.discord}\n"
        f"6. Часы в CS: {user_data.hours}\n"
        f"7. Опыт в командах: {user_data.experience}"
    )
    
    admin_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Принять", callback_data=f"accept_{user_data.user_id}"),
            InlineKeyboardButton(text="❌ Отказать", callback_data=f"reject_{user_data.user_id}")
        ]
    ])
    
    await bot.send_message(ADMIN_ID, admin_message, reply_markup=admin_keyboard)
    
    await message.answer(
        "✅ Спасибо за ответы! Ваша заявка отправлена администратору.\n"
        "Ожидайте решения, мы свяжемся с вами в ближайшее время."
    )
    
    await state.clear()

@dp.callback_query(F.data.startswith("accept_"))
async def process_accept(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    
    try:
        await bot.send_message(
            user_id,
            f"✅ Поздравляю, вы добавлены в команду!\n\n"
            f"Ссылка для вступления: {GROUP_LINK}"
        )
        
        await callback.message.edit_text(
            callback.message.text + "\n\n✅ Заявка ПРИНЯТА"
        )
        
        await callback.answer("Заявка принята, пользователю отправлено уведомление")
    except Exception as e:
        await callback.answer(f"Ошибка: пользователь заблокировал бота?", show_alert=True)

@dp.callback_query(F.data.startswith("reject_"))
async def process_reject(callback: types.CallbackQuery, state: FSMContext):
    user_id = int(callback.data.split("_")[1])
    
    await state.update_data(reject_user_id=user_id)
    
    await callback.message.answer(
        "Напишите причину отказа для пользователя:"
    )
    
    await state.set_state("waiting_for_reject_reason")
    
    await callback.answer()

@dp.message(F.text)
async def process_reject_reason(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state == "waiting_for_reject_reason":
        data = await state.get_data()
        user_id = data.get('reject_user_id')
        reason = message.text
        
        try:
            await bot.send_message(
                user_id,
                f"❌ Сожалеем, но мы не можем вас принять.\n\n"
                f"Причина: {reason}\n\n"
                f"По вопросам обращайтесь: {SUPPORT_USERNAME}"
            )
            await message.answer("✅ Отказ отправлен пользователю с указанной причиной.")
        except Exception as e:
            await message.answer("❌ Не удалось отправить сообщение пользователю (возможно, он заблокировал бота).")
        
        await state.clear()

# Команда для проверки статуса (только для админа)
@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У вас нет прав для этой команды.")
        return
    
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users WHERE completed_survey = 1')
    total_users = cursor.fetchone()[0]
    conn.close()
    
    await message.answer(f"📊 Всего анкет заполнено: {total_users}")

async def main():
    # Инициализируем базу данных при запуске
    init_db()
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())