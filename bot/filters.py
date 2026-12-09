from aiogram.filters import Filter
from aiogram.types import Message

from bot.i18n import all_variants


class ButtonText(Filter):
    """Matches a reply-keyboard button label in any of the supported languages."""

    def __init__(self, key: str) -> None:
        self.variants = all_variants(key)

    async def __call__(self, message: Message) -> bool:
        return (message.text or "") in self.variants


class HasRole(Filter):
    """Passes only when the current user's role is one of the given roles."""

    def __init__(self, *roles: str) -> None:
        self.roles = roles

    async def __call__(self, obj, role: str = "user") -> bool: # type: ignore
        return role in self.roles
