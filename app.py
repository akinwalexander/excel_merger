import io
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Excel Premium Merger", layout="wide")

st.title("📊 Excel Premium Merger")
st.write(
    "Upload an Excel file. Rows with the same policy_code and insured "
    "whose ppn values sum to 100% will be merged. Groups already "
    "containing a 100% row are left as-is."
)

uploaded_file = st.file_uploader(
    "Choose an Excel file",
    type=["xlsx"]
)

if uploaded_file:

    df = pd.read_excel(uploaded_file)

     # Clean up column headers: strip leading/trailing whitespace so
    # e.g. "ppn " or " insured" match the expected column names
    df.columns = df.columns.str.strip()

    required_columns = [
        "policy_code",
        "insured",
        "ppn",
        "sum_insured",
        "gross_premium",
        "commission",
        "vat",
        "net_premium",
        "amount_received",
        "amount_remitted",
        "lodgement bank",
        "subrisk_name",
        "risk_name",
        "start_date",
        "end_date",
        "receipt_date",
        "receipt_code"
    ]

    missing = [c for c in required_columns if c not in df.columns]

    if missing:
        st.error(f"Missing columns: {', '.join(missing)}")
        st.stop()

    # Normalize text fields to avoid mixed-type serialization issues
    df["policy_code"] = df["policy_code"].astype("string")
    df["insured"] = df["insured"].astype("string")
    df["subrisk_name"] = df["subrisk_name"].astype("string")
    df["risk_name"] = df["risk_name"].astype("string")
    df["receipt_date"] = pd.to_datetime(df["receipt_date"], errors="coerce")
    df["receipt_code"] = df["receipt_code"].astype("string")
    df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce")
    df["end_date"] = pd.to_datetime(df["end_date"], errors="coerce")

    # Strip stray leading/trailing/repeated whitespace from text values so
    # e.g. "ABC123 " and "ABC123" are treated as the same group key
    text_columns = ["policy_code", "insured", "subrisk_name", "risk_name", "receipt_code"]
    for col in text_columns:
        df[col] = df[col].str.strip().str.replace(r"\s+", " ", regex=True)


    # Convert share proportion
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
        "net_premium",
        "amount_received",
        "amount_remitted"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    groups = df.groupby(
        ["policy_code", "insured", "start_date", "end_date", "subrisk_name", "risk_name", "receipt_date", "receipt_code"],
        sort=False,
        dropna=False
    )

    groups_processed = 0
    rows_zeroed = 0
    skip_log = []

    TOLERANCE = 0.01  # allows for floating-point rounding, e.g. 33.33+33.33+33.34

    for key, idx in groups.groups.items():

        rows = df.loc[idx]

        share_sum = rows["_share"].sum()
        has_nan = rows["_share"].isna().any()
        has_100 = (rows["_share"] == 100).any()

        # Skip groups that already contain a 100% row — nothing to merge
        if has_100:
            skip_log.append((*key, share_sum, "contains a 100% row"))
            continue

        # Skip groups where ppn couldn't be parsed (blank/non-numeric)
        if has_nan:
            skip_log.append((*key, share_sum, "unparseable/blank ppn value"))
            continue

        # Merge only when the shares in the group add up to 100
        if abs(share_sum - 100) < TOLERANCE:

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

    st.success("Processing Complete!")

    col1, col2, col3 = st.columns(3)

    col1.metric("Groups Processed", groups_processed)
    col2.metric("Rows Zeroed", rows_zeroed)
    col3.metric("Groups Skipped", len(skip_log))

    st.dataframe(df.head(20), width="stretch")

    if skip_log:
        skip_df = pd.DataFrame(
            skip_log,
            columns=[
                "policy_code",
                "insured",
                "start_date",
                "end_date",
                "subrisk_name",
                "risk_name",
                "receipt_date",
                "receipt_code",
                "ppn_sum",
                "reason",
            ],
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