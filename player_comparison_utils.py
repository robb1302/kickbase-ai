"""Pure helpers for player comparison charts."""
import pandas as pd

AXIS_LABELS = {
    "maik_score": "MAIK-Score",
    "durchschnitt_punkte": "Ø KB-Punkte",
    "punkte": "KB-Gesamtpunkte",
    "marktwert": "Marktwert",
    "trend_measure": "Markttrend",
    "ki_trend": "KI-Tendenz",
    "marktwert_trend_24h": "Markttrend 24h",
    "marktwert_trend_7t": "Markttrend 7 Tage",
    "marktwert_fair_value": "Fair Value",
    "startelf_quote": "Startelfquote",
}
DEFAULT_AXIS_COLUMNS = [
    "maik_score",
    "durchschnitt_punkte",
    "punkte",
    "marktwert",
    "trend_measure",
    "ki_trend",
]
COMPACT_AXIS_LABELS = {
    "maik_score": "MAIK",
    "durchschnitt_punkte": "Ø KB",
    "punkte": "KB gesamt",
    "marktwert": "Marktwert",
    "ki_trend": "KI-Tendenz",
    "marktwert_trend_24h": "Trend 24h",
    "marktwert_trend_7t": "Trend 7T",
    "marktwert_fair_value": "Fair Value",
    "startelf_quote": "Startelf %",
    "einsaetze": "Einsätze",
    "startelf_einsaetze": "Startelf-E.",
    "durchschnitt_minuten": "Ø Min.",
    "maik_score_change": "MAIK Δ",
    "roh_punkte": "Rohpkt.",
    "roh_durchschnitt": "Ø Rohpkt.",
    "form_5": "Form (5)",
    "median_punkte": "Median",
    "punkte_pro_mio": "Pkt./Mio.",
    "tore": "Tore",
    "assists": "Assists",
    "gelbe_karten": "Gelb",
    "rote_karten": "Rot",
}


def normalize_axis(
    values: pd.Series, reference_values: pd.Series | None = None
) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce").astype("float64")
    reference = pd.to_numeric(
        values if reference_values is None else reference_values,
        errors="coerce",
    ).astype("float64")
    valid = reference.dropna()
    if valid.empty:
        return pd.Series(float("nan"), index=numeric.index)

    minimum = valid.min()
    spread = valid.max() - minimum
    if spread == 0:
        return numeric.where(numeric.isna(), 50.0)
    return ((numeric - minimum) / spread * 100).clip(0, 100)


def average_metric_values(
    players: pd.DataFrame, metric_columns: list[str]
) -> pd.Series:
    return players[metric_columns].apply(pd.to_numeric, errors="coerce").mean()


def apply_numeric_ranges(
    players: pd.DataFrame, ranges: dict[str, tuple[float, float]]
) -> pd.DataFrame:
    result = players
    for column, (minimum, maximum) in ranges.items():
        result = result[
            result[column].between(minimum, maximum, inclusive="both")
            | result[column].isna()
        ]
    return result


def build_numeric_axis_specs(
    players: pd.DataFrame,
    columns: list[str],
    labels: dict[str, str],
    excluded_columns: set[str],
) -> list[tuple[str, str]]:
    axes = []
    for column in dict.fromkeys(columns):
        if column in excluded_columns or column not in players:
            continue
        values = pd.to_numeric(players[column], errors="coerce")
        if values.notna().any():
            axes.append((labels.get(column, column), column))
    return axes


def build_axis_specs(
    scope: pd.DataFrame,
    numeric_columns: list[str],
    detail_columns: dict[str, str],
) -> list[tuple[str, str]]:
    columns = list(
        dict.fromkeys(
            [
                *DEFAULT_AXIS_COLUMNS,
                *numeric_columns,
                *detail_columns,
                "einsaetze",
                "startelf_einsaetze",
                "durchschnitt_minuten",
                "startelf_quote",
            ]
        )
    )
    return build_numeric_axis_specs(
        scope,
        columns,
        {**detail_columns, **AXIS_LABELS},
        {"status_code"},
    )


def compact_axis_label(
    column: str, label: str, trend_period: str, trend_unit: str
) -> str:
    if column == "trend_measure":
        period = "24h" if trend_period == "24 Stunden" else "7T"
        unit = "%" if trend_unit == "Prozent" else "€"
        return f"Trend {period} ({unit})"
    return COMPACT_AXIS_LABELS.get(column, label)


def top_positive_risers(players: pd.DataFrame, limit: int = 5) -> list[str]:
    rising = players.loc[
        pd.to_numeric(players["trend_measure"], errors="coerce") > 0,
        ["spieler", "trend_measure"],
    ].dropna(subset=["spieler", "trend_measure"])
    return (
        rising.nlargest(limit, "trend_measure")["spieler"]
        .astype(str)
        .tolist()
    )


def build_axis_containers(
    all_axes: list[str],
    selected_axes: list[str],
    selected_header: str = "Im Spider",
) -> list[dict[str, object]]:
    selected = list(dict.fromkeys(axis for axis in selected_axes if axis in all_axes))
    available = [axis for axis in all_axes if axis not in selected]
    return [
        {"header": selected_header, "items": selected},
        {"header": "Verfügbar", "items": available},
    ]


def resize_player_selection(
    selected_players: list[str],
    ranked_players: list[str],
    available_players: list[str],
    target_count: int,
) -> list[str]:
    selected = [
        player for player in selected_players if player in available_players
    ][:target_count]
    candidates = list(dict.fromkeys([*ranked_players, *available_players]))
    selected.extend(
        player
        for player in candidates
        if player not in selected and len(selected) < target_count
    )
    return selected
