import io
import streamlit as st
import pandas as pd
from merge_rows import merge_duplicate_rows

st.set_page_config(page_title="Excel Premium Merger", layout="wide")

st.title("📊 Excel Premium Merger")
st.write(
    "Upload an Excel file to merge matching policy rows."
)

uploaded_file = st.file_uploader(
    "Choose an Excel file",
    type=["xlsx"]
)

if uploaded_file:

    df = pd.read_excel(uploaded_file)

    df.columns = df.columns.str.strip()

    groups_processed = 0
    rows_zeroed = 0
    skip_log = []
    skip_columns = []

    match_keys = ["policy_number", "receipt_code", "TrackingNumber"]
    matched_values = [
        "sum_insured",
        "gross_premium",
        "commission",
        "amount_received",
        "net_premium",
    ]

    if "policy_number" in df.columns or "TrackingNumber" in df.columns:
        required_columns = match_keys + matched_values
        missing = [c for c in required_columns if c not in df.columns]

        if missing:
            st.error(f"Missing columns: {', '.join(missing)}")
            st.stop()

        st.write(
            "Rows with the same policy number, receipt code, and tracking "
            "number are merged. Numeric totals stay in the first row and "
            "duplicate rows are zeroed."
        )

        for col in match_keys:
            df[col] = (
                df[col]
                .astype("string")
                .str.strip()
                .str.replace(r"\s+", " ", regex=True)
            )

        for col in matched_values:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

        df, groups_processed, rows_zeroed = merge_duplicate_rows(
            df,
            key_columns=match_keys,
            value_columns=matched_values,
        )

    else:
        st.write(
            "Rows with the same policy_code and insured whose ppn values "
            "sum to 100% will be merged. Groups already containing a 100% "
            "row are left as-is."
        )

        required_columns = [
            "policy_code",
            "insured",
            "ppn",
            "sum_insured",
            "gross_premium",
            "commission",
            "vat",
            "amount_remitted",
            "lodgement bank",
            "subrisk_name",
            "risk_name",
            "start_date",
            "receipt_date",
            "receipt_code",
        ]

        missing = [c for c in required_columns if c not in df.columns]

        if missing:
            st.error(f"Missing columns: {', '.join(missing)}")
            st.stop()

        df["policy_code"] = df["policy_code"].astype("string")
        df["insured"] = df["insured"].astype("string")
        df["subrisk_name"] = df["subrisk_name"].astype("string")
        df["risk_name"] = df["risk_name"].astype("string")
        df["receipt_date"] = pd.to_datetime(df["receipt_date"], errors="coerce")
        df["receipt_code"] = df["receipt_code"].astype("string")
        df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce")

        text_columns = [
            "policy_code",
            "insured",
            "subrisk_name",
            "risk_name",
            "receipt_code",
        ]
        for col in text_columns:
            df[col] = df[col].str.strip().str.replace(r"\s+", " ", regex=True)

        share = (
            df["ppn"]
            .astype(str)
            .str.replace("%", "", regex=False)
            .str.strip()
        )

        df["_share"] = pd.to_numeric(share, errors="coerce")

        numeric_columns = [
            "sum_insured",
            "gross_premium",
            "commission",
            "vat",
            "amount_remitted",
        ]

        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

        groups = df.groupby(
            [
                "policy_code",
                "insured",
                "start_date",
                "subrisk_name",
                "risk_name",
                "receipt_date",
                "receipt_code",
            ],
            sort=False,
            dropna=False,
        )

        tolerance = 0.01

        for key, idx in groups.groups.items():
            rows = df.loc[idx]

            share_sum = rows["_share"].sum()
            has_nan = rows["_share"].isna().any()
            has_100 = (rows["_share"] == 100).any()

            if has_100:
                skip_log.append((*key, share_sum, "contains a 100% row"))
                continue

            if has_nan:
                skip_log.append((*key, share_sum, "unparseable/blank ppn value"))
                continue

            if abs(share_sum - 100) < tolerance:
                first = idx[0]

                for col in numeric_columns:
                    df.at[first, col] = rows[col].sum()

                if len(idx) > 1:
                    for i in idx[1:]:
                        for col in numeric_columns:
                            df.at[i, col] = 0

                    rows_zeroed += len(idx) - 1

                groups_processed += 1
            else:
                skip_log.append((*key, share_sum, f"sum ≠ 100 (got {share_sum})"))

        df.drop(columns="_share", inplace=True)
        skip_columns = [
            "policy_code",
            "insured",
            "start_date",
            "subrisk_name",
            "risk_name",
            "receipt_date",
            "receipt_code",
            "ppn_sum",
            "reason",
        ]

    st.success("Processing Complete!")

    col1, col2, col3 = st.columns(3)

    col1.metric("Groups Processed", groups_processed)
    col2.metric("Rows Zeroed", rows_zeroed)
    col3.metric("Groups Skipped", len(skip_log))

    st.dataframe(df.head(20), width="stretch")

    if skip_log:
        skip_df = pd.DataFrame(
            skip_log,
            columns=skip_columns,
        )
        st.subheader("⚠️ Groups Not Merged")
        st.dataframe(skip_df, width="stretch")

    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)

    output.seek(0)

    st.download_button(
        "📥 Download Processed Excel",
        data=output,
        file_name="processed_data.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )