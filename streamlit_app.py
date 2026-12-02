"""Cairn Demand lab: a what-if demand and pricing simulator for a fictional outdoor retailer.

A forecasting app: the value is the computation, and it runs in Python
next to the data. Every lever change reruns a Monte Carlo simulation of the
season (thousands of simulated futures with demand, price, and elasticity
uncertainty), a lever sensitivity analysis, a price-response curve, and a
profit surface. The interface and the computation are the same code.

Demonstrates:
- Scenario levers in the sidebar, bound to the URL with ``bind="query-params"``,
  so every scenario is a shareable link, plus a reset callback
- Layout-first loading: ``st.skeleton`` holds each card at its final size while
  ``@st.fragment(parallel=True)`` fragments load, and ``st.cache_data`` makes
  repeat scenarios instant
- ``st.echarts_chart`` for a forecast fan chart, an outcome distribution, a
  tornado chart, a price-response curve, and a clickable profit heatmap whose
  ``on_select`` callback applies the clicked levers
- ``st.metric`` cards with sparklines, a plain-language forecast brief, and a
  scenario comparison with ``ButtonColumn`` row actions and an ECharts boxplot
- ``@st.dialog`` to save scenarios, ``st.download_button``, and a warm
  editorial light/dark theme (serif headings, paper tones, pill buttons) with a
  CVD-checked chart palette

All data is synthetic. Replace ``model.load_history`` with your own query and
fit the ``Product`` parameters from it.
"""

from pathlib import Path

from utils import i18n, model, ui

import streamlit as st

st.set_page_config(
    page_title="需求预测实验室",
    page_icon=":material/model_training:",
    layout="wide",
)

STATIC = Path(__file__).parent / "static"
st.html(STATIC / "streamlit-zh.html", unsafe_allow_javascript=True)
logo_variant = "dark" if st.context.theme.type == "dark" else "light"
st.logo(
    STATIC / f"logo-{logo_variant}.svg", icon_image=STATIC / "icon.svg", size="large"
)

page = st.navigation(
    [
        st.Page(
            "app_pages/forecast.py",
            title="需求预测",
            icon=":material/insights:",
            default=True,
        ),
        st.Page(
            "app_pages/pricing.py",
            title="定价分析",
            icon=":material/sell:",
            url_path="pricing",
        ),
        st.Page(
            "app_pages/scenarios.py",
            title="场景对比",
            icon=":material/compare_arrows:",
            url_path="scenarios",
        ),
    ],
    position="top",
)
i18n.restore_shared_options()

# The entrypoint draws the title, the product toolbar, and the levers, so every
# page shares them. Each lever is bound to the URL.
with st.container(horizontal=True, vertical_alignment="center"):
    with st.container(gap=None):
        st.title(page.title, icon=page.icon, anchor=False)
        summary = st.empty()
    save = st.button("保存场景", icon=":material/bookmark_add:", key="save")
    st.button(
        "重置参数",
        icon=":material/restart_alt:",
        type="tertiary",
        on_click=ui.reset_levers,
        help="恢复基准计划的标价、营销预算和供货量，并取消促销。",
    )

product = st.segmented_control(
    "产品线",
    list(model.PRODUCTS),
    default="Jackets",
    required=True,
    key="product",
    bind="query-params",
    on_change=ui.reset_levers,
    format_func=i18n.option_formatter("product"),
    label_visibility="collapsed",
)
plan = ui.plan_settings(product)
item = model.PRODUCTS[product]

with st.sidebar:
    st.markdown("**场景参数**")
    st.slider(
        "相对标价",
        min_value=model.PRICE_RANGE[0],
        max_value=model.PRICE_RANGE[1],
        value=plan["price"],
        step=1,
        format="%+d%%",
        key="price",
        bind="query-params",
        help=f"标价为 ${item.price:,.0f}。",
    )
    promo = st.slider(
        "促销折扣",
        min_value=model.PROMO_RANGE[0],
        max_value=model.PROMO_RANGE[1],
        value=plan["promo"],
        step=5,
        format="减 %d%%",
        key="promo",
        bind="query-params",
    )
    st.select_slider(
        "促销周",
        model.WEEK_LABELS,
        value=plan["window"],
        key="window",
        bind="query-params",
        disabled=promo == 0,
        format_func=i18n.option_formatter("window"),
        help="日期为每周起始日。黑色星期五在 11 月 23 日当周。",
    )
    st.slider(
        "每周营销预算",
        min_value=model.MARKETING_RANGE[0],
        max_value=model.MARKETING_RANGE[1],
        value=plan["marketing"],
        step=2.5,
        format="%.1f 千美元",
        key="marketing",
        bind="query-params",
        help=f"基准计划每周营销预算为 {item.marketing:g} 千美元。",
    )
    st.slider(
        "每周供货量",
        min_value=model.SUPPLY_RANGE[0],
        max_value=model.SUPPLY_RANGE[1],
        value=plan["supply"],
        step=5,
        format="计划的 %d%%",
        key="supply",
        bind="query-params",
        help=f"基准计划每周供货 {item.supply:,} 件。",
    )
    with st.expander("模型设置", icon=":material/tune:"):
        st.segmented_control(
            "需求不确定性",
            list(model.UNCERTAINTY),
            default="Normal",
            required=True,
            key="uncertainty",
            bind="query-params",
            format_func=i18n.option_formatter("uncertainty"),
        )
        st.segmented_control(
            "模拟次数",
            list(model.SIMULATIONS),
            default="5k",
            required=True,
            key="simulations",
            bind="query-params",
            format_func=i18n.option_formatter("simulations"),
            help="每个场景模拟的销售季数量。次数越多，结果越平滑，计算也越久。",
        )
    st.caption("场景参数保存在网址中，可通过链接分享。")

levers = ui.current_levers()
summary.caption(
    f"{ui.product_description(product)} · {ui.describe_levers(levers)} · "
    + f"自 {model.AS_OF.year} 年 {model.AS_OF.month} 月 {model.AS_OF.day} 日起，共 {model.HORIZON} 周"
)
if save:
    ui.save_scenario_dialog(levers)

page.run()
