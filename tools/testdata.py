#!/usr/bin/env python3
"""Generate deterministic synthetic CSV datasets defined in api-catalogue.yaml.
Usage: python tools/testdata.py <project_dir>
Writes <project_dir>/data/<dataset_name>.csv. Never generates real personal data. Requires PyYAML.
"""
import sys, os, csv, uuid, yaml

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    d = sys.argv[1].rstrip("/")
    cat_path = os.path.join(d, "api-catalogue.yaml")
    if not os.path.exists(cat_path):
        sys.exit(f"Missing {cat_path}")
    cat = yaml.safe_load(open(cat_path, encoding="utf-8")) or {}
    datasets = cat.get("datasets") or []
    if not datasets:
        print("TESTDATA: no datasets defined in api-catalogue.yaml; nothing to generate.")
        return
    out_dir = os.path.join(d, "data")
    os.makedirs(out_dir, exist_ok=True)
    for ds in datasets:
        name = ds.get("name", "dataset")
        rows = int(ds.get("rows", 100))
        fields = ds.get("fields") or []
        if not fields:
            continue
        csv_path = os.path.join(out_dir, f"{name}.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=[col["name"] for col in fields])
            writer.writeheader()
            for i in range(1, rows + 1):
                row = {}
                for col in fields:
                    ctype = col.get("type", "prefix")
                    if ctype == "uuid":
                        row[col["name"]] = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{name}-{i}"))
                    elif ctype == "sequence":
                        row[col["name"]] = i
                    elif ctype == "choice":
                        vals = col.get("values") or ["sample"]
                        row[col["name"]] = vals[(i - 1) % len(vals)]
                    else:
                        row[col["name"]] = f"{col.get('prefix', 'val')}_{i}"
                writer.writerow(row)
        print(f"TESTDATA: wrote {rows} rows to {csv_path}")

if __name__ == "__main__":
    main()
