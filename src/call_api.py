import json
from pathlib import Path
import pandas as pd
import requests

project_root = Path(__file__).resolve().parents[1]
payload_path = project_root / "data" / "merged" / "payload.json"
with payload_path.open("r", encoding="utf-8") as f:
    inv_df = json.load(f)
print("done")


def _coerce_inv_df_for_api(rows: object) -> object:
    if not isinstance(rows, list):
        return rows

    for row in rows:
        if not isinstance(row, dict):
            continue
        extra = row.get("extra_params")
        if isinstance(extra, (dict, list)):
            row["extra_params"] = json.dumps(extra, ensure_ascii=False, separators=(",", ":"))
    return rows


inv_df_for_api = _coerce_inv_df_for_api(inv_df)


r = requests.post(
    #"http://localhost:8000/api/v1/simulation/raw_simulate",
    "https://api.nostradamus-api.com/api/v1/simulation/raw_simulate",
    json={"inv_df": inv_df_for_api},
    timeout=120,
)

r.raise_for_status()

print("Done")   


data = r.json()


out = data.get("simulator_output")



df = pd.json_normalize(out, sep=".")

df_inv = pd.json_normalize(inv_df, sep=".")


def _ordered_item_ids_from_payload(rows: list[dict]) -> list[object]:
    ordered: list[object] = []
    seen: set[object] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        item = row.get("item_id")
        if isinstance(item, (str, int)) and item not in seen:
            ordered.append(item)
            seen.add(item)
    return ordered


def _maybe_remap_item_id_series(series: pd.Series, ordered_item_ids: list[object]) -> pd.Series:
    if not ordered_item_ids:
        return series

    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.notna().all():
        try:
            min_val = int(numeric.min())
            max_val = int(numeric.max())
        except Exception:
            return series

        # If the simulator encoded item_id as indices 0..N-1, map back.
        if min_val >= 0 and max_val < len(ordered_item_ids):
            return numeric.astype(int).map(lambda i: ordered_item_ids[i])

    return series


ordered_item_ids = _ordered_item_ids_from_payload(inv_df)
if ordered_item_ids:
    print("item_id index->value mapping:", {i: v for i, v in enumerate(ordered_item_ids)})

if not df.empty and ordered_item_ids:
    for col in [c for c in df.columns if c == "item_id" or c.endswith(".item_id")]:
        df[col] = _maybe_remap_item_id_series(df[col], ordered_item_ids)







print(df.head())
print(df_inv.head())
