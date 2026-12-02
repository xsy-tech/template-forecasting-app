"""Shared UI pieces for Cairn Demand lab: levers, cards, formatting, and the brief."""

from __future__ import annotations

from dataclasses import replace
from enum import Enum
from typing import TYPE_CHECKING, TypedDict

import numpy as np

import streamlit as st
from utils import i18n, model

if TYPE_CHECKING:
    import pandas as pd

    from streamlit.delta_generator import DeltaGenerator


def money(value: float) -> str:
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1e6:
        return f"{sign}${value / 1e6:.2f}M"
    if value >= 1e3:
        return f"{sign}${value / 1e3:.0f}k"
    return f"{sign}${value:.0f}"


def signed_money(value: float) -> str:
    return f"+{money(value)}" if value >= 0 else money(value)


def pct_change(new: float, old: float) -> float:
    return (new - old) / abs(old) * 100 if old else 0.0


def signed_pct(value: float) -> str:
    return f"{value:+.1f}%"


def product_description(product: str) -> str:
    return i18n.PRODUCT_DESCRIPTIONS[product]


def describe_levers(levers: model.Levers) -> str:
    parts = [f"价格 {levers.price_change:+d}%" if levers.price_change else "按标价"]
    if levers.promo_discount:
        start, end = (
            i18n.option_label("window", model.WEEK_LABELS[week])
            for week in levers.promo_window
        )
        window = start if start == end else f"{start}–{end}"
        parts.append(f"{window} 促销减 {levers.promo_discount}%")
    parts.append(f"每周营销 {levers.marketing:g} 千美元")
    if levers.supply != 100:
        parts.append(f"供货量为计划的 {levers.supply}%")
    return " · ".join(parts)


# Widget keys of the levers. They're bound to the URL, so every scenario is a link.
LEVER_KEYS = ("price", "promo", "window", "marketing", "supply")


class LeverSettings(TypedDict):
    price: int
    promo: int
    window: tuple[str, str]
    marketing: float
    supply: int


def plan_settings(product: str) -> LeverSettings:
    """Widget values of the plan for ``product``."""
    start, end = model.DEFAULT_WINDOW
    return {
        "price": 0,
        "promo": 0,
        "window": (model.WEEK_LABELS[start], model.WEEK_LABELS[end]),
        "marketing": float(model.PRODUCTS[product].marketing),
        "supply": 100,
    }


def reset_levers() -> None:
    # Bound widgets are reset by assigning their keys in a callback.
    for key, value in plan_settings(st.session_state.product).items():
        st.session_state[key] = value


def apply_levers(levers: model.Levers) -> None:
    """Set the lever widgets to ``levers``. Call it from a callback."""
    st.session_state.product = levers.product
    st.session_state.price = levers.price_change
    st.session_state.promo = levers.promo_discount
    st.session_state.window = tuple(
        model.WEEK_LABELS[week] for week in levers.promo_window
    )
    st.session_state.marketing = levers.marketing
    st.session_state.supply = levers.supply


def current_levers() -> model.Levers:
    """The scenario set by the lever widgets in the entrypoint."""
    state = st.session_state
    start, end = state.window
    return model.Levers(
        product=state.product,
        price_change=int(state.price),
        promo_discount=int(state.promo),
        promo_window=(model.WEEK_LABELS.index(start), model.WEEK_LABELS.index(end)),
        marketing=float(state.marketing),
        supply=int(state.supply),
        uncertainty=state.uncertainty,
        simulations=model.SIMULATIONS[state.simulations],
    )


def card_header(
    title: str, caption: str | None = None, *, help: str | None = None
) -> DeltaGenerator:
    """Render a card title row and return a right-aligned container for controls."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        with st.container(gap=None):
            st.markdown(f"**{title}**", help=help)
            if caption:
                st.caption(caption)
        controls = st.container(
            horizontal=True,
            horizontal_alignment="right",
            vertical_alignment="center",
            width="content",
        )
    return controls


class ExampleScenario(Enum):
    PLAN = ("Plan", "基准计划")
    HOLIDAY_PROMO = ("Holiday promo", "节日促销")
    PREMIUM_PRICE = ("Premium price", "高价策略")


def scenario_name(name: str | ExampleScenario) -> str:
    return name.value[1] if isinstance(name, ExampleScenario) else name


def default_scenarios(product: str) -> list[tuple[str | ExampleScenario, model.Levers]]:
    """Example scenarios for a product line, so the comparison page isn't empty."""
    levers = model.Levers(product=product, marketing=model.PRODUCTS[product].marketing)
    spend = model.PRODUCTS[product].marketing
    return [
        (ExampleScenario.PLAN, levers),
        (
            ExampleScenario.HOLIDAY_PROMO,
            replace(levers, promo_discount=20, marketing=spend * 1.4, supply=115),
        ),
        (
            ExampleScenario.PREMIUM_PRICE,
            replace(levers, price_change=8, marketing=spend * 1.2),
        ),
    ]


def saved_scenarios(product: str) -> list[tuple[str | ExampleScenario, model.Levers]]:
    """The scenarios saved for ``product`` in this session, in the order saved."""
    scenarios = st.session_state.setdefault("scenarios", {})
    if product not in scenarios:
        scenarios[product] = default_scenarios(product)
    return scenarios[product]


