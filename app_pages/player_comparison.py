"""Compare players with a normalized spider chart."""
import plotly.graph_objects as go
import pandas as pd
import streamlit as st
from plotly.colors import qualitative
from streamlit_sortables import sort_items

from dashboard_common import (
    DETAIL_COLUMNS,
    NUMERIC_COLUMNS,
    add_market_trend,
    filtered_players,
    load_data,
)
from player_comparison_utils import (
    AXIS_LABELS,
    DEFAULT_AXIS_COLUMNS,
    average_metric_values,
    build_axis_containers,
    build_axis_specs,
    normalize_axis,
    resize_player_selection,
    top_positive_risers,
)

MAX_PLAYERS = 10
DEFAULT_PLAYERS = 5
PLAYER_SELECTION_KEY = "comparison_selected_players"
PLAYER_COUNT_KEY = "comparison_player_count"
AXIS_SELECTION_KEY = "comparison_selected_axes"
HIGHLIGHT_KEY = "comparison_highlighted_player"
SCALE_MODE_KEY = "comparison_scale_mode"
AVERAGE_VISIBLE_KEY = "comparison_show_average"

GLOBAL_SCALE_MODE = "Gesamter Spielerbestand"
SELECTED_SCALE_MODE = "Nur ausgewählte Spieler"

def format_raw_value(value: object, column: str, trend_unit: str) -> str:
    if pd.isna(value):
        return "—"

    value = float(value)
    if column in {"marktwert", "marktwert_fair_value"}:
        return f"{value / 1_000_000:.2f}".replace(".", ",") + " Mio. €"
    if column in {
        "ki_trend",
        "marktwert_trend_24h",
        "marktwert_trend_7t",
    }:
        return f"{value / 1_000:+.1f} Tsd. €".replace(".", ",")
    if column == "trend_measure":
        if trend_unit == "Euro":
            return f"{value:+.0f} €"
        return f"{value:+.2f} %".replace(".", ",")
    if column == "startelf_quote":
        return f"{value:.1f} %".replace(".", ",")
    if column in {
        "maik_score",
        "durchschnitt_punkte",
        "roh_punkte",
        "roh_durchschnitt",
        "form_5",
        "median_punkte",
        "punkte_pro_mio",
        "maik_score_change",
        "durchschnitt_minuten",
    }:
        return f"{value:.1f}".replace(".", ",")
    return f"{value:.0f}"


def resize_selection(ranked_players: list[str], available_players: list[str]) -> None:
    selected = resize_player_selection(
        st.session_state[PLAYER_SELECTION_KEY],
        ranked_players,
        available_players,
        st.session_state[PLAYER_COUNT_KEY],
    )
    st.session_state[PLAYER_SELECTION_KEY] = selected
    st.session_state[PLAYER_COUNT_KEY] = len(selected)


def sync_count_from_selection() -> None:
    st.session_state[PLAYER_COUNT_KEY] = len(
        st.session_state[PLAYER_SELECTION_KEY]
    )


def clear_player_selection() -> None:
    st.session_state[PLAYER_SELECTION_KEY] = []
    st.session_state[PLAYER_COUNT_KEY] = 0


players, _, _ = load_data()
scope, _, filters = filtered_players(players)
st.title("Spielervergleich", icon=":material/radar:")
st.caption(
    "Vergleiche Spieler mit Kennzahlen aus den Tabellen. Du kannst die Skalen "
    "am gesamten Spielerbestand oder nur an den ausgewählten Spielern ausrichten."
)
st.radio(
    "Skalenbezug",
    options=[GLOBAL_SCALE_MODE, SELECTED_SCALE_MODE],
    horizontal=True,
    key=SCALE_MODE_KEY,
)
st.caption(
    "Der niedrigste und höchste Wert im jeweiligen Bezugspool entsprechen 0 "
    "und 100. Der Durchschnitt wird über denselben Bezugspool berechnet."
)

reference_data = add_market_trend(players, filters["period"], filters["unit"])
axis_specs = build_axis_specs(reference_data, NUMERIC_COLUMNS, DETAIL_COLUMNS)
available_axes = [label for label, _ in axis_specs]
default_axes = [
    AXIS_LABELS[column]
    for column in DEFAULT_AXIS_COLUMNS
    if AXIS_LABELS[column] in available_axes
]
if AXIS_SELECTION_KEY not in st.session_state:
    st.session_state[AXIS_SELECTION_KEY] = default_axes
else:
    st.session_state[AXIS_SELECTION_KEY] = [
        axis
        for axis in st.session_state[AXIS_SELECTION_KEY]
        if axis in available_axes
    ]

with st.expander("Spider-Achsen", expanded=False):
    st.caption(
        "Ziehe Kennzahlen zwischen den Listen, um sie hinzuzufügen oder zu entfernen. "
        "Die Reihenfolge links bestimmt die Reihenfolge im Spider."
    )
    axis_containers = build_axis_containers(
        available_axes, st.session_state[AXIS_SELECTION_KEY]
    )
    sorted_axis_containers = sort_items(
        axis_containers,
        multi_containers=True,
        direction="vertical",
        key="comparison_axis_sortable",
    )
    selected_axes = sorted_axis_containers[0]["items"]
    st.session_state[AXIS_SELECTION_KEY] = selected_axes

available_players = sorted(scope["spieler"].dropna().astype(str).unique())
ranked_players = (
    scope.dropna(subset=["trend_measure"])
    .sort_values("trend_measure", ascending=False)["spieler"]
    .dropna()
    .astype(str)
    .drop_duplicates()
    .tolist()
)
if PLAYER_SELECTION_KEY not in st.session_state:
    st.session_state[PLAYER_SELECTION_KEY] = top_positive_risers(
        scope, min(DEFAULT_PLAYERS, MAX_PLAYERS)
    )
else:
    st.session_state[PLAYER_SELECTION_KEY] = [
        player
        for player in st.session_state[PLAYER_SELECTION_KEY]
        if player in available_players
    ][:MAX_PLAYERS]
st.session_state[PLAYER_COUNT_KEY] = len(st.session_state[PLAYER_SELECTION_KEY])

slider_max = min(MAX_PLAYERS, len(available_players))
count_column, clear_column = st.columns([3, 1], vertical_alignment="bottom")
with count_column:
    if available_players:
        st.slider(
            "Anzahl Spieler",
            min_value=0,
            max_value=slider_max,
            step=1,
            key=PLAYER_COUNT_KEY,
            on_change=resize_selection,
            args=(ranked_players, available_players),
        )
with clear_column:
    st.button(
        "Auswahl leeren",
        key="clear_player_comparison",
        on_click=clear_player_selection,
        use_container_width=True,
    )

st.caption(
    "Standardmäßig sind die fünf größten positiven Marktanstiege ausgewählt. "
    "Der Regler ergänzt beim Erhöhen weitere Spieler nach Marktanstieg; beim "
    "Entfernen eines Spielers wird die Anzahl angepasst."
)
selected_players = st.multiselect(
    "Spieler auswählen",
    options=available_players,
    max_selections=MAX_PLAYERS,
    key=PLAYER_SELECTION_KEY,
    on_change=sync_count_from_selection,
)

if not selected_players:
    st.info("Wähle Spieler für den Vergleich aus.")
