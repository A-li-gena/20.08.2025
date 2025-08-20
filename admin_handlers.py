"""
Обработчики для администраторов
"""
from aiogram import types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from keyboards import get_confirmation_keyboard, get_back_keyboard
import json


class AdminStates(StatesGroup):
    waiting_for_customer_price = State()
    waiting_for_worker_price = State()
    waiting_for_admin_notes = State()
    waiting_for_broadcast_message = State()


class ModerationData:
    """Временное хранилище данных модерации"""
    current_task_id = None
    customer_price = None
    worker_price = None
    admin_notes = None


async def handle_moderate_task(callback: types.CallbackQuery, state: FSMContext, db, ADMIN_IDS):
    """Начало модерации задания"""
    user_id = callback.from_user.id
    
    if user_id not in ADMIN_IDS:
        await callback.answer("❌ У вас нет прав доступа к этой функции")
        return
    
    task_id = callback.data[9:]  # Убираем "moderate_"
    task = await db.get_task(task_id)
    
    if not task:
        await callback.answer("❌ Задание не найдено")
        return
    
    # Сохраняем ID задания в состоянии
    await state.update_data(task_id=task_id)
    ModerationData.current_task_id = task_id
    
    await callback.message.edit_text(
        f"💰 <b>Модерация задания</b>\n\n"
        f"Текущая цена заказчика: {task[3]:,} ₽\n\n"
        f"Введите цену, которую увидит заказчик (окончательную):",
        parse_mode="HTML"
    )
    
    await state.set_state(AdminStates.waiting_for_customer_price)
    await callback.answer()


async def handle_customer_price_input(message: types.Message, state: FSMContext):
    """Обработка ввода цены для заказчика"""
    try:
        customer_price = int(message.text.replace(' ', '').replace(',', ''))
        await state.update_data(customer_price=customer_price)
        ModerationData.customer_price = customer_price
        
        await message.answer(
            f"💰 Цена для заказчика: {customer_price:,} ₽\n\n"
            f"Теперь введите цену, которую получит исполнитель:",
            parse_mode="HTML"
        )
        
        await state.set_state(AdminStates.waiting_for_worker_price)
        
    except ValueError:
        await message.answer("❌ Неверный формат суммы. Введите число:")


async def handle_worker_price_input(message: types.Message, state: FSMContext):
    """Обработка ввода цены для исполнителя"""
    try:
        worker_price = int(message.text.replace(' ', '').replace(',', ''))
        await state.update_data(worker_price=worker_price)
        ModerationData.worker_price = worker_price
        
        await message.answer(
            f"💰 Цена для исполнителя: {worker_price:,} ₽\n\n"
            f"Введите комментарий администратора (или /skip для пропуска):",
            parse_mode="HTML"
        )
        
        await state.set_state(AdminStates.waiting_for_admin_notes)
        
    except ValueError:
        await message.answer("❌ Неверный формат суммы. Введите число:")


async def handle_admin_notes_input(message: types.Message, state: FSMContext, db, bot):
    """Обработка ввода заметок администратора"""
    admin_notes = None if message.text == "/skip" else message.text
    data = await state.get_data()
    
    task_id = data['task_id']
    customer_price = data['customer_price']
    worker_price = data['worker_price']
    user_id = message.from_user.id
    
    # Сохраняем модерацию в БД
    await db.moderate_task(task_id, user_id, customer_price, worker_price, admin_notes)
    
    # Получаем информацию о задании для отправки заказчику
    task = await db.get_task(task_id)
    if task:
        customer_id = task[15]  # customer_id поле
        
        # Отправляем уведомление заказчику
        approval_keyboard = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    types.InlineKeyboardButton(text="✅ Согласен", callback_data=f"approve_moderated_{task_id}"),
                    types.InlineKeyboardButton(text="❌ Не согласен", callback_data=f"reject_moderated_{task_id}")
                ]
            ]
        )
        
        moderation_text = f"""
📋 <b>Модерация вашего задания завершена</b>

<b>Задание:</b> {task[1]}  # title
💰 <b>Стоимость:</b> {customer_price:,} ₽
📅 <b>Дата:</b> {task[9]}  # work_date
⏰ <b>Время:</b> {task[10]}  # work_time

<b>Согласны с условиями?</b>
        """
        
        try:
            await bot.send_message(
                customer_id,
                moderation_text,
                reply_markup=approval_keyboard,
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"Не удалось отправить уведомление заказчику {customer_id}: {e}")
    
    await message.answer(
        "✅ <b>Задание успешно промодерировано!</b>\n\n"
        f"Цена заказчика: {customer_price:,} ₽\n"
        f"Цена исполнителя: {worker_price:,} ₽\n"
        f"Заметки: {admin_notes or 'Нет'}\n\n"
        "Уведомление отправлено заказчику.",
        parse_mode="HTML"
    )
    
    await state.clear()


