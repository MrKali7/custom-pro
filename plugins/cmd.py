from bot import Bot
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from config import ADMINS, OWNER
from plugins.start import get_user_subscription, phdlust
from database.database import (
    get_referral_count, get_referral_days, full_userbase, del_user,
    get_premium_text, get_premium_qr, is_premium_enabled,
    ban_user, unban_user, is_user_banned,
)
from pyrogram.errors import FloodWait, UserIsBlocked, InputUserDeactivated
from html import escape
import asyncio
import time


# ── User commands ─────────────────────────────────────────────────────────

@Bot.on_message(filters.command("help") & filters.private)
async def help_command(bot: Bot, message: Message):
    is_admin = message.from_user.id in ADMINS
    text = (
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "      📖 <b>Help & Commands</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        "━━━ 👤 <b>User Commands</b> ━━━\n"
        "▸ /start — Open main menu\n"
        "▸ /myplan — Check premium status\n"
        "▸ /refer — Get your referral link\n"
        "▸ /plans — View premium plans\n"
    )
    if is_admin:
        text += (
            "\n━━━ 👑 <b>Admin Commands</b> ━━━\n"
            "▸ /genlink — Link for a single post\n"
            "   <i>↳ Forward post or send its link</i>\n\n"
            "▸ /batch — Link for a range of posts\n"
            "   <i>↳ Forward first post, then last post</i>\n\n"
            "▸ /broadcast — Send message to all users\n"
            "   <i>↳ Reply to a message with this command</i>\n\n"
            "▸ /users — Total registered user count\n"
            "▸ /getpremiumusers — List premium users\n"
            "▸ /ban &lt;user_id&gt; — Ban a user\n"
            "▸ /unban &lt;user_id&gt; — Unban a user\n"
            "▸ /profile &lt;user_id&gt; — View user profile\n"
        )
    await message.reply(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]]
        ),
    )


@Bot.on_message(filters.command("myplan") & filters.private)
async def myplan_cmd(bot: Bot, message: Message):
    user_id = message.from_user.id
    is_premium, expiry_time = await get_user_subscription(user_id)
    now = time.time()
    header = (
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "      ✨ <b>My Plan</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
    )
    if is_premium and expiry_time and expiry_time > now:
        left = int(expiry_time - now)
        d, h, m = left // 86400, (left % 86400) // 3600, (left % 3600) // 60
        text = (
            header +
            "▸ Status: <b>✅ Premium Active</b>\n"
            f"▸ Time Left: <b>{d}d {h}h {m}m</b>"
        )
        buttons = [
            [InlineKeyboardButton("✨ Upgrade Plan", callback_data="show_plans")],
            [InlineKeyboardButton("📞 Support", url=f"https://t.me/{OWNER}")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")],
        ]
    elif is_premium:
        text = (
            header +
            "▸ Status: <b>⚠️ Premium Expired</b>\n\n"
            "<i>Renew your plan to continue enjoying premium benefits.</i>"
        )
        buttons = [
            [InlineKeyboardButton("🔄 Renew Plan", callback_data="show_plans")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")],
        ]
    else:
        text = (
            header +
            "▸ Status: <b>❌ No Active Plan</b>\n\n"
            "<i>Upgrade to premium to unlock all features.</i>"
        )
        buttons = [
            [InlineKeyboardButton("✨ View Plans", callback_data="show_plans")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")],
        ]
    await message.reply(text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode=ParseMode.HTML)


@Bot.on_message(filters.command("refer") & filters.private)
async def refer_cmd(bot: Bot, message: Message):
    user_id = message.from_user.id
    ref_link = f"https://t.me/{bot.username}?start=ref_{user_id}"
    count = await get_referral_count(user_id)
    days = await get_referral_days()
    text = (
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "   🎁 <b>Refer & Earn</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"🏆 Earn <b>{days} Premium day(s)</b> for every referral!\n\n"
        f"🔗 <b>Your Referral Link:</b>\n<code>{ref_link}</code>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Total Referrals: <b>{count}</b>\n\n"
        f"<i>ℹ️ No self-referral • Each user counted once</i>"
    )
    await message.reply(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⚡ My Plan", callback_data="my_plan")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")],
        ]),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


