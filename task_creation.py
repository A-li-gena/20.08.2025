"""
Модуль для создания и управления заданиями
"""
from aiogram import types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime, timedelta
import json
from keyboards import get_calendar_keyboard, get_time_keyboard, get_hours_keyboard, get_metro_keyboard


class TaskCreationStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_price = State()
    waiting_for_location = State()
    waiting_for_metro = State()
    waiting_for_date = State()
    waiting_for_time = State()
    waiting_for_hours = State()
    waiting_for_workers_count = State()
    waiting_for_roles = State()
    waiting_for_confirmation = State()


async def start_task_creation(message: types.Message, state: FSMContext, db):
    """Начало создания задания"""
    await message.answer(
        "➕ <b>Создание нового задания</b>\n\n"
        "📝 Введите название задания:",
        parse_mode="HTML"
    )
    await state.set_state(TaskCreationStates.waiting_for_title)


async def handle_task_title(message: types.Message, state: FSMContext):
    """Обработка названия задания"""
    await state.update_data(title=message.text)
    await message.answer(
        "📝 <b>Описание задания</b>\n\n"
        "Введите подробное описание работы, что нужно делать:",
        parse_mode="HTML"
    )
    await state.set_state(TaskCreationStates.waiting_for_description)


async def handle_task_description(message: types.Message, state: FSMContext):
    """Обработка описания задания"""
    await state.update_data(description=message.text)
    await message.answer(
        "💰 <b>Стоимость задания</b>\n\n"
        "Введите сумму, которую готовы заплатить (в рублях):",
        parse_mode="HTML"
    )
    await state.set_state(TaskCreationStates.waiting_for_price)


async def handle_task_price(message: types.Message, state: FSMContext):
    """Обработка цены задания"""
    try:
        price = int(message.text.replace(' ', '').replace(',', ''))
        await state.update_data(customer_price=price)
        
        await message.answer(
            "📍 <b>Адрес выполнения</b>\n\n"
            "Введите адрес, где будет выполняться работа:",
            parse_mode="HTML"
        )
        await state.set_state(TaskCreationStates.waiting_for_location)
    except ValueError:
        await message.answer(
            "❌ Неверный формат суммы. Введите число (например: 5000):"
        )


async def handle_task_location(message: types.Message, state: FSMContext):
    """Обработка адреса задания"""
    await state.update_data(location=message.text)
    await message.answer(
        "🚇 <b>Ближайшее метро</b>\n\n"
        "Выберите ближайшую станцию метро:",
        reply_markup=get_metro_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(TaskCreationStates.waiting_for_metro)


async def handle_task_date_selection(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора даты для задания"""
    if callback.data.startswith("date_"):
        date_parts = callback.data.split("_")
        year, month, day = int(date_parts[1]), int(date_parts[2]), int(date_parts[3])
        
        selected_date = datetime(year, month, day).date()
        today = datetime.now().date()
        
        if selected_date < today:
            await callback.answer("❌ Нельзя выбрать прошедшую дату!")
            return
        
        await state.update_data(work_date=selected_date.strftime('%Y-%m-%d'))
        
        await callback.message.edit_text(
            f"📅 Выбрана дата: {selected_date.strftime('%d.%m.%Y')}\n\n"
            "⏰ <b>Выберите время начала работы:</b>",
            reply_markup=get_time_keyboard(),
            parse_mode="HTML"
        )
        await state.set_state(TaskCreationStates.waiting_for_time)


async def handle_task_time_selection(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора времени для задания"""
    if callback.data.startswith("time_"):
        time_str = callback.data[5:]
        await state.update_data(work_time=time_str)
        
        await callback.message.edit_text(
            f"⏰ Время: {time_str}\n\n"
            "⏱️ <b>Выберите продолжительность работы:</b>",
            reply_markup=get_hours_keyboard(),
            parse_mode="HTML"
        )
        await state.set_state(TaskCreationStates.waiting_for_hours)


async def handle_task_hours_selection(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора количества часов"""
    if callback.data.startswith("hours_"):
        hours = int(callback.data[6:])
        await state.update_data(hours_count=hours)
        
        await callback.message.edit_text(
            f"⏱️ Продолжительность: {hours} часов\n\n"
            "👥 <b>Количество работников</b>\n\n"
            "Введите количество нужных исполнителей (число):",
            parse_mode="HTML"
        )
        await state.set_state(TaskCreationStates.waiting_for_workers_count)


async def handle_workers_count(message: types.Message, state: FSMContext):
    """Обработка количества работников"""
    try:
        workers_count = int(message.text)
        if workers_count < 1 or workers_count > 20:
            await message.answer("❌ Количество работников должно быть от 1 до 20")
            return
            
        await state.update_data(workers_needed=workers_count)
        
        # Показываем роли для выбора
        roles_keyboard = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    types.InlineKeyboardButton(text="👷 Грузчик", callback_data="role_Грузчик"),
                    types.InlineKeyboardButton(text="🚚 Водитель", callback_data="role_Водитель")
                ],
                [
                    types.InlineKeyboardButton(text="🔧 Такелажник", callback_data="role_Такелажник"),
                    types.InlineKeyboardButton(text="🏗️ Разнорабочий", callback_data="role_Разнорабочий")
                ],
                [
                    types.InlineKeyboardButton(text="✅ Готово", callback_data="roles_done")
                ]
            ]
        )
        
        await message.answer(
            f"👥 Количество: {workers_count} человек\n\n"
            "🏷️ <b>Выберите нужные роли</b>\n"
            "(можно выбрать несколько):",
            reply_markup=roles_keyboard,
            parse_mode="HTML"
        )
        await state.set_state(TaskCreationStates.waiting_for_roles)
        
    except ValueError:
        await message.answer("❌ Введите число от 1 до 20")


async def handle_role_selection(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора ролей"""
    data = await state.get_data()
    selected_roles = data.get('selected_roles', [])
    
    if callback.data.startswith("role_"):
        role = callback.data[5:]
        if role in selected_roles:
            selected_roles.remove(role)
        else:
            selected_roles.append(role)
        
        await state.update_data(selected_roles=selected_roles)
        
        # Обновляем клавиатуру с отмеченными ролями
        roles_keyboard = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    types.InlineKeyboardButton(
                        text=f"{'✅' if 'Грузчик' in selected_roles else '👷'} Грузчик", 
                        callback_data="role_Грузчик"
                    ),
                    types.InlineKeyboardButton(
                        text=f"{'✅' if 'Водитель' in selected_roles else '🚚'} Водитель", 
                        callback_data="role_Водитель"
                    )
                ],
                [
                    types.InlineKeyboardButton(
                        text=f"{'✅' if 'Такелажник' in selected_roles else '🔧'} Такелажник", 
                        callback_data="role_Такелажник"
                    ),
                    types.InlineKeyboardButton(
                        text=f"{'✅' if 'Разнорабочий' in selected_roles else '🏗️'} Разнорабочий", 
                        callback_data="role_Разнорабочий"
                    )
                ],
                [
                    types.InlineKeyboardButton(text="✅ Готово", callback_data="roles_done")
                ]
            ]
        )
        
        roles_text = ", ".join(selected_roles) if selected_roles else "не выбраны"
        
        await callback.message.edit_text(
            f"🏷️ <b>Выбранные роли:</b> {roles_text}\n\n"
            "Выберите нужные роли (можно несколько):",
            reply_markup=roles_keyboard,
            parse_mode="HTML"
        )
    
    elif callback.data == "roles_done":
        if not selected_roles:
            await callback.answer("❌ Выберите хотя бы одну роль!")
            return
        
        await show_task_confirmation(callback, state)


