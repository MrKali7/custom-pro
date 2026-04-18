from pymongo import MongoClient
import asyncio
import base64
import logging
import os
import random
import re
import string
import time
from html import escape
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
from pyrogram import Client, filters, __version__
from pyrogram.enums import ParseMode
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, ChatJoinRequest
from pyrogram.errors import FloodWait, UserIsBlocked, InputUserDeactivated

from bot import Bot
from config import *
from helper_func import subscribed, encode, decode, get_messages, get_shortlink, get_verify_status, update_verify_status, get_exp_time, parse_chat_id
from database.database import (
    add_user, del_user, full_userbase, present_user, add_referral,
    has_been_referred, get_referral_days, get_force_sub_channels,
    get_force_sub_message, add_force_join_request, get_verify_time_seconds,
    get_verify_required_count, is_premium_enabled, is_verify_enabled,
    get_verify_shortlink_url, get_verify_shortlink_api, get_verify_tutorial,
    is_auto_delete_enabled, get_auto_delete_seconds, get_notification_seconds,
    is_protect_content_enabled, is_get_again_enabled, is_refer_enabled,
    is_force_sub_enabled, get_custom_caption, get_start_message,
    is_user_banned,
)
from shortzy import Shortzy

client = MongoClient(DB_URI)
db = client[DB_NAME]
phdlust = db["phdlust"]
phdlust_tasks = db["phdlust_tasks"]


# ── Premium helpers ────────────────────────────────────────────────────────

async def add_premium_user(user_id, duration_in_days):
    seconds_to_add = duration_in_days * 86400
    user = phdlust.find_one({"user_id": user_id})
    if user and user.get("is_premium") and user.get("expiry_time") and user["expiry_time"] > time.time():
        expiry_time = user["expiry_time"] + seconds_to_add
    else:
        expiry_time = time.time() + seconds_to_add
    phdlust.update_one(
        {"user_id": user_id},
        {"$set": {"is_premium": True, "expiry_time": expiry_time}},
        upsert=True
    )

async def remove_premium_user(user_id):
    phdlust.update_one(
        {"user_id": user_id},
        {"$set": {"is_premium": False, "expiry_time": None}}
    )

async def get_user_subscription(user_id):
    user = phdlust.find_one({"user_id": user_id})
    if user:
        return user.get("is_premium", False), user.get("expiry_time", None)
    return False, None

async def is_premium_user(user_id):
    is_premium, expiry_time = await get_user_subscription(user_id)
    if is_premium and expiry_time and expiry_time > time.time():
        return True
    return False


# ── Time formatting helper ─────────────────────────────────────────────────

def _seconds_to_human(secs):
    secs = int(secs)
    if secs >= 3600:
        h = secs // 3600
        m = (secs % 3600) // 60
        return f"{h}h {m}m" if m else f"{h}h"
    elif secs >= 60:
        m = secs // 60
        s = secs % 60
        return f"{m}m {s}s" if s else f"{m}m"
    return f"{secs}s"


# ── Auto-delete helpers ────────────────────────────────────────────────────

async def add_delete_task(chat_id, message_id, delete_at):
    phdlust_tasks.insert_one({
        "chat_id": chat_id,
        "message_id": message_id,
        "delete_at": delete_at
    })

async def delete_notification(client, chat_id, notification_id, delay):
    await asyncio.sleep(delay)
    try:
        await client.delete_messages(chat_id=chat_id, message_ids=notification_id)
    except Exception as e:
        print(f"Error deleting notification {notification_id} in chat {chat_id}: {e}")

async def schedule_auto_delete(client, chat_id, message_id, delay):
    delete_at = datetime.now() + timedelta(seconds=int(delay))
    await add_delete_task(chat_id, message_id, delete_at)

    async def delete_message():
        await asyncio.sleep(int(delay))
        try:
            await client.delete_messages(chat_id=chat_id, message_ids=message_id)
            phdlust_tasks.delete_one({"chat_id": chat_id, "message_id": message_id})
            notification_msg = await client.send_message(chat_id, DELETE_INFORM)
            asyncio.create_task(delete_notification(client, chat_id, notification_msg.id, 40))
        except Exception as e:
            print(f"Error deleting message {message_id} in chat {chat_id}: {e}")

    asyncio.create_task(delete_message())

