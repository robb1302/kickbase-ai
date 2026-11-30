import unittest

import pandas as pd

from dashboard_common import known_absences


class KnownAbsencesTests(unittest.TestCase):
    def test_keeps_known_non_fit_statuses_only(self):
        players = pd.DataFrame(
            {
                "spieler": ["Fit", "Verletzt", "Abwesend", "Unbekannt"],
                "status_code": [0, 1, 256, 999],
            }
        )

        result = known_absences(players)

        self.assertEqual(result["spieler"].tolist(), ["Verletzt", "Abwesend"])


if __name__ == "__main__":
    unittest.main()
