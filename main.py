import os
import json
import random
import logging
import facts
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters
)

from facts import science_facts, history_facts, animals_facts, tech_facts


# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# Темы фактов
TOPICS = {
    'random': '🎲 Случайный факт',
    'science': '🔬 Научный факт',
    'history': '📜 Исторический факт',
    'animals': '🐾 Факт о животных',
    'technology': '💻 Технологический факт'
}


class FactBot:
    def __init__(self):
        self.user_data_file = 'user_preferences.json'
        self.stats_file = 'bot_statistics.json'
        self.user_prefs = self.load_user_preferences()
        self.bot_stats = self.load_bot_statistics()

    def load_user_preferences(self):
        """Загрузка пользовательских предпочтений"""
        if os.path.exists(self.user_data_file):
            with open(self.user_data_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def save_user_preferences(self):
        """Сохранение пользовательских предпочтений"""
        with open(self.user_data_file, 'w', encoding='utf-8') as f:
            json.dump(self.user_prefs, f, ensure_ascii=False, indent=2)

    def load_bot_statistics(self):
        """Загрузка статистики бота"""
        if os.path.exists(self.stats_file):
            with open(self.stats_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            return {'total_facts': 0, 'topic_stats': {}, 'user_stats': {}}

    def save_bot_statistics(self):
        """Сохранение статистики бота"""
        with open(self.stats_file, 'w', encoding='utf-8') as f:
            json.dump(self.bot_stats, f, ensure_ascii=False, indent=2)

    async def get_random_fact(self):
        return random.choice(facts.random_facts)

    async def get_topic_fact(self, topic: str):
        """Получение факта по теме"""
        # Для демонстрации используем заранее подготовленные факты
        topic_facts = {
            'science': facts.science_facts,
            'history': facts.history_facts,
            'animals': facts.animals_facts,
            'technology': facts.tech_facts
        }

        if topic in topic_facts:
            return random.choice(topic_facts[topic])

    async def update_user_stats(self, user_id: int, topic: str):
        """Обновление статистики пользователя"""
        if 'user_stats' not in self.bot_stats:
            self.bot_stats['user_stats'] = {}
        if 'topic_stats' not in self.bot_stats:
            self.bot_stats['topic_stats'] = {}
        if 'total_facts' not in self.bot_stats:
            self.bot_stats['total_facts'] = 0

            # Получаем данные пользователя
        user_id_str = str(user_id)
        if user_id_str not in self.bot_stats['user_stats']:
            # Создаем запись с текущими данными
            self.bot_stats['user_stats'][user_id_str] = {
                'total_requests': 0,
                'topics': {},
            }

        user_data = self.bot_stats['user_stats'][user_id_str]

        # Обновляем счетчики
        current_total = user_data.get('total_requests', 0)
        user_data['total_requests'] = current_total + 1

        # Обновляем статистику по темам
        if 'topics' not in user_data:
            user_data['topics'] = {}

        current_topic_count = user_data['topics'].get(topic, 0)
        user_data['topics'][topic] = current_topic_count + 1

        # Обновляем общую статистику
        self.bot_stats['total_facts'] += 1
        if topic not in self.bot_stats['topic_stats']:
            self.bot_stats['topic_stats'][topic] = 0
        self.bot_stats['topic_stats'][topic] += 1

        # Сохраняем
        self.save_bot_statistics()

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        user = update.effective_user

        welcome_message = (
            f"Привет, {user.first_name}! 👋\n\n"
            "Я — бот с интересными фактами! 🤖\n\n"
            "Доступные команды:\n"
            "/random - Случайный интересный факт\n"
            "/topic - Выбрать тему для факта\n"
            "/stats - Статистика бота\n"
            "/settings - Настройки\n"
            "/analyze - Анализ данных (для разработчика)\n\n"

        )

        keyboard = [
            [InlineKeyboardButton("🎲 Случайный факт", callback_data='random_fact')],
            [InlineKeyboardButton("📚 Выбрать тему", callback_data='select_topic')],
            [InlineKeyboardButton("⚙️ Настройки", callback_data='settings')],
            [InlineKeyboardButton("📊 Статистика", callback_data='show_stats')]
        ]

        reply_keyboard = [
            ["🎲 Случайный факт", "📚 Выбрать тему"],
            ["⚙️ Настройки", "📊 Статистика"]
        ]

        reply_markup = InlineKeyboardMarkup(keyboard)
        reply_markup1 = ReplyKeyboardMarkup(reply_keyboard, resize_keyboard=True)

        await update.message.reply_text(welcome_message, reply_markup=reply_markup1)
        await update.message.reply_text(text="Выберите действие:", reply_markup=reply_markup)


    async def random_fact_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /random"""
        fact = await self.get_random_fact()
        await update.message.reply_text(f"🎲 *Случайный факт:*\n\n{fact}", parse_mode='Markdown')

        # Обновляем статистику
        user_id = update.effective_user.id
        await self.update_user_stats(user_id, 'random')

    async def topic_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        keyboard = []
        for topic_key, topic_name in TOPICS.items():
            if topic_key != 'random':
                keyboard.append([InlineKeyboardButton(topic_name, callback_data=f'topic_{topic_key}')])


        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(text="Выберите тему:", reply_markup=reply_markup)

    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик нажатий на кнопки"""
        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id

        if query.data == 'random_fact':
            fact = await self.get_random_fact()
            await query.edit_message_text(
                text=f"🎲 *Случайный факт:*\n\n{fact}",
                parse_mode='Markdown'
            )
            await self.update_user_stats(user_id, 'random')

            keyboard = [
                [InlineKeyboardButton("🎲 Случайный факт", callback_data='random_fact')],
                [InlineKeyboardButton("📚 Выбрать тему", callback_data='select_topic')],
                [InlineKeyboardButton("⚙️ Настройки", callback_data='settings')],
                [InlineKeyboardButton("📊 Статистика", callback_data='show_stats')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.message.reply_text(
                text="Выберите действие:",
                reply_markup=reply_markup
            )

        elif query.data == 'select_topic':
            keyboard = []
            for topic_key, topic_name in TOPICS.items():
                if topic_key != 'random':
                    keyboard.append([InlineKeyboardButton(topic_name, callback_data=f'topic_{topic_key}')])

            keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data='back_to_main')])
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.edit_message_text(
                text="Выберите тему для факта:",
                reply_markup=reply_markup
            )

        elif query.data.startswith('topic_'):
            topic = query.data.split('_')[1]
            fact = await self.get_topic_fact(topic)

            await query.edit_message_text(
                text=f"{TOPICS.get(topic, '📚')}\n\n{fact}",
                parse_mode='Markdown'
            )
            await self.update_user_stats(user_id, topic)

            keyboard = [
                [InlineKeyboardButton("🎲 Случайный факт", callback_data='random_fact')],
                [InlineKeyboardButton("📚 Выбрать тему", callback_data='select_topic')],
                [InlineKeyboardButton("⚙️ Настройки", callback_data='settings')],
                [InlineKeyboardButton("📊 Статистика", callback_data='show_stats')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.message.reply_text(
                text="Выберите действие:",
                reply_markup=reply_markup
            )

        elif query.data == 'settings':
            keyboard = [
                [InlineKeyboardButton("🔔 Уведомления", callback_data='toggle_notifications')],
                [InlineKeyboardButton("🔙 Назад", callback_data='back_to_main')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            # Загружаем настройки пользователя
            user_pref = self.user_prefs.get(str(user_id), {})
            notifications = user_pref.get('notifications', True)

            await query.edit_message_text(
                text=f"⚙️ *Настройки*\n\n"
                     f"Уведомления: {'✅ Вкл' if notifications else '❌ Выкл'}\n\n"
                     f"Выберите настройку для изменения:",
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

        elif query.data == 'toggle_notifications':
            # Переключаем настройки уведомлений
            user_id_str = str(user_id)
            if user_id_str not in self.user_prefs:
                self.user_prefs[user_id_str] = {}

            current = self.user_prefs[user_id_str].get('notifications', True)
            self.user_prefs[user_id_str]['notifications'] = not current
            self.save_user_preferences()

            await self.settings_command(update, context, query=query)

        elif query.data == 'show_stats':
            await self.stats_command(update, context, query=query)

        elif query.data == 'back_to_main':
            keyboard = [
                [InlineKeyboardButton("🎲 Случайный факт", callback_data='random_fact')],
                [InlineKeyboardButton("📚 Выбрать тему", callback_data='select_topic')],
                [InlineKeyboardButton("⚙️ Настройки", callback_data='settings')],
                [InlineKeyboardButton("📊 Статистика", callback_data='show_stats')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.edit_message_text(
                text="Выберите действие:",
                reply_markup=reply_markup
            )

    async def reply_button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик кнопок Reply-клавиатуры"""
        user_text = update.message.text
        user_id = update.effective_user.id

        # Обработка кнопок главного меню
        if user_text == "🎲 Случайный факт":
            fact = await self.get_random_fact()
            await update.message.reply_text(
                text=f"🎲 *Случайный факт:*\n\n{fact}",
                parse_mode='Markdown'
            )
            await self.update_user_stats(user_id, 'random')

            # Показываем inline-клавиатуру для дополнительных действий
            inline_keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔁 Еще факт", callback_data='random_fact')],
                [InlineKeyboardButton("📚 Выбрать тему", callback_data='select_topic')],
                [InlineKeyboardButton("⚙️ Настройки", callback_data='settings')]
            ])
            await update.message.reply_text(
                text="Выберите действие:",
                reply_markup=inline_keyboard
            )

        elif user_text == "📚 Выбрать тему":
            # Показываем inline-клавиатуру с темами
            keyboard = []
            for topic_key, topic_name in TOPICS.items():
                if topic_key != 'random':
                    keyboard.append([InlineKeyboardButton(topic_name, callback_data=f'topic_{topic_key}')])

            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                text="Выберите тему для факта:",
                reply_markup=reply_markup
            )

        elif user_text == "⚙️ Настройки":
            # Показываем настройки через inline-клавиатуру
            user_pref = self.user_prefs.get(str(user_id), {})
            notifications = user_pref.get('notifications', True)

            keyboard = [
                [InlineKeyboardButton("🔔 Уведомления", callback_data='toggle_notifications')],
                [InlineKeyboardButton("🔙 Назад", callback_data='back_to_main')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(
                text=f"⚙️ *Настройки*\n\n"
                     f"Уведомления: {'✅ Вкл' if notifications else '❌ Выкл'}\n\n"
                     f"Выберите настройку для изменения:",
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

        elif user_text == "📊 Статистика":
            # Показываем статистику
            user_stats = self.bot_stats['user_stats'].get(str(user_id), {})
            total_user = user_stats.get('total_requests', 0)
            user_topics = user_stats.get('topics', {})

            # Общая статистика бота
            total_facts = self.bot_stats['total_facts']
            topic_stats = self.bot_stats['topic_stats']

            # Формируем сообщение
            stats_message = f"📊 *Статистика*\n\n"
            stats_message += f"*Ваша статистика:*\n"
            stats_message += f"Всего запросов: {total_user}\n"

            if user_topics:
                stats_message += "По темам:\n"
                for topic, count in user_topics.items():
                    topic_name = TOPICS.get(topic, topic)
                    stats_message += f"  {topic_name}: {count}\n"

            stats_message += f"\n*Статистика бота:*\n"
            stats_message += f"Всего выдано фактов: {total_facts}\n"

            if topic_stats:
                stats_message += "Популярность тем:\n"
                for topic, count in topic_stats.items():
                    topic_name = TOPICS.get(topic, topic)
                    percentage = (count / total_facts * 100) if total_facts > 0 else 0
                    stats_message += f"  {topic_name}: {count} ({percentage:.1f}%)\n"

            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data='back_to_main')]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(
                stats_message,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

        else:
            # Если текст не соответствует кнопкам, показываем справку
            await update.message.reply_text(
                "Используйте кнопки ниже для навигации или команды:\n"
                "/start - Главное меню\n"
                "/help - Помощь",
                reply_markup=ReplyKeyboardMarkup(
                    [
                        ["🎲 Случайный факт", "📚 Выбрать тему"],
                        ["⚙️ Настройки", "📊 Статистика"]
                    ],
                    resize_keyboard=True
                )
            )



    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE, query=None):
        """Показать статистику"""
        user_id = update.effective_user.id

        # Статистика пользователя
        user_stats = self.bot_stats['user_stats'].get(str(user_id), {})
        total_user = user_stats.get('total_requests', 0)
        user_topics = user_stats.get('topics', {})

        # Общая статистика бота
        total_facts = self.bot_stats['total_facts']
        topic_stats = self.bot_stats['topic_stats']

        # Формируем сообщение
        stats_message = f"📊 *Статистика*\n\n"
        stats_message += f"*Ваша статистика:*\n"
        stats_message += f"Всего запросов: {total_user}\n"

        if user_topics:
            stats_message += "По темам:\n"
            for topic, count in user_topics.items():
                topic_name = TOPICS.get(topic, topic)
                stats_message += f"  {topic_name}: {count}\n"

        stats_message += f"\n*Статистика бота:*\n"
        stats_message += f"Всего выдано фактов: {total_facts}\n"

        if topic_stats:
            stats_message += "Популярность тем:\n"
            for topic, count in topic_stats.items():
                topic_name = TOPICS.get(topic, topic)
                percentage = (count / total_facts * 100) if total_facts > 0 else 0
                stats_message += f"  {topic_name}: {count} ({percentage:.1f}%)\n"

        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data='back_to_main')]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if query:
            await query.edit_message_text(
                text=stats_message,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
        else:
            await update.message.reply_text(
                stats_message,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

    async def settings_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE, query=None):
        """Обработчик команды /settings"""
        user_id = update.effective_user.id
        user_pref = self.user_prefs.get(str(user_id), {})
        notifications = user_pref.get('notifications', True)

        settings_message = (
            f"⚙️ *Настройки*\n\n"
            f"Уведомления: {'✅ Вкл' if notifications else '❌ Выкл'}\n\n"
            f"Выберите настройку для изменения:"
        )

        keyboard = [
            [InlineKeyboardButton("🔔 Уведомления", callback_data='toggle_notifications')],
            [InlineKeyboardButton("🔙 Назад", callback_data='back_to_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if query:
            await query.edit_message_text(
                text=settings_message,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
        else:
            await update.message.reply_text(
                text=settings_message,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )

    async def analyze_data(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Анализ данных статистики бота"""
        # Проверяем, является ли пользователь разработчиком
        user_id = update.effective_user.id
        if user_id != 539609552:  # Замените на ваш ID
            await update.message.reply_text("Эта команда доступна только разработчику.")
            return

        try:
            # Создаем датасет из статистики
            await self.create_dataset_and_analyze(update)

        except Exception as e:
            logger.error(f"Ошибка при анализе данных: {e}")
            await update.message.reply_text(f"Ошибка при анализе данных: {str(e)}")

    async def create_dataset_and_analyze(self, update: Update):
        """Создание датасета и анализ данных"""
        # Выбор и описание датасета
        # Датасет: статистика использования бота по темам и пользователям

        # Создаем DataFrame из статистики
        data = []
        for user_id_str, user_stats in self.bot_stats['user_stats'].items():
            for topic, count in user_stats.get('topics').items():
                data.append({
                    'user_id': int(user_id_str),
                    'topic': topic,
                    'request_count': count,
                    'total_requests': user_stats.get('total_requests')
                })

        if not data:
            await update.message.reply_text("Недостаточно данных для анализа.")
            return

        df = pd.DataFrame(data)

        # Подготовка данных для исследования
        df['topic_name'] = df['topic'].map(lambda x: TOPICS.get(x, x))
        df['request_frequency'] = df['request_count'] / df['total_requests']

        # Сохраняем датасет
        df.to_csv('bot_usage_dataset.csv', index=False, encoding='utf-8')

        analysis_report = "📈 *Анализ данных использования бота*\n\n"

        # Основная статистика
        analysis_report += "*Основные показатели:*\n"
        analysis_report += f"Всего пользователей: {df['user_id'].nunique()}\n"
        analysis_report += f"Всего запросов: {df['request_count'].sum()}\n"
        analysis_report += f"Среднее кол-во запросов на пользователя: {df['request_count'].sum() / df['user_id'].nunique():.2f}\n\n"

        # Популярность тем
        topic_popularity = df.groupby('topic_name')['request_count'].sum().sort_values(ascending=False)
        analysis_report += "*Популярность тем:*\n"
        for topic, count in topic_popularity.items():
            percentage = (count / df['request_count'].sum() * 100)
            analysis_report += f"{topic}: {count} ({percentage:.1f}%)\n"

        await update.message.reply_text(analysis_report, parse_mode='Markdown')

        # Визуализация данных
        await self.visualize_data(df, update)

        # Статистическая гипотеза
        await self.test_statistical_hypothesis(df, update)

    async def visualize_data(self, df: pd.DataFrame, update: Update):
        """Визуализация данных с использованием Matplotlib"""
        try:
            # Создаем фигуру с несколькими графиками
            fig, axes = plt.subplots(2, 2, figsize=(12, 10))
            fig.suptitle('Анализ использования бота с интересными фактами', fontsize=16)

            # 1. Распределение запросов по темам
            topic_counts = df.groupby('topic_name')['request_count'].sum()
            axes[0, 0].pie(topic_counts.values, labels=topic_counts.index, autopct='%1.1f%%')
            axes[0, 0].set_title('Распределение запросов по темам')

            # 2. Количество запросов на пользователя
            user_requests = df.groupby('user_id')['total_requests'].first()
            axes[0, 1].hist(user_requests, bins=20, edgecolor='black', alpha=0.7)
            axes[0, 1].set_title('Распределение запросов на пользователя')
            axes[0, 1].set_xlabel('Количество запросов')
            axes[0, 1].set_ylabel('Количество пользователей')

            # 3. Топ-10 самых активных пользователей
            top_users = df.groupby('user_id')['request_count'].sum().nlargest(10)
            axes[1, 0].bar(range(len(top_users)), top_users.values)
            axes[1, 0].set_title('Топ-10 самых активных пользователей')
            axes[1, 0].set_xlabel('Пользователь (ID)')
            axes[1, 0].set_ylabel('Количество запросов')
            axes[1, 0].set_xticks(range(len(top_users)))
            axes[1, 0].set_xticklabels([f'User {i}' for i in top_users.index], rotation=45)

            # 4. Box plot распределения запросов по темам
            topic_data = []
            topic_labels = []
            for topic in df['topic'].unique():
                topic_data.append(df[df['topic'] == topic]['request_count'].values)
                topic_labels.append(TOPICS.get(topic, topic))

            axes[1, 1].boxplot(topic_data, tick_labels=topic_labels)
            axes[1, 1].set_title('Распределение запросов по темам (Box Plot)')
            axes[1, 1].set_ylabel('Количество запросов')
            axes[1, 1].tick_params(axis='x', rotation=45)

            plt.tight_layout()

            # Сохраняем график
            plt.savefig('bot_usage_analysis.png', dpi=300, bbox_inches='tight')
            plt.close()

            # Отправляем график пользователю
            with open('bot_usage_analysis.png', 'rb') as photo:
                await update.message.reply_photo(
                    photo=photo,
                    caption="📊 Визуализация данных использования бота"
                )

        except Exception as e:
            logger.error(f"Ошибка при визуализации данных: {e}")
            await update.message.reply_text(f"Ошибка при создании графиков: {str(e)}")

    async def test_statistical_hypothesis(self, df: pd.DataFrame, update: Update):
        """Проверка статистических гипотез """
        try:
            hypothesis_report = "🔬 *Проверка статистических гипотез*\n\n"

            if df.empty:
                await update.message.reply_text("Недостаточно данных для проверки гипотез.")
                return

            # 1. Гипотеза: Люди чаще спрашивают случайный факт нежели тематический

            # Подсчитываем общее количество запросов по каждой теме
            topic_counts = df.groupby('topic')['request_count'].sum()

            # Проверяем первую гипотезу
            random_count = topic_counts.get('random', 0)

            # Считаем среднее для тематических фактов (без random)
            thematic_topics = [topic for topic in topic_counts.index if topic != 'random']
            if thematic_topics:
                thematic_mean = topic_counts[thematic_topics].mean()
            else:
                thematic_mean = 0

            hypothesis_report += "*Гипотеза 1:* Люди чаще спрашивают случайный факт нежели тематический\n"
            hypothesis_report += f"Случайные факты: {random_count} запросов\n"
            hypothesis_report += f"Среднее тематических фактов: {thematic_mean:.1f} запросов\n"

            if random_count > thematic_mean:
                hypothesis_report += "✅ **Гипотеза подтверждена**\n"
            else:
                hypothesis_report += "❌ **Гипотеза не подтверждена**\n"

            # 2. Гипотеза: Темы имеют разную популярность (исключая случайный факт)
            hypothesis_report += f"\n*Гипотеза 2:* Темы имеют разную популярность (без случайных фактов)\n"

            if len(thematic_topics) > 1:
                # Получаем данные только по тематическим фактам
                thematic_data = {topic: topic_counts[topic] for topic in thematic_topics}

                # Сортируем по популярности
                sorted_topics = sorted(thematic_data.items(), key=lambda x: x[1], reverse=True)

                hypothesis_report += "Популярность тем:\n"
                for topic, count in sorted_topics:
                    topic_name = TOPICS.get(topic, topic)
                    hypothesis_report += f"  {topic_name}: {count} запросов\n"

                # Проверяем, есть ли значительная разница между самой и наименее популярной темой
                most_popular = sorted_topics[0][1]
                least_popular = sorted_topics[-1][1]
                difference_ratio = most_popular / least_popular if least_popular > 0 else float('inf')

                if difference_ratio > 1.5:
                    hypothesis_report += "✅ **Гипотеза подтверждена**\n"
                else:
                    hypothesis_report += "❌ **Гипотеза не подтверждена**\n"
            else:
                hypothesis_report += "Недостаточно данных\n"

            # 3. Гипотеза: Корреляция между общим числом запросов и разнообразием тем
            hypothesis_report += f"\n*Гипотеза 3:* Корреляция между общим числом запросов и разнообразием тем\n"

            # Группируем данные по пользователям из датасета df
            user_stats = df.groupby('user_id').agg({
                'total_requests': 'first',
                'topic': 'nunique'  # количество уникальных тем для пользователя
            }).reset_index()

            user_stats.columns = ['user_id', 'total_requests', 'topics_count']

            if len(user_stats) >= 3:
                # Проверяем корреляцию
                correlation = user_stats['total_requests'].corr(user_stats['topics_count'])

                hypothesis_report += f"Корреляция: {correlation:.3f}\n"

                # Интерпретируем результат
                if correlation > 0.7:
                    hypothesis_report += "✅ **Сильная положительная корреляция**\n"
                elif correlation > 0.3:
                    hypothesis_report += "⚠️ **Умеренная положительная корреляция**\n"
                elif correlation > -0.3:
                    hypothesis_report += "📉 **Слабая или отсутствующая корреляция**\n"
                elif correlation > -0.7:
                    hypothesis_report += "⚠️ **Умеренная отрицательная корреляция**\n"
                else:
                    hypothesis_report += "📉 **Сильная отрицательная корреляция**\n"

                # Визуализация корреляции
                fig, ax = plt.subplots(figsize=(10, 6))

                # Точечная диаграмма
                ax.scatter(user_stats['total_requests'], user_stats['topics_count'],
                           alpha=0.6, s=100, c='blue', edgecolors='black')

                # Линия тренда
                if len(user_stats) >= 2:
                    z = np.polyfit(user_stats['total_requests'], user_stats['topics_count'], 1)
                    p = np.poly1d(z)
                    ax.plot(user_stats['total_requests'], p(user_stats['total_requests']),
                            "r--", alpha=0.8, linewidth=2)

                ax.set_title(f'Корреляция между запросами и разнообразием тем\n(корреляция: {correlation:.3f})',
                             fontsize=14)
                ax.set_xlabel('Общее количество запросов', fontsize=12)
                ax.set_ylabel('Количество разных тем', fontsize=12)
                ax.grid(True, alpha=0.3)

                plt.tight_layout()
                plt.savefig('correlation_analysis.png', dpi=300, bbox_inches='tight')
                plt.close()

                # Отправляем график
                with open('correlation_analysis.png', 'rb') as photo:
                    await update.message.reply_photo(
                        photo=photo,
                        caption="📈 Визуализация корреляции"
                    )

            else:
                hypothesis_report += "Недостаточно данных\n"

            await update.message.reply_text(hypothesis_report, parse_mode='Markdown')

        except Exception as e:
            logger.error(f"Ошибка при проверке гипотез: {e}")
            await update.message.reply_text(f"Ошибка при проверке гипотез: {str(e)}")


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    logger.error(f"Ошибка: {context.error}")

    try:
        # Пытаемся отправить сообщение об ошибке пользователю
        error_message = (
            "⚠️ Произошла ошибка при обработке вашего запроса. "
            "Попробуйте еще раз или свяжитесь с разработчиком."
        )

        if update and update.effective_message:
            await update.effective_message.reply_text(error_message)
    except:
        pass


def main():
    """Основная функция для запуска бота"""
    with open('secret.txt', 'r', encoding='utf-8') as f:
        BOT_TOKEN = f.read()

    # Создаем экземпляр бота
    fact_bot = FactBot()

    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()

    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", fact_bot.start))
    application.add_handler(CommandHandler("random", fact_bot.random_fact_command))
    application.add_handler(CommandHandler("topic", fact_bot.topic_command))
    application.add_handler(CommandHandler("stats", fact_bot.stats_command))
    application.add_handler(CommandHandler("settings", fact_bot.settings_command))
    application.add_handler(CommandHandler("analyze", fact_bot.analyze_data))

    # Добавляем обработчик кнопок
    application.add_handler(CallbackQueryHandler(fact_bot.button_handler))

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fact_bot.reply_button_handler))

    # Добавляем обработчик ошибок
    application.add_error_handler(error_handler)

    # Запускаем бота
    print("Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()