async def delete_notification_after_delay(client, chat_id, message_id, delay):
    await asyncio.sleep(delay)
    try:
        await client.delete_messages(chat_id=chat_id, message_ids=message_id)
    except Exception as e:
        print(f"Error deleting notification {message_id} in chat {chat_id}: {e}")


# ── Main menu markup ───────────────────────────────────────────────────────

def _main_menu_markup(user_id):
    rows = [
        [InlineKeyboardButton("😎 About",       callback_data="about"),
         InlineKeyboardButton("⚡ My Plan",      callback_data="my_plan")],
        [InlineKeyboardButton("🎁 Refer & Earn", callback_data="refer"),
         InlineKeyboardButton("✨ Premium",      callback_data="show_plans")],
    ]
    if user_id in ADMINS:
        rows.append([InlineKeyboardButton("👑 Admin Panel", callback_data="admin_panel"),
                     InlineKeyboardButton("📖 Help",        callback_data="help_menu")])
    rows.append([InlineKeyboardButton("🔒 Close", callback_data="close")])
    return InlineKeyboardMarkup(rows)


# ── /start handler ─────────────────────────────────────────────────────────

@Bot.on_message(filters.command('start') & filters.private & subscribed)
async def start_command(client: Client, message: Message):
    id = message.from_user.id

    if id == BAN:
        return await message.reply("You are the U-BAN!")

    # Ban check (MongoDB)
    if await is_user_banned(id):
        return await message.reply(
            "🚫 <b>You have been banned</b> from using this bot.\n\n"
            "Contact the admin if you think this is a mistake.",
            parse_mode=ParseMode.HTML,
        )

    # Register user — capture whether this is a brand-new user BEFORE adding
    is_new_user = not await present_user(id)
    if is_new_user:
        try:
            await add_user(id)
        except Exception as e:
            print(f"Error adding user: {e}")

    verify_expire = await get_verify_time_seconds()
    required_verify_count = max(await get_verify_required_count(), 1)

    # Refresh verify status, expire if needed
    verify_status = await get_verify_status(id)
    if verify_status['is_verified'] and verify_expire < (time.time() - verify_status['verified_time']):
        await update_verify_status(id, is_verified=False, verify_count=0)
        verify_status = await get_verify_status(id)

    verify_enabled = await is_verify_enabled()
    premium_enabled = await is_premium_enabled()
    premium_status = await is_premium_user(id) if premium_enabled else False

    # Parse payload
    parts = message.text.split()
    payload = parts[1] if len(parts) > 1 else ""

    # ── 1. Referral ────────────────────────────────────────────────────────
    if payload.startswith("ref_"):
        try:
            referrer_id = int(payload[4:])
            refer_on = await is_refer_enabled()
            # Only reward for brand-new users who have never started the bot
            # and have never been referred before — no self-referral ever
            if referrer_id != id and refer_on and is_new_user:
                already_referred = await has_been_referred(id)
                if not already_referred:
                    referral_days = await get_referral_days()
                    await add_referral(referrer_id, id)
                    await add_premium_user(referrer_id, referral_days)
                    # Build notification showing new expiry (extended, not reset)
                    try:
                        referrer_sub = phdlust.find_one({"user_id": referrer_id})
                        new_expiry = referrer_sub.get("expiry_time") if referrer_sub else None
                        if new_expiry:
                            exp_str = datetime.fromtimestamp(new_expiry).strftime("%d %b %Y, %H:%M")
                            extra = f"\n⏳ <b>New expiry:</b> <code>{exp_str}</code>"
                        else:
                            extra = ""
                        await client.send_message(
                            referrer_id,
                            f"🎉 <b>Referral Reward!</b>\n\n"
                            f"A new user joined via your referral link.\n"
                            f"✅ <b>{referral_days} Premium day(s)</b> have been added to your account.{extra}\n\n"
                            f"<i>Your existing premium was extended — not reset.</i>",
                            parse_mode=ParseMode.HTML
                        )
                    except Exception:
                        pass
        except Exception:
            pass
        # After referral processing, show main menu
        payload = ""

    # ── 2. Verify token ────────────────────────────────────────────────────
    if payload.startswith("verify_"):
        token = payload[7:]
        if verify_status['verify_token'] != token:
            return await message.reply(
                "<b>Your token is invalid or expired. Click /start to get a new one.</b>",
                parse_mode=ParseMode.HTML
            )
        verify_count = int(verify_status.get('verify_count', 0) or 0) + 1
        if verify_count >= required_verify_count:
            await update_verify_status(id, is_verified=True, verified_time=time.time(), verify_count=verify_count)
            return await message.reply(
                f"<b>✅ Token verified! Valid for {get_exp_time(verify_expire)}.</b>",
                parse_mode=ParseMode.HTML
            )
        next_token = ''.join(random.choices(string.ascii_letters + string.digits, k=10))
        await update_verify_status(id, verify_token=next_token, is_verified=False, verified_time=0, verify_count=verify_count)
        shortlink_url = await get_verify_shortlink_url()
        shortlink_api = await get_verify_shortlink_api()
        tutorial_url = await get_verify_tutorial()
        try:
            link = await get_shortlink(
                shortlink_url, shortlink_api,
                f'https://telegram.dog/{client.username}?start=verify_{next_token}'
            )
        except Exception as e:
            return await message.reply(
                "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
                "   ⚠️ <b>Shortner Error</b>\n"
                "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
                "The shortlink service is currently unavailable.\n\n"
                f"<b>Error:</b> <code>{escape(str(e))}</code>\n\n"
                "<i>Please contact the admin or try again later.</i>",
                parse_mode=ParseMode.HTML,
            )
        return await message.reply(
            f"<b>✅ Verification {verify_count}/{required_verify_count} completed.\n\n"
            f"Complete {required_verify_count - verify_count} more verification to access files.</b>",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚡ Verify Next ⚡", url=link)],
                [InlineKeyboardButton("💡 How To Verify 💡", url=tutorial_url)],
            ]),
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True
        )

    # ── 3. File payload ────────────────────────────────────────────────────
    if payload:
        # Guard: DB channel must be configured to serve files
        if client.db_channel is None:
            return await message.reply(
                "⚠️ <b>The bot is not fully configured yet.</b>\n\n"
                "The file database channel has not been set. "
                "Please contact the admin.",
                parse_mode=ParseMode.HTML,
            )
        if (verify_enabled or premium_enabled) and not (verify_status['is_verified'] or premium_status):
            # Show verify/premium gate ONLY when user is trying to access a file
            if verify_enabled:
                token = ''.join(random.choices(string.ascii_letters + string.digits, k=10))
                verify_count = int(verify_status.get('verify_count', 0) or 0)
                await update_verify_status(id, verify_token=token, link="", verify_count=verify_count)
                shortlink_url = await get_verify_shortlink_url()
                shortlink_api = await get_verify_shortlink_api()
                tutorial_url = await get_verify_tutorial()
                protect_content = await is_protect_content_enabled()
                try:
                    link = await get_shortlink(
                        shortlink_url, shortlink_api,
                        f'https://telegram.dog/{client.username}?start=verify_{token}'
                    )
                except Exception as e:
                    return await message.reply(
                        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
                        "   ⚠️ <b>Shortner Error</b>\n"
                        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
                        "The shortlink service is currently unavailable.\n\n"
                        f"<b>Error:</b> <code>{escape(str(e))}</code>\n\n"
                        "<i>Please contact the admin or try again later.</i>",
                        reply_markup=InlineKeyboardMarkup([
                            [InlineKeyboardButton("💳 Get Premium", callback_data="upi_info")],
                        ]),
                        protect_content=protect_content,
                        parse_mode=ParseMode.HTML,
                    )
                return await message.reply(
                    f"<b>Your Ads token is expired. Refresh your token and try again.\n\n"
                    f"Token Timeout: {get_exp_time(verify_expire)}\n"
                    f"Verification: {verify_count}/{required_verify_count}\n\n"
                    f"Pass ads to use the bot, or get a premium subscription.</b>",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⚡ Verify ⚡", url=link)],
                        [InlineKeyboardButton("💡 How To Verify 💡", url=tutorial_url)],
                        [InlineKeyboardButton("💳 Get Premium 💳", callback_data="upi_info")],
                    ]),
                    protect_content=protect_content,
                    quote=True,
                    parse_mode=ParseMode.HTML
                )
            elif premium_enabled:
                return await message.reply(
                    "<b>You need a premium subscription to access files.</b>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("✨ View Plans", callback_data="show_plans")]
                    ])
                )

        # Verified or premium → decode and serve the file
        try:
            _string = await decode(payload)
            argument = _string.split("-")
            ids = []
            if len(argument) == 3:
                start = int(int(argument[1]) / abs(client.db_channel.id))
                end = int(int(argument[2]) / abs(client.db_channel.id))
                ids = range(start, end + 1) if start <= end else []
            elif len(argument) == 2:
                ids = [int(int(argument[1]) / abs(client.db_channel.id))]
        except Exception:
            return await message.reply("Invalid or expired link.")

        temp_msg = await message.reply("Please wait...")
        try:
            messages = await get_messages(client, ids)
        except Exception:
            await temp_msg.delete()
            return await message.reply_text("Something went wrong. Please try again.")
        await temp_msg.delete()

        sent_list = []
        auto_delete_enabled = await is_auto_delete_enabled()
        delete_after        = await get_auto_delete_seconds()
        notification_time   = await get_notification_seconds()
        protect_content     = await is_protect_content_enabled()
        custom_cap          = await get_custom_caption()
        for msg in messages:
            if bool(custom_cap) and bool(msg.document):
                caption = custom_cap.format(
                    previouscaption="" if not msg.caption else msg.caption.html,
                    filename=msg.document.file_name
                )
            else:
                caption = "" if not msg.caption else msg.caption.html

            reply_markup = msg.reply_markup if DISABLE_CHANNEL_BUTTON else None
            try:
                sent = await msg.copy(
                    chat_id=message.from_user.id,
                    caption=caption,
                    reply_markup=reply_markup,
                    protect_content=protect_content
                )
                sent_list.append(sent)
                if auto_delete_enabled:
                    asyncio.create_task(schedule_auto_delete(client, sent.chat.id, sent.id, delay=delete_after))
                await asyncio.sleep(0.2)
            except FloodWait as e:
                await asyncio.sleep(e.x)
                sent = await msg.copy(
                    chat_id=message.from_user.id,
                    caption=caption,
                    reply_markup=reply_markup,
                    protect_content=protect_content
                )
                sent_list.append(sent)

        if await is_get_again_enabled():
            await message.reply(
                GET_INFORM,
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("GET FILE AGAIN", url=f"https://t.me/{client.username}?start={payload}")
                ]])
            )
        if auto_delete_enabled:
            notif_text = f"⚠️ File will be deleted after <b>{_seconds_to_human(delete_after)}</b>."
            notif = await message.reply(notif_text, parse_mode=ParseMode.HTML)
            asyncio.create_task(delete_notification_after_delay(client, notif.chat.id, notif.id, delay=notification_time))
        return

    # ── 4. Plain /start → show main menu to ALL subscribed users ──────────
    start_msg = await get_start_message()
    await message.reply_text(
        text=start_msg.format(
            first=message.from_user.first_name,
            last=message.from_user.last_name or "",
            username=None if not message.from_user.username else '@' + message.from_user.username,
            mention=message.from_user.mention,
            id=message.from_user.id
        ),
        reply_markup=_main_menu_markup(id),
        disable_web_page_preview=True,
        quote=True
    )


