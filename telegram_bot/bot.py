import os
import django
import logging
import asyncio

# Настройка Django должна быть в самом начале
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')
django.setup()

from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from telegram.ext import (
    Application, CommandHandler, ContextTypes, MessageHandler,
    filters, ConversationHandler
)
from assets.models import Asset
from telegram_bot.models import UserSession
from asgiref.sync import sync_to_async

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
(
    TYPING_NAME,
    TYPING_TICKER,
    CHOOSING_TYPE,
    TYPING_QUANTITY,
    TYPING_PRICE,
    CONFIRMING
) = range(6)

# Асинхронные обертки для Django ORM
@sync_to_async
def get_all_assets():
    return list(Asset.objects.all())

@sync_to_async
def create_asset(asset_data):
    return Asset.objects.create(**asset_data)

@sync_to_async
def get_or_create_session(user_id):
    session, created = UserSession.objects.get_or_create(
        user_id=user_id,
        defaults={'current_state': '', 'temp_data': {}}
    )
    return session

@sync_to_async
def update_session(session, state=None, data=None):
    if state is not None:
        session.current_state = state
    if data is not None:
        session.temp_data = {**session.temp_data, **data}
    session.save()
    return session

@sync_to_async
def clear_session(session):
    session.current_state = ''
    session.temp_data = {}
    session.save()