async def handle_customer_approval(callback: types.CallbackQuery, db):
    """Обработка ответа заказчика на модерацию"""
    if callback.data.startswith("approve_moderated_"):
        task_id = callback.data[18:]  # Убираем "approve_moderated_"
        
        # Обновляем статус задания на "active"
        async with db.get_connection() as conn:
            await conn.execute(
                "UPDATE tasks SET status = 'active' WHERE id = ?",
                (task_id,)
            )
            await conn.commit()
        
        await callback.message.edit_text(
            "✅ <b>Задание одобрено!</b>\n\n"
            "Ваше задание опубликовано и доступно для откликов исполнителей.",
            parse_mode="HTML"
        )
        
    elif callback.data.startswith("reject_moderated_"):
        task_id = callback.data[17:]  # Убираем "reject_moderated_"
        
        # Обновляем статус задания на "rejected"
        async with db.get_connection() as conn:
            await conn.execute(
                "UPDATE tasks SET status = 'rejected' WHERE id = ?",
                (task_id,)
            )
            await conn.commit()
        
        await callback.message.edit_text(
            "❌ <b>Задание отклонено</b>\n\n"
            "Вы можете создать новое задание с учетом замечаний.",
            parse_mode="HTML"
        )
    
    await callback.answer()


async def handle_quick_approve(callback: types.CallbackQuery, db, bot, ADMIN_IDS):
    """Быстрое одобрение задания без изменений"""
    user_id = callback.from_user.id
    
    if user_id not in ADMIN_IDS:
        await callback.answer("❌ У вас нет прав доступа к этой функции")
        return
    
    task_id = callback.data[8:]  # Убираем "approve_"
    task = await db.get_task(task_id)
    
    if not task:
        await callback.answer("❌ Задание не найдено")
        return
    
    # Одобряем с теми же ценами
    customer_price = task[3]  # customer_price
    worker_price = customer_price  # Для быстрого одобрения цены одинаковые
    
    await db.moderate_task(task_id, user_id, customer_price, worker_price, "Быстрое одобрение")
    
    # Сразу активируем задание
    async with db.get_connection() as conn:
        await conn.execute(
            "UPDATE tasks SET status = 'active' WHERE id = ?",
            (task_id,)
        )
        await conn.commit()
    
    # Уведомляем заказчика
    customer_id = task[15]  # customer_id
    try:
        await bot.send_message(
            customer_id,
            f"✅ <b>Ваше задание одобрено!</b>\n\n"
            f"<b>{task[1]}</b>\n"  # title
            f"💰 Стоимость: {customer_price:,} ₽\n\n"
            f"Задание опубликовано и доступно для откликов.",
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"Не удалось отправить уведомление заказчику {customer_id}: {e}")
    
    await callback.message.edit_text(
        "✅ <b>Задание быстро одобрено!</b>\n\n"
        "Задание активировано и доступно для откликов.",
        parse_mode="HTML"
    )
    
    await callback.answer("✅ Задание одобрено")


