
import motor.motor_asyncio
import time
from config import (
    DB_URI, DB_NAME, FORCE_MSG, PAYMENT_TEXT, PAYMENT_QR,
    SHORTLINK_URL, SHORTLINK_API, VERIFY_EXPIRE, IS_VERIFY, TUT_VID,
    AUTO_DELETE, DELETE_AFTER, NOTIFICATION_TIME, PROTECT_CONTENT,
    CUSTOM_CAPTION, START_MSG, GET_AGAIN
)

dbclient = motor.motor_asyncio.AsyncIOMotorClient(DB_URI)
database = dbclient[DB_NAME]

user_data = database['users']
referral_data = database['referrals']
settings_data = database['settings']
force_join_request_data = database['force_join_requests']

# ── Settings keys ───────────────────────────────────────────────────────────
FORCE_SUB_CHANNELS_KEY      = 'force_sub_channels'
REQUEST_FORCE_SUB_CHANNELS_KEY = 'request_force_sub_channels'
FORCE_SUB_MESSAGE_KEY       = 'force_sub_message'
FORCE_SUB_ENABLED_KEY       = 'force_sub_enabled'

PREMIUM_TEXT_KEY            = 'premium_text'
PREMIUM_QR_KEY              = 'premium_qr'
PREMIUM_ENABLED_KEY         = 'premium_enabled'

SHORTNERS_LIST_KEY          = 'shortners_list'
VERIFY_MODE_KEY             = 'verify_mode'
VERIFY_ENABLED_KEY          = 'verify_enabled'

# Legacy keys (kept for migration)
VERIFY_SHORTLINK_URL_KEY    = 'verify_shortlink_url'
VERIFY_SHORTLINK_API_KEY    = 'verify_shortlink_api'
VERIFY_TUTORIAL_KEY         = 'verify_tutorial'
VERIFY_TIME_HOURS_KEY       = 'verify_time_hours'
VERIFY1_ENABLED_KEY         = 'verify1_enabled'
VERIFY2_SHORTLINK_URL_KEY   = 'verify2_shortlink_url'
VERIFY2_SHORTLINK_API_KEY   = 'verify2_shortlink_api'
VERIFY2_TUTORIAL_KEY        = 'verify2_tutorial'
VERIFY2_TIME_HOURS_KEY      = 'verify2_time_hours'
VERIFY2_ENABLED_KEY         = 'verify2_enabled'
VERIFY_REQUIRED_COUNT_KEY   = 'verify_required_count'

AUTO_DELETE_ENABLED_KEY     = 'auto_delete_enabled'
AUTO_DELETE_SECONDS_KEY     = 'auto_delete_seconds'
NOTIFICATION_SECONDS_KEY    = 'notification_seconds'
PROTECT_CONTENT_KEY         = 'protect_content'
GET_AGAIN_KEY               = 'get_again_enabled'

REFER_ENABLED_KEY           = 'refer_enabled'
CUSTOM_CAPTION_KEY          = 'custom_caption'
START_MESSAGE_KEY           = 'start_message'
DB_CHANNEL_KEY              = 'db_channel_id'

default_verify = {
    'is_verified': False,
    'verified_time': 0,
    'verify_token': "",
    'link': ""
}

def new_user(id):
    return {
        '_id': id,
        'verify_status': {
            'is_verified': False,
            'verified_time': "",
            'verify_token': "",
            'link': ""
        }
    }

async def present_user(user_id: int):
    found = await user_data.find_one({'_id': user_id})
    return bool(found)

async def add_user(user_id: int):
    await user_data.insert_one(new_user(user_id))

async def db_verify_status(user_id):
    user = await user_data.find_one({'_id': user_id})
    if user:
        return user.get('verify_status', default_verify)
    return default_verify

async def db_update_verify_status(user_id, verify):
    await user_data.update_one({'_id': user_id}, {'$set': {'verify_status': verify}})

async def full_userbase():
    return [doc['_id'] async for doc in user_data.find()]

async def del_user(user_id: int):
    await user_data.delete_one({'_id': user_id})