# ──────────────────────────────────────────────────────────────────────────

WAIT_MSG = "<b>Processing ...</b>"
REPLY_ERROR = "<code>Use this command as a reply to any telegram message without any spaces.</code>"


async def _get_channel_join_url(client: Client, channel_id, request_join=False):
    channel_id = parse_chat_id(channel_id)
    chat = await client.get_chat(channel_id)
    if getattr(chat, "username", None):
        return f"https://t.me/{chat.username}"
    if request_join:
        invite = await client.create_chat_invite_link(chat_id=channel_id, creates_join_request=True)
        return invite.invite_link
    link = getattr(chat, "invite_link", None)
    if not link:
        link = await client.export_chat_invite_link(channel_id)
    return link


async def _force_sub_buttons(client: Client, payload=""):
    rows = []
    button_row = []
    custom_channels = await get_force_sub_channels('custom')
    request_channels = await get_force_sub_channels('request')
    for channel in custom_channels:
        try:
            url = channel.get('invite_link') or await _get_channel_join_url(client, channel.get('id'), request_join=False)
        except Exception:
            continue
        button_row.append(InlineKeyboardButton(text="Join Channel", url=url))
        if len(button_row) == 2:
            rows.append(button_row)
            button_row = []
    for channel in request_channels:
        try:
            url = channel.get('invite_link') or await _get_channel_join_url(client, channel.get('id'), request_join=True)
        except Exception:
            continue
        button_row.append(InlineKeyboardButton(text="Request to Join", url=url))
        if len(button_row) == 2:
            rows.append(button_row)
            button_row = []
    if button_row:
        rows.append(button_row)
    retry_url = f"https://t.me/{client.username}?start={payload}" if payload else f"https://t.me/{client.username}?start"
    rows.append([InlineKeyboardButton(text='Try Again', url=retry_url)])
    return InlineKeyboardMarkup(rows)