async def handle_quick_reject(callback: types.CallbackQuery, db, bot, ADMIN_IDS):
    """Быстрое отклонение задания"""
    user_id = callback.from_user.id
    
    if user_id not in ADMIN_IDS:
        await callback.answer("❌ У вас нет прав доступа к этой функции")
        return
    
    task_id = callback.data[7:]  # Убираем "reject_"
    task = await db.get_task(task_id)
    
    if not task:
        await callback.answer("❌ Задание не найдено")
        return
    
    # Отклоняем задание
    async with db.get_connection() as conn:
        await conn.execute(
            "UPDATE tasks SET status = 'rejected', moderated_by = ?, moderated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (user_id, task_id)
        )
        await conn.commit()
    
    # Уведомляем заказчика
    customer_id = task[15]  # customer_id
    try:
        await bot.send_message(
            customer_id,
            f"❌ <b>Ваше задание отклонено</b>\n\n"
            f"<b>{task[1]}</b>\n"  # title
            f"Причина: Не соответствует требованиям.\n\n"
            f"Вы можете создать новое задание с учетом требований.",
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"Не удалось отправить уведомление заказчику {customer_id}: {e}")
    
    await callback.message.edit_text(
        "❌ <b>Задание отклонено</b>\n\n"
        "Уведомление отправлено заказчику.",
        parse_mode="HTML"
    )
    
    await callback.answer("❌ Задание отклонено")


async def start_broadcast(message: types.Message, state: FSMContext, ADMIN_IDS):
    """Начало массовой рассылки"""
    user_id = message.from_user.id
    
    if user_id not in ADMIN_IDS:
        await message.answer("❌ У вас нет прав доступа к этой функции")
        return
    
    await message.answer(
        "📢 <b>Массовая рассылка</b>\n\n"
        "Введите текст сообщения для рассылки всем пользователям:",
        parse_mode="HTML"
    )
    
    await state.set_state(AdminStates.waiting_for_broadcast_message)


async def handle_broadcast_message(message: types.Message, state: FSMContext, db, bot):
    """Обработка сообщения для рассылки"""
    broadcast_text = message.text
    
    # Подтверждение рассылки
    confirmation_keyboard = types.InlineKeyboardMarkup(
        inline_keyboard=[
            [
                types.InlineKeyboardButton(text="✅ Отправить всем", callback_data="confirm_broadcast"),
                types.InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_broadcast")
            ]
        ]
    )
    
    await state.update_data(broadcast_text=broadcast_text)
    
    await message.answer(
        f"📢 <b>Подтверждение рассылки</b>\n\n"
        f"<b>Текст сообщения:</b>\n{broadcast_text}\n\n"
        f"Отправить всем пользователям?",
        reply_markup=confirmation_keyboard,
        parse_mode="HTML"
    )


async def confirm_broadcast(callback: types.CallbackQuery, state: FSMContext, db, bot):
    """Подтверждение и выполнение рассылки"""
    data = await state.get_data()
    broadcast_text = data['broadcast_text']
    
    # Получаем всех активных пользователей
    async with db.get_connection() as conn:
        cursor = await conn.execute(
            "SELECT user_id FROM users WHERE is_active = 1 AND notifications = 1"
        )
        users = await cursor.fetchall()
    
    success_count = 0
    error_count = 0
    
    await callback.message.edit_text(
        f"📤 Начинаю рассылку {len(users)} пользователям...",
        parse_mode="HTML"
    )
    
    for user in users:
        try:
            await bot.send_message(user[0], f"📢 <b>Уведомление</b>\n\n{broadcast_text}", parse_mode="HTML")
            success_count += 1
        except Exception as e:
            error_count += 1
            print(f"Ошибка отправки пользователю {user[0]}: {e}")
    
    await callback.message.edit_text(
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"📤 Отправлено: {success_count}\n"
        f"❌ Ошибок: {error_count}",
        parse_mode="HTML"
    )
    
    await state.clear()
    await callback.answer("✅ Рассылка завершена!")


async def cancel_broadcast(callback: types.CallbackQuery, state: FSMContext):
    """Отмена рассылки"""
    await callback.message.edit_text("❌ Рассылка отменена.")
    await state.clear()
    await callback.answer()