class FinanceBot:
    def __init__(self, token):
        self.token = token
        self.application = Application.builder().token(token).build()
        self.setup_handlers()

    def setup_handlers(self):
        """Настройка обработчиков команд"""

        # Conversation Handler для добавления активов
        conv_handler = ConversationHandler(
            entry_points=[CommandHandler("add", self.start_add_asset)],
            states={
                TYPING_NAME: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_name)
                ],
                TYPING_TICKER: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_ticker)
                ],
                CHOOSING_TYPE: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_type)
                ],
                TYPING_QUANTITY: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_quantity)
                ],
                TYPING_PRICE: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.receive_price)
                ],
                CONFIRMING: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.confirm_asset)
                ],
            },
            fallbacks=[CommandHandler('cancel', self.cancel_add)],
        )

        self.application.add_handler(conv_handler)
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("portfolio", self.show_portfolio))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("cancel", self.cancel_add))

        # Обработчик для любых сообщений
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        user = update.effective_user
        welcome_text = f"""
Привет, {user.first_name}! 👋

Я бот для учета финансовых активов.

Доступные команды:
/portfolio - Показать портфель
/add - Добавить актив
/help - Помощь

Управляй своими инвестициями прямо здесь! 💰
        """
        await update.message.reply_text(welcome_text)

    # ===== ADD ASSET FLOW =====

    async def start_add_asset(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начало процесса добавления актива"""
        user_id = update.effective_user.id

        # Создаем или получаем сессию пользователя
        session = await get_or_create_session(user_id)
        await update_session(session, state='adding_asset', data={})

        await update.message.reply_text(
            "📥 **Добавление нового актива**\n\n"
            "Шаг 1 из 5\n"
            "📛 Введите название актива:\n"
            "*Пример: Сбербанк, Bitcoin, ОФЗ-26240*",
            parse_mode='Markdown',
            reply_markup=ReplyKeyboardRemove()
        )

        return TYPING_NAME

    async def receive_name(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получение названия актива"""
        name = update.message.text.strip()
        user_id = update.effective_user.id

        if len(name) < 2:
            await update.message.reply_text("❌ Название слишком короткое. Введите еще раз:")
            return TYPING_NAME

        session = await get_or_create_session(user_id)
        await update_session(session, data={'name': name})

        await update.message.reply_text(
            "✅ Принято!\n\n"
            "Шаг 2 из 5\n"
            "🏷️ Введите тикер актива:\n"
            "*Пример: SBER, BTC, SU26240*",
            parse_mode='Markdown'
        )

        return TYPING_TICKER

    async def receive_ticker(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получение тикера"""
        ticker = update.message.text.strip().upper()
        user_id = update.effective_user.id

        if len(ticker) < 2:
            await update.message.reply_text("❌ Тикер слишком короткий. Введите еще раз:")
            return TYPING_TICKER

        session = await get_or_create_session(user_id)
        await update_session(session, data={'ticker': ticker})

        # Клавиатура для выбора типа актива
        keyboard = [
            ["📈 Акции", "📄 Облигации"],
            ["₿ Криптовалюта"]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)

        await update.message.reply_text(
            "✅ Принято!\n\n"
            "Шаг 3 из 5\n"
            "📊 Выберите тип актива:",
            reply_markup=reply_markup
        )

        return CHOOSING_TYPE

    async def receive_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получение типа актива"""
        type_text = update.message.text
        user_id = update.effective_user.id

        # Маппинг текста на тип актива
        type_mapping = {
            "📈 акции": "STOCK",
            "акции": "STOCK",
            "📄 облигации": "BOND",
            "облигации": "BOND",
            "₿ криптовалюта": "CRYPTO",
            "криптовалюта": "CRYPTO"
        }

        asset_type = type_mapping.get(type_text.lower())
        if not asset_type:
            await update.message.reply_text(
                "❌ Пожалуйста, выберите тип из предложенных кнопок:",
                reply_markup=ReplyKeyboardMarkup([
                    ["📈 Акции", "📄 Облигации"],
                    ["₿ Криптовалюта"]
                ], one_time_keyboard=True, resize_keyboard=True)
            )
            return CHOOSING_TYPE

        session = await get_or_create_session(user_id)
        await update_session(session, data={'asset_type': asset_type})

        type_names = {
            'STOCK': 'Акция',
            'BOND': 'Облигация',
            'CRYPTO': 'Криптовалюта'
        }

        await update.message.reply_text(
            f"✅ Выбран тип: {type_names[asset_type]}\n\n"
            "Шаг 4 из 5\n"
            "🔢 Введите количество:\n"
            "*Пример: 10 (для акций) или 0.5 (для крипты)*",
            parse_mode='Markdown',
            reply_markup=ReplyKeyboardRemove()
        )

        return TYPING_QUANTITY

    async def receive_quantity(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получение количества"""
        try:
            quantity_text = update.message.text.replace(',', '.')
            quantity = float(quantity_text)

            if quantity <= 0:
                await update.message.reply_text("❌ Количество должно быть больше 0. Введите еще раз:")
                return TYPING_QUANTITY

            user_id = update.effective_user.id

            session = await get_or_create_session(user_id)
            await update_session(session, data={'quantity': quantity})

            await update.message.reply_text(
                "✅ Принято!\n\n"
                "Шаг 5 из 5\n"
                "💰 Введите цену покупки за единицу (в рублях):\n"
                "*Пример: 250.50 или 1000*",
                parse_mode='Markdown'
            )

            return TYPING_PRICE

        except ValueError:
            await update.message.reply_text(
                "❌ Пожалуйста, введите корректное число для количества.\n"
                "Например: 10 или 0.5"
            )
            return TYPING_QUANTITY

    async def receive_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получение цены и подтверждение"""
        try:
            price_text = update.message.text.replace(',', '.')
            price = float(price_text)

            if price <= 0:
                await update.message.reply_text("❌ Цена должна быть больше 0. Введите еще раз:")
                return TYPING_PRICE

            user_id = update.effective_user.id

            session = await get_or_create_session(user_id)
            await update_session(session, data={'purchase_price': price})

            # Показываем сводку для подтверждения
            temp_data = session.temp_data

            type_names = {
                'STOCK': 'Акция',
                'BOND': 'Облигация',
                'CRYPTO': 'Криптовалюта'
            }

            total = temp_data['quantity'] * price

            summary_text = (
                "📋 **Проверьте данные:**\n\n"
                f"📛 *Название:* {temp_data['name']}\n"
                f"🏷️ *Тикер:* {temp_data['ticker']}\n"
                f"📊 *Тип:* {type_names.get(temp_data['asset_type'], temp_data['asset_type'])}\n"
                f"🔢 *Количество:* {temp_data['quantity']}\n"
                f"💰 *Цена:* {price:,.2f} ₽\n"
                f"💵 *Общая сумма:* {total:,.2f} ₽\n\n"
                "**Всё верно?**"
            )

            # Клавиатура подтверждения
            keyboard = [["✅ Да, добавить", "❌ Нет, отменить"]]
            reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)

            await update.message.reply_text(
                summary_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )

            return CONFIRMING

        except ValueError:
            await update.message.reply_text(
                "❌ Пожалуйста, введите корректную цену.\n"
                "Например: 250.50 или 1000"
            )
            return TYPING_PRICE

    async def confirm_asset(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Подтверждение и сохранение актива"""
        user_id = update.effective_user.id
        choice = update.message.text.lower()

        if 'да' in choice or 'добавить' in choice:
            session = await get_or_create_session(user_id)
            temp_data = session.temp_data

            try:
                # Создаем актив
                asset = await create_asset({
                    'name': temp_data['name'],
                    'ticker': temp_data['ticker'],
                    'asset_type': temp_data['asset_type'],
                    'quantity': temp_data['quantity'],
                    'purchase_price': temp_data['purchase_price']
                })

                total = asset.total_amount

                success_text = (
                    "🎉 **Актив успешно добавлен!**\n\n"
                    f"💼 *{asset.name} ({asset.ticker})*\n"
                    f"💵 *Общая стоимость:* {total:,.2f} ₽\n\n"
                    "Можете посмотреть портфель командой /portfolio"
                )

                await update.message.reply_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=ReplyKeyboardRemove()
                )

            except Exception as e:
                logger.error(f"Error creating asset: {e}")
                await update.message.reply_text(
                    "❌ Произошла ошибка при сохранении актива.\n"
                    "Попробуйте еще раз с командой /add",
                    reply_markup=ReplyKeyboardRemove()
                )

            # Очищаем сессию
            await clear_session(session)
            return ConversationHandler.END

        else:
            # Отмена
            session = await get_or_create_session(user_id)
            await clear_session(session)

            await update.message.reply_text(
                "❌ Добавление актива отменено.",
                reply_markup=ReplyKeyboardRemove()
            )
            return ConversationHandler.END

    async def cancel_add(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Отмена добавления актива"""
        user_id = update.effective_user.id
        session = await get_or_create_session(user_id)
        await clear_session(session)

        await update.message.reply_text(
            "❌ Добавление актива отменено.",
            reply_markup=ReplyKeyboardRemove()
        )
        return ConversationHandler.END

    # ===== PORTFOLIO AND OTHER COMMANDS =====

    async def show_portfolio(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать портфель активов"""
        try:
            # Получаем все активы асинхронно
            assets = await get_all_assets()
            asset_count = len(assets)

            if asset_count == 0:
                await update.message.reply_text(
                    "📭 Ваш портфель пуст.\n"
                    "Используйте /add чтобы добавить активы."
                )
                return

            # Считаем суммы по типам активов
            portfolio_text = "📊 **Ваш портфель:**\n\n"
            total_by_type = {}
            grand_total = 0

            for asset_type_code, asset_type_name in Asset.ASSET_TYPES:
                # Фильтруем активы по типу
                type_assets = [asset for asset in assets if asset.asset_type == asset_type_code]
                type_count = len(type_assets)

                if type_count > 0:
                    type_total = sum(asset.total_amount for asset in type_assets)
                    total_by_type[asset_type_name] = type_total
                    grand_total += type_total

                    # Эмодзи для разных типов активов
                    emoji = {
                        'Акция': '📈',
                        'Облигация': '📄',
                        'Криптовалюта': '₿'
                    }.get(asset_type_name, '💼')

                    portfolio_text += f"{emoji} **{asset_type_name}:** {type_total:,.2f} ₽\n"

                    for asset in type_assets:
                        portfolio_text += f"   └ {asset.name} ({asset.ticker}): {asset.total_amount:,.2f} ₽\n"

                    portfolio_text += "\n"

            # Общая статистика
            portfolio_text += "=" * 30 + "\n"
            portfolio_text += f"💰 **Общая сумма:** {grand_total:,.2f} ₽\n"
            portfolio_text += f"📦 **Всего активов:** {asset_count}"

            await update.message.reply_text(portfolio_text, parse_mode='Markdown')

        except Exception as e:
            logger.error(f"Ошибка в show_portfolio: {e}", exc_info=True)
            error_text = (
                "❌ Произошла ошибка при получении портфеля.\n"
                "Попробуйте позже или проверьте веб-интерфейс."
            )
            await update.message.reply_text(error_text)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Помощь по командам"""
        help_text = """
📋 **Доступные команды:**

/start - Начать работу
/portfolio - Показать портфель
/add - Добавить новый актив
/cancel - Отменить текущее действие
/help - Помощь

💻 **Веб-интерфейс:** http://localhost:8000

💡 *Теперь вы можете добавлять активы прямо в боте!*
Просто используйте /add и следуйте инструкциям.
        """
        await update.message.reply_text(help_text)

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка обычных сообщений"""
        await update.message.reply_text(
            "🤖 Используйте команды для взаимодействия:\n"
            "/start - Начать работу\n"
            "/portfolio - Портфель\n"
            "/add - Добавить актив\n"
            "/help - Помощь"
        )

    def run(self):
        """Запуск бота"""
        logger.info("Запуск бота...")
        self.application.run_polling()

# Функция для запуска бота
def main():
    # Токен твоего бота
    BOT_TOKEN = "8370581889:AAEBRrp0gS9MOGRpNT22BM_yAfltTb2LStg"

    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ Пожалуйста, установите реальный токен бота")
        return

    try:
        bot = FinanceBot(BOT_TOKEN)
        print("🤖 Бот запущен...")
        print("💡 Используйте Ctrl+C для остановки")
        bot.run()
    except Exception as e:
        logger.error(f"Ошибка запуска бота: {e}")
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()
