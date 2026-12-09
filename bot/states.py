from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    await_address = State()
    await_shop = State()
    await_service = State()
    await_month = State()
    await_day = State()
    await_time = State()


class AddShopStates(StatesGroup):
    name = State()
    address = State()
    district = State()
    open_hour = State()
    close_hour = State()
    location = State()


class AssignAdminStates(StatesGroup):
    shop = State()
    admin_id = State()


class RemovePartnerStates(StatesGroup):
    shop = State()
    partners = State()


class RemoveShopStates(StatesGroup):
    shop = State()
    confirm = State()


class ScheduleStates(StatesGroup):
    start_hour = State()
    end_hour = State()
    off_day = State()
