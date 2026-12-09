from aiogram.filters.callback_data import CallbackData


class LangCB(CallbackData, prefix="lang"):
    code: str


class ShopCB(CallbackData, prefix="shop"):
    shop_id: int


class BookingServiceCB(CallbackData, prefix="bsvc"):
    shop_id: int
    kind: str  # beard | hair | hair_beard
    duration: int


class MonthCB(CallbackData, prefix="mon"):
    shop_id: int
    ym: str  # YYYY-MM


class DayCB(CallbackData, prefix="day"):
    shop_id: int
    day: str  # YYYY-MM-DD


class TimeCB(CallbackData, prefix="tm"):
    shop_id: int
    day: str  # YYYY-MM-DD
    hhmm: str  # HHMM


class DecideCB(CallbackData, prefix="dec"):
    booking_id: int
    action: str  # ok | no


class SACB(CallbackData, prefix="sa"):
    action: str  # add_shop | assign | remove_partner | remove_shop


class PartnerActionCB(CallbackData, prefix="pact"):
    action: str  # inspect | delete
    partner_id: int


class SAShopCB(CallbackData, prefix="sashop"):
    shop_id: int


class SADeleteShopCB(CallbackData, prefix="sadelshop"):
    shop_id: int
    action: str  # confirm | cancel


class ShopHourCB(CallbackData, prefix="shour"):
    hour: int


class HistoryCB(CallbackData, prefix="hist"):
    period: str  # today | week | month
    shop_id: int


class HistoryShopCB(CallbackData, prefix="histshop"):
    shop_id: int


class ScheduleHourCB(CallbackData, prefix="schhour"):
    hour: int


class WeekDayCB(CallbackData, prefix="weekday"):
    day: int  # Monday=0 ... Sunday=6


class ClosedDateCB(CallbackData, prefix="closed"):
    day: str  # YYYY-MM-DD
