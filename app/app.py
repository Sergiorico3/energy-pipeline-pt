import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = "/data/energy.duckdb"

st.set_page_config(
    page_title="Energy Pipeline Portugal",
    page_icon="⚡",
    layout="wide"
)


@st.cache_data(ttl=60)
def load_daily_data():
    con = duckdb.connect(DB_PATH, read_only=True)
    try:
        return con.execute("""
            SELECT *
            FROM mart_daily_energy
            ORDER BY date
        """).df()
    finally:
        con.close()


@st.cache_data(ttl=60)
def load_source_data():
    con = duckdb.connect(DB_PATH, read_only=True)
    try:
        return con.execute("""
            SELECT
                date,
                source,
                SUM(value_mw * 0.25) AS energy_mwh
            FROM int_production_classified
            WHERE is_primary_generation = true
            GROUP BY date, source
            ORDER BY date, source
        """).df()
    finally:
        con.close()


st.title("⚡ Energy Pipeline Portugal")
st.caption("Análise da produção eléctrica em Portugal — dados da REN")

daily = load_daily_data()
sources = load_source_data()

if daily.empty:
    st.warning("Ainda não existem dados disponíveis.")
    st.stop()

min_date = daily["date"].min()
max_date = daily["date"].max()

date_range = st.date_input(
    "Período de análise",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if len(date_range) != 2:
    st.stop()

start_date, end_date = date_range

daily = daily[
    (daily["date"] >= pd.Timestamp(start_date)) &
    (daily["date"] <= pd.Timestamp(end_date))
]

sources = sources[
    (sources["date"] >= pd.Timestamp(start_date)) &
    (sources["date"] <= pd.Timestamp(end_date))
]

if daily.empty:
    st.warning("Não existem dados para o período seleccionado.")
    st.stop()

latest = daily.iloc[-1]

col1, col2, col3 = st.columns(3)

col1.metric(
    "Produção total",
    f"{latest['total_generation_mwh']:,.0f} MWh"
)

col2.metric(
    "Produção renovável",
    f"{latest['renewable_mwh']:,.0f} MWh"
)

col3.metric(
    "Quota renovável",
    f"{latest['renewable_share_pct']:.2f}%"
)

st.subheader("Evolução da quota renovável")

fig_renewable = px.line(
    daily,
    x="date",
    y="renewable_share_pct",
    markers=True,
    labels={
        "date": "Data",
        "renewable_share_pct": "Quota renovável (%)"
    }
)

fig_renewable.update_layout(
    yaxis_title="Quota renovável (%)",
    xaxis_title="Data"
)

st.plotly_chart(fig_renewable, use_container_width=True)

st.subheader("Produção diária por fonte energética")

fig_sources = px.bar(
    sources,
    x="date",
    y="energy_mwh",
    color="source",
    labels={
        "date": "Data",
        "energy_mwh": "Energia (MWh)",
        "source": "Fonte energética"
    }
)

fig_sources.update_layout(
    barmode="stack",
    xaxis_title="Data",
    yaxis_title="Energia (MWh)",
    legend_title="Fonte"
)

st.plotly_chart(fig_sources, use_container_width=True)

st.subheader("Dados diários")

st.dataframe(
    daily,
    use_container_width=True,
    hide_index=True
)