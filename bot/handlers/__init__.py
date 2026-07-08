from aiogram import Dispatcher

from bot.handlers import (
    admin_broadcast,
    admin_channel,
    admin_fields,
    admin_menu,
    admin_stats,
    user,
)


def register_all_routers(dp: Dispatcher) -> None:
    # Admin routers first so admin-only commands/callbacks are not swallowed
    # by the more permissive user router.
    dp.include_router(admin_menu.router)
    dp.include_router(admin_stats.router)
    dp.include_router(admin_broadcast.router)
    dp.include_router(admin_channel.router)
    dp.include_router(admin_fields.router)
    dp.include_router(user.router)
