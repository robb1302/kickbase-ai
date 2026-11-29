"""Player search and value analysis."""
import plotly.express as px
import streamlit as st
from dashboard_common import DETAIL_COLUMNS, load_data, filtered_players, player_table

players, _, _ = load_data()
scope, view, filters = filtered_players(players)
st.title("Spielersuche", icon=":material/search:")
st.caption("Spieler filtern, vergleichen und nach Punkten pro Marktwert sortieren.")

metric_options = {"\u00d8 Kickbase-Score": "durchschnitt_punkte", "Kickbase-Gesamt-Score": "punkte", "KI-Trend": "ki_trend", "MAIK-Score": "maik_score"}
selected_metric = st.selectbox("Kennzahl f\u00fcr Preis-Leistung", list(metric_options), key="player_metric")
metric_column = metric_options[selected_metric]
view = view.copy()
view["value_ratio"] = view[metric_column] / view["marktwert_mio"].where(view["marktwert_mio"] > 0)
trend_label = "Trend (Tsd. \u20ac)" if filters["unit"] == "Euro" else "Trend (%)"
trend_format = "%+.1f" if filters["unit"] == "Euro" else "%+.2f %%"
main_table = view.sort_values("value_ratio", ascending=False, na_position="last").assign(trend_value=lambda frame: frame["trend_measure"])
st.subheader("Spielerauswahl")
player_table(main_table, ["spieler", "team", "position", "marktwert", "trend_value", "value_ratio", "durchschnitt_punkte", "maik_score"], height=480, trend_label=trend_label, trend_format=trend_format)

st.subheader("Punkte im Verh\u00e4ltnis zum Marktwert")
chart_data = view.dropna(subset=["marktwert_mio", "value_ratio"])
chart_data = chart_data[chart_data["marktwert_mio"] > 0]
if chart_data.empty:
    st.info("F\u00fcr diese Filter gibt es keine vollst\u00e4ndigen Marktwert- und Punktewerte.")
else:
    metric_label = {"maik_score": "MAIK-Score", "durchschnitt_punkte": "\u00d8 Kickbase-Score", "punkte": "Kickbase-Gesamt-Score", "ki_trend": "KI-Trend"}[metric_column]
    fig = px.scatter(chart_data, x="marktwert_mio", y="value_ratio", color="position", hover_name="spieler", hover_data={"team": True, "marktwert_mio": ":.2f", metric_column: ":.1f", "value_ratio": ":.2f", "position": False}, labels={"marktwert_mio": "Marktwert (Mio. \u20ac)", "value_ratio": f"{metric_label} je Mio. \u20ac Marktwert", "position": "Position"})
    fig.update_layout(height=440, margin={"l": 10, "r": 10, "t": 15, "b": 10}, legend_title_text="Position")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Weiter oben bedeutet mehr Punkte beziehungsweise Score je eingesetztem Marktwert.")

with st.expander("Weitere Rohdaten"):
    details = [c for c in DETAIL_COLUMNS if c in view and view[c].notna().any()]
    selected = st.multiselect("Zus\u00e4tzliche Spalten", details, format_func=lambda column: DETAIL_COLUMNS[column], key="player_detail_columns")
    if selected:
        detail = view[["spieler", "team", *selected]].copy()
        for column in ("marktwert_trend_24h", "marktwert_trend_7t"):
            if column in detail:
                detail[column] /= 1_000
        if "marktwert_fair_value" in detail:
            detail["marktwert_fair_value"] /= 1_000_000
        st.dataframe(detail.rename(columns=DETAIL_COLUMNS), width="stretch", hide_index=True)

st.subheader("Echtdaten")
real_columns = [c for c in ["spieler", "team", "status", "status_text", "einsaetze", "startelf_einsaetze", "punkte_pro_mio", "startelf_quote", "tore", "assists", "gelbe_karten", "rote_karten"] if c in view and view[c].notna().any()]
real_data = view[real_columns].rename(columns={"spieler": "Spieler", "team": "Team", "status": "Status", "status_text": "Statusdetail", "einsaetze": "Eins\u00e4tze Saison", "startelf_einsaetze": "Startelf-Eins\u00e4tze", "punkte_pro_mio": "Punkte pro Mio", "startelf_quote": "Startelfquote (%)", "tore": "Tore", "assists": "Assists", "gelbe_karten": "Gelbe Karten", "rote_karten": "Rote Karten"})
st.dataframe(real_data, width="stretch", hide_index=True)
