# https://t.me/Ultroid_Official/524


from aiohttp import web
from plugins import web_server
import pyromod.listen
from pyrogram import Client
from pyrogram.enums import ParseMode
import sys
from datetime import datetime
from config import API_HASH, APP_ID, LOGGER, TG_BOT_TOKEN, TG_BOT_WORKERS, CHANNEL_ID, PORT
from database.database import get_db_channel_id
import pyrogram.utils

pyrogram.utils.MIN_CHAT_ID = -999999999999
pyrogram.utils.MIN_CHANNEL_ID = -100999999999999

name ="""By @ultroid_official From Telegram"""


class Bot(Client):
    def __init__(self):
        super().__init__(
            name="Bot",
            api_hash=API_HASH,
            api_id=APP_ID,
            plugins={
                "root": "plugins"
            },
            workers=TG_BOT_WORKERS,
            bot_token=TG_BOT_TOKEN
        )
        self.LOGGER = LOGGER

    async def start(self):
        await super().start()
        usr_bot_me = await self.get_me()
        self.uptime = datetime.now()

        # Prefer MongoDB-overridden channel ID; fall back to env var (0 = not set)
        saved_channel_id = await get_db_channel_id()
        effective_channel_id = saved_channel_id if saved_channel_id is not None else (CHANNEL_ID or None)
        self.db_channel = None
        self.default_channel_id = CHANNEL_ID or None
        if effective_channel_id:
            try:
                db_channel = await self.get_chat(effective_channel_id)
                self.db_channel = db_channel
                test = await self.send_message(chat_id=db_channel.id, text="Test Message")
                await test.delete()
            except Exception as e:
                self.LOGGER(__name__).warning(e)
                self.LOGGER(__name__).warning(
                    f"⚠️ Cannot connect to DB channel {effective_channel_id}. "
                    "Make sure the bot is an admin there. Set a new channel from the admin panel."
                )
        else:
            self.LOGGER(__name__).warning(
                "⚠️ No DB channel configured. Bot will start but file storage is disabled "
                "until you set a channel from the admin panel."
            )

        self.set_parse_mode(ParseMode.HTML)
        self.LOGGER(__name__).info(f"Bot Running..!\n\nCreated by \nhttps://t.me/ultroid_official")
        self.LOGGER(__name__).info(f""" \n\n 
        bot running...!
(っ◔◡◔)っ ♥ ULTROIDOFFICIAL ♥
░╚════╝░░╚════╝░╚═════╝░╚══════╝
                                         """)
        self.username = usr_bot_me.username
        #web-response
        app = web.AppRunner(await web_server())
        await app.setup()
        bind_address = "0.0.0.0"
        await web.TCPSite(app, bind_address, PORT).start()

    async def stop(self, *args):
        await super().stop()
        self.LOGGER(__name__).info("Bot stopped , https://t.me/ultroid_official.")
            





# https://t.me/Ultroid_Official/524
