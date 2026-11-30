"""Shared loading, filtering and rendering helpers for the Kickbase dashboard."""
from __future__ import annotations

import pandas as pd
import streamlit as st

NUMERIC_COLUMNS = [
    "maik_score",
    "marktwert",
    "marktwert_trend_24h",
    "marktwert_trend_7t",
    "ki_trend",
    "punkte",
    "durchschnitt_punkte",
    "roh_punkte",
    "roh_durchschnitt",
    "form_5",
    "median_punkte",
    "punkte_pro_mio",
    "marktwert_fair_value",
    "status_code",
    "tore",
    "assists",
    "gelbe_karten",
    "rote_karten",
]

DETAIL_COLUMNS = {
    "marktwert_trend_24h": "Trend 24h",
    "marktwert_trend_7t": "Trend 7 Tage",
    "ki_trend": "KI-Trend",
    "ki_trend_status": "KI-Trend-Status",
    "roh_punkte": "Rohpunkte",
    "roh_durchschnitt": "\u00d8 Rohpunkte",
    "form_5": "Form (5)",
    "punkte": "Kickbase-Punkte gesamt",
    "durchschnitt_punkte": "\u00d8 Kickbase-Punkte",
    "median_punkte": "Median Punkte",
    "punkte_pro_mio": "Punkte pro Mio",
    "tore": "Tore",
    "assists": "Assists",
    "gelbe_karten": "Gelbe Karten",
    "rote_karten": "Rote Karten",
    "marktwert_fair_value": "Fair Value",
    "status": "Status",
    "status_text": "Statusdetail (Quelle)",
    "einsaetze": "Eins\u00e4tze",
    "startelf_einsaetze": "Startelf-Eins\u00e4tze",
    "durchschnitt_minuten": "\u00d8 Minuten",
    "maik_score_change": "MAIK-Ver\u00e4nderung",
    "maik_rolle": "MAIK-Rolle",
    "url": "LigaInsider",
}

STATUS_LABELS = {
    0: "Fit / verf\u00fcgbar",
    1: "Verletzt",
    2: "Angeschlagen",
    4: "Aufbautraining / Reha",
    8: "Rot gesperrt",
    16: "Gelb-Rot gesperrt",
    32: "5. Gelbe Karte",
    64: "Nicht im Kader",
    128: "Nicht in der Liga",
    256: "Abwesend",
}
ABSENCE_STATUS_CODES = frozenset(STATUS_LABELS) - {0}


def decode_status(value: object) -> str:
    """Translate Kickbase status codes and keep unknown values recognizable."""
    try:
        code = int(value)
    except (TypeError, ValueError, OverflowError):
        return "Unbekannt"
    return STATUS_LABELS.get(code, "Unbekannt")


def known_absences(players: pd.DataFrame) -> pd.DataFrame:
    return players[players["status_code"].isin(ABSENCE_STATUS_CODES)]


@st.cache_data(ttl=60)
def load_update_status() -> pd.DataFrame:
    try:
        return pd.read_csv("data/update_status.csv", sep=";", encoding="utf-8-sig")
    except FileNotFoundError:
        return pd.DataFrame(columns=["step", "status", "updated_at"])


