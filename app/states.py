from aiogram.fsm.state import State, StatesGroup


class InspectionFlow(StatesGroup):
    choosing_scenario = State()
    accident_guilt = State()
    plate_digits = State()
    plate_select = State()
    plate_photo = State()
    plate_confirm = State()
    plate_text = State()
    dashboard_photo = State()
    damage_question = State()
    damage_photos = State()
    damage_description = State()
    score = State()
    score_comment = State()
    driver_remarks = State()
    driver_remarks_comment = State()
    lamps_question = State()
    lamps_select = State()
    lamps_other = State()
    kit_question = State()
    kit_select = State()
    roof_light = State()
    tire_type = State()
    tire_photo = State()
    tire_score = State()
    tire_comment = State()
    publishing = State()


class ExportFlow(StatesGroup):
    custom_period = State()
    inspection_custom_period = State()
    problem_custom_period = State()
    charge_custom_period = State()
    charge_edit_case_id = State()


class TireCampaignFlow(StatesGroup):
    waiting_list_file = State()


class CorrectionFlow(StatesGroup):
    plate_text = State()
