import re
from aiogram import Router, F, types
from aiogram.types import CallbackQuery, FSInputFile
from aiogram.exceptions import TelegramBadRequest

from keyboards.analysis_kb import get_analysis_keyboard
from keyboards.inline import inline_keyboard
from utils.api import resolve_user_asset, get_crypto_price
from utils.analysis import analyze_market, render_analysis_text, AnalysisError
from utils.state import START_MSG
from text import salam

router = Router()

CAPTION_LIMIT = 1024

def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]*>", "", text or "")

async def safe_edit_caption(bot, chat_id: int, message_id: int, caption: str, reply_markup=None, parse_mode: str | None = "HTML"):
    # обрезаем до лимита
    if caption and len(caption) > CAPTION_LIMIT:
        caption = caption[: CAPTION_LIMIT - 1]
    try:
        return await bot.edit_message_caption(
            chat_id=chat_id,
            message_id=message_id,
            caption=caption,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
        )
    except TelegramBadRequest:
        # если проблемы с HTML — отправим без разметки
        return await bot.edit_message_caption(
            chat_id=chat_id,
            message_id=message_id,
            caption=_strip_html(caption),
            reply_markup=reply_markup,
            parse_mode=None,
        )

async def _ensure_anchor(message: types.Message) -> int:
    chat_id = message.chat.id
    msg_id = START_MSG.get(chat_id)
    if msg_id:
        return msg_id
    sent = await message.answer_photo(
        photo=FSInputFile("kyb.jpg"),
        caption=salam,
        reply_markup=inline_keyboard,
        parse_mode="HTML",
    )
    START_MSG[chat_id] = sent.message_id
    return sent.message_id

@router.message(F.text.regexp(r"^[A-Za-z0-9/ ._-]{2,30}$"))
async def handle_user_input(message: types.Message):
    chat_id = message.chat.id
    try:
        await message.delete()
    except Exception:
        pass

    anchor_id = await _ensure_anchor(message)

    raw = message.text.strip()
    coin_id = resolve_user_asset(raw)
    if not coin_id:
        await safe_edit_caption(
            message.bot, chat_id, anchor_id,
            "❌ Не удалось найти такую криптовалюту. Попробуйте другой тикер/название.",
            reply_markup=inline_keyboard, parse_mode="HTML",
        )
        return

    price = get_crypto_price(coin_id)
    if price is None:
        await safe_edit_caption(
            message.bot, chat_id, anchor_id,
            "⚠️ Не удалось получить цену. Попробуйте позже.",
            reply_markup=inline_keyboard, parse_mode="HTML",
        )
        return

    await safe_edit_caption(
        message.bot, chat_id, anchor_id,
        f"💰 <b>{raw.upper()}</b> ({coin_id}) стоит <b>{price}</b> $\nВыберите таймфрейм:",
        reply_markup=get_analysis_keyboard(coin_id), parse_mode="HTML",
    )

@router.callback_query(F.data.startswith("analyze:"))
async def on_analyze(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    try:
        _, tf, coin_id = callback.data.split(":", 2)
        analysis = analyze_market(coin_id, tf)
        text = render_analysis_text(analysis)
        await safe_edit_caption(
            callback.message.bot, chat_id, callback.message.message_id,
            text, reply_markup=get_analysis_keyboard(coin_id), parse_mode="HTML",
        )
    except AnalysisError as e:
        await safe_edit_caption(
            callback.message.bot, chat_id, callback.message.message_id,
            f"⚠️ {e}", reply_markup=get_analysis_keyboard(coin_id), parse_mode="HTML",
        )
    except Exception as e:
        await safe_edit_caption(
            callback.message.bot, chat_id, callback.message.message_id,
            f"⚠️ Ошибка анализа: {e}", reply_markup=get_analysis_keyboard(coin_id), parse_mode=None,
        )
    finally:
        await callback.answer()

@router.callback_query(F.data.startswith("back_to_price:"))
async def back_to_price(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    try:
        _, coin_id = callback.data.split(":", 1)
        price = get_crypto_price(coin_id)
        if price is None:
            await safe_edit_caption(
                callback.message.bot, chat_id, callback.message.message_id,
                "⚠️ Не удалось получить цену. Попробуйте позже.",
                reply_markup=get_analysis_keyboard(coin_id), parse_mode="HTML",
            )
        else:
            await safe_edit_caption(
                callback.message.bot, chat_id, callback.message.message_id,
                f"💰 ({coin_id}) стоит <b>{price}</b> $\nВыберите таймфрейм:",
                reply_markup=get_analysis_keyboard(coin_id), parse_mode="HTML",
            )
    finally:
        await callback.answer()

@router.callback_query(F.data == "back_to_start")
async def back_to_start(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    await safe_edit_caption(
        callback.message.bot, chat_id, callback.message.message_id,
        salam, reply_markup=inline_keyboard, parse_mode="HTML",
    )
    START_MSG[chat_id] = callback.message.message_id
    await callback.answer()

@router.callback_query(F.data == "howto")
async def howto(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    await safe_edit_caption(
        callback.message.bot, chat_id, callback.message.message_id,
        "Просто отправь тикер (например, BTC) и нажми 'Анализировать'.",
        reply_markup=inline_keyboard, parse_mode=None,
    )
    await callback.answer()
