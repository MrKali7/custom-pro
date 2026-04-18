from pyrogram import __version__, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from pyrogram.enums import ParseMode
from pyrogram.errors import FloodWait, UserIsBlocked, InputUserDeactivated
from bot import Bot
from config import OWNER, CHANNEL, SUPPORT_GROUP, START_MSG, ADMINS
from plugins.start import (
    get_user_subscription, add_premium_user, remove_premium_user, phdlust
)
from database.database import (
    get_referral_count, get_referral_days, set_referral_days,
    full_userbase, del_user,
    get_force_sub_channels, add_force_sub_channel, remove_force_sub_channel,
    get_force_sub_message, set_force_sub_message,
    is_force_sub_enabled, toggle_force_sub_enabled,
    get_premium_text, get_premium_qr, set_premium_plan,
    is_premium_enabled, toggle_premium_enabled,
    get_shortners_list, save_shortners_list, add_shortner, update_shortner,
    delete_shortner, toggle_shortner_enabled,
    get_verify_mode, toggle_verify_mode,
    is_verify_enabled, toggle_verify_enabled,
    is_auto_delete_enabled, toggle_auto_delete_enabled,
    get_auto_delete_seconds, set_auto_delete_seconds,
    get_notification_seconds, set_notification_seconds,
    is_protect_content_enabled, toggle_protect_content_enabled,
    is_get_again_enabled, toggle_get_again_enabled,
    is_refer_enabled, toggle_refer_enabled,
    get_custom_caption, set_custom_caption,
    get_start_message, set_start_message,
    get_db_channel_id, set_db_channel_id, reset_db_channel_id,
)
from helper_func import parse_chat_id
import asyncio
import time
from html import escape

# ── Reusable buttons ────────────────────────────────────────────────────────

BACK         = InlineKeyboardButton("⬅️ Back",           callback_data="main_menu")
ADMIN_BACK   = InlineKeyboardButton("⬅️ Admin Panel",    callback_data="admin_panel")
MORE_BACK    = InlineKeyboardButton("⬅️ More Settings",  callback_data="adm_more")
AUTODEL_BACK = InlineKeyboardButton("⬅️ Auto Delete",    callback_data="adm_autodel_menu")
REFER_BACK   = InlineKeyboardButton("⬅️ Refer & Earn",   callback_data="adm_refer_menu")
PREM_BACK    = InlineKeyboardButton("⬅️ Premium Plan",   callback_data="adm_premium")
TOKEN_BACK   = InlineKeyboardButton("⬅️ Token Verify",   callback_data="adm_token")
FS_BACK      = InlineKeyboardButton("⬅️ Force Subscribe",callback_data="adm_force_sub")
DB_CH_BACK   = InlineKeyboardButton("⬅️ DB Channel",     callback_data="adm_db_channel")


# ══════════════════════════════════════════════════════════════════════════════
# Markup builders
# ══════════════════════════════════════════════════════════════════════════════

def main_menu_markup(user_id=None):
    rows = [
        [InlineKeyboardButton("😎 About",       callback_data="about"),
         InlineKeyboardButton("⚡ My Plan",      callback_data="my_plan")],
        [InlineKeyboardButton("🎁 Refer & Earn", callback_data="refer"),
         InlineKeyboardButton("✨ Premium",      callback_data="show_plans")],
    ]
    if user_id and user_id in ADMINS:
        rows.append([InlineKeyboardButton("👑 Admin Panel", callback_data="admin_panel"),
                     InlineKeyboardButton("📖 Help",        callback_data="help_menu")])
    rows.append([InlineKeyboardButton("🔒 Close", callback_data="close")])
    return InlineKeyboardMarkup(rows)


# ── Admin panel ───────────────────────────────────────────────────────────────

def admin_panel_markup():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👑 Premium Plan",    callback_data="adm_premium")],
        [InlineKeyboardButton("🔗 Token Verify",    callback_data="adm_token")],
        [InlineKeyboardButton("🔐 Force Subscribe", callback_data="adm_force_sub")],
        [InlineKeyboardButton("📦 DB Channel",      callback_data="adm_db_channel")],
        [InlineKeyboardButton("👥 Total Users",     callback_data="adm_users")],
        [InlineKeyboardButton("📢 Broadcast",       callback_data="adm_broadcast")],
        [InlineKeyboardButton("⚙️ More Settings",   callback_data="adm_more")],
        [BACK],
    ])


def db_channel_markup(is_overridden: bool):
    rows = [
        [InlineKeyboardButton("✏️ Change Channel", callback_data="adm_change_db_channel")],
    ]
    if is_overridden:
        rows.append([InlineKeyboardButton("↩️ Reset to Default", callback_data="adm_reset_db_channel")])
    rows.append([ADMIN_BACK])
    return InlineKeyboardMarkup(rows)


# ── More Settings ─────────────────────────────────────────────────────────────

def more_settings_markup(pc_on):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🗑 Auto Delete",                          callback_data="adm_autodel_menu")],
        [InlineKeyboardButton("🎁 Refer & Earn",                         callback_data="adm_refer_menu")],
        [InlineKeyboardButton(f"{'✅' if pc_on else '❌'} Protect Content", callback_data="adm_toggle_protect")],
        [InlineKeyboardButton("📝 Bot Messages",                         callback_data="adm_bot_messages")],
        [ADMIN_BACK],
    ])


def autodel_menu_markup(ad_on, ga_on, del_secs, notif_secs):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{'✅ On' if ad_on else '❌ Off'} Auto Delete", callback_data="adm_toggle_autodel")],
        [InlineKeyboardButton(f"⏱ Delete Time: {del_secs}s",    callback_data="adm_set_delete_time"),
         InlineKeyboardButton(f"🔔 Notif Time: {notif_secs}s",  callback_data="adm_set_notif_time")],
        [InlineKeyboardButton(f"{'✅ On' if ga_on else '❌ Off'} Get Again",   callback_data="adm_toggle_get_again")],
        [MORE_BACK],
    ])


def refer_menu_markup(ref_on, ref_days):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{'✅ On' if ref_on else '❌ Off'} Refer & Earn", callback_data="adm_toggle_refer")],
        [InlineKeyboardButton(f"📅 Days Per Refer: {ref_days}",                  callback_data="adm_setreferdays")],
        [MORE_BACK],
    ])


def bot_messages_markup():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🖊 Start Message",     callback_data="adm_set_start_msg")],
        [InlineKeyboardButton("📎 Custom Caption",    callback_data="adm_set_caption")],
        [MORE_BACK],
    ])


# ── Premium Plan ──────────────────────────────────────────────────────────────

