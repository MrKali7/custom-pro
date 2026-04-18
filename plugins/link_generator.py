from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from bot import Bot
from config import ADMINS
from helper_func import encode, get_message_id

_NO_DB_CHANNEL_MSG = (
    "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
    "   ⚠️ <b>DB Channel Not Set</b>\n"
    "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
    "No database channel is configured.\n\n"
    "▸ Go to <b>Admin Panel → 📦 DB Channel</b> and set one first."
)
_NO_DB_BTN = InlineKeyboardMarkup(
    [[InlineKeyboardButton("📦 Set DB Channel", callback_data="adm_db_channel")]]
)


@Bot.on_message(filters.private & filters.user(ADMINS) & filters.command('batch'))
async def batch(client: Client, message: Message):
    if client.db_channel is None:
        return await message.reply(_NO_DB_CHANNEL_MSG, reply_markup=_NO_DB_BTN)

    while True:
        try:
            first_message = await client.ask(
                text="Forward the First Message from DB Channel (With Quotes)..\n\nOr Send the DB Channel Post Link",
                chat_id=message.from_user.id,
                filters=(filters.forwarded | (filters.text & ~filters.forwarded)),
                timeout=60,
            )
        except Exception:
            return
        f_msg_id = await get_message_id(client, first_message)
        if f_msg_id:
            break
        else:
            await first_message.reply(
                "❌ Error\n\nThis Forwarded Post is not from my DB Channel or this Link is taken from DB Channel",
                quote=True,
            )

    while True:
        try:
            second_message = await client.ask(
                text="Forward the Last Message from DB Channel (with Quotes)..\nor Send the DB Channel Post link",
                chat_id=message.from_user.id,
                filters=(filters.forwarded | (filters.text & ~filters.forwarded)),
                timeout=60,
            )
        except Exception:
            return
        s_msg_id = await get_message_id(client, second_message)
        if s_msg_id:
            break
        else:
            await second_message.reply(
                "❌ Error\n\nThis Forwarded Post is not from my DB Channel or this Link is taken from DB Channel",
                quote=True,
            )

    string = f"get-{f_msg_id * abs(client.db_channel.id)}-{s_msg_id * abs(client.db_channel.id)}"
    base64_string = await encode(string)
    link = f"https://t.me/{client.username}?start={base64_string}"
    reply_markup = InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔁 Share URL", url=f"https://telegram.me/share/url?url={link}")]]
    )
    await second_message.reply_text(
        f"<b>Here is your link</b>\n\n{link}", quote=True, reply_markup=reply_markup
    )


@Bot.on_message(filters.private & filters.user(ADMINS) & filters.command('genlink'))
async def link_generator(client: Client, message: Message):
    if client.db_channel is None:
        return await message.reply(_NO_DB_CHANNEL_MSG, reply_markup=_NO_DB_BTN)

    while True:
        try:
            channel_message = await client.ask(
                text="Forward Message from the DB Channel (with Quotes)..\nor Send the DB Channel Post link",
                chat_id=message.from_user.id,
                filters=(filters.forwarded | (filters.text & ~filters.forwarded)),
                timeout=60,
            )
        except Exception:
            return
        msg_id = await get_message_id(client, channel_message)
        if msg_id:
            break
        else:
            await channel_message.reply(
                "❌ Error\n\nthis Forwarded Post is not from my DB Channel or this Link is not taken from DB Channel",
                quote=True,
            )

    base64_string = await encode(f"get-{msg_id * abs(client.db_channel.id)}")
    link = f"https://t.me/{client.username}?start={base64_string}"
    reply_markup = InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔁 Share URL", url=f"https://telegram.me/share/url?url={link}")]]
    )
    await channel_message.reply_text(
        f"<b>Here is your link</b>\n\n{link}", quote=True, reply_markup=reply_markup
    )
