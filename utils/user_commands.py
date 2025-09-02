from aiogram import Router, types
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile
from keyboards.inline import inline_keyboard
from text import salam
from utils.state import START_MSG

router = Router()

@router.message(CommandStart())
async def start(message: types.Message):
    try:
        await message.delete()
    except Exception:
        pass

    chat_id = message.chat.id
    msg_id = START_MSG.get(chat_id)

    if msg_id:
        try:
            await message.bot.edit_message_caption(
                chat_id=chat_id,
                message_id=msg_id,
                caption=salam,
                reply_markup=inline_keyboard,
                parse_mode="HTML",
            )
            return
        except Exception:
            START_MSG.pop(chat_id, None)

    sent = await message.answer_photo(
        photo=FSInputFile("kyb.jpg"),
        caption=salam,
        reply_markup=inline_keyboard,
        parse_mode="HTML",
    )
    START_MSG[chat_id] = sent.message_id
