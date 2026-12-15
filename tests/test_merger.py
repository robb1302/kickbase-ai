import unittest

import pandas as pd

from src.merger import preserve_previous_ligainsider_data


class PreservePreviousLigaInsiderDataTests(unittest.TestCase):
    def test_restores_valid_links_by_player_name(self):
        players = pd.DataFrame(
            {
                "spieler": ["Said El Mala", "New Player"],
                "url": [None, None],
            }
        )
        previous = pd.DataFrame(
            {
                "spieler": ["Said El Mala"],
                "ligainsider_id": ["38546"],
                "url": ["https://www.ligainsider.de/said-el-mala_38546/"],
                "verein": ["FC Cologne"],
                "verein_id": [15],
            }
        )

        result = preserve_previous_ligainsider_data(players, previous)

        self.assertEqual(
            result.loc[0, "url"],
            "https://www.ligainsider.de/said-el-mala_38546/",
        )
        self.assertEqual(result.loc[0, "ligainsider_id"], "38546")
        self.assertTrue(pd.isna(result.loc[1, "url"]))

    def test_replaces_invalid_url_with_previous_valid_link(self):
        players = pd.DataFrame(
            {"spieler": ["Said El Mala"], "url": ["None"]}
        )
        previous = pd.DataFrame(
            {
                "spieler": ["Said El Mala"],
                "url": ["https://www.ligainsider.de/said-el-mala_38546/"],
            }
        )

        result = preserve_previous_ligainsider_data(players, previous)

        self.assertEqual(
            result.loc[0, "url"],
            "https://www.ligainsider.de/said-el-mala_38546/",
        )


if __name__ == "__main__":
    unittest.main()
