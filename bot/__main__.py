import asyncio
import logging

from bot.app import main

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, asyncio.CancelledError):
        logging.getLogger("barber_bot").info("Bot to'xtatildi.")