@Bot.on_message(filters.command('start') & filters.private)
async def not_joined(client: Client, message: Message):
    payload = message.command[1] if len(message.command) > 1 else ""
    force_message = await get_force_sub_message()
    buttons = await _force_sub_buttons(client, payload)
    try:
        text = force_message.format(
            first=message.from_user.first_name,
            last=message.from_user.last_name,
            username=None if not message.from_user.username else '@' + message.from_user.username,
            mention=message.from_user.mention,
            id=message.from_user.id
        )
    except Exception:
        text = force_message
    try:
        await message.reply(
            text=text,
            reply_markup=buttons,
            quote=True,
            disable_web_page_preview=True
        )
    except Exception:
        await message.reply(
            text=escape(text),
            reply_markup=buttons,
            quote=True,
            disable_web_page_preview=True
        )


@Bot.on_chat_join_request()
async def save_force_join_request(client: Client, request: ChatJoinRequest):
    request_channels = await get_force_sub_channels('request')
    request_channel_ids = {str(channel.get('id')) for channel in request_channels}
    if str(request.chat.id) in request_channel_ids:
        await add_force_join_request(request.chat.id, request.from_user.id)


@Bot.on_message(filters.command('users') & filters.private & filters.user(ADMINS))
async def get_users(client: Bot, message: Message):
    msg = await client.send_message(chat_id=message.chat.id, text=WAIT_MSG)
    users = await full_userbase()
    await msg.edit(f"{len(users)} users are using this bot")


