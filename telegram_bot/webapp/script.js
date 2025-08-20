// Инициализация Telegram WebApp
let tg = window.Telegram?.WebApp;

if (tg) {
    tg.ready();
    tg.expand();
}

// Получаем параметры из URL
const urlParams = new URLSearchParams(window.location.search);
const taskId = urlParams.get('task');
const page = urlParams.get('page');

// Данные пользователя
let userData = {
    id: tg?.initDataUnsafe?.user?.id || 123456,
    first_name: tg?.initDataUnsafe?.user?.first_name || 'Тестовый пользователь',
    username: tg?.initDataUnsafe?.user?.username || 'testuser'
};

// Тестовые данные для заданий
const sampleTasks = [
    {
        id: 1,
        title: "Переезд 1-комнатной квартиры",
        description: "Нужна помощь с переездом из центра в спальный район. Мебель: диван, шкаф, стол, холодильник.",
        price: 8000,
        location: "СПб, Центральный → Приморский",
        category: "Переезды",
        metro: "admiralteyskaya",
        date: "Сегодня"
    },
    {
        id: 2,
        title: "Грузчики на склад",
        description: "Требуются грузчики для разгрузки фуры с товаром. Работа на 4-5 часов.",
        price: 2500,
        location: "СПб, Московский район",
        category: "Грузчики",
        metro: "gorny-institut",
        date: "Завтра"
    },
    {
        id: 3,
        title: "Сборка мебели IKEA",
        description: "Нужно собрать кухонный гарнитур и шкаф-купе. Все инструменты есть.",
        price: 4000,
        location: "СПб, Василеостровский",
        category: "Сборка мебели",
        metro: "admiralteyskaya",
        date: "На выходных"
    },
    {
        id: 4,
        title: "Переезд офиса",
        description: "Переезд небольшого офиса: столы, стулья, оргтехника. Аккуратность обязательна.",
        price: 15000,
        location: "СПб, Невский → Фрунзенский",
        category: "Переезды",
        metro: "chernaya-rechka",
        date: "В будни"
    },
    {
        id: 5,
        title: "Погрузка стройматериалов",
        description: "Погрузка кирпича и блоков в грузовик. Тяжелая физическая работа.",
        price: 3000,
        location: "СПб, Красносельский",
        category: "Грузчики",
        metro: "gorny-institut",
        date: "Срочно"
    }
];

// Инициализация при загрузке
document.addEventListener('DOMContentLoaded', function() {
    // Если передан параметр task, показываем конкретное задание
    if (taskId) {
        showSpecificTask(taskId);
    }
    // Если передан параметр page, показываем соответствующую страницу
    else if (page === 'settings') {
        showSettings();
    } else if (page === 'tasks') {
        showTasks();
    } else if (page === 'profile') {
        showProfile();
    } else {
        showMainMenu();
    }
    
    // Настройка фильтров
    const metroFilter = document.getElementById('metro-filter');
    const priceFilter = document.getElementById('price-filter');
    
    if (metroFilter) {
        metroFilter.addEventListener('change', filterTasks);
    }
    
    if (priceFilter) {
        priceFilter.addEventListener('change', filterTasks);
    }
});