async def add_referral(referrer_id: int, referred_id: int):
    await referral_data.insert_one({
        'referrer_id': referrer_id,
        'referred_id': referred_id,
        'timestamp': time.time()
    })

async def has_been_referred(user_id: int):
    return bool(await referral_data.find_one({'referred_id': user_id}))

async def get_referral_count(user_id: int):
    return await referral_data.count_documents({'referrer_id': user_id})

async def get_referral_days() -> int:
    doc = await settings_data.find_one({'_id': 'referral_days'})
    return doc.get('value', 3) if doc else 3

async def set_referral_days(days: int):
    await settings_data.update_one(
        {'_id': 'referral_days'}, {'$set': {'value': days}}, upsert=True
    )

# ── Generic helpers ──────────────────────────────────────────────────────────

async def get_setting(key, default=None):
    doc = await settings_data.find_one({'_id': key})
    return doc.get('value', default) if doc else default

async def set_setting(key, value):
    await settings_data.update_one(
        {'_id': key}, {'$set': {'value': value}}, upsert=True
    )

def _config_bool(value):
    if isinstance(value, bool):
        return value
    return str(value).lower() in ("true", "1", "yes", "on")

async def get_bool_setting(key, default=False):
    return _config_bool(await get_setting(key, default))

async def toggle_bool_setting(key, default=False):
    new_value = not await get_bool_setting(key, default)
    await set_setting(key, new_value)
    return new_value

# ── Force Subscribe ──────────────────────────────────────────────────────────

async def is_force_sub_enabled():
    return await get_bool_setting(FORCE_SUB_ENABLED_KEY, True)

async def toggle_force_sub_enabled():
    return await toggle_bool_setting(FORCE_SUB_ENABLED_KEY, True)

async def get_force_sub_channels(kind='custom'):
    key = REQUEST_FORCE_SUB_CHANNELS_KEY if kind == 'request' else FORCE_SUB_CHANNELS_KEY
    channels = await get_setting(key, None)
    if channels is None:
        channels = []
        await set_setting(key, channels)
    return channels if isinstance(channels, list) else []

async def add_force_sub_channel(kind, channel_id, title=None, invite_link=None):
    channels = await get_force_sub_channels(kind)
    key_str = str(channel_id)
    channels = [c for c in channels if str(c.get('id')) != key_str]
    entry = {'id': key_str, 'title': title or key_str}
    if invite_link:
        entry['invite_link'] = invite_link
    channels.append(entry)
    key = REQUEST_FORCE_SUB_CHANNELS_KEY if kind == 'request' else FORCE_SUB_CHANNELS_KEY
    await set_setting(key, channels)

async def remove_force_sub_channel(kind, channel_id):
    channels = await get_force_sub_channels(kind)
    key = REQUEST_FORCE_SUB_CHANNELS_KEY if kind == 'request' else FORCE_SUB_CHANNELS_KEY
    await set_setting(key, [c for c in channels if str(c.get('id')) != str(channel_id)])

async def get_all_force_sub_channels():
    return (await get_force_sub_channels('custom')) + (await get_force_sub_channels('request'))

async def get_force_sub_message():
    return await get_setting(FORCE_SUB_MESSAGE_KEY, FORCE_MSG)

async def set_force_sub_message(message):
    await set_setting(FORCE_SUB_MESSAGE_KEY, message)

async def add_force_join_request(channel_id, user_id):
    await force_join_request_data.update_one(
        {'channel_id': str(channel_id), 'user_id': int(user_id)},
        {'$set': {'requested_at': time.time()}},
        upsert=True
    )

async def has_force_join_request(channel_id, user_id):
    return bool(await force_join_request_data.find_one({
        'channel_id': str(channel_id), 'user_id': int(user_id)
    }))

# ── Premium ──────────────────────────────────────────────────────────────────

async def get_premium_text():
    return await get_setting(PREMIUM_TEXT_KEY, PAYMENT_TEXT)

async def get_premium_qr():
    return await get_setting(PREMIUM_QR_KEY, PAYMENT_QR)

async def set_premium_plan(text, qr):
    await set_setting(PREMIUM_TEXT_KEY, text)
    await set_setting(PREMIUM_QR_KEY, qr)

