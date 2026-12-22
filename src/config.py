"""Central settings: every file path and dataset constant lives here.

Other files import from this module, so if a path changes we edit one line
instead of hunting through the whole project.
"""

from pathlib import Path

# This file is <project>/src/config.py, so parents[1] is the project folder.
# Building paths from here works on any computer, including Streamlit Cloud.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
ASSETS_DIR = PROJECT_ROOT / "assets"

DATASET_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
RAW_DATA_FILE = RAW_DATA_DIR / "Online Retail.xlsx"

# Files created by the cleaning step (Phase 2).
SALES_FILE = PROCESSED_DATA_DIR / "sales_clean.parquet"
CANCELLATIONS_FILE = PROCESSED_DATA_DIR / "cancellations.parquet"
CLEANING_LOG_FILE = PROCESSED_DATA_DIR / "cleaning_log.csv"

# The columns UCI documents for this dataset, in order.
EXPECTED_COLUMNS = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
]

# Codes for fees, postage and accounting entries. They are not products, so
# they are left out of product sales.
NON_PRODUCT_CODES = [
    "AMAZONFEE",  # marketplace fee
    "B",  # bad debt adjustment
    "BANK CHARGES",
    "C2",  # carriage
    "CRUK",  # charity commission
    "D",  # discount
    "DOT",  # Dotcom postage
    "M",  # manual adjustment
    "POST",  # postage
    "S",  # samples
]

# Clearer names for two abbreviated countries.
COUNTRY_NAMES = {"EIRE": "Ireland", "RSA": "South Africa"}

# Three-letter ISO codes used to draw the world map. "Channel Islands",
# "European Community" and "Unspecified" are not single countries on the map,
# so they appear in the tables and bar charts only.
COUNTRY_ISO = {
    "Australia": "AUS",
    "Austria": "AUT",
    "Bahrain": "BHR",
    "Belgium": "BEL",
    "Brazil": "BRA",
    "Canada": "CAN",
    "Cyprus": "CYP",
    "Czech Republic": "CZE",
    "Denmark": "DNK",
    "Finland": "FIN",
    "France": "FRA",
    "Germany": "DEU",
    "Greece": "GRC",
    "Hong Kong": "HKG",
    "Iceland": "ISL",
    "Ireland": "IRL",
    "Israel": "ISR",
    "Italy": "ITA",
    "Japan": "JPN",
    "Lebanon": "LBN",
    "Lithuania": "LTU",
    "Malta": "MLT",
    "Netherlands": "NLD",
    "Norway": "NOR",
    "Poland": "POL",
    "Portugal": "PRT",
    "Saudi Arabia": "SAU",
    "Singapore": "SGP",
    "South Africa": "ZAF",
    "Spain": "ESP",
    "Sweden": "SWE",
    "Switzerland": "CHE",
    "USA": "USA",
    "United Arab Emirates": "ARE",
    "United Kingdom": "GBR",
}

WEEKDAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]
