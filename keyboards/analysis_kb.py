from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_analysis_keyboard(coin_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Анализировать (1h)", callback_data=f"analyze:1h:{coin_id}"),
                InlineKeyboardButton(text="📊 Анализировать (4h)", callback_data=f"analyze:4h:{coin_id}")
            ],
            [InlineKeyboardButton(text="💵 К цене", callback_data=f"back_to_price:{coin_id}")],
            [InlineKeyboardButton(text="🔙 В начало", callback_data="back_to_start")]
        ]
    )
