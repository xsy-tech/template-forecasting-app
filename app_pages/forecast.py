"""Forecast: the simulated season under the current levers, compared with the plan.

The main script paints the layout first: card frames, titles, and an
``st.skeleton`` sized like each card's content. Each card is an
``@st.fragment(parallel=True)``, so the cards load concurrently. They share
one cached simulation per scenario, so a lever change computes it once.
"""

from typing import Literal

import numpy as np
from utils import charts, i18n, model, ui

import streamlit as st

KPI_HEIGHT = 178
FAN_HEIGHT = 380
CARD_HEIGHT = 270
KPIS: dict[str, tuple[str, str, str, Literal["line", "bar", "area"], str]] = {
    "units": (
        "销量",
        ":material/shopping_bag:",
        "sales_p50",
        "bar",
        "未来 26 周销量的中位数（P50），销量受供货量限制。",
    ),
    "revenue": (
        "营收",
        ":material/payments:",
        "revenue_p50",
        "area",
        "扣除促销折扣后的销售季营收中位数（P50）。",
    ),
    "profit": (
        "利润",
        ":material/savings:",
        "profit_p50",
        "area",
        "营收减去商品成本和营销支出后的中位数（P50）。",
    ),
    "stockout_risk": (
        "缺货风险",
        ":material/inventory_2:",
        "stockout_risk",
        "bar",
        "至少一周需求超过供货量的模拟销售季占比。迷你图显示每周的风险。",
    ),
}

levers = ui.current_levers()


@st.fragment(parallel=True)
def kpi_card(kpi: str, levers: model.Levers) -> None:
    forecast = model.simulate(levers)
    current, plan = forecast.summary, model.simulate(model.plan_for(levers)).summary
    label, icon, column, chart_type, help = KPIS[kpi]
    if kpi == "stockout_risk":
        value = f"{current.stockout_risk:.0%}"
        change = (current.stockout_risk - plan.stockout_risk) * 100
        delta = f"{change:+.0f} 个百分点"
    else:
        value = (
            f"{current.units:,.0f}"
            if kpi == "units"
            else ui.money(getattr(current, kpi))
        )
        change = ui.pct_change(getattr(current, kpi), getattr(plan, kpi))
        delta = ui.signed_pct(change)
    on_plan = abs(change) < 0.05
    st.metric(
        label,
        value,
        "与计划一致" if on_plan else delta,
        delta_color="gray"
        if on_plan
        else "inverse"
        if kpi == "stockout_risk"
        else "normal",
        delta_arrow="off" if on_plan else "auto",
        delta_description=None if on_plan else "较计划",
        icon=icon,
        chart_data=forecast.weekly[column],
        chart_type=chart_type,
        help=help,
        border=True,
        height=KPI_HEIGHT,
    )


@st.fragment(parallel=True)
def fan_card(levers: model.Levers) -> None:
    """The weekly forecast with its own Units / Revenue control."""
    with st.container(border=True, height="stretch"):
        controls = ui.card_header(
            "每周预测",
            f"{levers.simulations:,} 次销售季模拟的中位数和 50% / 80% 区间",
        )
        labels = {"Units": "销量", "Revenue": "营收"}
        metric = controls.segmented_control(
            "指标",
            labels,
            default="Units",
            required=True,
            key="fan_metric",
            format_func=labels.__getitem__,
            label_visibility="collapsed",
        )
        with st.skeleton(height=FAN_HEIGHT):
            history = model.load_history(levers.product)
            st.echarts_chart(
                charts.fan_chart(
                    history,
                    model.simulate(levers),
                    metric=metric,
                    promo=levers.promo_window if levers.promo_discount else None,
                ),
                height=FAN_HEIGHT,
                alt=(
                    f"{i18n.PRODUCT_NAMES[levers.product]}每周"
                    f"{'销量' if metric == 'Units' else '营收'}预测，含预测区间、近期实绩和去年同期数据"
                ),
            )


@st.fragment(parallel=True)
def brief_body(levers: model.Levers) -> None:
    with st.container(gap="medium"):
        for icon, text in ui.brief(levers):
            with st.container(horizontal=True, gap="small", wrap=False):
                st.markdown(f":primary[{icon}]", width="content")
                st.markdown(text)


@st.fragment(parallel=True)
def outcomes_chart(levers: model.Levers) -> None:
    forecast = model.simulate(levers)
    target = model.revenue_target(levers)
    st.echarts_chart(
        charts.outcome_histogram(forecast.outcomes, target),
        height=CARD_HEIGHT,
        alt=f"模拟销售季营收分布及 {ui.money(target)} 营收目标",
    )


@st.fragment(parallel=True)
def tornado_chart(levers: model.Levers) -> None:
    st.echarts_chart(
        charts.tornado(model.sensitivity(levers)),
        height=CARD_HEIGHT,
        alt="上调或下调各项参数对销售季利润中位数的影响",
    )


with st.container(horizontal=True):
    for kpi in KPIS:
        with st.skeleton(height=KPI_HEIGHT):
            kpi_card(kpi, levers)

fan_col, brief_col = st.columns([3, 2])
with fan_col:
    fan_card(levers)
with brief_col.container(border=True, height="stretch"):
    ui.card_header(
        "预测摘要",
        "当前场景的模拟结果解读",
        help="与图表使用相同的模拟数据，包含基准计划、取消促销的场景和参数敏感性分析。",
    )
    with st.skeleton(height=FAN_HEIGHT - 20):
        brief_body(levers)

outcomes_col, tornado_col = st.columns(2)
with outcomes_col.container(border=True, height="stretch"):
    target = model.revenue_target(levers)
    beat = float(np.mean(model.simulate(levers).outcomes["revenue"] >= target))
    ui.card_header(
        "销售季营收分布",
        f"{beat:.0%} 的模拟销售季达到 {ui.money(target)} 的营收目标",
        help="营收目标为基准计划营收中位数上浮 4%。",
    )
    with st.skeleton(height=CARD_HEIGHT):
        outcomes_chart(levers)
with tornado_col.container(border=True, height="stretch"):
    ui.card_header(
        "影响利润的因素",
        "上调或下调各项参数后，利润中位数的变化",
        help=(
            "价格 ±5 个百分点，促销折扣 ±10 个百分点，营销预算 ×0.5 / ×1.5，"
            "供货比例 ±15 个百分点。每次测试使用相同的随机样本来衡量参数变化的影响。"
        ),
    )
    with st.skeleton(height=CARD_HEIGHT):
        tornado_chart(levers)
