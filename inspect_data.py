from pathlib import Path
import pandas as pd

data_dir = Path("B_analys_AA")
files = sorted(list(data_dir.glob("*.xlsx")) + list(data_dir.glob("*.xls")))

print("Antal filer:", len(files))
for f in files:
    print("-", f.name)

if files:
    df = pd.read_excel(files[0], skiprows=2)
    print("\nExempel från:", files[0].name)
    print("Kolumner:", df.columns.tolist())
    print(df.head())