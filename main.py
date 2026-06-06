import asyncio
from api.api import bot, dp
import dispatcher.dispatcher
import dispatcher.keyboards
import music.music

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())