@st.cache_data(ttl=300)
def load_data() -> tuple[pd.DataFrame, pd.Timestamp, pd.DataFrame]:
    players = pd.read_csv(
        "data/final/final.csv",
        sep=";",
        encoding="utf-8-sig",
        dtype={"ligainsider_id": "string"},
    )
    try:
        alternatives = pd.read_csv(
            "data/matchday/bundesliga_alternativen.csv",
            sep=";",
            encoding="utf-8-sig",
            dtype={"ligainsider_id": "string"},
        )
    except FileNotFoundError:
        alternatives = pd.DataFrame(columns=["ligainsider_id"])
    if "ligainsider_id" not in alternatives:
        alternatives["ligainsider_id"] = pd.Series(dtype="string")
    try:
        ligainsider_status = pd.read_csv(
            "data/matchday/ligainsider_status.csv",
            sep=";",
            encoding="utf-8-sig",
            dtype={"team_id": "string"},
        )
    except FileNotFoundError:
        ligainsider_status = pd.DataFrame()

    last_update = pd.to_datetime(
        players.get("retrieved_at"), errors="coerce", utc=True
    ).max()

    # Older exports may not contain every optional BaseXI field yet.
    for column in [*NUMERIC_COLUMNS, *DETAIL_COLUMNS]:
        if column not in players:
            players[column] = pd.NA

    required_columns = [
        "spieler",
        "team",
        "position",
        "maik_score",
        "marktwert",
        "punkte",
        "durchschnitt_punkte",
        "startelf",
        "ligainsider_id",
    ]
    for column in required_columns:
        if column not in players:
            players[column] = pd.NA

    players = players.drop(columns=[c for c in ["team.1"] if c in players])
    selected_columns = list(dict.fromkeys([
        *required_columns,
        "status_code",
        *[column for column in DETAIL_COLUMNS if column in players],
    ]))
    players = players[selected_columns].copy()

    for column in NUMERIC_COLUMNS:
        if column in players:
            players[column] = pd.to_numeric(players[column], errors="coerce")

    players["startelf"] = players["startelf"].map(
        lambda value: str(value).strip().casefold() in {"true", "1", "yes"}
    )
    players["status"] = players["status_code"].map(decode_status)
    players["startelf_quote"] = (
        players["startelf_einsaetze"]
        .div(players["einsaetze"].where(players["einsaetze"] > 0))
        .mul(100)
    )
    player_ids = (
        players["ligainsider_id"]
        .astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
    )
    alternative_ids = (
        alternatives["ligainsider_id"]
        .dropna()
        .astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
    )
    players["alternative"] = player_ids.isin(alternative_ids)
    players = players.drop(columns="ligainsider_id")

    players["marktwert_mio"] = players["marktwert"] / 1_000_000
    return players, last_update, ligainsider_status


def player_table(
    data: pd.DataFrame,
    columns: list[str],
    *,
    height: int = 340,
    trend_label: str = "Trend",
    trend_format: str = "%+.2f",
) -> None:
    """Render a compact, consistently formatted player table."""
    visible = data[[column for column in columns if column in data]].copy()
    if "marktwert" in visible:
        visible["marktwert"] = visible["marktwert"] / 1_000_000
    if "trend_value" in visible and "Tsd." in trend_label:
        visible["trend_value"] = visible["trend_value"] / 1_000
    if "ki_trend" in visible:
        visible["ki_trend"] = visible["ki_trend"] / 1_000
    labels = {
        "spieler": "Spieler",
        "team": "Team",
        "position": "Pos.",
        "marktwert": "MW (Mio. \u20ac)",
        "maik_score": "MAIK",
        "ki_trend": "KI-Trend (Tsd. \u20ac)",
        "durchschnitt_punkte": "\u00d8 KB",
        "punkte": "KB gesamt",
        "trend_value": trend_label,
        "value_ratio": "Score/Mio. \u20ac",
        "url": "LigaInsider",
    }
    visible = visible.rename(columns=labels)
    config = {
        "MW (Mio. \u20ac)": st.column_config.NumberColumn(format="%.2f"),
        "MAIK": st.column_config.NumberColumn(format="%.1f"),
        "KI-Trend (Tsd. \u20ac)": st.column_config.NumberColumn(format="%+.1f"),
        "\u00d8 KB": st.column_config.NumberColumn(format="%.1f"),
        "KB gesamt": st.column_config.NumberColumn(format="%.0f"),
        trend_label: st.column_config.NumberColumn(format=trend_format),
        "Score/Mio. \u20ac": st.column_config.NumberColumn(format="%.1f"),
        "LigaInsider": st.column_config.LinkColumn(display_text="Profil"),
    }
    st.dataframe(
        visible,
        width="stretch",
        height=height,
        hide_index=True,
        column_config=config,
    )


def add_market_trend(
    df: pd.DataFrame, trend_period: str, trend_unit: str
) -> pd.DataFrame:
    trend_column = (
        "marktwert_trend_24h" if trend_period == "24 Stunden" else "marktwert_trend_7t"
    )
    result = df.copy()
    result["trend_value"] = result[trend_column]
    previous_market_value = result["marktwert"] - result["trend_value"]
    result["trend_percent"] = (
        result["trend_value"]
        / previous_market_value.where(previous_market_value > 0)
        * 100
    )
    measure_column = "trend_value" if trend_unit == "Euro" else "trend_percent"
    result["trend_measure"] = result[measure_column]
    return result


