"""Phase 2: turn the raw Excel file into a clean, analysis-ready dataset.

Run from the project folder:
    python -m src.data_cleaning

Creates three files in data/processed:
    sales_clean.parquet    one row per product line that was really sold
    cancellations.parquet  cancelled lines, kept for cancellation analysis
    cleaning_log.csv       how many rows (and how much money) each step removed
"""

import sys

import pandas as pd

from src.config import (
    CANCELLATIONS_FILE,
    CLEANING_LOG_FILE,
    COUNTRY_NAMES,
    NON_PRODUCT_CODES,
    PROCESSED_DATA_DIR,
    RAW_DATA_FILE,
    SALES_FILE,
    WEEKDAYS,
)


def load_raw() -> pd.DataFrame:
    """Read the Excel file.

    InvoiceNo and StockCode mix numbers and letters ("536365", "C536379"),
    so we read them as text to keep every value exactly as written.
    """
    return pd.read_excel(RAW_DATA_FILE, dtype={"InvoiceNo": str, "StockCode": str})


def inspect_raw(raw: pd.DataFrame) -> None:
    """Print the data quality checks we do before changing anything."""
    cancelled = raw["InvoiceNo"].str.startswith("C")
    print(f"Shape: {raw.shape[0]:,} rows x {raw.shape[1]} columns\n")
    print("Data types:")
    print(raw.dtypes.to_string())
    print("\nMissing values:")
    print(raw.isna().sum().to_string())
    print(f"\nExact duplicate rows:        {raw.duplicated().sum():,}")
    print(f"Cancelled lines (C...):      {cancelled.sum():,}")
    print(f"Quantity of zero or less:    {(raw['Quantity'] <= 0).sum():,}")
    print(f"Unit price of zero or less:  {(raw['UnitPrice'] <= 0).sum():,}")


def standardise_text(data: pd.DataFrame) -> pd.DataFrame:
    """Tidy codes, countries and product names so equal things look equal."""
    data = data.copy()
    data["StockCode"] = data["StockCode"].str.strip().str.upper()
    data["Country"] = data["Country"].str.strip().replace(COUNTRY_NAMES)
    data["Description"] = (
        data["Description"].str.strip().str.replace(r"\s+", " ", regex=True)
    )
    return data


def product_names(sales: pd.DataFrame) -> pd.Series:
    """Find the most common description for each StockCode.

    Some codes have several spellings. Without this step one product would be
    split across several bars in a chart.
    """
    return (
        sales.groupby(["StockCode", "Description"])
        .size()
        .reset_index(name="lines")
        .sort_values(["lines", "Description"], ascending=[False, True])
        .drop_duplicates("StockCode")
        .set_index("StockCode")["Description"]
    )


def find_reversed_sales(sales: pd.DataFrame, cancelled: pd.DataFrame) -> pd.Index:
    """Return the index of sales that were later cancelled in full.

    A cancellation is a separate row, so deleting only the "C" rows would leave
    the original sale in the data even though the money was never kept.

    Rule 1: same customer, product and quantity, sold before the cancellation.
            If several sales fit, the most recent one is chosen.
    Rule 2: the credit was entered as "Manual" (code M): same customer, same
            day and exactly the same amount.
    """
    known_sales = sales.dropna(subset=["CustomerID"]).copy()
    known_sales["SaleIndex"] = known_sales.index
    known_cancelled = cancelled.dropna(subset=["CustomerID"]).copy()

    # Rule 1. merge_asof joins each cancellation to the latest earlier sale.
    returns = known_cancelled.assign(Quantity=-known_cancelled["Quantity"])
    rule_1 = pd.merge_asof(
        returns.sort_values("InvoiceDate"),
        known_sales[
            ["InvoiceDate", "CustomerID", "StockCode", "Quantity", "SaleIndex"]
        ].sort_values("InvoiceDate"),
        on="InvoiceDate",
        by=["CustomerID", "StockCode", "Quantity"],
        direction="backward",
    )["SaleIndex"]

    # Rule 2. Compare amounts in whole pence to avoid decimal rounding issues.
    manual = known_cancelled[known_cancelled["StockCode"] == "M"]
    rule_2 = known_sales.assign(
        Day=known_sales["InvoiceDate"].dt.date,
        Pence=(known_sales["Quantity"] * known_sales["UnitPrice"] * 100).round(),
    ).merge(
        manual.assign(
            Day=manual["InvoiceDate"].dt.date,
            Pence=(-manual["Quantity"] * manual["UnitPrice"] * 100).round(),
        )[["CustomerID", "Day", "Pence"]],
        on=["CustomerID", "Day", "Pence"],
    )["SaleIndex"]

    matched = pd.concat([rule_1, rule_2]).dropna().astype("int64").unique()
    return pd.Index(matched)