async def is_premium_enabled():
    return await get_bool_setting(PREMIUM_ENABLED_KEY, True)

async def toggle_premium_enabled():
    return await toggle_bool_setting(PREMIUM_ENABLED_KEY, True)

# ── Shortners (dynamic list) ─────────────────────────────────────────────────

async def get_shortners_list():
    shortners = await get_setting(SHORTNERS_LIST_KEY, None)
    if shortners is None:
        # Migrate from legacy keys
        url1  = await get_setting(VERIFY_SHORTLINK_URL_KEY, SHORTLINK_URL) or SHORTLINK_URL
        api1  = await get_setting(VERIFY_SHORTLINK_API_KEY, SHORTLINK_API) or SHORTLINK_API
        tut1  = await get_setting(VERIFY_TUTORIAL_KEY, TUT_VID) or TUT_VID
        hrs1  = int(await get_setting(VERIFY_TIME_HOURS_KEY, max(int(VERIFY_EXPIRE / 3600), 1)))
        en1   = _config_bool(await get_setting(VERIFY1_ENABLED_KEY, True))
        shortners = [{'url': url1, 'api': api1, 'tutorial': tut1, 'hours': hrs1, 'enabled': en1}]
        url2 = await get_setting(VERIFY2_SHORTLINK_URL_KEY, '')
        if url2:
            shortners.append({
                'url': url2,
                'api': await get_setting(VERIFY2_SHORTLINK_API_KEY, '') or '',
                'tutorial': await get_setting(VERIFY2_TUTORIAL_KEY, '') or '',
                'hours': int(await get_setting(VERIFY2_TIME_HOURS_KEY, 24)),
                'enabled': _config_bool(await get_setting(VERIFY2_ENABLED_KEY, False)),
            })
        await set_setting(SHORTNERS_LIST_KEY, shortners)
    return shortners if isinstance(shortners, list) else []

async def save_shortners_list(shortners):
    await set_setting(SHORTNERS_LIST_KEY, shortners)

async def add_shortner(url, api, tutorial='', hours=24):
    shortners = await get_shortners_list()
    shortners.append({'url': url, 'api': api, 'tutorial': tutorial or '', 'hours': int(hours), 'enabled': True})
    await save_shortners_list(shortners)
    return len(shortners) - 1

async def update_shortner(idx, **kwargs):
    shortners = await get_shortners_list()
    if 0 <= idx < len(shortners):
        shortners[idx].update(kwargs)
        await save_shortners_list(shortners)

async def delete_shortner(idx):
    shortners = await get_shortners_list()
    if 0 <= idx < len(shortners):
        shortners.pop(idx)
        await save_shortners_list(shortners)

async def toggle_shortner_enabled(idx):
    shortners = await get_shortners_list()
    if 0 <= idx < len(shortners):
        shortners[idx]['enabled'] = not shortners[idx].get('enabled', True)
        await save_shortners_list(shortners)
        return shortners[idx]['enabled']
    return False

# ── Legacy compat wrappers (used by start.py, kept for compatibility) ────────

async def get_verify_shortlink_url():
    shortners = await get_shortners_list()
    enabled = [s for s in shortners if s.get('enabled', True)]
    return (enabled[0] if enabled else shortners[0] if shortners else {}).get('url', SHORTLINK_URL)

async def get_verify_shortlink_api():
    shortners = await get_shortners_list()
    enabled = [s for s in shortners if s.get('enabled', True)]
    return (enabled[0] if enabled else shortners[0] if shortners else {}).get('api', SHORTLINK_API)

async def get_verify_tutorial():
    shortners = await get_shortners_list()
    enabled = [s for s in shortners if s.get('enabled', True)]
    return (enabled[0] if enabled else shortners[0] if shortners else {}).get('tutorial', TUT_VID) or TUT_VID

async def get_verify_time_hours():
    shortners = await get_shortners_list()
    enabled = [s for s in shortners if s.get('enabled', True)]
    return int((enabled[0] if enabled else shortners[0] if shortners else {}).get('hours', max(int(VERIFY_EXPIRE / 3600), 1)))

