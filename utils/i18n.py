"""Display strings and localized labels for scenario widgets."""

from collections.abc import Callable

import streamlit as st

from utils import model

PRODUCT_NAMES = {"Jackets": "夹克", "Boots": "登山靴", "Tents": "帐篷", "Daypacks": "背包"}
PRODUCT_DESCRIPTIONS = {
    "Jackets": "保暖夹克",
    "Boots": "徒步登山靴",
    "Tents": "背包旅行帐篷",
    "Daypacks": "一日徒步背包",
}
LEVER_NAMES = {
    "Price": "价格",
    "Promo discount": "促销折扣",
    "Marketing": "营销预算",
    "Supply": "供货量",
}

_OPTIONS = {
    "product": PRODUCT_NAMES,
    "window": {
        label: f"{week.month}月{week.day}日"
        for label, week in zip(model.WEEK_LABELS, model.forecast_weeks())
    },
    "uncertainty": {"Low": "低", "Normal": "中等", "High": "高"},
    "simulations": {"1k": "1千次", "5k": "5千次", "20k": "2万次"},
}


def option_label(key: str, value: str) -> str:
    return _OPTIONS[key][value]


def option_formatter(key: str) -> Callable[[str], str]:
    return _OPTIONS[key].__getitem__


def restore_shared_options() -> None:
    """Convert legacy English options to the widget labels used by Streamlit."""
    st.query_params.pop("lang", None)
    changed = False
    for key, labels in _OPTIONS.items():
        if key in st.session_state:
            continue
        values = st.query_params.get_all(key)
        localized = [labels.get(value, value) for value in values]
        if localized != values:
            st.query_params[key] = localized
            changed = True
    if changed:
        # Bound widgets read the URL snapshot at the start of a run.
        st.rerun()


def lever_name(name: str) -> str:
    return LEVER_NAMES[name]


def lever_setting(setting: str) -> str:
    return setting.replace("% off", "% 优惠").replace("k/wk", " 千美元/周")
