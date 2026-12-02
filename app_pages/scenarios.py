"""Scenarios: saved what-ifs side by side, with their spread of outcomes."""

import pandas as pd
from utils import charts, model, ui

import streamlit as st

CHART_HEIGHT = 320
LOAD = ":material/upload: " + "加载"
DELETE = ":material/delete: " + "删除"

levers = ui.current_levers()
scenarios = ui.saved_scenarios(levers.product)
plan = model.simulate(model.plan_for(levers)).summary


def handle_action() -> None:
    click = st.session_state.scenario_action
    name, saved = scenarios[click.row]
    if click.label == LOAD:
        # The levers are shared by every page, so the loaded scenario shows up
        # here as "Current" and on the other pages.
        ui.apply_levers(saved)
        label = ui.scenario_name(name)
        st.toast(f"已应用 **{label}** 的参数", icon=":material/upload:")
    elif click.label == DELETE:
        del scenarios[click.row]
        label = ui.scenario_name(name)
        st.toast(f"已删除 **{label}**", icon=":material/delete:")


rows = []
for name, saved in scenarios:
    forecast = model.simulate(saved)
    summary = forecast.summary
    rows.append(
        {
            "actions": [LOAD, DELETE],
            "name": ui.scenario_name(name),
            "levers": ui.describe_levers(saved),
            "units": round(summary.units),
            "revenue": summary.revenue / 1e6,
            "profit": summary.profit / 1e6,
            "vs_plan": ui.pct_change(summary.profit, plan.profit),
            "stockout_risk": summary.stockout_risk * 100,
            "weekly_units": forecast.weekly["sales_p50"].round().tolist(),
        }
    )
table = pd.DataFrame(rows)

with st.container(horizontal=True, vertical_alignment="center"):
    st.subheader(ui.product_description(levers.product), anchor=False)
    with st.container(horizontal=True, horizontal_alignment="right", width="content"):
        st.download_button(
            "导出",
            table.drop(columns=["actions", "weekly_units"])
            .assign(
                name=[
                    name.value[0] if isinstance(name, ui.ExampleScenario) else name
                    for name, _ in scenarios
                ],
                levers=[saved.describe() for _, saved in scenarios],
            )
            .rename(columns={"revenue": "revenue_musd", "profit": "profit_musd"})
            .to_csv(index=False)
            if not table.empty
            else "",
            file_name=f"cairn_{levers.product.lower()}_scenarios.csv",
            mime="text/csv",
            icon=":material/download:",
            on_click="ignore",
            disabled=table.empty,
        )

if table.empty:
    st.info(
        "调整参数后点击 **保存场景**，即可在此比较。",
        icon=":material/bookmark_add:",
    )
    st.stop()

with st.container(border=True):
    ui.card_header(
        "已保存的场景",
        f"各场景基于 {levers.simulations:,} 次销售季模拟得出的中位数。加载场景即可编辑参数。",
    )
    st.dataframe(
        table,
        column_config={
            "actions": st.column_config.ButtonColumn(
                "",
                type="tertiary",
                pinned=True,
                key="scenario_action",
                on_click=handle_action,
                help="加载或删除此场景",
            ),
            "name": st.column_config.TextColumn("场景", pinned=True),
            "levers": st.column_config.TextColumn("参数", width="medium"),
            "units": st.column_config.NumberColumn("销量", format="localized"),
            "revenue": st.column_config.NumberColumn("营收", format="$%.2fM"),
            "profit": st.column_config.NumberColumn("利润", format="$%.2fM"),
            "vs_plan": st.column_config.NumberColumn("利润较计划", format="%+.1f%%"),
            "stockout_risk": st.column_config.ProgressColumn(
                "缺货风险",
                min_value=0,
                max_value=100,
                format="%.0f%%",
                width="small",
            ),
            "weekly_units": st.column_config.LineChartColumn(
                "每周销量", width="medium", y_min=0
            ),
        },
        hide_index=True,
        alt="已保存场景的销量、营收和利润中位数以及缺货风险",
    )
    st.caption("当前参数 " + ui.describe_levers(levers))

compared = [(ui.scenario_name(name), saved) for name, saved in scenarios]
if levers not in [saved for _, saved in scenarios]:
    compared.append(("当前场景", levers))

spread_col, weekly_col = st.columns(2)
with spread_col.container(border=True, height="stretch"):
    ui.card_header(
        "风险与收益",
        "模拟销售季利润分布。箱体为 P25–P75，须线为 P5–P95。",
    )
    st.echarts_chart(
        charts.scenario_boxplot(
            [
                (name, model.simulate(saved).outcomes["profit"].to_numpy())
                for name, saved in compared
            ]
        ),
        height=CHART_HEIGHT,
        alt="各场景的模拟销售季利润分布",
    )
with weekly_col.container(border=True, height="stretch"):
    ui.card_header("每周销量", "每周销量中位数")
    weekly = pd.DataFrame(
        {
            name: model.simulate(saved).weekly["sales_p50"].to_numpy()
            for name, saved in compared
        },
        index=pd.Index(model.forecast_weeks(), name="week"),
    ).round()
    st.echarts_chart(
        charts.scenario_lines(weekly),
        height=CHART_HEIGHT,
        alt="各场景的每周销量中位数",
    )

best_name, best = max(compared, key=lambda item: model.simulate(item[1]).summary.profit)
gap = model.simulate(best).summary.profit - model.simulate(levers).summary.profit
if best != levers and gap > 0:
    st.caption(
        ":material/lightbulb: " + f"**{best_name}** 的利润中位数最高，比当前场景高 {ui.money(gap)}。"
    )