// Функция для отображения конкретного задания
function showSpecificTask(taskId) {
    hideAllSections();
    const task = sampleTasks.find(t => t.id == taskId);
    
    if (task) {
        // Создаем секцию для конкретного задания
        const taskSection = document.createElement('div');
        taskSection.className = 'container';
        taskSection.id = 'specific-task';
        
        taskSection.innerHTML = `
            <div class="header">
                <button class="back-button" onclick="showMainMenu()">← Назад</button>
                <h2>📋 ${task.title}</h2>
            </div>
            
            <div class="task-card">
                <div class="task-header">
                    <div class="task-price">${task.price.toLocaleString()}₽</div>
                </div>
                
                <div class="task-info">
                    <div class="task-info-item">
                        <span>📍</span>
                        <span>${task.location}</span>
                    </div>
                    <div class="task-info-item">
                        <span>🏷️</span>
                        <span>${task.category}</span>
                    </div>
                    <div class="task-info-item">
                        <span>🗓️</span>
                        <span>${task.date}</span>
                    </div>
                </div>
                
                <div class="task-description">
                    ${task.description}
                </div>
                
                <div class="task-actions">
                    <button class="action-button" onclick="respondToTask(${task.id})">
                        ✅ Откликнуться
                    </button>
                    <button class="action-button secondary" onclick="favoriteTask(${task.id})">
                        ❤️ В избранное
                    </button>
                </div>
            </div>
        `;
        
        document.getElementById('app').appendChild(taskSection);
    } else {
        showMainMenu();
    }
}

// Добавляем функцию для избранного
function favoriteTask(taskId) {
    const task = sampleTasks.find(t => t.id === taskId);
    if (task) {
        if (tg) {
            tg.showAlert(`❤️ Задание "${task.title}" добавлено в избранное!`);
        } else {
            alert(`❤️ Задание "${task.title}" добавлено в избранное!`);
        }
    }
}

// Загрузка профиля
function loadProfile() {
    document.getElementById('user-name').textContent = userData.first_name;
    document.getElementById('user-role').textContent = 'Грузчик';
}

// Обработка откликов на задания
function respondToTask(taskId) {
    const task = sampleTasks.find(t => t.id === taskId);
    if (task) {
        if (tg) {
            tg.showAlert(`✅ Отклик на задание "${task.title}" отправлен!\n\nЗаказчик свяжется с вами в ближайшее время.`);
        } else {
            alert(`✅ Отклик на задание "${task.title}" отправлен!\n\nЗаказчик свяжется с вами в ближайшее время.`);
        }
    }
}

function showTaskDetails(taskId) {
    const task = sampleTasks.find(t => t.id === taskId);
    if (task) {
        if (tg) {
            tg.showAlert(`📋 Подробности задания:\n\n${task.title}\n\n💰 ${task.price.toLocaleString()}₽\n📍 ${task.location}\n🗓️ ${task.date}\n\n${task.description}`);
        } else {
            alert(`📋 Подробности задания:\n\n${task.title}\n\n💰 ${task.price.toLocaleString()}₽\n📍 ${task.location}\n🗓️ ${task.date}\n\n${task.description}`);
        }
    }
}

// Переход в бота
function switchToBot() {
    if (tg) {
        tg.close();
    } else {
        alert('🤖 Для перехода в бота откройте это приложение через Telegram');
    }
}

// Редактирование профиля
function editProfile() {
    if (tg) {
        tg.showAlert('✏️ Редактирование профиля будет добавлено в следующем обновлении');
    } else {
        alert('✏️ Редактирование профиля будет добавлено в следующем обновлении');
    }
}

function showStatistics() {
    if (tg) {
        tg.showAlert('📈 Подробная статистика:\n\n🎯 Выполнено заданий: 12\n⭐ Средний рейтинг: 4.8\n💰 Заработано: 48,500₽\n📅 В системе: 2 месяца');
    } else {
        alert('📈 Подробная статистика:\n\n🎯 Выполнено заданий: 12\n⭐ Средний рейтинг: 4.8\n💰 Заработано: 48,500₽\n📅 В системе: 2 месяца');
    }
}

// Фильтрация заданий
document.addEventListener('DOMContentLoaded', function() {
    const metroFilter = document.getElementById('metro-filter');
    const priceFilter = document.getElementById('price-filter');
    
    if (metroFilter) {
        metroFilter.addEventListener('change', filterTasks);
    }
    
    if (priceFilter) {
        priceFilter.addEventListener('change', filterTasks);
    }
});

