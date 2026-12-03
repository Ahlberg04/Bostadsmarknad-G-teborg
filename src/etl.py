from pathlib import Path
import sqlite3
import pandas as pd

MONTH_MAP = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04",
    "maj": "05", "jun": "06", "jul": "07", "aug": "08",
    "sep": "09", "okt": "10", "nov": "11", "dec": "12",
}

def parse_swedish_month(val):
    if not isinstance(val, str):
        return pd.NaT
    parts = val.strip().lower().replace("-", " ").split()
    if len(parts) != 2:
        return pd.NaT
    m_str, y_str = parts
    month = MONTH_MAP.get(m_str)
    if not month:
        return pd.NaT
    year = int(y_str) + 2000 if len(y_str) == 2 else int(y_str)
    return pd.Timestamp(f"{year}-{month}")

data_dir = Path("B_analys_AA")
area_files = sorted(data_dir.glob("Svensk Mäklarstatistik Bostadsrätter *.xlsx"))

frames = []
for file_path in area_files:
    area_name = (
        file_path.stem
        .replace("Svensk Mäklarstatistik Bostadsrätter ", "")
        .strip()
    )
    df = pd.read_excel(file_path, skiprows=2)
    df = df.dropna(subset=["Månad"]).copy()
    df["area"] = area_name
    df["date"] = df["Månad"].apply(parse_swedish_month)
    df["kr_per_kvm"] = pd.to_numeric(df["kr/kvm"], errors="coerce")
    df["antal_forsaljningar"] = pd.to_numeric(df["antal försäljningar"], errors="coerce")
    df["post_april_2026"] = (df["date"] >= pd.Timestamp("2026-04-01")).astype(int)
    frames.append(df[["area", "date", "kr_per_kvm", "antal_forsaljningar", "post_april_2026"]])

monthly_df = pd.concat(frames, ignore_index=True).sort_values(["area", "date"])
monthly_df["date"] = monthly_df["date"].dt.strftime("%Y-%m")

Path("data").mkdir(exist_ok=True)
with sqlite3.connect("data/gbg_housing.db") as conn:
    monthly_df.to_sql("monthly_prices", conn, if_exists="replace", index=False)
    count = conn.execute("SELECT COUNT(*) FROM monthly_prices").fetchone()[0]

print("Sparade rader i monthly_prices:", count)
print(monthly_df.head(10))