@Bot.on_message(filters.private & filters.command('broadcast') & filters.user(ADMINS))
async def send_text(client: Bot, message: Message):
    if not message.reply_to_message:
        msg = await message.reply(REPLY_ERROR)
        await asyncio.sleep(8)
        await msg.delete()
        return

    query = await full_userbase()
    broadcast_msg = message.reply_to_message
    total = successful = blocked = deleted = unsuccessful = 0

    pls_wait = await message.reply("<i>Broadcasting Message.. This will Take Some Time</i>")
    for chat_id in query:
        try:
            await broadcast_msg.copy(chat_id)
            successful += 1
        except FloodWait as e:
            await asyncio.sleep(e.x)
            await broadcast_msg.copy(chat_id)
            successful += 1
        except UserIsBlocked:
            await del_user(chat_id)
            blocked += 1
        except InputUserDeactivated:
            await del_user(chat_id)
            deleted += 1
        except Exception:
            unsuccessful += 1
        total += 1

    await pls_wait.edit(
        f"<b><u>Broadcast Completed</u>\n\n"
        f"Total Users: <code>{total}</code>\n"
        f"Successful: <code>{successful}</code>\n"
        f"Blocked Users: <code>{blocked}</code>\n"
        f"Deleted Accounts: <code>{deleted}</code>\n"
        f"Unsuccessful: <code>{unsuccessful}</code></b>",
        parse_mode=ParseMode.HTML
    )