def premium_menu_markup(enabled):
    icon = "✅" if enabled else "❌"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Plan Text & QR",     callback_data="adm_premium_text")],
        [InlineKeyboardButton("➕ Add User",            callback_data="adm_addpr"),
         InlineKeyboardButton("➖ Remove User",         callback_data="adm_removepr")],
        [InlineKeyboardButton("📋 Premium User List",  callback_data="adm_premium_list")],
        [InlineKeyboardButton(f"{icon} Premium {'On' if enabled else 'Off'}", callback_data="adm_toggle_premium")],
        [ADMIN_BACK],
    ])


# ── Token Verification ────────────────────────────────────────────────────────

def token_menu_markup(verify_on, shortners, mode):
    v_icon      = "✅" if verify_on else "❌"
    mode_label  = "🔀 Parallel" if mode == 'parallel' else "➡️ Series"
    rows = []
    # Pair shortners into rows of 2
    pairs = [shortners[i:i+2] for i in range(0, len(shortners), 2)]
    for pair in pairs:
        row = []
        for s in pair:
            idx = s['_idx']
            dot = "🟢" if s.get('enabled', True) else "🔴"
            label = (s.get('url') or f"Shortner {idx+1}")[:15]
            row.append(InlineKeyboardButton(f"{dot} {label}", callback_data=f"adm_sn_{idx}"))
        rows.append(row)
    rows.append([InlineKeyboardButton("➕ Add Shortner", callback_data="adm_sn_add")])
    rows.append([InlineKeyboardButton(f"Mode: {mode_label}", callback_data="adm_toggle_verify_mode")])
    rows.append([InlineKeyboardButton(f"{v_icon} Verify {'On' if verify_on else 'Off'}", callback_data="adm_toggle_verify")])
    rows.append([ADMIN_BACK])
    return InlineKeyboardMarkup(rows)


def shortner_detail_markup(idx, enabled, hours):
    icon = "✅" if enabled else "❌"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔗 Set URL & API",              callback_data=f"adm_sn_{idx}_url")],
        [InlineKeyboardButton("🎬 Tutorial Link",              callback_data=f"adm_sn_{idx}_tut")],
        [InlineKeyboardButton(f"⏱ Verify Time: {hours}h",     callback_data=f"adm_sn_{idx}_time")],
        [InlineKeyboardButton(f"{icon} {'On' if enabled else 'Off'}", callback_data=f"adm_sn_{idx}_toggle")],
        [InlineKeyboardButton("🗑 Delete Shortner",            callback_data=f"adm_sn_{idx}_del")],
        [TOKEN_BACK],
    ])


# ── Force Subscribe ───────────────────────────────────────────────────────────

def force_sub_menu_markup(fs_on):
    icon = "✅" if fs_on else "❌"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{icon} Force Sub {'On' if fs_on else 'Off'}", callback_data="adm_toggle_force_sub")],
        [InlineKeyboardButton("📌 Custom Channels",  callback_data="adm_fs_custom"),
         InlineKeyboardButton("📝 Request Channels", callback_data="adm_fs_request")],
        [InlineKeyboardButton("💬 Set Force Message", callback_data="adm_fs_msg")],
        [ADMIN_BACK],
    ])


def force_sub_list_markup(kind, channels):
    rows = [[InlineKeyboardButton("➕ Add Channel", callback_data=f"adm_fs_add_{kind}")]]
    for ch in channels:
        title = ch.get("title") or ch.get("id")
        rows.append([InlineKeyboardButton(f"🗑 {title}", callback_data=f"adm_fs_rm_{kind}_{ch.get('id')}")])
    rows.append([InlineKeyboardButton("⬅️ Force Subscribe", callback_data="adm_force_sub")])
    return InlineKeyboardMarkup(rows)


# ══════════════════════════════════════════════════════════════════════════════
# Async show-page helpers
# ══════════════════════════════════════════════════════════════════════════════

async def _show_admin_panel(query):
    await query.message.edit_text(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "     👑 <b>Admin Panel</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        "Select a category to manage:",
        reply_markup=admin_panel_markup(),
        parse_mode=ParseMode.HTML,
    )


async def _show_more_settings(query):
    pc_on = await is_protect_content_enabled()
    await query.message.edit_text(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "     ⚙️ <b>More Settings</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        "Select a section to configure:",
        reply_markup=more_settings_markup(pc_on),
        parse_mode=ParseMode.HTML,
    )


async def _show_autodel_menu(query):
    ad_on    = await is_auto_delete_enabled()
    ga_on    = await is_get_again_enabled()
    del_secs = await get_auto_delete_seconds()
    not_secs = await get_notification_seconds()
    await query.message.edit_text(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "   🗑 <b>Auto Delete Settings</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ Status: <b>{'✅ Enabled' if ad_on else '❌ Disabled'}</b>\n"
        f"▸ Delete After: <b>{del_secs}s</b>\n"
        f"▸ Notify Before: <b>{not_secs}s</b>\n"
        f"▸ Get Again: <b>{'✅ Enabled' if ga_on else '❌ Disabled'}</b>",
        reply_markup=autodel_menu_markup(ad_on, ga_on, del_secs, not_secs),
        parse_mode=ParseMode.HTML,
    )


async def _show_refer_menu(query):
    ref_on   = await is_refer_enabled()
    ref_days = await get_referral_days()
    await query.message.edit_text(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "   🎁 <b>Refer & Earn Settings</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ Status: <b>{'✅ Enabled' if ref_on else '❌ Disabled'}</b>\n"
        f"▸ Days Per Referral: <b>{ref_days} day(s)</b>",
        reply_markup=refer_menu_markup(ref_on, ref_days),
        parse_mode=ParseMode.HTML,
    )


