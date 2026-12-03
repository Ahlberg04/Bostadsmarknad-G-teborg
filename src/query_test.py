import sqlite3
import pandas as pd

query = """
SELECT
    m.area,
    m.date,
    m.kr_per_kvm,
    o.kr_kvm_12m,
    ROUND(
        100.0 * (m.kr_per_kvm - o.kr_kvm_12m) / NULLIF(o.kr_kvm_12m, 0),
        2
    ) AS procentuell_skillnad_pct
FROM monthly_prices m
LEFT JOIN gbg_overview o ON m.area = o.area
WHERE m.post_april_2026 = 1
  AND m.area = 'Angered-Bergsjön'
ORDER BY m.date
LIMIT 15;
"""

with sqlite3.connect("data/gbg_housing.db") as conn:
    result = pd.read_sql(query, conn)

print(result.to_string(index=False))