async def get_verify_time_seconds():
    return int(await get_verify_time_hours()) * 3600

async def get_verify_required_count():
    shortners = await get_shortners_list()
    return max(len([s for s in shortners if s.get('enabled', True)]), 1)

# ── Verify mode & global toggle ──────────────────────────────────────────────

async def get_verify_mode():
    return await get_setting(VERIFY_MODE_KEY, 'series')

async def toggle_verify_mode():
    current = await get_verify_mode()
    new_mode = 'parallel' if current == 'series' else 'series'
    await set_setting(VERIFY_MODE_KEY, new_mode)
    return new_mode

async def is_verify_enabled():
    return await get_bool_setting(VERIFY_ENABLED_KEY, IS_VERIFY)

async def toggle_verify_enabled():
    return await toggle_bool_setting(VERIFY_ENABLED_KEY, IS_VERIFY)

# ── Auto delete ──────────────────────────────────────────────────────────────

async def is_auto_delete_enabled():
    return await get_bool_setting(AUTO_DELETE_ENABLED_KEY, AUTO_DELETE)

async def toggle_auto_delete_enabled():
    return await toggle_bool_setting(AUTO_DELETE_ENABLED_KEY, AUTO_DELETE)

async def get_auto_delete_seconds():
    return int(await get_setting(AUTO_DELETE_SECONDS_KEY, DELETE_AFTER))

async def set_auto_delete_seconds(seconds):
    await set_setting(AUTO_DELETE_SECONDS_KEY, int(seconds))

async def get_notification_seconds():
    return int(await get_setting(NOTIFICATION_SECONDS_KEY, NOTIFICATION_TIME))

async def set_notification_seconds(seconds):
    await set_setting(NOTIFICATION_SECONDS_KEY, int(seconds))

async def is_get_again_enabled():
    return await get_bool_setting(GET_AGAIN_KEY, bool(GET_AGAIN))

async def toggle_get_again_enabled():
    return await toggle_bool_setting(GET_AGAIN_KEY, bool(GET_AGAIN))

# ── Protect content ──────────────────────────────────────────────────────────

async def is_protect_content_enabled():
    return await get_bool_setting(PROTECT_CONTENT_KEY, PROTECT_CONTENT)

async def toggle_protect_content_enabled():
    return await toggle_bool_setting(PROTECT_CONTENT_KEY, PROTECT_CONTENT)

# ── Refer & Earn ─────────────────────────────────────────────────────────────

async def is_refer_enabled():
    return await get_bool_setting(REFER_ENABLED_KEY, True)

async def toggle_refer_enabled():
    return await toggle_bool_setting(REFER_ENABLED_KEY, True)

# ── Bot messages (custom caption & start message) ────────────────────────────

async def get_custom_caption():
    return await get_setting(CUSTOM_CAPTION_KEY, CUSTOM_CAPTION)

async def set_custom_caption(caption):
    await set_setting(CUSTOM_CAPTION_KEY, caption)

async def get_start_message():
    return await get_setting(START_MESSAGE_KEY, START_MSG)

async def set_start_message(msg):
    await set_setting(START_MESSAGE_KEY, msg)


# ── DB Channel override ───────────────────────────────────────────────────────

async def get_db_channel_id():
    """Return the MongoDB-overridden DB channel ID, or None if not set."""
    val = await get_setting(DB_CHANNEL_KEY, None)
    return int(val) if val is not None else None

async def set_db_channel_id(channel_id: int):
    await set_setting(DB_CHANNEL_KEY, channel_id)

async def reset_db_channel_id():
    await settings_data.delete_one({'_id': DB_CHANNEL_KEY})


# ── Ban system ────────────────────────────────────────────────────────────────

async def ban_user(user_id: int):
    await user_data.update_one(
        {'_id': user_id},
        {'$set': {'banned': True}},
        upsert=True,
    )

async def unban_user(user_id: int):
    await user_data.update_one(
        {'_id': user_id},
        {'$set': {'banned': False}},
    )

async def is_user_banned(user_id: int) -> bool:
    user = await user_data.find_one({'_id': user_id})
    return bool(user and user.get('banned', False))