else:
    selected = (
        scope.drop_duplicates("spieler")
        .set_index("spieler", drop=False)
        .loc[selected_players]
    )
    reference_scope = (
        reference_data
        if st.session_state[SCALE_MODE_KEY] == GLOBAL_SCALE_MODE
        else selected
    )
    average_label = (
        "Durchschnitt · Gesamtbestand"
        if st.session_state[SCALE_MODE_KEY] == GLOBAL_SCALE_MODE
        else "Durchschnitt · Auswahl"
    )
    show_average = st.checkbox(
        "Durchschnittsspieler anzeigen",
        value=True,
        key=AVERAGE_VISIBLE_KEY,
    )
    trend_unit = "%" if filters["unit"] == "Prozent" else "€"
    metric_specs = []
    axis_columns = dict(axis_specs)
    for axis in selected_axes:
        column = axis_columns[axis]
        label = (
            f"Markttrend ({filters['period']}, {trend_unit})"
            if column == "trend_measure"
            else axis
        )
        metric_specs.append((label, column))

    raw_table = pd.DataFrame({"Spieler": selected["spieler"].astype(str).tolist()})
    average_values = average_metric_values(
        reference_scope.drop_duplicates("spieler"),
        [column for _, column in metric_specs],
    )
    for metric_label, column in metric_specs:
        raw_table[metric_label] = [
            format_raw_value(value, column, filters["unit"])
            for value in selected[column]
        ]
    if show_average:
        raw_table.loc[len(raw_table)] = [
            average_label,
            *[
                format_raw_value(average_values[column], column, filters["unit"])
                for _, column in metric_specs
            ],
        ]

    if len(metric_specs) < 3:
        st.info("Wähle mindestens drei Achsen aus, um den Spider-Graphen anzuzeigen.")
    elif len(selected_players) < 2:
        st.info("Wähle mindestens zwei Spieler, damit die Skalen vergleichbar sind.")
    else:
        normalized_data = {"spieler": selected["spieler"].astype(str).to_numpy()}
        for metric_label, column in metric_specs:
            normalized_data[metric_label] = normalize_axis(
                selected[column], reference_values=reference_scope[column]
            ).to_numpy()
        normalized_by_player = (
            pd.DataFrame(normalized_data)
            .drop_duplicates("spieler")
            .set_index("spieler")
        )
        raw_by_player = raw_table.set_index("Spieler")
        figure = go.Figure()
        highlight_options = ["Keiner", *selected_players]
        if st.session_state.get(HIGHLIGHT_KEY, "Keiner") not in highlight_options:
            st.session_state[HIGHLIGHT_KEY] = "Keiner"
        highlighted_player = st.selectbox(
            "Spieler hervorheben",
            options=highlight_options,
            key=HIGHLIGHT_KEY,
        )
        teams_by_player = selected.set_index("spieler")["team"].to_dict()
        colors = qualitative.Dark24

        for player_index, player in enumerate(selected_players):
            is_highlighted = player == highlighted_player
            is_dimmed = highlighted_player != "Keiner" and not is_highlighted
            color = colors[player_index % len(colors)]
            radar_values = []
            hover_values = []
            for metric_label, _ in metric_specs:
                normalized_value = normalized_by_player.loc[player, metric_label]
                radar_values.append(
                    None if pd.isna(normalized_value) else float(normalized_value)
                )
                hover_values.append(raw_by_player.loc[player, metric_label])

            figure.add_trace(
                go.Scatterpolar(
                    r=radar_values + radar_values[:1],
                    theta=[label for label, _ in metric_specs]
                    + [metric_specs[0][0]],
                    customdata=hover_values + hover_values[:1],
                    mode="lines+markers",
                    fill="toself",
                    connectgaps=False,
                    opacity=0.18 if is_dimmed else 1,
                    line={
                        "color": color,
                        "width": 4 if is_highlighted else 2,
                    },
                    marker={
                        "color": color,
                        "size": 10 if is_highlighted else 6,
                    },
                    legendgroup=player,
                    name=f"{player} · {teams_by_player[player]}",
                    hovertemplate=(
                        "%{theta}: %{customdata}<br>"
                        "Vergleichsskala: %{r:.0f}/100<extra>%{fullData.name}</extra>"
                    ),
                )
            )
            valid_points = [
                (index, value)
                for index, value in enumerate(radar_values)
                if value is not None
            ]
            if valid_points:
                strongest_axis, highest_value = max(
                    valid_points, key=lambda item: item[1]
                )
                label_radius = min(
                    117,
                    highest_value + 5 + player_index * 1.3,
                )
                text_positions = [
                    "top center",
                    "bottom center",
                    "middle right",
                    "middle left",
                ]
                figure.add_trace(
                    go.Scatterpolar(
                        r=[label_radius],
                        theta=[metric_specs[strongest_axis][0]],
                        text=[player],
                        mode="text",
                        textposition=text_positions[
                            player_index % len(text_positions)
                        ],
                        textfont={
                            "color": color,
                            "size": 14 if is_highlighted else 11,
                        },
                        showlegend=False,
                        hoverinfo="skip",
                        legendgroup=player,
                    )
                )

        if show_average:
            average_radar_values = []
            average_hover_values = []
            for metric_label, column in metric_specs:
                normalized_value = normalize_axis(
                    pd.Series([average_values[column]]),
                    reference_values=reference_scope[column],
                ).iloc[0]
                average_radar_values.append(
                    None if pd.isna(normalized_value) else float(normalized_value)
                )
                average_hover_values.append(
                    format_raw_value(
                        average_values[column], column, filters["unit"]
                    )
                )

            figure.add_trace(
                go.Scatterpolar(
                    r=average_radar_values + average_radar_values[:1],
                    theta=[label for label, _ in metric_specs]
                    + [metric_specs[0][0]],
                    customdata=average_hover_values + average_hover_values[:1],
                    mode="lines+markers",
                    fill="none",
                    connectgaps=False,
                    line={"color": "#202020", "width": 3, "dash": "dash"},
                    marker={
                        "color": "#202020",
                        "size": 8,
                        "symbol": "diamond",
                    },
                    name=average_label,
                    hovertemplate=(
                        "%{theta}: %{customdata}<br>"
                        "Vergleichsskala: %{r:.0f}/100<extra>%{fullData.name}</extra>"
                    ),
                )
            )

        figure.update_layout(
            polar={
                "radialaxis": {
                    "visible": True,
                    "range": [0, 120],
                    "tickvals": [0, 25, 50, 75, 100],
                },
                "domain": {"x": [0, 0.72]},
            },
            showlegend=True,
            height=560,
            margin={"l": 35, "r": 180, "t": 35, "b": 35},
            legend={
                "title": {"text": "Spieler · Verein"},
                "orientation": "v",
                "x": 1.02,
                "y": 1,
                "xanchor": "left",
                "yanchor": "top",
            },
        )
        st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})

    st.subheader("Originalwerte")
    st.dataframe(raw_table, width="stretch", hide_index=True)
