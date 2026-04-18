import asyncio
from pyrogram import filters, Client
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.errors import FloodWait
from bot import Bot
from config import ADMINS, DISABLE_CHANNEL_BUTTON
from helper_func import encode


# ── Dynamic DB-channel filter (resolved at call time, not at import) ──────────
async def _is_db_channel(_, client, message):
    return (
        client.db_channel is not None
        and message.chat is not None
        and message.chat.id == client.db_channel.id
    )

db_channel_filter = filters.create(_is_db_channel)

_NO_DB_CHANNEL_MSG = (
    "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
    "   ⚠️ <b>DB Channel Not Set</b>\n"
    "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
    "No database channel is configured.\n\n"
    "▸ Go to <b>Admin Panel → 📦 DB Channel</b> and set one before storing files."
)


@Bot.on_message(
    filters.private & filters.user(ADMINS)
    & ~filters.command([
        'start', 'users', 'broadcast', 'batch', 'genlink',
        'upi', 'myplan', 'plans', 'stats', 'removepr', 'addpr',
        'ban', 'unban', 'profile',
    ])
)
async def channel_post(client: Client, message: Message):
    if client.db_channel is None:
        return await message.reply(
            _NO_DB_CHANNEL_MSG,
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("📦 Set DB Channel", callback_data="adm_db_channel")]]
            ),
        )
    reply_text = await message.reply_text("Please Wait...!", quote=True)
    try:
        post_message = await message.copy(chat_id=client.db_channel.id, disable_notification=True)
    except FloodWait as e:
        await asyncio.sleep(e.x)
        post_message = await message.copy(chat_id=client.db_channel.id, disable_notification=True)
    except Exception as e:
        print(e)
        await reply_text.edit_text("Something went Wrong..!")
        return
    converted_id = post_message.id * abs(client.db_channel.id)
    string = f"get-{converted_id}"
    base64_string = await encode(string)
    link = f"https://t.me/{client.username}?start={base64_string}"

    reply_markup = InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔁 Share URL", url=f"https://telegram.me/share/url?url={link}")]]
    )
    await reply_text.edit(
        f"<b>Here is your link</b>\n\n{link}",
        reply_markup=reply_markup,
        disable_web_page_preview=True,
    )
    if not DISABLE_CHANNEL_BUTTON:
        await post_message.edit_reply_markup(reply_markup)


@Bot.on_message(filters.channel & filters.incoming & db_channel_filter)
async def new_post(client: Client, message: Message):
    if DISABLE_CHANNEL_BUTTON or client.db_channel is None:
        return
    converted_id = message.id * abs(client.db_channel.id)
    string = f"get-{converted_id}"
    base64_string = await encode(string)
    link = f"https://t.me/{client.username}?start={base64_string}"
    reply_markup = InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔁 Share URL", url=f"https://telegram.me/share/url?url={link}")]]
    )
    try:
        await message.edit_reply_markup(reply_markup)
    except Exception as e:
        print(e)
