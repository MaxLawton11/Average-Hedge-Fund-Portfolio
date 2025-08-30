import os
import pandas as pd
import numpy as np
from fpdf import FPDF
from datetime import date

# -------------------------------
# Configuration
# -------------------------------
FOLDER = 'hedge_fund_data/'   # Folder containing raw hedge fund CSVs
OUTPUT_DIR = "output/"        # Folder where reports will be saved


# -------------------------------
# Step 1. Load and clean data
# -------------------------------
def load_and_clean_data(folder: str) -> pd.DataFrame:
    """
    Load all hedge fund CSVs from a folder, clean them,
    combine them, and return one standardized DataFrame.
    """
    dfs = []

    # Loop through each CSV file in the folder
    for file in os.listdir(folder):
        file_path = os.path.join(folder, file)

        # Read only the needed columns
        file_df = pd.read_csv(file_path, index_col=0)[
            ['Stock', 'Sector', 'Shares Held', 'Market Value']
        ]

        # Clean numeric columns: remove commas → convert to float
        for col in ['Shares Held', 'Market Value']:
            file_df[col] = (
                file_df[col].astype(str)
                .str.replace(',', '', regex=False)  # remove commas
                .astype(float)
            )

        dfs.append(file_df)

    # Combine all hedge fund files into one DataFrame
    combined_df = pd.concat(dfs, ignore_index=True)

    # Standardize stock tickers: strip spaces + uppercase
    combined_df['Stock'] = combined_df['Stock'].astype(str).str.strip().str.upper()

    # Group by Stock + Sector and sum up shares + market value
    result = (
        combined_df
        .groupby(['Stock', 'Sector'], as_index=False)[['Shares Held', 'Market Value']]
        .sum()
    )

    # Filter out CALL/PUT options and rows with Market Value = 0
    result = result[~result["Stock"].str.contains("CALL|PUT", case=False, na=False)]
    result = result[result['Market Value'] != 0]

    # Sort by Market Value descending
    return result.sort_values(by='Market Value', ascending=False, ignore_index=True)


# -------------------------------
# Step 2. Create a "Top N" slice
# -------------------------------
def prepare_top_n(df: pd.DataFrame, n: int) -> pd.DataFrame:
    """
    Create a DataFrame of the top N holdings with a rank column
    and percentage of total Market Value.
    """
    # Keep only the top N rows
    top_df = df.head(n).copy()

    # Insert ranking column as the first column
    top_df.insert(0, "#", np.arange(1, len(top_df) + 1))

    # Compute total market value (rounded for simplicity)
    total_value = round(top_df['Market Value'].sum(), -10)

    # Add relative market value as percent of total
    top_df['Market Value Percent'] = top_df['Market Value'] / total_value

    return top_df


# -------------------------------
# Step 3. Generate report (PDF + CSV)
# -------------------------------
def generate_report(input_df: pd.DataFrame, output_dir: str, label: str) -> str:
    """
    Generate a PDF and CSV report for a given DataFrame.

    Parameters
    ----------
    input_df : pd.DataFrame
        Cleaned and prepared portfolio DataFrame.
    output_dir : str
        Directory where the PDF and CSV will be saved.
    label : str
        Label for the report (e.g., '10', '20', '50', '100').

    Returns
    -------
    str
        Path to the generated PDF file.
    """
    # Work on a copy to avoid modifying original
    df = input_df.copy()
    os.makedirs(output_dir, exist_ok=True)  # ensure output directory exists

    # Add rounded percent column for nicer display
    df['Round %'] = (df['Market Value Percent'] * 100).round(2)

    # -----------------
    # Create PDF report
    # -----------------
    pdf = FPDF()
    pdf.add_page()

    # Title section
    pdf.set_font("Arial", size=20)
    pdf.cell(
        200, 10,
        txt=f"Average Hedge Fund Portfolio (Top {label})",
        ln=True, align="C"
    )

    # Date + copyright
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 5, txt=str(date.today()), ln=True, align="C")

    pdf.set_font("Arial", size=9)
    pdf.cell(200, 5, txt='© Max Lawton', ln=True, align="C")
    pdf.ln(6)

    # Table header
    header = df.columns.tolist()
    data = df.values.tolist()

    # Define fixed column widths (could be made dynamic later)
    col_widths = [5, 15] + [40] * (len(header) - 3) + [15]

    # Print header row
    pdf.set_font('Arial', 'B', 8)
    for i, col in enumerate(header):
        pdf.cell(col_widths[i], 5, col, border=1, align="C")
    pdf.ln()

    # Print data rows
    pdf.set_font("Arial", size=5)
    for row in data:
        for i, val in enumerate(row):
            pdf.cell(col_widths[i], 5, str(val), border=1, align="C")
        pdf.ln()

    # -----------------
    # Save report files
    # -----------------
    pdf_filename = os.path.join(output_dir, f"AHP_top{label}.pdf")
    csv_filename = os.path.join(output_dir, f"AHP_top{label}.csv")

    pdf.output(pdf_filename)           # save PDF
    df.to_csv(csv_filename, index=False)  # save CSV

    print(f"Report generated: {pdf_filename}")
    return pdf_filename


# -------------------------------
# Step 4. Run full pipeline
# -------------------------------
if __name__ == "__main__":
    # Load and clean all hedge fund data
    combined = load_and_clean_data(FOLDER)

    # Generate reports for multiple cutoffs
    for n in [10, 20, 50, 100, 200]:
        top_df = prepare_top_n(combined, n)
        generate_report(top_df, OUTPUT_DIR, label=str(n))
