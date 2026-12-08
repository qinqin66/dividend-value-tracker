
# ============================================================
# app.py
# Dividend / Value Relative Allocation Dashboard
# ============================================================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from tracker import (
    load_data,
    calculate_fixed_percentile,
    calculate_rolling_percentile,
    calculate_thresholds,
    BASELINE_START,
    BASELINE_END,
    DATA_FILE
)


# ------------------------------------------------------------
# Page configuration
# ------------------------------------------------------------

st.set_page_config(
    page_title="红利—价值相对配置监测",
    page_icon="📈",
    layout="wide"
)

st.title("📈 红利—价值相对配置监测")

st.caption(
    "中证红利 000922 / 上证指数 000001"
    " | Daily Closing Price Ratio"
)


# ------------------------------------------------------------
# Load data
# ------------------------------------------------------------

@st.cache_data(ttl=900)
def get_data():

    df = load_data()

    if df.empty:
        return df

    df["date"] = pd.to_datetime(df["date"])

    return df.sort_values(
        "date"
    ).reset_index(drop=True)


df = get_data()


if df.empty:

    st.error(
        "目前没有历史数据，请先执行："
    )

    st.code(
        "python tracker.py --full"
    )

    st.stop()


# ------------------------------------------------------------
# Calculate indicators
# ------------------------------------------------------------

@st.cache_data(ttl=900)
def calculate_indicators(data):

    result = calculate_fixed_percentile(data)

    result["rolling_3y"] = (
        calculate_rolling_percentile(
            data,
            years=3
        )["rolling_percentile"]
    )

    result["rolling_5y"] = (
        calculate_rolling_percentile(
            data,
            years=5
        )["rolling_percentile"]
    )

    result["rolling_10y"] = (
        calculate_rolling_percentile(
            data,
            years=10
        )["rolling_percentile"]
    )

    return result


df = calculate_indicators(df)

latest = df.iloc[-1]

latest_date = latest["date"].strftime(
    "%Y-%m-%d"
)

latest_ratio = float(
    latest["ratio"]
)

latest_fixed = float(
    latest["fixed_percentile"]
)


# ------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------

st.sidebar.title("分析设置")

benchmark = st.sidebar.radio(
    "历史基准",
    [
        "固定历史基准",
        "滚动3年",
        "滚动5年",
        "滚动10年"
    ]
)

show_indices = st.sidebar.checkbox(
    "显示指数收盘点位",
    value=False
)

show_data = st.sidebar.checkbox(
    "显示最近交易日数据",
    value=True
)


percentile_map = {
    "固定历史基准": "fixed_percentile",
    "滚动3年": "rolling_3y",
    "滚动5年": "rolling_5y",
    "滚动10年": "rolling_10y"
}

percentile_col = percentile_map[benchmark]

latest_percentile = float(
    latest[percentile_col]
)


# ------------------------------------------------------------
# Signal classification
# ------------------------------------------------------------

def get_signal(p):

    if p < 10:

        return (
            "红利显著偏弱",
            "红利重点关注区"
        )

    elif p < 20:

        return (
            "红利偏弱",
            "红利逐步买入区"
        )

    elif p < 40:

        return (
            "红利略弱",
            "适度倾向红利"
        )

    elif p < 60:

        return (
            "相对均衡",
            "均衡配置区"
        )

    elif p < 80:

        return (
            "红利略强",
            "逐步关注上证宽基"
        )

    elif p < 90:

        return (
            "红利偏强",
            "上证宽基关注区"
        )

    else:

        return (
            "红利显著偏强",
            "上证宽基相对配置区"
        )


signal, allocation = get_signal(
    latest_percentile
)


# ------------------------------------------------------------
# Latest indicators
# ------------------------------------------------------------

st.subheader("一、最新市场状态")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "最新交易日期",
    latest_date
)

c2.metric(
    "中证红利 / 上证",
    f"{latest_ratio:.4f}"
)

c3.metric(
    "历史百分位",
    f"{latest_percentile:.1f}%"
)

c4.metric(
    "相对配置状态",
    signal
)

st.info(
    f"当前建议观察区间：{allocation}。"
    "该信号反映相对历史强弱，不代表绝对估值或确定性买入时点。"
)


# ------------------------------------------------------------
# Fixed baseline thresholds
# ------------------------------------------------------------

st.subheader("二、固定历史基准买入区间")

baseline = df[
    df["date"].between(
        BASELINE_START,
        BASELINE_END
    )
]

thresholds = calculate_thresholds(
    df,
    BASELINE_START,
    BASELINE_END
)