def filtered_players(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Render shared filters and return scoped and movement-filtered players."""
    with st.sidebar:
        st.header("Filter")
        search = st.text_input("Spieler oder Verein", key="shared_search")
        team_options = sorted(df["team"].dropna().unique())
        teams = st.multiselect("Team", team_options, key="shared_teams")
        position_options = sorted(df["position"].dropna().unique())
        positions = st.multiselect("Position", position_options, key="shared_positions")
        status_options = sorted(df["status"].dropna().unique())
        statuses = st.multiselect("Spielerstatus", status_options, key="shared_statuses")

        with st.expander("Weitere Filter"):
            market_values = df["marktwert_mio"].dropna()
            market_bounds = (float(market_values.min()), float(market_values.max())) if not market_values.empty else (0.0, 0.0)
            maik_values = df["maik_score"].dropna()
            maik_bounds = (float(maik_values.min()), float(maik_values.max())) if not maik_values.empty else (0.0, 0.0)
            points_values = df["durchschnitt_punkte"].dropna()
            points_bounds = (float(points_values.min()), float(points_values.max())) if not points_values.empty else (0.0, 0.0)
            market_range = st.slider("Marktwert (Mio. \u20ac)", *market_bounds, value=market_bounds, step=0.5, key="shared_market") if market_bounds[0] < market_bounds[1] else market_bounds
            maik_range = st.slider("MAIK-Score", *maik_bounds, value=maik_bounds, step=100.0, key="shared_maik") if maik_bounds[0] < maik_bounds[1] else maik_bounds
            points_range = st.slider("\u00d8 Punkte", *points_bounds, value=points_bounds, step=10.0, key="shared_points") if points_bounds[0] < points_bounds[1] else points_bounds
            trend_period = st.segmented_control("Trendzeitraum", ["24 Stunden", "7 Tage"], default="24 Stunden", key="shared_trend_period")
            trend_unit = st.segmented_control("Trend-Einheit", ["Euro", "Prozent"], default="Prozent", key="shared_trend_unit")
            trend_direction = st.selectbox("Trendrichtung", ["Alle", "Anstieg", "Abstieg"], key="shared_direction")
            min_move = st.number_input("Mindestbewegung (Euro bzw. Prozent)", min_value=0.0, value=0.0, step=0.25 if trend_unit == "Prozent" else 100_000.0, key="shared_min_move")
            only_startelf = st.checkbox("Nur Startelf LigaInsider", value=True, key="shared_startelf")
            only_alternatives = st.checkbox("Nur Alternativen LigaInsider", value=False, key="shared_alternatives")

    scope = df.copy()
    scope = scope[
        scope["marktwert_mio"].between(*market_range, inclusive="both")
        | scope["marktwert_mio"].isna()
    ]
    scope = scope[
        (scope["maik_score"].between(*maik_range, inclusive="both") | scope["maik_score"].isna())
        & (scope["durchschnitt_punkte"].between(*points_range, inclusive="both") | scope["durchschnitt_punkte"].isna())
    ]
    if search:
        scope = scope[scope["spieler"].astype("string").str.contains(search, case=False, na=False) | scope["team"].astype("string").str.contains(search, case=False, na=False)]
    if teams:
        scope = scope[scope["team"].isin(teams)]
    if positions:
        scope = scope[scope["position"].isin(positions)]
    if statuses:
        scope = scope[scope["status"].isin(statuses)]
    if only_startelf or only_alternatives:
        scope = scope[(only_startelf & scope["startelf"]) | (only_alternatives & scope["alternative"])]

    scope = add_market_trend(scope, trend_period, trend_unit)
    view = scope.dropna(subset=["trend_measure"]).copy()
    if trend_direction == "Anstieg":
        view = view[view["trend_measure"] > 0]
    elif trend_direction == "Abstieg":
        view = view[view["trend_measure"] < 0]
    if min_move > 0:
        view = view[view["trend_measure"].abs() >= min_move]
    return scope, view, {"period": trend_period, "unit": trend_unit, "direction": trend_direction}
