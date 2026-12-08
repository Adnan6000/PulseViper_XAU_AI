import pathlib
import csv

root = pathlib.Path(r"D:\PulseViper_XAU_AI")
raw_dir = root / "01_Data" / "Raw"

print("=== RAW DATA FILES ===")
for p in sorted(raw_dir.glob("*.csv")):
    try:
        with p.open(encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            if rows:
                first = rows[0].get("time", rows[0].get("date", "unknown"))
                last = rows[-1].get("time", rows[-1].get("date", "unknown"))
                print(f"{p.name}: rows={len(rows)}, first={first}, last={last}")
            else:
                print(f"{p.name}: empty")
    except Exception as e:
        print(f"{p.name}: error {e}")
