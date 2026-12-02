"""Headless checks for Cairn Demand lab. Run with ``pytest tests`` from the app folder."""

from __future__ import annotations

from pathlib import Path

import pytest

from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.element_tree import Metric

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


@pytest.fixture
def at() -> AppTest:
    return AppTest.from_file(APP, default_timeout=30).run()


def metric(at: AppTest, label: str) -> Metric:
    return next(m for m in at.metric if m.label == label)


def test_forecast_starts_on_plan(at: AppTest) -> None:
    assert not at.exception
    assert metric(at, "销量").delta == "与计划一致"
    assert [m.label for m in at.metric] == [
        "销量",
        "营收",
        "利润",
        "缺货风险",
    ]


def test_promo_lifts_units_and_risk(at: AppTest) -> None:
    # Daypacks have spare supply in the promo weeks; jackets sell out, so a
    # jacket promo mostly moves demand forward instead of adding units.
    at.segmented_control(key="product").set_value("Daypacks").run()
    at.slider(key="promo").set_value(20).run()
    assert not at.exception
    assert metric(at, "销量").delta.startswith("+")
    assert metric(at, "缺货风险").delta.startswith("+")
    # The brief explains what the promo did to profit.
    assert any("20% 促销折扣" in m.value for m in at.markdown)


def test_switching_products_resets_the_levers(at: AppTest) -> None:
    at.slider(key="price").set_value(10).run()
    at.segmented_control(key="product").set_value("Tents").run()
    assert at.slider(key="price").value == 0
    assert at.slider(key="marketing").value == 10.0


def test_pricing_and_scenarios_pages_render(at: AppTest) -> None:
    at.switch_page("app_pages/pricing.py").run()
    assert not at.exception
    assert metric(at, "利润最高的价格").value.startswith("$")
    at.switch_page("app_pages/scenarios.py").run()
    assert not at.exception
    assert len(at.dataframe[0].value) == 3  # The example scenarios


def test_legacy_english_link_opens_chinese_pages_with_original_settings() -> None:
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params.update(
        lang="English",
        product="Daypacks",
        price="5",
        promo="20",
        window=["Dec 7", "Dec 14"],
        uncertainty="High",
        simulations="1k",
    )
    app.switch_page("app_pages/pricing.py").run()
    assert not app.exception
    assert "lang" not in app.query_params
    assert not app.selectbox
    assert app.title[0].value == "定价分析"
    assert metric(app, "利润最高的价格").value.startswith("$")
    app.switch_page("app_pages/forecast.py").run()
    assert not app.exception
    assert app.title[0].value == "需求预测"
    assert metric(app, "销量").value
    assert any("促销" in item.value and "12月7日" in item.value for item in app.markdown)
    assert app.segmented_control(key="product").value == "Daypacks"
    assert app.slider(key="price").value == 5
    assert app.select_slider(key="window").value == ("Dec 7", "Dec 14")

    app.switch_page("app_pages/scenarios.py").run()
    assert not app.exception
    assert app.title[0].value == "场景对比"
    assert app.dataframe[0].value["name"].tolist() == ["基准计划", "节日促销", "高价策略"]

    assert app.segmented_control(key="product").value == "Daypacks"
    assert app.segmented_control(key="uncertainty").value == "High"
    assert app.segmented_control(key="simulations").value == "1k"
    assert app.slider(key="price").value == 5
    assert app.select_slider(key="window").value == ("Dec 7", "Dec 14")