q05 = thresholds.loc[0.05, "ratio_threshold"]
q10 = thresholds.loc[0.10, "ratio_threshold"]
q20 = thresholds.loc[0.20, "ratio_threshold"]
q40 = thresholds.loc[0.40, "ratio_threshold"]
q60 = thresholds.loc[0.60, "ratio_threshold"]
q80 = thresholds.loc[0.80, "ratio_threshold"]
q90 = thresholds.loc[0.90, "ratio_threshold"]
q95 = thresholds.loc[0.95, "ratio_threshold"]

zone_data = pd.DataFrame({

    "历史百分位": [
        "0–10%",
        "10–20%",
        "20–40%",
        "40–60%",
        "60–80%",
        "80–90%",
        "90–100%"
    ],

    "比值范围": [
        f"≤ {q10:.4f}",
        f"{q10:.4f} – {q20:.4f}",
        f"{q20:.4f} – {q40:.4f}",
        f"{q40:.4f} – {q60:.4f}",
        f"{q60:.4f} – {q80:.4f}",
        f"{q80:.4f} – {q90:.4f}",
        f"> {q90:.4f}"
    ],

    "相对状态": [
        "红利显著偏弱",
        "红利偏弱",
        "红利略弱",
        "相对均衡",
        "红利略强",
        "红利偏强",
        "红利显著偏强"
    ],

    "配置参考": [
        "红利重点关注",
        "红利逐步买入",
        "适度倾向红利",
        "均衡配置",
        "关注上证宽基",
        "逐步倾向宽基",
        "宽基相对配置"
    ]

})

st.dataframe(
    zone_data,
    hide_index=True,
    use_container_width=True
)

st.caption(
    f"基准样本：{BASELINE_START} 至 {BASELINE_END}。"
    "比值阈值是历史经验分位，不是未来价格预测。"
)


# ------------------------------------------------------------
# Current ratio position
# ------------------------------------------------------------

st.subheader("三、当前比值在历史区间中的位置")

fig_gauge = go.Figure(
    go.Indicator(

        mode="gauge+number",

        value=latest_fixed,

        number={
            "suffix": "%",
            "font": {"size": 38}
        },

        title={
            "text": "固定历史基准百分位"
        },

        gauge={

            "axis": {
                "range": [0, 100],
                "ticksuffix": "%"
            },

            "bar": {
                "color": "#B7791F"
            },

            "steps": [

                {
                    "range": [0, 20],
                    "color": "#DCEFE5"
                },

                {
                    "range": [20, 40],
                    "color": "#E8F1EA"
                },

                {
                    "range": [40, 60],
                    "color": "#EEEEEE"
                },

                {
                    "range": [60, 80],
                    "color": "#F8EBD9"
                },

                {
                    "range": [80, 100],
                    "color": "#F4D9D9"
                }

            ]
        }
    )
)

fig_gauge.update_layout(
    height=260,
    margin=dict(
        l=25,
        r=25,
        t=55,
        b=15
    )
)

st.plotly_chart(
    fig_gauge,
    use_container_width=True
)


# ------------------------------------------------------------
# Historical ratio
# ------------------------------------------------------------

st.subheader("四、2010年至今历史比值走势")

fig_ratio = go.Figure()

fig_ratio.add_trace(

    go.Scatter(

        x=df["date"],
        y=df["ratio"],

        name="红利 / 上证",

        mode="lines",

        line={
            "width": 1.5
        }

    )
)

fig_ratio.add_hline(
    y=baseline["ratio"].quantile(0.5),
    line_dash="dash",
    annotation_text="历史中位数"
)

fig_ratio.add_hline(
    y=q20,
    line_dash="dot",
    annotation_text="历史20%分位"
)

fig_ratio.add_hline(
    y=q80,
    line_dash="dot",
    annotation_text="历史80%分位"
)

fig_ratio.update_layout(

    height=450,

    hovermode="x unified",

    xaxis_title="日期",

    yaxis_title="中证红利 / 上证指数",

    margin=dict(
        l=20,
        r=20,
        t=35,
        b=20
    )
)

st.plotly_chart(
    fig_ratio,
    use_container_width=True
)


# ------------------------------------------------------------
# Historical percentile
# ------------------------------------------------------------

st.subheader("五、固定与滚动历史百分位")

fig_pct = go.Figure()

fig_pct.add_trace(

    go.Scatter(

        x=df["date"],
        y=df["fixed_percentile"],

        name="固定历史基准",

        mode="lines"

    )
)

fig_pct.add_trace(

    go.Scatter(

        x=df["date"],
        y=df["rolling_3y"],

        name="滚动3年",

        mode="lines"

    )
)

