"""Overview page with freshness and a compact market summary."""
from pathlib import Path

import pandas as pd
import streamlit as st
from dashboard_common import load_data, load_update_status, filtered_players, player_table

players, last_update, ligainsider_status = load_data()
scope, view, filters = filtered_players(players)
st.title("Kickbase Markt & Spieler", icon=":material/sports_soccer:")
st.caption("Schneller \u00dcberblick \u00fcber Datenstand und aktuelle Marktbewegungen.")

links = st.container(horizontal=True)
with links:
    st.link_button("LigaInsider Spieltage", "https://www.ligainsider.de/bundesliga/spieltage/")
    st.link_button("Kicker Spieltag", "https://www.kicker.de/bundesliga/spieltag/")

if pd.notna(last_update):
    st.caption(f"Datenstand: {last_update.strftime('%d.%m.%Y %H:%M UTC')}")

lineup_path = Path("data/matchday/bundesliga_startelf.csv")
unmatched_path = Path("data/matchday/startelf_unmatched.csv")
if lineup_path.exists() and unmatched_path.exists():
    lineup = pd.read_csv(lineup_path, sep=";", encoding="utf-8-sig")
    unmatched = pd.read_csv(unmatched_path, sep=";", encoding="utf-8-sig")
    st.subheader("Nicht gematchte Startspieler")
    st.caption(f"{len(lineup) - len(unmatched)} von {len(lineup)} Startspielern zugeordnet.")
    if unmatched.empty:
        st.success("Aktuell gibt es keine nicht gematchten Startspieler.")
    else:
        st.dataframe(unmatched, width="stretch", hide_index=True)
    missing_maik = players.loc[
        players["startelf"] & players["maik_score"].isna(), ["spieler", "team"]
    ].rename(columns={"spieler": "Spieler", "team": "Verein"})
    if not missing_maik.empty:
        st.caption("Zugeordnet, aber ohne MAIK-Score:")
        st.dataframe(missing_maik, width="stretch", hide_index=True)

updates = load_update_status()
if not updates.empty and {"step", "status"}.issubset(updates.columns):
    latest = updates.loc[updates["step"] == "Update"].tail(1)
    if not latest.empty:
        result = str(latest.iloc[0]["status"])
        labels = {"complete": "Vollst\u00e4ndig", "partial": "Teilweise abgeschlossen", "failed": "Fehlgeschlagen", "running": "L\u00e4uft gerade"}
        st.info(f"Letztes Datenupdate: {labels.get(result, result)}")

st.subheader("Dein gefilterter \u00dcberblick")
metrics = st.container(horizontal=True)
with metrics:
    st.metric("Spieler", f"{len(scope):,}", border=True)
    st.metric("\u00d8 Marktwert", f"{scope['marktwert'].mean() / 1_000_000:.1f} Mio. \u20ac" if scope["marktwert"].notna().any() else "n/a", border=True)
    st.metric("\u00d8 MAIK", f"{scope['maik_score'].mean():.0f}" if scope["maik_score"].notna().any() else "n/a", border=True)

st.subheader("Gr\u00f6\u00dfte Marktbewegungen")
market_moves = scope.dropna(subset=["trend_value", "trend_percent"])
risers = market_moves[market_moves["trend_value"] > 0].nlargest(5, "trend_value")
fallers = market_moves[market_moves["trend_value"] < 0].nsmallest(5, "trend_value")


def movement_table(data, value_label):
    table = data[["spieler", "trend_value", "trend_percent"]].copy()
    table["trend_value"] = table["trend_value"] / 1_000_000
    table = table.rename(columns={"spieler": "Spieler", "trend_value": "Absolut (Mio. \u20ac)", "trend_percent": value_label})
    st.dataframe(
        table,
        width="stretch",
        hide_index=True,
        height=min(240, 38 * (len(table) + 1)),
        column_config={
            "Spieler": st.column_config.TextColumn(width="medium"),
            value_label: st.column_config.NumberColumn(format="%+.1f%%", width="small"),
            "Absolut (Mio. \u20ac)": st.column_config.NumberColumn(format="%+.2f", width="small"),
        },
    )


st.markdown("**Anstiege**")
if risers.empty:
    st.caption("Keine Anstiege im aktuellen Filter.")
else:
    movement_table(risers, "Relativ (%)")
st.markdown("**R\u00fcckg\u00e4nge**")
if fallers.empty:
    st.caption("Keine R\u00fcckg\u00e4nge im aktuellen Filter.")
else:
    movement_table(fallers, "Relativ (%)")

with st.expander("LigaInsider-Datenstatus"):
    if ligainsider_status.empty:
        st.info("Abrufstatus wird beim n\u00e4chsten Datenlauf erfasst.")
    else:
        status_cols = [c for c in ["verein", "kader_status", "startelf_status", "alternativen_status", "details"] if c in ligainsider_status]
        status = ligainsider_status[status_cols].fillna("Unbekannt").rename(columns={"verein": "Verein", "kader_status": "Kader", "startelf_status": "Startelf", "alternativen_status": "Alternativen", "details": "Hinweis"})
        st.dataframe(status, width="stretch", hide_index=True)