async def show_task_confirmation(callback: types.CallbackQuery, state: FSMContext):
    """Показать подтверждение создания задания"""
    data = await state.get_data()
    
    confirmation_text = f"""
✅ <b>Подтверждение создания задания</b>

📝 <b>Название:</b> {data['title']}
📄 <b>Описание:</b> {data['description']}
💰 <b>Цена:</b> {data['customer_price']:,} ₽
📍 <b>Адрес:</b> {data['location']}
🚇 <b>Метро:</b> {data.get('metro_station', 'Не указано')}
📅 <b>Дата:</b> {data['work_date']}
⏰ <b>Время:</b> {data['work_time']}
⏱️ <b>Часов:</b> {data['hours_count']}
👥 <b>Работников:</b> {data['workers_needed']}
🏷️ <b>Роли:</b> {', '.join(data['selected_roles'])}

<i>После создания задание будет отправлено на модерацию администраторам.</i>
    """
    
    confirmation_keyboard = types.InlineKeyboardMarkup(
        inline_keyboard=[
            [
                types.InlineKeyboardButton(text="✅ Создать задание", callback_data="confirm_task_creation"),
                types.InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_task_creation")
            ]
        ]
    )
    
    await callback.message.edit_text(
        confirmation_text,
        reply_markup=confirmation_keyboard,
        parse_mode="HTML"
    )
    await state.set_state(TaskCreationStates.waiting_for_confirmation)


async def confirm_task_creation(callback: types.CallbackQuery, state: FSMContext, db):
    """Подтверждение создания задания"""
    data = await state.get_data()
    user_id = callback.from_user.id
    
    # Создаем задание в БД
    task_data = {
        'title': data['title'],
        'description': data['description'],
        'customer_price': data['customer_price'],
        'worker_price': None,  # Будет установлено при модерации
        'location': data['location'],
        'metro_station': data.get('metro_station', ''),
        'category': data['selected_roles'][0] if data['selected_roles'] else 'Общие',
        'work_date': data['work_date'],
        'work_time': data['work_time'],
        'hours_count': data['hours_count'],
        'workers_needed': data['workers_needed'],
        'roles_needed': data['selected_roles'],
        'customer_id': user_id,
        'verified_only': False
    }
    
    task_id = await db.create_task(task_data)
    
    await callback.message.edit_text(
        "✅ <b>Задание создано!</b>\n\n"
        f"ID задания: <code>{task_id}</code>\n\n"
        "Ваше задание отправлено на модерацию. "
        "После проверки администраторами вы получите уведомление.",
        parse_mode="HTML"
    )
    
    await state.clear()
    await callback.answer("✅ Задание создано и отправлено на модерацию!")


async def cancel_task_creation(callback: types.CallbackQuery, state: FSMContext):
    """Отмена создания задания"""
    await callback.message.edit_text(
        "❌ Создание задания отменено."
    )
    await state.clear()
    await callback.answer()