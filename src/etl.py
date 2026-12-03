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
    return pd.Timestamp(f"{year}-{month}-01")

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
monthly_df["date"] = monthly_df["date"].dt.strftime("%Y-%m-01")

# Läs in översiktstabellen ("Tabell Göteborg")
overview_path = data_dir / "Svensk Mäklarstatistik Tabell Göteborg.xlsx"
ov = pd.read_excel(overview_path, header=1)
first_col = ov.columns[0]
ov = ov[ov[first_col].notna()].copy()
ov = ov.rename(columns={first_col: "area"})
ov["area"] = ov["area"].astype(str).str.strip()

normalized_columns = []
for column in ov.columns:
    name = str(column).strip().lower()
    period = "12m" if name.endswith(".1") else "3m"
    if period == "12m":
        name = name[:-2]

    name = (
        name.replace("å", "a")
        .replace("ä", "a")
        .replace("ö", "o")
        .replace(" ", "_")
        .replace("/", "_")
        .replace("(", "")
        .replace(")", "")
        .replace("%", "pct")
    )
    if name == "medelpris_kr":
        name = "medelpris"
    if name != "area":
        name = f"{name}_{period}"
    normalized_columns.append(name)
ov.columns = normalized_columns

Path("data").mkdir(exist_ok=True)
with sqlite3.connect("data/gbg_housing.db") as conn:
    monthly_df.to_sql("monthly_prices", conn, if_exists="replace", index=False)
    ov.to_sql("gbg_overview", conn, if_exists="replace", index=False)

    count_monthly = conn.execute("SELECT COUNT(*) FROM monthly_prices").fetchone()[0]
    count_overview = conn.execute("SELECT COUNT(*) FROM gbg_overview").fetchone()[0]

    # Exempel på koppling (JOIN) mellan månadsdata och översiktstabellen
    joined = pd.read_sql(
        """
        SELECT
            m.area,
            m.date,
            m.kr_per_kvm,
            o.medelpris_12m AS medelpris_12m,
            o.prisutveckling_pct_12m AS prisutveckling_12m_pct
        FROM monthly_prices m
        LEFT JOIN gbg_overview o ON m.area = o.area
        WHERE m.date >= '2026-04-01'
        LIMIT 5
        """,
        conn,
    )

print("Sparade rader i monthly_prices:", count_monthly)
print("Sparade rader i gbg_overview:", count_overview)
print("\nExempel på JOIN:")
print(joined)