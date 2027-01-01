import pandas as pd


def merge_duplicate_rows(
    frame: pd.DataFrame,
    key_columns: list[str],
    value_columns: list[str],
) -> tuple[pd.DataFrame, int, int]:
    merged = frame.copy()
    value_positions = [merged.columns.get_loc(column) for column in value_columns]
    groups = merged.groupby(key_columns, sort=False, dropna=False).indices.values()

    groups_merged = 0
    rows_zeroed = 0

    for positions in groups:
        if len(positions) < 2:
            continue

        totals = merged.iloc[positions, value_positions].sum(axis=0).to_numpy()
        merged.iloc[positions[0], value_positions] = totals
        merged.iloc[positions[1:], value_positions] = 0

        groups_merged += 1
        rows_zeroed += len(positions) - 1

    return merged, groups_merged, rows_zeroed