@st.dialog("保存场景", icon=":material/bookmark_add:")
def save_scenario_dialog(levers: model.Levers) -> None:
    summary = model.simulate(levers).summary
    st.caption(describe_levers(levers))
    st.markdown(
        (
            f"利润中位数为 **{money(summary.profit)}**，营收中位数为 "
            f"**{money(summary.revenue)}**，缺货风险为 **{summary.stockout_risk:.0%}**。"
        )
    )
    # A form submits on Enter or on the button, with the name already applied.
    with st.form("save_scenario_form", border=False):
        name = st.text_input(
            "场景名称",
            placeholder="例如：黑五促销",
            max_chars=40,
            required=True,
            key="scenario_name",
        )
        submitted = st.form_submit_button(
            "保存", type="primary", icon=":material/check:", key="save_confirm"
        )
    if submitted and name.strip():
        saved_scenarios(levers.product).append((name.strip(), levers))
        st.toast(f"已保存 **{name.strip()}**", icon=":material/bookmark_added:")
        st.rerun()


def brief(levers: model.Levers) -> list[tuple[str, str]]:
    """A plain-language read of the scenario, as (icon, Markdown) pairs.

    Every sentence comes from the same simulations as the charts: the plan,
    the scenario without its promo, and the lever sensitivity.
    """
    forecast = model.simulate(levers)
    summary = forecast.summary
    plan = model.simulate(model.plan_for(levers)).summary
    target = model.revenue_target(levers)
    lines: list[tuple[str, str]] = []

    profit_change = pct_change(summary.profit, plan.profit)
    if abs(profit_change) < 0.5:
        headline = f"利润与计划基本一致，为 **{money(summary.profit)}**"
    else:
        direction = "增加" if profit_change > 0 else "减少"
        color = "green" if profit_change > 0 else "red"
        headline = (
            f"利润为 **{money(summary.profit)}**，较计划"
            f":{color}[**{direction} {abs(profit_change):.1f}%**]"
        )
    p10, p90 = np.percentile(forecast.outcomes["units"], [10, 90])
    lines.append(
        (
            ":material/insights:",
            (
                f"{headline}。销售季销量中位数为 **{summary.units:,.0f} 件**"
                f"（80% 区间为 {p10:,.0f}–{p90:,.0f} 件）。"
            ),
        )
    )

    if levers.promo_discount:
        without = model.simulate(replace(levers, promo_discount=0)).summary
        promo_effect = summary.profit - without.profit
        start, end = (
            i18n.option_label("window", model.WEEK_LABELS[week])
            for week in levers.promo_window
        )
        window = start if start == end else f"{start}至{end}"
        verdict = (
            "新增销量足以弥补折扣成本。" if promo_effect > 0 else "新增销量未能弥补折扣成本，部分需求来自后续周的提前购买。"
        )
        lines.append(
            (
                ":material/sell:",
                (
                    f"{window}的 **{levers.promo_discount}% 促销折扣**使利润变化 "
                    f"**{signed_money(promo_effect)}**。{verdict}"
                ),
            )
        )

    if summary.stockout_weeks:
        weeks = "、".join(
            i18n.option_label("window", model.WEEK_LABELS[week])
            for week in summary.stockout_weeks
        )
        lines.append(
            (
                ":material/inventory_2:",
                (
                    f"以 **{weeks}** 为起始日的周，需求可能超过供货量。"
                    f"销售季未满足需求的中位数为 **{summary.lost_units:,.0f} 件**。"
                ),
            )
        )
    elif summary.stockout_risk >= 0.25:
        lines.append(
            (
                ":material/inventory_2:",
                f"至少有一周缺货的概率为 **{summary.stockout_risk:.0%}**。",
            )
        )
    else:
        lines.append(
            (
                ":material/inventory_2:",
                "在几乎所有模拟销售季中，供货都能满足需求。",
            )
        )

    beat = float((forecast.outcomes["revenue"] >= target).mean())
    lines.append(
        (
            ":material/flag:",
            f"达到 **{money(target)}** 营收目标的概率为 **{beat:.0%}**。",
        )
    )

    moves = model.sensitivity(levers)
    best = moves.melt(
        id_vars=["lever", "low_label", "high_label"],
        value_vars=["low", "high"],
        var_name="direction",
        value_name="profit",
    ).sort_values("profit", ascending=False)
    top = best.iloc[0]
    if top["profit"] > 0.002 * abs(summary.profit):
        setting = top["low_label"] if top["direction"] == "low" else top["high_label"]
        lines.append(
            (
                ":material/lightbulb:",
                (
                    f"最有效的单项调整是将 **{i18n.lever_name(top['lever'])}**设为 "
                    f"**{i18n.lever_setting(setting)}**，利润中位数可增加 "
                    f"**{signed_money(top['profit'])}**。"
                ),
            )
        )
    else:
        lines.append(
            (
                ":material/lightbulb:",
                "当前场景已接近这些参数能达到的最佳结果，单项调整的利润增幅有限。",
            )
        )
    return lines


def week_range_label(weekly: pd.DataFrame) -> str:
    first, last = weekly["week"].iloc[0], weekly["week"].iloc[-1]
    return f"{first:%b %-d, %Y} – {last:%b %-d, %Y}"
