"""Download the UCI Online Retail dataset and check that it is usable.

Run from the project folder:
    python -m src.download_data            # download if missing, then check
    python -m src.download_data --force    # download again
"""

import argparse
import io
import sys
import urllib.error
import urllib.request
import zipfile

import pandas as pd

from src.config import DATASET_URL, EXPECTED_COLUMNS, RAW_DATA_DIR, RAW_DATA_FILE
from src.data_cleaning import load_raw


def download_dataset(force: bool = False) -> None:
    """Download the ZIP from UCI and save the Excel file into data/raw."""
    if RAW_DATA_FILE.exists() and not force:
        print(f"Already downloaded: {RAW_DATA_FILE.name} (use --force to redo)")
        return

    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    print("Downloading from UCI (about 23 MB)...")
    with urllib.request.urlopen(DATASET_URL, timeout=120) as response:
        zip_bytes = response.read()

    # Read the one file we need out of the ZIP, held in memory.
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        excel_bytes = archive.read(RAW_DATA_FILE.name)

    RAW_DATA_FILE.write_bytes(excel_bytes)
    print(f"Saved: data/raw/{RAW_DATA_FILE.name} ({len(excel_bytes) / 1e6:.1f} MB)")


def check_dataset() -> pd.DataFrame:
    """Open the Excel file, confirm its columns, and print a first look."""
    print("Opening the Excel file (this can take a minute)...")
    data = load_raw()

    if list(data.columns) != EXPECTED_COLUMNS:
        raise ValueError(f"Unexpected columns: {list(data.columns)}")

    print(f"\nRows:       {len(data):,}")
    print(f"Columns:    {data.shape[1]}")
    print(f"First sale: {data['InvoiceDate'].min()}")
    print(f"Last sale:  {data['InvoiceDate'].max()}")
    print("\nFirst 5 rows:")
    print(data.head().to_string())
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="download again")
    args = parser.parse_args()

    try:
        download_dataset(force=args.force)
        check_dataset()
    except (urllib.error.URLError, TimeoutError) as error:
        sys.exit(f"Download failed. Check your internet connection. Details: {error}")
    except (zipfile.BadZipFile, KeyError, ValueError) as error:
        sys.exit(f"The file is not what we expected. Try --force. Details: {error}")

    print("\nPhase 1 check passed: the dataset is ready.")


if __name__ == "__main__":
    main()