@Bot.on_message(filters.command("plans") & filters.private)
async def plans_cmd(bot: Bot, message: Message):
    if not await is_premium_enabled():
        return await message.reply("⚠️ <b>Premium plans are currently unavailable.</b>", parse_mode=ParseMode.HTML)
    premium_text = await get_premium_text()
    qr = await get_premium_qr()
    buttons = [
        [InlineKeyboardButton("💳 Contact Owner", url=f"https://t.me/{OWNER}")],
        [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")],
    ]
    if qr:
        buttons.insert(0, [InlineKeyboardButton("📷 Payment QR", url=qr)])
    await message.reply(
        premium_text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


@Bot.on_message(filters.command("upi") & filters.private)
async def upi_cmd(bot: Bot, message: Message):
    if not await is_premium_enabled():
        return await message.reply("⚠️ <b>Premium plans are currently unavailable.</b>", parse_mode=ParseMode.HTML)
    premium_text = await get_premium_text()
    qr = await get_premium_qr()
    buttons = [
        [InlineKeyboardButton("💳 Contact Owner", url=f"https://t.me/{OWNER}")],
        [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")],
    ]
    if qr:
        buttons.insert(0, [InlineKeyboardButton("📷 Payment QR", url=qr)])
    await message.reply(
        premium_text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


# ── Admin commands ─────────────────────────────────────────────────────────

@Bot.on_message(filters.private & filters.command("getpremiumusers") & filters.user(ADMINS))
async def get_premium_users_cmd(bot: Bot, message: Message):
    try:
        now = time.time()
        premium_users = list(phdlust.find({"is_premium": True, "expiry_time": {"$gt": now}}))
        if not premium_users:
            return await message.reply("No active premium users found.")
        lines = [
            f"  ▸ <code>{u.get('user_id')}</code> — <b>{max(int((u.get('expiry_time', 0) - now) / 86400), 0)}d</b> left"
            for u in premium_users
        ]
        await message.reply(
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "   👑 <b>Premium Users</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            + "\n".join(lines),
            parse_mode=ParseMode.HTML,
        )
    except Exception as e:
        await message.reply(f"Error: {e}")


@Bot.on_message(filters.private & filters.command("users") & filters.user(ADMINS))
async def get_users_cmd(bot: Bot, message: Message):
    msg = await message.reply("<i>Fetching...</i>", parse_mode=ParseMode.HTML)
    users = await full_userbase()
    await msg.edit(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "      👥 <b>User Stats</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ Total Users: <b>{len(users)}</b>",
        parse_mode=ParseMode.HTML,
    )


@Bot.on_message(filters.private & filters.command("broadcast") & filters.user(ADMINS))
async def broadcast_cmd(bot: Bot, message: Message):
    if not message.reply_to_message:
        return await message.reply("Reply to a message to broadcast it.")
    query = await full_userbase()
    broadcast_msg = message.reply_to_message
    total = successful = blocked = deleted = unsuccessful = 0
    pls_wait = await message.reply("<i>Broadcasting...</i>", parse_mode=ParseMode.HTML)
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
        f"<b>Broadcast Complete</b>\n\n"
        f"Total: {total}\nSuccessful: {successful}\n"
        f"Blocked: {blocked}\nDeleted: {deleted}\nFailed: {unsuccessful}",
        parse_mode=ParseMode.HTML,
    )


@Bot.on_message(filters.private & filters.command("ban") & filters.user(ADMINS))
async def ban_cmd(bot: Bot, message: Message):
    args = message.text.split()
    if len(args) < 2:
        return await message.reply(
            "Usage: <code>/ban &lt;user_id&gt;</code>", parse_mode=ParseMode.HTML
        )
    try:
        target_id = int(args[1])
    except ValueError:
        return await message.reply("❌ Invalid user ID. Must be a number.")
    if target_id in ADMINS:
        return await message.reply("❌ You cannot ban an admin.")
    await ban_user(target_id)
    await message.reply(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "      🚫 <b>User Banned</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ User ID: <code>{target_id}</code>\n"
        f"▸ Status: <b>Banned</b>\n\n"
        f"<i>User can no longer use this bot.</i>",
        parse_mode=ParseMode.HTML,
    )


@Bot.on_message(filters.private & filters.command("unban") & filters.user(ADMINS))
async def unban_cmd(bot: Bot, message: Message):
    args = message.text.split()
    if len(args) < 2:
        return await message.reply(
            "Usage: <code>/unban &lt;user_id&gt;</code>", parse_mode=ParseMode.HTML
        )
    try:
        target_id = int(args[1])
    except ValueError:
        return await message.reply("❌ Invalid user ID. Must be a number.")
    await unban_user(target_id)
    await message.reply(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "   ✅ <b>User Unbanned</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ User ID: <code>{target_id}</code>\n"
        f"▸ Status: <b>Unbanned</b>\n\n"
        f"<i>User can now use the bot again.</i>",
        parse_mode=ParseMode.HTML,
    )


@Bot.on_message(filters.private & filters.command("profile") & filters.user(ADMINS))
async def profile_cmd(bot: Bot, message: Message):
    args = message.text.split()
    if len(args) < 2:
        return await message.reply(
            "Usage: <code>/profile &lt;user_id&gt;</code>", parse_mode=ParseMode.HTML
        )
    try:
        target_id = int(args[1])
    except ValueError:
        return await message.reply("❌ Invalid user ID. Must be a number.")

    now = time.time()
    # Premium info
    is_prem, expiry = await get_user_subscription(target_id)
    if is_prem and expiry and expiry > now:
        left = int(expiry - now)
        d, h, m = left // 86400, (left % 86400) // 3600, (left % 3600) // 60
        prem_line = f"✅ Active (<b>{d}d {h}h {m}m</b> left)"
    elif is_prem:
        prem_line = "⚠️ Expired"
    else:
        prem_line = "❌ None"

    # Referral count
    from database.database import get_referral_count as _grc, has_been_referred as _hbr
    ref_count = await _grc(target_id)
    was_referred = await _hbr(target_id)

    # Ban status
    banned = await is_user_banned(target_id)
    ban_line = "🚫 Banned" if banned else "✅ Active"

    # Try to fetch Telegram profile
    tg_info = ""
    try:
        tg_user = await bot.get_users(target_id)
        name = escape(tg_user.first_name or "")
        if tg_user.last_name:
            name += f" {escape(tg_user.last_name)}"
        username = f"@{tg_user.username}" if tg_user.username else "—"
        tg_info = (
            f"▸ Name: <b>{name}</b>\n"
            f"▸ Username: <b>{username}</b>\n"
        )
    except Exception:
        tg_info = "▸ Telegram profile: <i>not accessible</i>\n"

    await message.reply(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "   🪪 <b>User Profile</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"{tg_info}"
        f"▸ User ID: <code>{target_id}</code>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"▸ Premium: {prem_line}\n"
        f"▸ Account: {ban_line}\n"
        f"▸ Referrals Made: <b>{ref_count}</b>\n"
        f"▸ Was Referred: <b>{'Yes' if was_referred else 'No'}</b>",
        parse_mode=ParseMode.HTML,
    )
