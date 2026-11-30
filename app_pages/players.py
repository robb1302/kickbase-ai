"""Player search and value analysis."""
import math

import plotly.express as px
import pandas as pd
import streamlit as st
from streamlit_sortables import sort_items

from dashboard_common import (
    DETAIL_COLUMNS,
    NUMERIC_COLUMNS,
    filtered_players,
    known_absences,
    load_data,
    player_table,
)
from player_comparison_utils import (
    apply_numeric_ranges,
    build_axis_containers,
    build_axis_specs,
)

players, _, _ = load_data()
scope, view, filters = filtered_players(players)
st.title("Spielersuche", icon=":material/search:")
st.caption("Spieler filtern, vergleichen und nach Punkten pro Marktwert sortieren.")

filter_specs = build_axis_specs(scope, NUMERIC_COLUMNS, DETAIL_COLUMNS)
filter_labels = [label for label, _ in filter_specs]
filter_columns = dict(filter_specs)
filter_selection_key = "player_search_selected_metric_filters"
if filter_selection_key not in st.session_state:
    st.session_state[filter_selection_key] = []
else:
    st.session_state[filter_selection_key] = [
        label
        for label in st.session_state[filter_selection_key]
        if label in filter_labels
    ]

active_metric_ranges = {}
with st.expander("Zusätzliche Kennzahlenfilter", expanded=False):
    st.caption(
        "Ziehe Kennzahlen in „Im Filter“ und passe anschließend den Wertebereich "
        "an. Spieler ohne Wert für eine Kennzahl bleiben enthalten."
    )
    filter_containers = build_axis_containers(
        filter_labels,
        st.session_state[filter_selection_key],
        selected_header="Im Filter",
    )
    sorted_filter_containers = sort_items(
        filter_containers,
        multi_containers=True,
        direction="vertical",
        key="player_search_metric_filter_sortable",
    )
    selected_filter_labels = sorted_filter_containers[0]["items"]
    st.session_state[filter_selection_key] = selected_filter_labels

    for label in selected_filter_labels:
        column = filter_columns[label]
        values = pd.to_numeric(scope[column], errors="coerce")
        values = values.dropna()
        values = values[values.map(math.isfinite)]
        if values.empty:
            continue

        minimum = float(values.min())
        maximum = float(values.max())
        if minimum == maximum:
            continue

        display_label = label
        if column == "trend_measure":
            unit = "%" if filters["unit"] == "Prozent" else "€"
            display_label = f"Markttrend ({filters['period']}, {unit})"

        range_key = f"player_search_metric_range_{column}"
        previous_range = st.session_state.get(range_key)
        if isinstance(previous_range, (tuple, list)) and len(previous_range) == 2:
            lower = max(minimum, float(previous_range[0]))
            upper = min(maximum, float(previous_range[1]))
            if lower > upper:
                lower, upper = minimum, maximum
            st.session_state[range_key] = (lower, upper)
        else:
            st.session_state[range_key] = (minimum, maximum)

        active_metric_ranges[column] = st.slider(
            display_label,
            min_value=minimum,
            max_value=maximum,
            step=(maximum - minimum) / 100,
            key=range_key,
        )

view = apply_numeric_ranges(view, active_metric_ranges)

metric_options = {"\u00d8 Kickbase-Score": "durchschnitt_punkte", "Kickbase-Gesamt-Score": "punkte", "KI-Trend": "ki_trend", "MAIK-Score": "maik_score"}
selected_metric = st.selectbox("Kennzahl f\u00fcr Preis-Leistung", list(metric_options), key="player_metric")
metric_column = metric_options[selected_metric]
view = view.copy()
view["value_ratio"] = view[metric_column] / view["marktwert_mio"].where(view["marktwert_mio"] > 0)
trend_label = "Trend (Tsd. \u20ac)" if filters["unit"] == "Euro" else "Trend (%)"
trend_format = "%+.1f" if filters["unit"] == "Euro" else "%+.2f %%"
main_table = view.sort_values("value_ratio", ascending=False, na_position="last").assign(trend_value=lambda frame: frame["trend_measure"])
st.subheader("Spielerauswahl")
player_table(main_table, ["spieler", "url", "team", "position", "marktwert", "trend_value", "value_ratio", "durchschnitt_punkte", "maik_score"], height=480, trend_label=trend_label, trend_format=trend_format)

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
show_only_absences = st.checkbox(
    "Nur bekannte Ausfälle anzeigen",
    value=True,
    key="player_search_only_absences",
    help="Fit/verfügbar und unbekannte Status werden ausgeblendet.",
)
real_scope = known_absences(view) if show_only_absences else view
real_columns = [c for c in ["spieler", "team", "status", "status_text", "einsaetze", "startelf_einsaetze", "punkte_pro_mio", "startelf_quote", "tore", "assists", "gelbe_karten", "rote_karten"] if c in real_scope and real_scope[c].notna().any()]
real_data = real_scope[real_columns].rename(columns={"spieler": "Spieler", "team": "Team", "status": "Status", "status_text": "Statusdetail", "einsaetze": "Eins\u00e4tze Saison", "startelf_einsaetze": "Startelf-Eins\u00e4tze", "punkte_pro_mio": "Punkte pro Mio", "startelf_quote": "Startelfquote (%)", "tore": "Tore", "assists": "Assists", "gelbe_karten": "Gelbe Karten", "rote_karten": "Rote Karten"})
if real_data.empty:
    st.info("Keine bekannten Ausfälle in der aktuellen Spielerauswahl.")
else:
    st.dataframe(real_data, width="stretch", hide_index=True)
