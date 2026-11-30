"""Market movers page."""
import pandas as pd
import plotly.express as px
import streamlit as st
from dashboard_common import load_data, filtered_players

players, _, _ = load_data()
scope, _, filters = filtered_players(players)
st.title("Marktbewegung", icon=":material/trending_up:")
st.caption(f"Zeitraum: {filters['period']}. Balkenl\u00e4nge und erste Zeile = absolute Ver\u00e4nderung; zweite Zeile = aktueller Gesamtmarktwert; Farbe = relatives Verh\u00e4ltnis.")
sort_option = st.segmented_control(
    "Sortieren nach",
    ["Relativ", "Absolut (\u20ac)"],
    default="Absolut (\u20ac)",
    key="market_mover_sort_v2",
)
player_limit = st.slider("Spieler je Block", min_value=5, max_value=50, value=15, step=5, key="market_mover_limit")
movers = scope.dropna(subset=["trend_value", "trend_percent"])
rise_candidates = movers[movers["trend_value"] > 0]
fall_candidates = movers[movers["trend_value"] < 0]
sort_column = "trend_percent" if sort_option == "Relativ" else "trend_value"
rise_data = rise_candidates.nlargest(player_limit, sort_column)
fall_data = fall_candidates.nsmallest(player_limit, sort_column)


def render_chart(data: pd.DataFrame, palette: list[str]) -> None:
    if data.empty:
        st.info("F\u00fcr diese Filter gibt es keine passenden Marktwertbewegungen.")
        return
    plot = data.copy().sort_values(sort_column, ascending=False, key=lambda values: values.abs())
    plot["trend_mio"] = plot["trend_value"].abs() / 1_000_000
    plot["relative_percent"] = plot["trend_percent"].abs()
    plot["trend_label"] = [
        f"{change / 1_000_000:+.2f} Mio. \u20ac<br>MW {market_value / 1_000_000:.2f} Mio. \u20ac"
        if pd.notna(market_value)
        else f"{change / 1_000_000:+.2f} Mio. \u20ac<br>MW unbekannt"
        for change, market_value in zip(plot["trend_value"], plot["marktwert"])
    ]
    fig = px.bar(
        plot, x="trend_mio", y="spieler", orientation="h", text="trend_label",
        color="relative_percent", color_continuous_scale=palette,
        hover_data={"team": True, "position": True, "trend_value": ":+,.0f", "marktwert": ":,.0f", "relative_percent": False},
        labels={"spieler": "Spieler", "trend_mio": "Betrag (Mio. \u20ac)", "trend_value": "Absolute Ver\u00e4nderung (\u20ac)", "trend_percent": "Relative Ver\u00e4nderung (%)", "relative_percent": "Relative Ver\u00e4nderungsst\u00e4rke (%)", "marktwert": "Aktueller Marktwert (\u20ac)"},
    )
    fig.update_traces(textposition="outside", cliponaxis=False, textfont={"size": 11})
    fig.update_coloraxes(showscale=False)
    fig.update_layout(height=max(340, 27 * len(plot) + 65), margin={"l": 135, "r": 90, "t": 10, "b": 35}, showlegend=False, yaxis={"title": None, "autorange": "reversed", "automargin": True, "tickfont": {"size": 11}}, xaxis_title="Betrag (Mio. \u20ac)", xaxis_zeroline=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with st.container(border=True):
    st.subheader("Marktwertanstiege")
    render_chart(rise_data, ["#d9ead3", "#38761d"])
with st.container(border=True):
    st.subheader("Marktwertabstiege")
    render_chart(fall_data, ["#f4cccc", "#990000"])
