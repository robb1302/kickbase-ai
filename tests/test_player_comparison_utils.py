import unittest

import pandas as pd

from player_comparison_utils import (
    apply_numeric_ranges,
    average_metric_values,
    build_axis_specs,
    build_axis_containers,
    build_numeric_axis_specs,
    compact_axis_label,
    normalize_axis,
    resize_player_selection,
    top_positive_risers,
)


class ApplyNumericRangesTests(unittest.TestCase):
    def test_filters_values_and_keeps_missing_values(self):
        players = pd.DataFrame(
            {"score": [1, 2, None, 4], "spieler": ["A", "B", "C", "D"]}
        )

        result = apply_numeric_ranges(players, {"score": (2, 4)})

        self.assertEqual(result["spieler"].tolist(), ["B", "C", "D"])


class AverageMetricValuesTests(unittest.TestCase):
    def test_averages_numeric_metrics_and_skips_missing_values(self):
        players = pd.DataFrame(
            {
                "score": [10, 20, None],
                "trend": [None, 5, 10],
            }
        )

        result = average_metric_values(players, ["score", "trend"])

        self.assertEqual(result["score"], 15)
        self.assertEqual(result["trend"], 7.5)


class NormalizeAxisTests(unittest.TestCase):
    def test_scales_values_and_preserves_missing_values(self):
        result = normalize_axis(pd.Series([10, 20, None]))

        self.assertEqual(result.iloc[0], 0)
        self.assertEqual(result.iloc[1], 100)
        self.assertTrue(pd.isna(result.iloc[2]))

    def test_normalizes_signed_values_between_selected_players(self):
        result = normalize_axis(pd.Series([-4, 0, 2]))

        self.assertEqual(result.iloc[0], 0)
        self.assertAlmostEqual(result.iloc[1], 200 / 3)
        self.assertEqual(result.iloc[2], 100)

    def test_scales_selected_values_against_global_reference(self):
        selected = pd.Series([305_830, 390_738])
        global_values = pd.Series([-500_814, 448_140])

        result = normalize_axis(selected, reference_values=global_values)

        self.assertAlmostEqual(result.iloc[0], 85.0, places=1)
        self.assertAlmostEqual(result.iloc[1], 93.95, places=2)

    def test_constant_values_map_to_middle(self):
        result = normalize_axis(pd.Series([7, 7]))

        self.assertEqual(result.tolist(), [50, 50])


class CompactAxisLabelTests(unittest.TestCase):
    def test_shortens_default_and_trend_axis_names(self):
        self.assertEqual(
            compact_axis_label("durchschnitt_punkte", "Ø KB-Punkte", "24 Stunden", "Euro"),
            "Ø KB",
        )
        self.assertEqual(
            compact_axis_label("trend_measure", "Markttrend", "7 Tage", "Prozent"),
            "Trend 7T (%)",
        )


class TopPositiveRisersTests(unittest.TestCase):
    def test_returns_largest_positive_trends_only(self):
        players = pd.DataFrame(
            {
                "spieler": ["A", "B", "C", "D", "E", "F"],
                "trend_measure": [1, 9, -5, 0, 4, 2],
            }
        )

        self.assertEqual(top_positive_risers(players, limit=3), ["B", "E", "F"])


class AxisContainerTests(unittest.TestCase):
    def test_keeps_selected_axis_order_and_lists_remaining_axes(self):
        axes = ["MAIK", "Ø KB", "Marktwert"]

        result = build_axis_containers(axes, ["Marktwert", "MAIK"])

        self.assertEqual(result[0]["items"], ["Marktwert", "MAIK"])
        self.assertEqual(result[1]["items"], ["Ø KB"])

    def test_ignores_unknown_and_duplicate_selected_axes(self):
        result = build_axis_containers(["MAIK", "Marktwert"], ["MAIK", "MAIK", "Other"])

        self.assertEqual(result[0]["items"], ["MAIK"])
        self.assertEqual(result[1]["items"], ["Marktwert"])


class NumericAxisSpecsTests(unittest.TestCase):
    def test_only_includes_numeric_metrics_with_data(self):
        players = pd.DataFrame(
            {
                "score": [2, 4],
                "empty": [None, None],
                "status_code": [0, 1],
                "team": ["A", "B"],
            }
        )

        result = build_numeric_axis_specs(
            players,
            ["score", "empty", "status_code", "team"],
            {"score": "Score"},
            {"status_code"},
        )

        self.assertEqual(result, [("Score", "score")])

    def test_build_axis_specs_provides_shared_numeric_metrics(self):
        players = pd.DataFrame(
            {
                "maik_score": [100, 200],
                "durchschnitt_punkte": [10, 20],
                "trend_measure": [-1, 1],
                "marktwert_trend_24h": [1000, 2000],
                "status_code": [0, 1],
            }
        )

        result = build_axis_specs(
            players,
            ["maik_score", "marktwert_trend_24h", "status_code"],
            {"marktwert_trend_24h": "Trend 24h"},
        )

        self.assertIn(("MAIK-Score", "maik_score"), result)
        self.assertIn(("Markttrend", "trend_measure"), result)
        self.assertIn(("Markttrend 24h", "marktwert_trend_24h"), result)
        self.assertNotIn(("status_code", "status_code"), result)


class PlayerSelectionTests(unittest.TestCase):
    def test_increasing_count_adds_ranked_players(self):
        result = resize_player_selection(
            ["B", "A"],
            ["A", "B", "C", "D"],
            ["A", "B", "C", "D", "E"],
            4,
        )

        self.assertEqual(result, ["B", "A", "C", "D"])

    def test_decreasing_count_removes_players_from_the_end(self):
        result = resize_player_selection(
            ["B", "A", "C"],
            ["A", "B", "C"],
            ["A", "B", "C"],
            2,
        )

        self.assertEqual(result, ["B", "A"])


if __name__ == "__main__":
    unittest.main()
