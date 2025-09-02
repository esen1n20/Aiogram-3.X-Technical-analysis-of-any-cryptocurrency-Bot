import asyncio
import logging
from aiogram import Bot, Dispatcher
from cfg_reader import config
from utils import user_commands
from handlers import signal

logging.basicConfig(level=logging.INFO)

async def main():
    bot = Bot(config.bot_token.get_secret_value())
    dp = Dispatcher()
    await bot.delete_webhook(drop_pending_updates=True)

    dp.include_router(user_commands.router)
    dp.include_router(signal.router)

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
