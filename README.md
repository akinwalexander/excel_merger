# Excel Premium Merger

A simple Streamlit app that processes Excel files containing insurance policy rows. The app merges rows for the same policy and insured party when the `ppn` share proportions sum to 100%, keeping numeric totals in the first row and zeroing duplicate rows.

## Features

- Upload `.xlsx` files through a browser UI
- Validates required columns before processing
- Converts percentage-formatted `ppn` strings to numeric values
- Aggregates numeric fields when rows in a group sum to 100%
- Displays processed data and a report of skipped groups
- Downloads the processed Excel file

## Required Columns

The input Excel file must contain all of the following columns:

- `policy_code`
- `insured`
- `ppn`
- `sum_insured`
- `gross_premium`
- `commission`
- `vat`
- `net_premium`
- `amount_received`
- `amount_remitted`
- `lodgement bank`
- `subrisk_name`
- `start_date`
- `end_date`
- `receipt_date`

## Prerequisites

- Python 3.11 or newer
- `pip` installed

## Installation

1. Open a terminal in the project folder:
   ```powershell
   cd C:\Users\USER\Documents\excel_merger
   ```

2. Install required dependencies:
   ```powershell
   py -m pip install -r requirements.txt
   ```

## Running the App

Start the Streamlit app with:

```powershell
streamlit run app.py
```

If `streamlit` is not recognized, use the Python module form:

```powershell
py -m streamlit run app.py
```

Then open the URL shown in the terminal, typically `http://localhost:8501`.

## How It Works

1. Upload an Excel file.
2. The app checks that all required columns exist.
3. It converts `ppn` values from strings like `33.33%` to numeric values.
4. Rows are grouped by:
   - `policy_code`
   - `insured`
   - `start_date`
   - `end_date`
   - `subrisk_name`
   - `receipt_date`
5. If a group contains no 100% row and the sum of `ppn` values is exactly 100, the app keeps the first row and sets numeric totals in that row.
6. Duplicate rows in the group have the numeric columns zeroed.

## Output

- A preview of the processed dataset is shown in the browser.
- A download button is available to save the processed Excel file as `processed_data.xlsx`.
- A skip report displays groups that were not merged and the reason.

## Troubleshooting

- `Streamlit` not found: use `py -m streamlit run app.py` or add the Python Scripts folder to your PATH.
- Missing columns: make sure the uploaded Excel includes every required heading exactly as listed.
- Mixed-type or invalid `policy_code` / `insured` values: the app coerces these to strings for display compatibility.
- 

## License

This project is provided as-is. Modify it to fit your workflow.
