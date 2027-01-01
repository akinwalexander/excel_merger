import unittest

import pandas as pd

from merge_rows import merge_duplicate_rows


class MergeDuplicateRowsTests(unittest.TestCase):
    def test_sums_values_only_when_all_keys_match(self):
        frame = pd.DataFrame(
            {
                "policy_number": ["P-1", "P-1", "P-1"],
                "receipt_code": ["R-1", "R-1", "R-1"],
                "TrackingNumber": ["T-1", "T-1", "T-2"],
                "sum_insured": [100.0, 40.0, 25.0],
                "gross_premium": [10.0, -2.0, 3.0],
                "commission": [1.0, 0.5, 0.25],
                "amount_received": [8.0, -1.0, 2.0],
                "other": ["kept", "also kept", "separate"],
            }
        )

        merged, groups_merged, rows_zeroed = merge_duplicate_rows(
            frame,
            key_columns=["policy_number", "receipt_code", "TrackingNumber"],
            value_columns=[
                "sum_insured",
                "gross_premium",
                "commission",
                "amount_received",
            ],
        )

        self.assertEqual(groups_merged, 1)
        self.assertEqual(rows_zeroed, 1)
        self.assertEqual(
            merged.loc[0, ["sum_insured", "gross_premium", "commission", "amount_received"]].tolist(),
            [140.0, 8.0, 1.5, 7.0],
        )
        self.assertEqual(
            merged.loc[1, ["sum_insured", "gross_premium", "commission", "amount_received"]].tolist(),
            [0.0, 0.0, 0.0, 0.0],
        )
        self.assertEqual(merged.loc[2, "gross_premium"], 3.0)
        self.assertEqual(merged["other"].tolist(), frame["other"].tolist())


if __name__ == "__main__":
    unittest.main()
