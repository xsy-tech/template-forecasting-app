"""Pricing: where profit peaks as price and marketing change.

The price-response curve reruns the season simulation at every price from
-25% to +25%, and the profit surface at every price and marketing pair.
Clicking a cell of the surface applies its levers through the chart's
``on_select`` callback.
"""

import functools

from utils import charts, i18n, model, ui

import streamlit as st

CURVE_HEIGHT = 320
SURFACE_HEIGHT = 420
KPI_HEIGHT = 136

levers = ui.current_levers()
product = model.PRODUCTS[levers.product]


@st.fragment(parallel=True)
def best_price_metrics(levers: model.Levers) -> None:
    curve = model.price_response(levers)
    best = curve.loc[curve["profit"].idxmax()]
    now = curve.loc[curve["price_change"] == levers.price_change].iloc[0]
    with st.container(horizontal=True):
        st.metric(
            "利润最高的价格",
            f"${best['price']:,.0f}",
            f"较标价 {best['price_change']:+.0f}%",
            delta_color="off",
            delta_arrow="off",
            icon=":material/sell:",
            border=True,
            height=KPI_HEIGHT,
        )
        st.metric(
            "该价格下的利润",
            ui.money(best["profit"]),
            ui.signed_money(best["profit"] - now["profit"]),
            delta_description="较当前价格",
            icon=":material/savings:",
            border=True,
            height=KPI_HEIGHT,
        )
        st.metric(
            "该价格下的销量",
            f"{best['units']:,.0f}",
            ui.signed_pct(ui.pct_change(best["units"], now["units"])),
            delta_description="较当前价格",
            delta_color="off",
            icon=":material/shopping_bag:",
            border=True,
            height=KPI_HEIGHT,
        )
        st.metric(
            "需求价格弹性",
            f"{product.elasticity:.1f}",
            icon=":material/ssid_chart:",
            help=(
                f"价格上涨 1% 时，销量约下降 {abs(product.elasticity):.1f}%。"
                "模拟时将弹性在 ±12% 范围内调整，以反映拟合误差。"
            ),
            border=True,
            height=KPI_HEIGHT,
        )


@st.fragment(parallel=True)
def price_curve_chart(levers: model.Levers) -> None:
    st.echarts_chart(
        charts.price_curve(model.price_response(levers), levers.price_change),
        height=CURVE_HEIGHT,
        alt=(f"{i18n.PRODUCT_NAMES[levers.product]}在不同价格下的销售季利润中位数，" "标注了当前价格和利润最高的价格"),
    )


def apply_cell(key: str, levers: model.Levers) -> None:
    """Apply the price and marketing of the clicked surface cell."""
    surface = model.profit_surface(levers)
    indices = [
        index
        for group in st.session_state[key].selection.selected
        for index in group["data_indices"]
    ]
    if not indices:
        return
    cell = surface.iloc[indices[0]]
    st.session_state.price = int(cell["price_change"])
    st.session_state.marketing = float(cell["spend"])
    st.toast(
        (f"已将价格设为较标价 **{cell['price']}**，" f"每周营销预算设为 **{cell['spend']:g} 千美元**。"),
        icon=":material/check:",
    )


with st.skeleton(height=KPI_HEIGHT):
    best_price_metrics(levers)

with st.container(border=True):
    ui.card_header(
        "价格与利润",
        f"不同价格对应的销售季利润中位数。标价为 ${product.price:,.0f}。",
        help=("每个数据点对应一个价格下的完整销售季模拟，其余参数固定。" "当供货不足时，提价导致的销量损失通常小于单靠需求价格弹性估算的结果。"),
    )
    with st.skeleton(height=CURVE_HEIGHT):
        price_curve_chart(levers)

with st.container(border=True):
    ui.card_header(
        "利润热力图",
        "展示各价格和每周营销预算组合的销售季利润中位数。点击格子可应用对应参数。",
        help="共模拟 143 种销售季组合，每格对应一种组合，促销和供货参数固定。",
    )
    # The surface runs in the main script, so a click reruns the whole app and
    # the sidebar levers show the applied values. The key changes with the
    # levers, so a new scenario starts without a selected cell.
    key = (
        f"surface-{levers.product}-{levers.price_change}-{levers.marketing}-"
        f"{levers.promo_discount}-{levers.promo_window}-{levers.supply}-"
        f"{levers.uncertainty}"
    )
    with st.skeleton(height=SURFACE_HEIGHT):
        st.echarts_chart(
            charts.profit_surface(
                model.profit_surface(levers), levers.price_change, levers.marketing
            ),
            height=SURFACE_HEIGHT,
            key=key,
            on_select=functools.partial(apply_cell, key, levers),
            alt="价格和每周营销预算对应的销售季利润中位数热力图",
        )