fig_pct.add_trace(

    go.Scatter(

        x=df["date"],
        y=df["rolling_5y"],

        name="滚动5年",

        mode="lines"

    )
)

fig_pct.add_trace(

    go.Scatter(

        x=df["date"],
        y=df["rolling_10y"],

        name="滚动10年",

        mode="lines"

    )
)

fig_pct.add_hline(
    y=20,
    line_dash="dot",
    line_color="gray"
)

fig_pct.add_hline(
    y=50,
    line_dash="dash",
    line_color="gray"
)

fig_pct.add_hline(
    y=80,
    line_dash="dot",
    line_color="gray"
)

fig_pct.update_layout(

    height=470,

    yaxis={
        "title": "历史百分位",
        "range": [0, 100]
    },

    xaxis_title="日期",

    hovermode="x unified",

    margin=dict(
        l=20,
        r=20,
        t=35,
        b=20
    )
)

st.plotly_chart(
    fig_pct,
    use_container_width=True
)


# ------------------------------------------------------------
# Multi-window comparison
# ------------------------------------------------------------

st.subheader("六、固定与滚动基准信号对照")

comparison = pd.DataFrame({

    "基准": [
        "固定历史基准",
        "滚动3年",
        "滚动5年",
        "滚动10年"
    ],

    "当前百分位": [
        latest["fixed_percentile"],
        latest["rolling_3y"],
        latest["rolling_5y"],
        latest["rolling_10y"]
    ]

})

comparison["相对配置状态"] = (
    comparison["当前百分位"]
    .apply(
        lambda x:
        get_signal(x)[0]
        if pd.notna(x)
        else "样本不足"
    )
)

comparison["当前百分位"] = (
    comparison["当前百分位"]
    .apply(
        lambda x:
        f"{x:.1f}%"
        if pd.notna(x)
        else "N/A"
    )
)

st.dataframe(
    comparison,
    hide_index=True,
    use_container_width=True
)


# ------------------------------------------------------------
# Optional index price charts
# ------------------------------------------------------------

if show_indices:

    st.subheader("七、两只指数历史收盘点位")

    fig_index = go.Figure()

    fig_index.add_trace(

        go.Scatter(

            x=df["date"],
            y=df["shanghai_close"],

            name="上证指数",

            mode="lines"

        )
    )

    fig_index.add_trace(

        go.Scatter(

            x=df["date"],
            y=df["dividend_close"],

            name="中证红利",

            mode="lines"

        )
    )

    fig_index.update_layout(
        height=400,
        hovermode="x unified",
        xaxis_title="日期",
        yaxis_title="指数收盘点位"
    )

    st.plotly_chart(
        fig_index,
        use_container_width=True
    )


# ------------------------------------------------------------
# Recent daily data
# ------------------------------------------------------------

if show_data:

    st.subheader("八、最近交易日行情")

    recent = df.tail(30).copy()

    recent["date"] = (
        recent["date"]
        .dt.strftime("%Y-%m-%d")
    )

    recent = recent.rename(
        columns={

            "date": "日期",

            "shanghai_close": "上证指数收盘",

            "dividend_close": "中证红利收盘",

            "ratio": "红利/上证"

        }
    )

    st.dataframe(
        recent.sort_values(
            "日期",
            ascending=False
        ),
        hide_index=True,
        use_container_width=True
    )


# ------------------------------------------------------------
# Download historical data
# ------------------------------------------------------------

st.subheader("九、历史数据下载")

csv = df.to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(

    label="下载完整历史数据 CSV",

    data=csv,

    file_name="dividend_shanghai_ratio.csv",

    mime="text/csv"

)


# ------------------------------------------------------------
# Methodology
# ------------------------------------------------------------

st.divider()

with st.expander("数据来源与计算方法"):

    st.markdown(f"""
    **数据来源**

    - 中证指数官网
    - 上证指数：000001
    - 中证红利：000922

    **固定历史基准**

    {BASELINE_START} 至 {BASELINE_END}

    **计算公式**

    \\[
    R_t = \\frac{{P_{{Dividend,t}}}}{{P_{{Shanghai,t}}}}
    \\]

    **历史百分位**

    \\[
    Percentile_t =
    \\frac{{\\#(R_i \\leq R_t)}}{{N}} \\times 100\\%
    \\]

    **滚动历史基准**

    - 过去3年
    - 过去5年
    - 过去10年

    滚动计算不包含当前交易日。

    **注意事项**

    上证指数只是宽基指数代理，并非严格意义上的价值因子指数。
    比值代表相对表现，不代表绝对估值。
    """)

