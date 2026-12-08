import pathlib
import json
import csv

root = pathlib.Path(r"D:\PulseViper_XAU_AI")

print("=== AUDIT OF HISTORICAL DATA SOURCES ===")

# Check 01_Data directories
data_dir = root / "01_Data"
for sub in ["Canonical", "Raw", "Processed", "VolumeMemory"]:
    p = data_dir / sub
    if p.exists():
        files = list(p.glob("**/*"))
        print(f"01_Data/{sub}: {len(files)} files/folders")
        for f in files[:5]:
            print(f"  - {f.relative_to(root)}")

# Check root manifests and json files
for json_file in root.glob("*.json"):
    print(f"Root JSON: {json_file.name}")

# Check portable 331 / train manifests and datasets
portable_files = list(root.glob("04_Testing/evidence/**/*.json"))
print(f"Evidence files: {len(portable_files)}")