function filterTasks() {
    const metroFilter = document.getElementById('metro-filter').value;
    const priceFilter = parseInt(document.getElementById('price-filter').value) || 0;
    
    const filteredTasks = sampleTasks.filter(task => {
        const metroMatch = !metroFilter || task.metro === metroFilter;
        const priceMatch = !priceFilter || task.price >= priceFilter;
        return metroMatch && priceMatch;
    });
    
    const tasksList = document.getElementById('tasks-list');
    tasksList.innerHTML = '';
    
    if (filteredTasks.length === 0) {
        tasksList.innerHTML = '<div style="text-align: center; padding: 40px; color: #666;">📭 Заданий по выбранным фильтрам не найдено</div>';
        return;
    }
    
    filteredTasks.forEach(task => {
        const taskElement = createTaskElement(task);
        tasksList.appendChild(taskElement);
    });
}

// =============== ОСНОВНЫЕ ФУНКЦИИ НАВИГАЦИИ ===============

function hideAllSections() {
    const sections = ['main-menu', 'tasks-section', 'profile-section', 'orders-section', 
                     'notifications-section', 'settings-section', 'support-section'];
    sections.forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            element.classList.add('hidden');
        }
    });
    
    // Удаляем также динамически созданные секции
    const specificTask = document.getElementById('specific-task');
    if (specificTask) {
        specificTask.remove();
    }
}

function showMainMenu() {
    hideAllSections();
    const mainMenu = document.getElementById('main-menu');
    if (mainMenu) {
        mainMenu.classList.remove('hidden');
    }
    loadProfile();
}

function showTasks() {
    hideAllSections();
    document.getElementById('tasks-section').classList.remove('hidden');
    loadTasks();
}

function showProfile() {
    hideAllSections();
    document.getElementById('profile-section').classList.remove('hidden');
    loadProfile();
}

function showOrders() {
    hideAllSections();
    const ordersSection = document.getElementById('orders-section') || createOrdersSection();
    ordersSection.classList.remove('hidden');
    loadOrders();
}

function showNotifications() {
    hideAllSections();
    const notificationsSection = document.getElementById('notifications-section') || createNotificationsSection();
    notificationsSection.classList.remove('hidden');
}

function showSettings() {
    hideAllSections();
    const settingsSection = document.getElementById('settings-section') || createSettingsSection();
    settingsSection.classList.remove('hidden');
}

function showSupport() {
    hideAllSections();
    const supportSection = document.getElementById('support-section') || createSupportSection();
    supportSection.classList.remove('hidden');
}

// =============== ФУНКЦИИ СОЗДАНИЯ СЕКЦИЙ ===============

function createOrdersSection() {
    const section = document.createElement('div');
    section.className = 'container hidden';
    section.id = 'orders-section';
    section.innerHTML = `
        <div class="header">
            <button class="back-button" onclick="showMainMenu()">← Назад</button>
            <h2>📋 Мои заказы</h2>
        </div>
        <div id="orders-list" class="orders-list">
            <!-- Заказы будут загружены здесь -->
        </div>
    `;
    document.getElementById('app').appendChild(section);
    return section;
}

function createNotificationsSection() {
    const section = document.createElement('div');
    section.className = 'container hidden';
    section.id = 'notifications-section';
    section.innerHTML = `
        <div class="header">
            <button class="back-button" onclick="showMainMenu()">← Назад</button>
            <h2>🔔 Уведомления</h2>
        </div>
        <div class="notification-card">
            <div class="notification-status">
                <div class="notification-icon">🔔</div>
                <div class="notification-text">
                    <h3>Уведомления включены</h3>
                    <p>Вы будете получать уведомления о новых заданиях</p>
                </div>
            </div>
            <button class="toggle-button" onclick="toggleNotifications()">
                Отключить уведомления
            </button>
        </div>
        <div class="notifications-types">
            <h3>Типы уведомлений:</h3>
            <div class="notification-type">
                <span>🆕</span>
                <span>Новые задания в вашем районе</span>
            </div>
            <div class="notification-type">
                <span>💰</span>
                <span>Задания с высокой оплатой</span>
            </div>
            <div class="notification-type">
                <span>⚡</span>
                <span>Срочные задания</span>
            </div>
            <div class="notification-type">
                <span>📞</span>
                <span>Ответы заказчиков</span>
            </div>
        </div>
    `;
    document.getElementById('app').appendChild(section);
    return section;
}