async def _show_premium_menu(query):
    enabled = await is_premium_enabled()
    qr      = await get_premium_qr()
    txt     = await get_premium_text()
    preview = txt[:80].replace('\n', ' ') + ('…' if len(txt) > 80 else '')
    await query.message.edit_text(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "   👑 <b>Premium Plan Settings</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ Status: <b>{'✅ Enabled' if enabled else '❌ Disabled'}</b>\n"
        f"▸ QR: <code>{escape(qr or 'Not set')}</code>\n\n"
        f"<i>📝 Preview: {escape(preview)}</i>",
        reply_markup=premium_menu_markup(enabled),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


async def _show_token_menu(query):
    enabled  = await is_verify_enabled()
    mode     = await get_verify_mode()
    raw      = await get_shortners_list()
    shortners = [dict(s, _idx=i) for i, s in enumerate(raw)]
    mode_lbl  = "🔀 Parallel (all at once)" if mode == 'parallel' else "➡️ Series (one by one)"
    lines = []
    for s in shortners:
        dot  = "🟢" if s.get('enabled', True) else "🔴"
        url  = s.get('url') or 'Not set'
        hrs  = s.get('hours', 24)
        lines.append(f"  {dot} <b>#{s['_idx']+1}</b> — <code>{escape(url)}</code>  ⏱ {hrs}h")
    has_active_shortner = any(s.get('enabled', True) for s in shortners)
    if not shortners:
        body = "  <i>No shortners configured yet.</i>"
    else:
        body = "\n".join(lines)
    # Warning if verify is on but no active shortner
    warn = ""
    if enabled and not has_active_shortner:
        warn = "\n\n⚠️ <b>Warning:</b> Verify is On but no active shortner is configured — users will see an error. Add a shortner below."
    elif not shortners:
        warn = "\n\n⚠️ <b>Add a shortner first before enabling verification.</b>"
    await query.message.edit_text(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "   🔗 <b>Token Verification</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ Global Verify: <b>{'✅ On' if enabled else '❌ Off'}</b>\n"
        f"▸ Mode: <b>{mode_lbl}</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"{body}{warn}",
        reply_markup=token_menu_markup(enabled, shortners, mode),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


async def _show_shortner(query, idx):
    shortners = await get_shortners_list()
    if idx < 0 or idx >= len(shortners):
        return await query.answer("Shortner not found.", show_alert=True)
    s = shortners[idx]
    await query.message.edit_text(
        f"┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        f"   🔗 <b>Shortner #{idx+1}</b>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ Status: <b>{'✅ On' if s.get('enabled', True) else '❌ Off'}</b>\n"
        f"▸ URL: <code>{escape(s.get('url') or 'Not set')}</code>\n"
        f"▸ API: <code>{escape(s.get('api') or 'Not set')}</code>\n"
        f"▸ Tutorial: <code>{escape(s.get('tutorial') or 'Not set')}</code>\n"
        f"▸ Verify Time: <b>{s.get('hours', 24)} hour(s)</b>",
        reply_markup=shortner_detail_markup(idx, s.get('enabled', True), s.get('hours', 24)),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


async def _show_force_sub_menu(query):
    fs_on        = await is_force_sub_enabled()
    force_msg    = await get_force_sub_message()
    custom_count = len(await get_force_sub_channels('custom'))
    req_count    = len(await get_force_sub_channels('request'))
    await query.message.edit_text(
        "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        "   🔐 <b>Force Subscribe</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"▸ Status: <b>{'✅ Enabled' if fs_on else '❌ Disabled'}</b>\n"
        f"▸ Custom Channels: <b>{custom_count}</b>\n"
        f"▸ Request Channels: <b>{req_count}</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📝 <i>Force Message:</i>\n<code>{escape(force_msg)}</code>",
        reply_markup=force_sub_menu_markup(fs_on),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


async def _show_force_sub_channels(query, kind):
    channels = await get_force_sub_channels(kind)
    icon  = "📝" if kind == "request" else "📌"
    title = "Request Channels" if kind == "request" else "Custom Channels"
    body  = "\n".join(
        f"  ▸ <code>{escape(str(c.get('id')))}</code> — <b>{escape(c.get('title') or 'Unknown')}</b>"
        for c in channels
    ) if channels else "  <i>No channels added yet.</i>"
    await query.message.edit_text(
        f"┏━━━━━━━━━━━━━━━━━━━━━┓\n"
        f"   {icon} <b>{title}</b>\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"{body}\n\n"
        f"<i>Tap ➕ to add a channel. Tap 🗑 to remove one.</i>",
        reply_markup=force_sub_list_markup(kind, channels),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


async def _create_force_sub_invite(client, channel_id, request_join=False):
    cid  = parse_chat_id(channel_id)
    chat = await client.get_chat(cid)
    title = getattr(chat, "title", None) or getattr(chat, "username", None) or str(chat.id)
    if getattr(chat, "username", None):
        return chat.id, title, f"https://t.me/{chat.username}"
    if request_join:
        invite = await client.create_chat_invite_link(chat_id=cid, creates_join_request=True)
        return chat.id, title, invite.invite_link
    link = getattr(chat, "invite_link", None) or await client.export_chat_invite_link(cid)
    return chat.id, title, link


async def _listen(client, chat_id, user_id, timeout=60):
    return await client.listen(
        filters=filters.text & filters.user(user_id),
        chat_id=chat_id,
        timeout=timeout,
    )


async def _listen_any(client, chat_id, user_id, timeout=120):
    return await client.listen(
        filters=filters.user(user_id),
        chat_id=chat_id,
        timeout=timeout,
    )


# ══════════════════════════════════════════════════════════════════════════════
# Main callback handler
# ══════════════════════════════════════════════════════════════════════════════

@Bot.on_callback_query()
async def cb_handler(client: Bot, query: CallbackQuery):
    data    = query.data
    user_id = query.from_user.id
    chat_id = query.message.chat.id

    # ── No-op (section headers) ────────────────────────────────────────────
    if data == "noop":
        return await query.answer()

    # ── Main Menu ──────────────────────────────────────────────────────────
    elif data == "main_menu":
        text = (await get_start_message()).format(
            first=query.from_user.first_name,
            last=query.from_user.last_name or "",
            username=None if not query.from_user.username else "@" + query.from_user.username,
            mention=query.from_user.mention,
            id=query.from_user.id,
        )
        try:
            await query.message.delete()
        except Exception:
            pass
        await client.send_message(
            chat_id, text,
            reply_markup=main_menu_markup(user_id),
            disable_web_page_preview=True,
        )

    # ── About ──────────────────────────────────────────────────────────────
    elif data == "about":
        await query.message.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "      ℹ️ <b>About This Bot</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            f"👨‍💻 <b>Creator:</b> Anonymous\n"
            f"🐍 <b>Language:</b> <code>Python 3</code>\n"
            f"📚 <b>Library:</b> <a href='https://docs.pyrogram.org/'>Pyrogram {__version__}</a>\n"
            f"🔒 <b>Source:</b> Not Free\n\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            f"📢 <b>Channel:</b> @{CHANNEL}\n"
            f"💬 <b>Support:</b> @{SUPPORT_GROUP}",
            reply_markup=InlineKeyboardMarkup([[BACK]]),
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )

    # ── My ID ─────────────────────────────────────────────────────────────
    elif data == "my_id":
        id_text = (
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "      🪪 <b>Your Telegram ID</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            f"<code>{query.from_user.id}</code>\n\n"
            f"<i>Tap the ID above to copy it.</i>"
        )
        try:
            await query.message.edit_text(
                id_text, reply_markup=InlineKeyboardMarkup([[BACK]]), parse_mode=ParseMode.HTML,
            )
        except Exception:
            try:
                await query.message.edit_caption(
                    id_text, reply_markup=InlineKeyboardMarkup([[BACK]]), parse_mode=ParseMode.HTML,
                )
            except Exception:
                await query.answer(f"Your ID: {query.from_user.id}", show_alert=True)

    # ── My Plan ────────────────────────────────────────────────────────────
    elif data == "my_plan":
        is_prem, expiry = await get_user_subscription(user_id)
        now = time.time()
        header = (
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "      ✨ <b>My Plan</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        )
        if is_prem and expiry and expiry > now:
            left = int(expiry - now)
            d, h, m = left // 86400, (left % 86400) // 3600, (left % 3600) // 60
            text = (
                header +
                "▸ Status: <b>✅ Premium Active</b>\n"
                f"▸ Time Left: <b>{d}d {h}h {m}m</b>"
            )
            buttons = [
                [InlineKeyboardButton("✨ Upgrade Plan", callback_data="show_plans")],
                [InlineKeyboardButton("📞 Support", url=f"https://t.me/{OWNER}")],
                [BACK],
            ]
        elif is_prem:
            text = (
                header +
                "▸ Status: <b>⚠️ Premium Expired</b>\n\n"
                "<i>Renew your plan to continue enjoying premium benefits.</i>"
            )
            buttons = [
                [InlineKeyboardButton("🔄 Renew Plan", callback_data="show_plans")],
                [InlineKeyboardButton("📞 Support", url=f"https://t.me/{OWNER}")],
                [BACK],
            ]
        else:
            text = (
                header +
                "▸ Status: <b>❌ No Active Plan</b>\n\n"
                "<i>Upgrade to premium to unlock all features.</i>"
            )
            buttons = [
                [InlineKeyboardButton("✨ View Plans", callback_data="show_plans")],
                [InlineKeyboardButton("📞 Support", url=f"https://t.me/{OWNER}")],
                [BACK],
            ]
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode=ParseMode.HTML)

    # ── Refer & Earn ───────────────────────────────────────────────────────
    elif data == "refer":
        if not await is_refer_enabled():
            return await query.message.edit_text(
                "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
                "   🎁 <b>Refer & Earn</b>\n"
                "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
                "⚠️ <b>Refer & Earn is currently disabled.</b>",
                reply_markup=InlineKeyboardMarkup([[BACK]]), parse_mode=ParseMode.HTML,
            )
        ref_link = f"https://t.me/{client.username}?start=ref_{user_id}"
        count    = await get_referral_count(user_id)
        days     = await get_referral_days()
        await query.message.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "   🎁 <b>Refer & Earn</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            f"🏆 Earn <b>{days} Premium day(s)</b> for every referral!\n\n"
            f"🔗 <b>Your Referral Link:</b>\n<code>{ref_link}</code>\n\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            f"👥 Total Referrals: <b>{count}</b>\n\n"
            f"<i>ℹ️ No self-referral • Each user counted once</i>",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚡ My Plan", callback_data="my_plan")], [BACK]
            ]),
            parse_mode=ParseMode.HTML, disable_web_page_preview=True,
        )

    # ── Premium Plans ──────────────────────────────────────────────────────
    elif data in ("show_plans", "upi_info"):
        if not await is_premium_enabled():
            return await query.message.edit_text(
                "⚠️ <b>Premium plans are currently unavailable.</b>",
                reply_markup=InlineKeyboardMarkup([[BACK]]), parse_mode=ParseMode.HTML,
            )
        prem_txt = await get_premium_text()
        qr       = await get_premium_qr()
        buttons  = InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Contact Owner", url=f"https://t.me/{OWNER}"),
             InlineKeyboardButton("🪪 My ID",         callback_data="my_id")],
            [BACK],
        ])
        if qr:
            try:
                await query.message.delete()
                await client.send_photo(
                    chat_id=chat_id,
                    photo=qr,
                    caption=prem_txt,
                    reply_markup=buttons,
                    parse_mode=ParseMode.HTML,
                )
                return
            except Exception:
                pass
        try:
            await query.message.edit_text(
                prem_txt, reply_markup=buttons,
                parse_mode=ParseMode.HTML, disable_web_page_preview=True,
            )
        except Exception:
            await query.answer("Already on plans page.", show_alert=False)

    # ── Help (admin only) ──────────────────────────────────────────────────
    elif data == "help_menu":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await query.message.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "      📖 <b>Help & Commands</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            "━━━ 👤 <b>User Commands</b> ━━━\n"
            "▸ /start — Open main menu\n"
            "▸ /myplan — Check premium status\n"
            "▸ /refer — Get your referral link\n"
            "▸ /plans — View premium plans\n\n"
            "━━━ 👑 <b>Admin Commands</b> ━━━\n"
            "▸ /genlink — Link for a single post\n"
            "   <i>↳ Forward post or send its link</i>\n\n"
            "▸ /batch — Link for a range of posts\n"
            "   <i>↳ Forward first post, then last post</i>\n\n"
            "▸ /broadcast — Send message to all users\n"
            "   <i>↳ Reply to a message with this command</i>\n\n"
            "▸ /users — Total registered user count\n"
            "▸ /getpremiumusers — List premium users\n"
            "▸ /ban &lt;id&gt; — Ban a user\n"
            "▸ /unban &lt;id&gt; — Unban a user\n"
            "▸ /profile &lt;id&gt; — View user profile",
            reply_markup=InlineKeyboardMarkup([[BACK]]),
            parse_mode=ParseMode.HTML,
        )

    # ══════════════════════════════════════════════════════════════════════
    # ADMIN PANEL
    # ══════════════════════════════════════════════════════════════════════

    elif data == "admin_panel":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await _show_admin_panel(query)

    # ── More Settings ──────────────────────────────────────────────────────
    elif data == "adm_more":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await _show_more_settings(query)

    # ── Auto Delete sub-menu ───────────────────────────────────────────────
    elif data == "adm_autodel_menu":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await _show_autodel_menu(query)

    elif data == "adm_toggle_autodel":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        on = await toggle_auto_delete_enabled()
        await query.answer(f"Auto Delete {'✅ On' if on else '❌ Off'}.", show_alert=False)
        await _show_autodel_menu(query)

    elif data == "adm_toggle_get_again":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        on = await toggle_get_again_enabled()
        await query.answer(f"Get Again {'✅ On' if on else '❌ Off'}.", show_alert=False)
        await _show_autodel_menu(query)

    elif data == "adm_set_delete_time":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        cur = await get_auto_delete_seconds()
        await query.message.edit_text(
            f"⏱ <b>Auto Delete Time</b>\n\nCurrent: <b>{cur}s</b>\n\n"
            "Send new time in <b>seconds</b>. (min 10)\nExample: <code>1200</code> = 20 min\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            msg = await _listen(client, chat_id, user_id, timeout=90)
            if msg.text.strip() == "/cancel":
                return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))
            secs = int(msg.text.strip())
            if secs < 10:
                return await msg.reply("⚠️ Minimum 10 seconds.", reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))
            await set_auto_delete_seconds(secs)
            await msg.reply(f"✅ Delete time set to <b>{secs}s</b>.", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))
        except ValueError:
            await client.send_message(chat_id, "⚠️ Invalid number.", reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))

    elif data == "adm_set_notif_time":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        cur = await get_notification_seconds()
        await query.message.edit_text(
            f"🔔 <b>Notification Time</b>\n\nCurrent: <b>{cur}s</b>\n\n"
            "Send new notification time in <b>seconds</b>.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            msg = await _listen(client, chat_id, user_id, timeout=90)
            if msg.text.strip() == "/cancel":
                return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))
            secs = int(msg.text.strip())
            if secs < 5:
                return await msg.reply("⚠️ Minimum 5 seconds.", reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))
            await set_notification_seconds(secs)
            await msg.reply(f"✅ Notification time set to <b>{secs}s</b>.", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))
        except ValueError:
            await client.send_message(chat_id, "⚠️ Invalid number.", reply_markup=InlineKeyboardMarkup([[AUTODEL_BACK]]))

    # ── Refer & Earn sub-menu ──────────────────────────────────────────────
    elif data == "adm_refer_menu":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await _show_refer_menu(query)

    elif data == "adm_toggle_refer":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        on = await toggle_refer_enabled()
        await query.answer(f"Refer & Earn {'✅ On' if on else '❌ Off'}.", show_alert=False)
        await _show_refer_menu(query)

    elif data == "adm_setreferdays":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        cur = await get_referral_days()
        await query.message.edit_text(
            f"📅 <b>Referral Days</b>\n\nCurrent: <b>{cur} days</b> per referral.\n\nSend new value.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            msg = await _listen(client, chat_id, user_id, timeout=60)
            if msg.text.strip() == "/cancel":
                return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[REFER_BACK]]))
            days = int(msg.text.strip())
            if days < 1:
                return await msg.reply("⚠️ Must be at least 1.", reply_markup=InlineKeyboardMarkup([[REFER_BACK]]))
            await set_referral_days(days)
            await msg.reply(f"✅ Referral days set to <b>{days}</b>.", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[REFER_BACK]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[REFER_BACK]]))
        except ValueError:
            await client.send_message(chat_id, "⚠️ Invalid number.", reply_markup=InlineKeyboardMarkup([[REFER_BACK]]))

    # ── Protect Content (stays in More Settings) ───────────────────────────
    elif data == "adm_toggle_protect":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        on = await toggle_protect_content_enabled()
        await query.answer(f"Protect Content {'✅ On' if on else '❌ Off'}.", show_alert=False)
        await _show_more_settings(query)

    elif data == "adm_bot_messages":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        cap   = await get_custom_caption()
        s_msg = await get_start_message()
        await query.message.edit_text(
            "📝 <b>Bot Messages</b>\n\n"
            f"Start Message (preview):\n<code>{escape((s_msg or '')[:100])}</code>\n\n"
            f"Custom Caption (preview):\n<code>{escape((cap or 'None')[:100])}</code>",
            reply_markup=bot_messages_markup(),
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )

    elif data == "adm_set_start_msg":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        msg_back = InlineKeyboardButton("⬅️ Bot Messages", callback_data="adm_bot_messages")
        await query.message.edit_text(
            "🖊 <b>Set Start Message</b>\n\n"
            "Placeholders: <code>{first}</code> <code>{last}</code> <code>{mention}</code> <code>{username}</code> <code>{id}</code>\n\n"
            "Send new start message text.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            msg = await _listen(client, chat_id, user_id, timeout=180)
            if msg.text.strip() == "/cancel":
                return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[msg_back]]))
            await set_start_message(msg.text)
            await msg.reply("✅ Start message updated.", reply_markup=InlineKeyboardMarkup([[msg_back]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[msg_back]]))

    elif data == "adm_set_caption":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        msg_back = InlineKeyboardButton("⬅️ Bot Messages", callback_data="adm_bot_messages")
        await query.message.edit_text(
            "📎 <b>Set Custom Caption</b>\n\n"
            "Placeholders: <code>{previouscaption}</code> <code>{filename}</code>\n\n"
            "Send new caption, or <code>none</code> to clear.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            msg = await _listen(client, chat_id, user_id, timeout=180)
            if msg.text.strip() == "/cancel":
                return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[msg_back]]))
            val = "" if msg.text.strip().lower() == "none" else msg.text.strip()
            await set_custom_caption(val)
            await msg.reply("✅ Custom caption updated.", reply_markup=InlineKeyboardMarkup([[msg_back]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[msg_back]]))

    # ══════════════════════════════════════════════════════════════════════
    # PREMIUM PLAN
    # ══════════════════════════════════════════════════════════════════════

    elif data == "adm_premium":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await _show_premium_menu(query)

    elif data == "adm_toggle_premium":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        on = await toggle_premium_enabled()
        await query.answer(f"Premium {'✅ On' if on else '❌ Off'}.", show_alert=False)
        await _show_premium_menu(query)

    elif data == "adm_premium_text":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        cur_txt = await get_premium_text()
        cur_qr  = await get_premium_qr()
        await query.message.edit_text(
            "📝 <b>Premium Plan Text & QR</b>\n\n"
            f"QR: <code>{escape(cur_qr or 'Not set')}</code>\n"
            f"Text:\n<code>{escape(cur_txt[:200])}</code>\n\n"
            "Send new plan text.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML, disable_web_page_preview=True,
        )
        try:
            t_msg = await _listen(client, chat_id, user_id, timeout=180)
            if t_msg.text.strip() == "/cancel":
                return await t_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
            await t_msg.reply("Now send the <b>QR image/link URL</b>.\n<code>none</code> to remove QR.\n/cancel to abort.", parse_mode=ParseMode.HTML)
            q_msg = await _listen(client, chat_id, user_id, timeout=120)
            if q_msg.text.strip() == "/cancel":
                return await q_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
            qr = "" if q_msg.text.strip().lower() == "none" else q_msg.text.strip()
            await set_premium_plan(t_msg.text, qr)
            await q_msg.reply("✅ Premium plan text & QR updated.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
        except Exception as e:
            await client.send_message(chat_id, f"Error: {escape(str(e))}", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))

    elif data == "adm_addpr":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await query.message.edit_text(
            "➕ <b>Add Premium User</b>\n\nSend the <b>User ID</b>.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            u_msg = await _listen(client, chat_id, user_id, timeout=60)
            if u_msg.text.strip() == "/cancel":
                return await u_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
            tid = int(u_msg.text.strip())
            await u_msg.reply(f"Send number of <b>days</b> for <code>{tid}</code>.\n\n/cancel to abort.", parse_mode=ParseMode.HTML)
            d_msg = await _listen(client, chat_id, user_id, timeout=60)
            if d_msg.text.strip() == "/cancel":
                return await d_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
            days = int(d_msg.text.strip())
            await add_premium_user(tid, days)
            await d_msg.reply(f"✅ User <code>{tid}</code> given premium for <b>{days} days</b>.", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
        except (ValueError, Exception) as e:
            await client.send_message(chat_id, f"⚠️ Error: {e}", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))

    elif data == "adm_removepr":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await query.message.edit_text(
            "➖ <b>Remove Premium User</b>\n\nSend the <b>User ID</b>.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            u_msg = await _listen(client, chat_id, user_id, timeout=60)
            if u_msg.text.strip() == "/cancel":
                return await u_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
            tid = int(u_msg.text.strip())
            await remove_premium_user(tid)
            await u_msg.reply(f"✅ Premium removed from <code>{tid}</code>.", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))
        except (ValueError, Exception) as e:
            await client.send_message(chat_id, f"⚠️ Error: {e}", reply_markup=InlineKeyboardMarkup([[PREM_BACK]]))

    elif data == "adm_premium_list":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        now  = time.time()
        prem = list(phdlust.find({"is_premium": True, "expiry_time": {"$gt": now}}))
        if not prem:
            text = "📋 <b>Premium Users</b>\n\nNo active premium users."
        else:
            lines = [f"• <code>{u.get('user_id')}</code> — {max(int((u.get('expiry_time', 0) - now) / 86400), 0)}d left" for u in prem]
            text  = f"📋 <b>Premium Users ({len(prem)})</b>\n\n" + "\n".join(lines)
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup([[PREM_BACK]]), parse_mode=ParseMode.HTML)

    # ══════════════════════════════════════════════════════════════════════
    # TOKEN VERIFICATION
    # ══════════════════════════════════════════════════════════════════════

    elif data == "adm_token":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await _show_token_menu(query)

    elif data == "adm_toggle_verify":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        on = await toggle_verify_enabled()
        await query.answer(f"Verification {'✅ On' if on else '❌ Off'}.", show_alert=False)
        await _show_token_menu(query)

    elif data == "adm_toggle_verify_mode":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        mode = await toggle_verify_mode()
        await query.answer(f"Mode: {'Parallel 🔀' if mode == 'parallel' else 'Series ➡️'}.", show_alert=False)
        await _show_token_menu(query)

    # ── Add Shortner ────────────────────────────────────────────────────────
    elif data == "adm_sn_add":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await query.message.edit_text(
            "➕ <b>Add Shortner</b>\n\nSend the <b>Shortner URL</b>.\nExample: <code>gplinks.com</code>\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            u_msg = await _listen(client, chat_id, user_id, timeout=120)
            if u_msg.text.strip() == "/cancel":
                return await u_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[TOKEN_BACK]]))
            await u_msg.reply("Now send the <b>API Key</b>.\n\n/cancel to abort.", parse_mode=ParseMode.HTML)
            a_msg = await _listen(client, chat_id, user_id, timeout=120)
            if a_msg.text.strip() == "/cancel":
                return await a_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[TOKEN_BACK]]))
            await a_msg.reply("Send <b>tutorial URL</b> (or <code>skip</code>).\n\n/cancel to abort.", parse_mode=ParseMode.HTML)
            t_msg = await _listen(client, chat_id, user_id, timeout=120)
            if t_msg.text.strip() == "/cancel":
                return await t_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[TOKEN_BACK]]))
            tutorial = "" if t_msg.text.strip().lower() == "skip" else t_msg.text.strip()
            await t_msg.reply("Send verify time in <b>hours</b>.\n\n/cancel to abort.", parse_mode=ParseMode.HTML)
            h_msg = await _listen(client, chat_id, user_id, timeout=90)
            if h_msg.text.strip() == "/cancel":
                return await h_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[TOKEN_BACK]]))
            hours = int(h_msg.text.strip())
            idx = await add_shortner(u_msg.text.strip(), a_msg.text.strip(), tutorial, hours)
            await h_msg.reply(f"✅ Shortner #{idx+1} added.", reply_markup=InlineKeyboardMarkup([[TOKEN_BACK]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[TOKEN_BACK]]))
        except ValueError:
            await client.send_message(chat_id, "⚠️ Invalid hours value.", reply_markup=InlineKeyboardMarkup([[TOKEN_BACK]]))
        except Exception as e:
            await client.send_message(chat_id, f"Error: {escape(str(e))}", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[TOKEN_BACK]]))

    # ── Shortner detail (dynamic via prefix) ──────────────────────────────
    elif data.startswith("adm_sn_") and not data.startswith("adm_sn_add"):
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        parts = data.split("_")
        # adm_sn_{idx}          → view
        # adm_sn_{idx}_url      → set url/api
        # adm_sn_{idx}_tut      → set tutorial
        # adm_sn_{idx}_time     → set time
        # adm_sn_{idx}_toggle   → toggle on/off
        # adm_sn_{idx}_del      → delete
        try:
            idx = int(parts[2])
        except (IndexError, ValueError):
            return await query.answer("Invalid shortner.", show_alert=True)

        action = parts[3] if len(parts) > 3 else "view"
        sn_back = InlineKeyboardButton(f"⬅️ Shortner #{idx+1}", callback_data=f"adm_sn_{idx}")

        if action == "view":
            await _show_shortner(query, idx)

        elif action == "toggle":
            on = await toggle_shortner_enabled(idx)
            await query.answer(f"Shortner #{idx+1} {'✅ On' if on else '❌ Off'}.", show_alert=False)
            await _show_shortner(query, idx)

        elif action == "del":
            shortners = await get_shortners_list()
            if len(shortners) <= 1:
                return await query.answer("⚠️ Can't delete the only shortner.", show_alert=True)
            await delete_shortner(idx)
            await query.answer(f"Shortner #{idx+1} deleted.", show_alert=False)
            await _show_token_menu(query)

        elif action == "url":
            await query.message.edit_text(
                f"🔗 <b>Shortner #{idx+1} — URL & API</b>\n\nSend the shortner <b>URL</b>.\nExample: <code>gplinks.com</code>\n\n/cancel to abort.",
                parse_mode=ParseMode.HTML,
            )
            try:
                u_msg = await _listen(client, chat_id, user_id, timeout=120)
                if u_msg.text.strip() == "/cancel":
                    return await u_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[sn_back]]))
                await u_msg.reply("Now send the <b>API Key</b>.\n\n/cancel to abort.", parse_mode=ParseMode.HTML)
                a_msg = await _listen(client, chat_id, user_id, timeout=120)
                if a_msg.text.strip() == "/cancel":
                    return await a_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[sn_back]]))
                await update_shortner(idx, url=u_msg.text.strip(), api=a_msg.text.strip())
                await a_msg.reply(f"✅ Shortner #{idx+1} URL & API updated.", reply_markup=InlineKeyboardMarkup([[sn_back]]))
            except asyncio.TimeoutError:
                await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[sn_back]]))

        elif action == "tut":
            await query.message.edit_text(
                f"🎬 <b>Shortner #{idx+1} — Tutorial</b>\n\nSend tutorial URL, or <code>none</code> to clear.\n\n/cancel to abort.",
                parse_mode=ParseMode.HTML, disable_web_page_preview=True,
            )
            try:
                msg = await _listen(client, chat_id, user_id, timeout=120)
                if msg.text.strip() == "/cancel":
                    return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[sn_back]]))
                val = "" if msg.text.strip().lower() == "none" else msg.text.strip()
                await update_shortner(idx, tutorial=val)
                await msg.reply(f"✅ Shortner #{idx+1} tutorial updated.", reply_markup=InlineKeyboardMarkup([[sn_back]]))
            except asyncio.TimeoutError:
                await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[sn_back]]))

        elif action == "time":
            shortners = await get_shortners_list()
            cur = shortners[idx].get('hours', 24) if idx < len(shortners) else 24
            await query.message.edit_text(
                f"⏱ <b>Shortner #{idx+1} — Verify Time</b>\n\nCurrent: <b>{cur}h</b>\n\nSend new time in <b>hours</b>.\n\n/cancel to abort.",
                parse_mode=ParseMode.HTML,
            )
            try:
                msg = await _listen(client, chat_id, user_id, timeout=90)
                if msg.text.strip() == "/cancel":
                    return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[sn_back]]))
                hours = int(msg.text.strip())
                if hours < 1:
                    return await msg.reply("⚠️ Min 1 hour.", reply_markup=InlineKeyboardMarkup([[sn_back]]))
                await update_shortner(idx, hours=hours)
                await msg.reply(f"✅ Shortner #{idx+1} time set to <b>{hours}h</b>.", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[sn_back]]))
            except asyncio.TimeoutError:
                await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[sn_back]]))
            except ValueError:
                await client.send_message(chat_id, "⚠️ Invalid number.", reply_markup=InlineKeyboardMarkup([[sn_back]]))

    # ══════════════════════════════════════════════════════════════════════
    # FORCE SUBSCRIBE
    # ══════════════════════════════════════════════════════════════════════

    elif data == "adm_force_sub":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await _show_force_sub_menu(query)

    elif data == "adm_toggle_force_sub":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        on = await toggle_force_sub_enabled()
        await query.answer(f"Force Subscribe {'✅ On' if on else '❌ Off'}.", show_alert=False)
        await _show_force_sub_menu(query)

    elif data in ("adm_fs_custom", "adm_fs_request"):
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await _show_force_sub_channels(query, "request" if data == "adm_fs_request" else "custom")

    elif data in ("adm_fs_add_custom", "adm_fs_add_request"):
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        kind  = "request" if data == "adm_fs_add_request" else "custom"
        label = "Request" if kind == "request" else "Custom"
        await query.message.edit_text(
            f"➕ <b>Add {label} Channel</b>\n\nSend channel ID, group ID, or @username.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML, disable_web_page_preview=True,
        )
        try:
            c_msg = await _listen(client, chat_id, user_id, timeout=90)
            raw   = c_msg.text.strip()
            if raw == "/cancel":
                return await c_msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[FS_BACK]]))
            cid, ctitle, link = await _create_force_sub_invite(client, raw, request_join=(kind == "request"))
            await add_force_sub_channel(kind, cid, ctitle, link)
            await c_msg.reply(f"✅ Added <b>{escape(ctitle)}</b>.", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[FS_BACK]]), disable_web_page_preview=True)
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[FS_BACK]]))
        except Exception as e:
            await client.send_message(chat_id, f"⚠️ Error:\n<code>{escape(str(e))}</code>", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[FS_BACK]]))

    elif data.startswith("adm_fs_rm_custom_") or data.startswith("adm_fs_rm_request_"):
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        if data.startswith("adm_fs_rm_request_"):
            kind, cid = "request", data.replace("adm_fs_rm_request_", "", 1)
        else:
            kind, cid = "custom",  data.replace("adm_fs_rm_custom_", "", 1)
        await remove_force_sub_channel(kind, cid)
        await query.answer("Removed.", show_alert=False)
        await _show_force_sub_channels(query, kind)

    elif data == "adm_fs_msg":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        cur = await get_force_sub_message()
        await query.message.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "   💬 <b>Force Subscribe Message</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            f"📝 <b>Current Message:</b>\n<code>{escape(cur)}</code>\n\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            "🔖 <b>Placeholders:</b>\n"
            "<code>{first}</code>  <code>{last}</code>  <code>{mention}</code>  <code>{id}</code>\n\n"
            "<i>Send your new message below, or /cancel to abort.</i>",
            parse_mode=ParseMode.HTML, disable_web_page_preview=True,
        )
        try:
            msg = await _listen(client, chat_id, user_id, timeout=120)
            if msg.text.strip() == "/cancel":
                return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[FS_BACK]]))
            await set_force_sub_message(msg.text)
            await msg.reply("✅ Force Subscribe message updated!", reply_markup=InlineKeyboardMarkup([[FS_BACK]]))
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[FS_BACK]]))

    # ══════════════════════════════════════════════════════════════════════
    # DB CHANNEL
    # ══════════════════════════════════════════════════════════════════════

    elif data == "adm_db_channel":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        ch = client.db_channel
        override_id = await get_db_channel_id()
        is_overridden = override_id is not None
        if ch is None:
            channel_info = "▸ Channel: <b>❌ Not configured</b>\n\n⚠️ <b>File storage and link generation are disabled until you set a DB channel.</b>"
        else:
            source_tag = "🗄 <i>MongoDB override</i>" if is_overridden else "🔧 <i>Env var default</i>"
            channel_info = (
                f"▸ Name: <b>{escape(ch.title)}</b>\n"
                f"▸ ID: <code>{ch.id}</code>\n"
                f"▸ Source: {source_tag}"
            )
        await query.message.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "   📦 <b>DB Channel</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            f"{channel_info}\n\n"
            "<i>The DB channel stores all files the bot serves.\n"
            "Bot must be an admin there with post permission.</i>",
            reply_markup=db_channel_markup(is_overridden),
            parse_mode=ParseMode.HTML,
        )

    elif data == "adm_change_db_channel":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await query.message.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "   ✏️ <b>Change DB Channel</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            "Send the new channel ID (e.g. <code>-1001234567890</code>)\n"
            "or forward any message from that channel.\n\n"
            "<b>⚠️ Make sure the bot is an admin with post permission in the new channel.</b>\n\n"
            "<i>Send /cancel to abort.</i>",
            reply_markup=InlineKeyboardMarkup([[DB_CH_BACK]]),
            parse_mode=ParseMode.HTML,
        )
        try:
            msg = await _listen(client, chat_id, user_id, timeout=120)
            if msg.text and msg.text.strip() == "/cancel":
                return await msg.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[DB_CH_BACK]]))
            # Parse channel from forwarded message or raw ID
            raw_id = None
            if msg.forward_from_chat:
                raw_id = msg.forward_from_chat.id
            elif msg.text:
                raw_id = parse_chat_id(msg.text.strip())
            if raw_id is None:
                return await msg.reply(
                    "❌ Could not parse a channel ID. Please send a valid ID or forward a message.",
                    reply_markup=InlineKeyboardMarkup([[DB_CH_BACK]]),
                )
            # Validate — try to get chat and send test message
            try:
                new_ch = await client.get_chat(raw_id)
            except Exception as e:
                return await msg.reply(
                    f"❌ <b>Cannot access that channel.</b>\n<code>{escape(str(e))}</code>",
                    reply_markup=InlineKeyboardMarkup([[DB_CH_BACK]]),
                    parse_mode=ParseMode.HTML,
                )
            try:
                test = await client.send_message(new_ch.id, "✅ DB Channel test — will be deleted.")
                await test.delete()
            except Exception as e:
                return await msg.reply(
                    "❌ <b>Bot cannot post in that channel.</b>\n"
                    "Make sure the bot is an admin with post permission.\n\n"
                    f"<code>{escape(str(e))}</code>",
                    reply_markup=InlineKeyboardMarkup([[DB_CH_BACK]]),
                    parse_mode=ParseMode.HTML,
                )
            # All good — save and apply live
            await set_db_channel_id(new_ch.id)
            client.db_channel = new_ch
            await msg.reply(
                "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
                "   ✅ <b>DB Channel Updated</b>\n"
                "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
                f"▸ Name: <b>{escape(new_ch.title)}</b>\n"
                f"▸ ID: <code>{new_ch.id}</code>\n\n"
                "<i>Change is live immediately and persists across restarts.</i>",
                reply_markup=InlineKeyboardMarkup([[DB_CH_BACK]]),
                parse_mode=ParseMode.HTML,
            )
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[DB_CH_BACK]]))

    elif data == "adm_reset_db_channel":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        from config import CHANNEL_ID as _DEFAULT_CID
        try:
            default_ch = await client.get_chat(_DEFAULT_CID)
            test = await client.send_message(default_ch.id, "✅ DB Channel reset test — will be deleted.")
            await test.delete()
        except Exception as e:
            return await query.message.edit_text(
                "❌ <b>Cannot restore the default channel.</b>\n\n"
                f"<code>{escape(str(e))}</code>\n\n"
                "<i>The env-var CHANNEL_ID may be invalid or the bot may not have access.</i>",
                reply_markup=InlineKeyboardMarkup([[DB_CH_BACK]]),
                parse_mode=ParseMode.HTML,
            )
        await reset_db_channel_id()
        client.db_channel = default_ch
        await query.message.edit_text(
            "┏━━━━━━━━━━━━━━━━━━━━━┓\n"
            "   ↩️ <b>DB Channel Reset</b>\n"
            "┗━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            f"▸ Name: <b>{escape(default_ch.title)}</b>\n"
            f"▸ ID: <code>{default_ch.id}</code>\n"
            "▸ Source: 🔧 <i>Env var default</i>\n\n"
            "<i>Restored to the original CHANNEL_ID from your environment.</i>",
            reply_markup=InlineKeyboardMarkup([[ADMIN_BACK]]),
            parse_mode=ParseMode.HTML,
        )

    # ══════════════════════════════════════════════════════════════════════
    # OTHER ADMIN
    # ══════════════════════════════════════════════════════════════════════

    elif data == "adm_users":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        users = await full_userbase()
        await query.message.edit_text(
            f"👥 <b>Total Users:</b> <code>{len(users)}</code>",
            reply_markup=InlineKeyboardMarkup([[ADMIN_BACK]]), parse_mode=ParseMode.HTML,
        )

    elif data == "adm_broadcast":
        if user_id not in ADMINS:
            return await query.answer("⛔ Access denied.", show_alert=True)
        await query.message.edit_text(
            "📢 <b>Broadcast</b>\n\nSend the message to broadcast to all users.\n\n/cancel to abort.",
            parse_mode=ParseMode.HTML,
        )
        try:
            bcast = await _listen_any(client, chat_id, user_id, timeout=120)
            if bcast.text and bcast.text.strip() == "/cancel":
                return await bcast.reply("❌ Cancelled.", reply_markup=InlineKeyboardMarkup([[ADMIN_BACK]]))
            users = await full_userbase()
            total = successful = blocked = deleted = failed = 0
            status = await bcast.reply("<i>📢 Broadcasting…</i>", parse_mode=ParseMode.HTML)
            for uid in users:
                try:
                    await bcast.copy(uid)
                    successful += 1
                except FloodWait as e:
                    await asyncio.sleep(e.x)
                    await bcast.copy(uid)
                    successful += 1
                except UserIsBlocked:
                    await del_user(uid); blocked += 1
                except InputUserDeactivated:
                    await del_user(uid); deleted += 1
                except Exception:
                    failed += 1
                total += 1
            await status.edit_text(
                f"<b>✅ Broadcast Complete</b>\n\n"
                f"Total: <code>{total}</code>\n"
                f"✅ Sent: <code>{successful}</code>\n"
                f"🚫 Blocked: <code>{blocked}</code>\n"
                f"🗑 Deleted: <code>{deleted}</code>\n"
                f"❌ Failed: <code>{failed}</code>",
                parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup([[ADMIN_BACK]]),
            )
        except asyncio.TimeoutError:
            await client.send_message(chat_id, "⏰ Timed out.", reply_markup=InlineKeyboardMarkup([[ADMIN_BACK]]))
        except Exception as e:
            await client.send_message(chat_id, f"Error: {e}", reply_markup=InlineKeyboardMarkup([[ADMIN_BACK]]))

    # ── Close ──────────────────────────────────────────────────────────────
    elif data == "close":
        try:
            await query.message.delete()
        except Exception:
            pass