def add_features(sales: pd.DataFrame) -> pd.DataFrame:
    """Create the revenue and calendar columns used by every later step."""
    dates = sales["InvoiceDate"]
    return sales.assign(
        Revenue=(sales["Quantity"] * sales["UnitPrice"]).round(2),
        Year=dates.dt.year,
        Month=dates.dt.month,
        Day=dates.dt.day,
        Weekday=pd.Categorical(dates.dt.day_name(), categories=WEEKDAYS, ordered=True),
        Hour=dates.dt.hour,
    )


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Apply every cleaning rule. Returns (sales, cancellations, log)."""
    log = []

    def record(step: str, before: pd.DataFrame, after: pd.DataFrame) -> None:
        """Note how many rows and how much money a step removed."""
        value_before = (before["Quantity"] * before["UnitPrice"]).sum()
        value_after = (after["Quantity"] * after["UnitPrice"]).sum()
        log.append(
            {
                "step": step,
                "rows_removed": len(before) - len(after),
                "value_removed": round(value_before - value_after, 2),
                "rows_left": len(after),
            }
        )

    data = standardise_text(raw)
    data["InvoiceDate"] = pd.to_datetime(data["InvoiceDate"])
    # "Int64" (capital I) is a whole-number type that allows missing values.
    data["CustomerID"] = data["CustomerID"].astype("Int64")

    # 1. Exact duplicates: every column identical, so most likely entered twice.
    unique_rows = data.drop_duplicates()
    record("Remove exact duplicate rows", data, unique_rows)

    # 2. Cancellations have an invoice number starting with C.
    is_cancelled = unique_rows["InvoiceNo"].str.startswith("C")
    cancelled = unique_rows[is_cancelled]
    sales = unique_rows[~is_cancelled]
    record("Move cancelled lines to their own file", unique_rows, sales)

    # 3. Zero or negative values are stock corrections, gifts and bad debts.
    valid = sales[(sales["Quantity"] > 0) & (sales["UnitPrice"] > 0)]
    record("Remove zero or negative quantity or price", sales, valid)

    # 4. Original sales that were later cancelled in full.
    kept = valid.drop(index=find_reversed_sales(valid, cancelled))
    record("Remove sales that were later cancelled in full", valid, kept)

    # 5. Postage, fees and manual adjustments are not products.
    products = kept[~kept["StockCode"].isin(NON_PRODUCT_CODES)]
    record("Remove postage, fees and adjustments", kept, products)

    names = product_names(products)
    products = products.assign(Description=products["StockCode"].map(names))
    products = add_features(products)
    products["InvoiceNo"] = products["InvoiceNo"].astype("int64")
    # "category" stores repeated text once, which saves a lot of memory.
    for column in ["StockCode", "Description", "Country"]:
        products[column] = products[column].astype("category")
    products = products.sort_values(["InvoiceDate", "InvoiceNo"], ignore_index=True)

    cancelled = cancelled[~cancelled["StockCode"].isin(NON_PRODUCT_CODES)].assign(
        CancelledValue=lambda d: (-d["Quantity"] * d["UnitPrice"]).round(2),
        # Use the same product names as the sales file, where the code exists.
        Description=lambda d: d["StockCode"].map(names).fillna(d["Description"]),
    )
    return products, cancelled.reset_index(drop=True), pd.DataFrame(log)


def check_clean(sales: pd.DataFrame) -> None:
    """Stop with an error if the cleaned data breaks one of our promises."""
    checks = {
        "no missing values except CustomerID": not sales.drop(columns="CustomerID")
        .isna()
        .any()
        .any(),
        "all quantities are positive": (sales["Quantity"] > 0).all(),
        "all prices are positive": (sales["UnitPrice"] > 0).all(),
        "each product code has one name": (
            sales.groupby("StockCode", observed=True)["Description"].nunique() == 1
        ).all(),
    }
    for name, passed in checks.items():
        print(f"  {'PASS' if passed else 'FAIL'}  {name}")
    if not all(checks.values()):
        raise ValueError("The cleaned data failed a quality check.")


def load_sales() -> pd.DataFrame:
    """Load the cleaned sales. Used by the notebook, report and dashboard."""
    return pd.read_parquet(SALES_FILE)


def load_cancellations() -> pd.DataFrame:
    """Load the cancelled product lines."""
    return pd.read_parquet(CANCELLATIONS_FILE)


def main() -> None:
    if not RAW_DATA_FILE.exists():
        sys.exit("Raw data not found. First run: python -m src.download_data")

    print("Reading the Excel file (this can take a minute)...\n")
    raw = load_raw()
    inspect_raw(raw)

    sales, cancelled, log = clean(raw)
    print("\nCleaning steps:")
    print(log.to_string(index=False, float_format="{:,.2f}".format))

    print("\nQuality checks:")
    check_clean(sales)

    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    sales.to_parquet(SALES_FILE, index=False)
    cancelled.to_parquet(CANCELLATIONS_FILE, index=False)
    log.to_csv(CLEANING_LOG_FILE, index=False)

    no_customer = sales["CustomerID"].isna()
    print(f"\nClean rows:              {len(sales):,}")
    print(f"Revenue:                 £{sales['Revenue'].sum():,.2f}")
    print(f"Rows without CustomerID: {no_customer.sum():,} ({no_customer.mean():.1%})")
    print("\nPhase 2 check passed: files saved in data/processed.")


if __name__ == "__main__":
    main()