function createSettingsSection() {
    const section = document.createElement('div');
    section.className = 'container hidden';
    section.id = 'settings-section';
    section.innerHTML = `
        <div class="header">
            <button class="back-button" onclick="showMainMenu()">← Назад</button>
            <h2>⚙️ Настройки</h2>
        </div>
        <div class="settings-list">
            <div class="setting-item" onclick="toggleNotifications()">
                <div class="setting-icon">🔔</div>
                <div class="setting-text">
                    <div class="setting-title">Уведомления</div>
                    <div class="setting-description">Включить/отключить оповещения</div>
                </div>
                <div class="setting-arrow">></div>
            </div>
            <div class="setting-item">
                <div class="setting-icon">🌍</div>
                <div class="setting-text">
                    <div class="setting-title">Регион поиска</div>
                    <div class="setting-description">Выберите районы СПб</div>
                </div>
                <div class="setting-arrow">></div>
            </div>
            <div class="setting-item">
                <div class="setting-icon">💰</div>
                <div class="setting-text">
                    <div class="setting-title">Фильтр по цене</div>
                    <div class="setting-description">Минимальная стоимость</div>
                </div>
                <div class="setting-arrow">></div>
            </div>
            <div class="setting-item">
                <div class="setting-icon">📱</div>
                <div class="setting-text">
                    <div class="setting-title">Контакты</div>
                    <div class="setting-description">Управление информацией</div>
                </div>
                <div class="setting-arrow">></div>
            </div>
        </div>
    `;
    document.getElementById('app').appendChild(section);
    return section;
}

function createSupportSection() {
    const section = document.createElement('div');
    section.className = 'container hidden';
    section.id = 'support-section';
    section.innerHTML = `
        <div class="header">
            <button class="back-button" onclick="showMainMenu()">← Назад</button>
            <h2>💬 Поддержка</h2>
        </div>
        <div class="support-card">
            <h3>Контакты поддержки</h3>
            <div class="support-contact">
                <span>👨‍💼</span>
                <span>Администратор: @admin_movespb</span>
            </div>
            <div class="support-contact">
                <span>📧</span>
                <span>Email: support@movespb.ru</span>
            </div>
            <div class="support-contact">
                <span>📱</span>
                <span>Телефон: +7 (812) 123-45-67</span>
            </div>
        </div>
        <div class="support-hours">
            <h3>Время работы поддержки</h3>
            <p>Пн-Пт: 09:00 - 18:00</p>
            <p>Сб-Вс: 10:00 - 16:00</p>
        </div>
        <div class="faq-section">
            <h3>Часто задаваемые вопросы</h3>
            <div class="faq-item" onclick="showFAQ('respond')">
                <span>❓ Как откликнуться на задание?</span>
            </div>
            <div class="faq-item" onclick="showFAQ('contact')">
                <span>❓ Как связаться с заказчиком?</span>
            </div>
            <div class="faq-item" onclick="showFAQ('notifications')">
                <span>❓ Что делать если не приходят уведомления?</span>
            </div>
        </div>
    `;
    document.getElementById('app').appendChild(section);
    return section;
}

// =============== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ===============

function loadTasks() {
    const tasksList = document.getElementById('tasks-list');
    if (!tasksList) return;
    
    tasksList.innerHTML = '';
    
    sampleTasks.forEach(task => {
        const taskElement = createTaskElement(task);
        tasksList.appendChild(taskElement);
    });
}

function createTaskElement(task) {
    const taskElement = document.createElement('div');
    taskElement.className = 'task-card';
    taskElement.innerHTML = `
        <div class="task-header">
            <div class="task-title">${task.title}</div>
            <div class="task-price">${task.price.toLocaleString()}₽</div>
        </div>
        <div class="task-info">
            <div class="task-info-item">
                <span>📍</span>
                <span>${task.location}</span>
            </div>
            <div class="task-info-item">
                <span>🏷️</span>
                <span>${task.category}</span>
            </div>
            <div class="task-info-item">
                <span>🗓️</span>
                <span>${task.date}</span>
            </div>
        </div>
        <div class="task-description">
            ${task.description.length > 100 ? task.description.substring(0, 100) + '...' : task.description}
        </div>
        <div class="task-actions">
            <button class="action-button" onclick="respondToTask(${task.id})">
                ✅ Откликнуться
            </button>
            <button class="action-button secondary" onclick="showTaskDetails(${task.id})">
                👁️ Подробнее
            </button>
        </div>
    `;
    return taskElement;
}

function loadOrders() {
    const ordersList = document.getElementById('orders-list');
    if (!ordersList) return;
    
    // Симуляция откликов пользователя (первые 3 задания)
    const userOrders = sampleTasks.slice(0, 3).map((task, index) => ({
        ...task,
        status: ['pending', 'accepted', 'completed'][index],
        responseDate: ['22.08.2025', '21.08.2025', '20.08.2025'][index]
    }));
    
    if (userOrders.length === 0) {
        ordersList.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📭</div>
                <h3>У вас пока нет откликов</h3>
                <p>Перейдите в раздел "Поиск заданий" чтобы найти работу</p>
                <button class="action-button" onclick="showTasks()">
                    🔍 Найти задания
                </button>
            </div>
        `;
        return;
    }
    
    ordersList.innerHTML = '';
    userOrders.forEach(order => {
        const orderElement = createOrderElement(order);
        ordersList.appendChild(orderElement);
    });
}

function createOrderElement(order) {
    const statusEmojis = {
        'pending': '⏳',
        'accepted': '✅',
        'rejected': '❌',
        'completed': '🎉'
    };
    
    const statusTexts = {
        'pending': 'Ожидание',
        'accepted': 'Принят',
        'rejected': 'Отклонен',
        'completed': 'Выполнен'
    };
    
    const orderElement = document.createElement('div');
    orderElement.className = 'order-card';
    orderElement.innerHTML = `
        <div class="order-header">
            <div class="order-title">${order.title}</div>
            <div class="order-status ${order.status}">
                ${statusEmojis[order.status]} ${statusTexts[order.status]}
            </div>
        </div>
        <div class="order-info">
            <div class="order-price">${order.price.toLocaleString()}₽</div>
            <div class="order-location">${order.location}</div>
            <div class="order-date">Отклик: ${order.responseDate}</div>
        </div>
        <div class="order-description">
            ${order.description.length > 80 ? order.description.substring(0, 80) + '...' : order.description}
        </div>
    `;
    return orderElement;
}

function toggleNotifications() {
    if (tg) {
        tg.showAlert('🔔 Настройки уведомлений изменены!');
    } else {
        alert('🔔 Настройки уведомлений изменены!');
    }
}

function showFAQ(type) {
    const faqTexts = {
        'respond': 'Для отклика на задание нажмите кнопку "Откликнуться" в карточке задания. Заказчик увидит ваш профиль и свяжется с вами.',
        'contact': 'После принятия вашего отклика заказчиком, вы получите его контактные данные в личных сообщениях бота.',
        'notifications': 'Проверьте настройки уведомлений в разделе "Настройки" и убедитесь, что уведомления от бота включены в Telegram.'
    };
    
    if (tg) {
        tg.showAlert(faqTexts[type] || 'Информация временно недоступна.');
    } else {
        alert(faqTexts[type] || 'Информация временно недоступна.');
    }
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    showMainMenu();
});
