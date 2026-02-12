"""Call Nostradamus raw_simulate API and preview results.

This module:
- Loads a merged payload JSON (inv_df) from data/merged/payload.json
- Coerces fields to match the API contract (notably extra_params)
- Calls the /simulation/raw_simulate endpoint
- Normalizes the JSON response into pandas DataFrames
- Optionally remaps item_id back to original values when the simulator returns indices

It can be used either as an importable client class or as a runnable script.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import requests


@dataclass(frozen=True)
class NostradamusSimulationClient:
    """Small client for the Nostradamus simulation endpoint.

    The instance is immutable (frozen) so configuration like endpoint URL and timeout
    cannot be accidentally mutated mid-run.
    """

    endpoint_url: str = "https://api.nostradamus-api.com/api/v1/simulation/raw_simulate"
    timeout_s: int = 120

    def load_payload(self, payload_path: Path) -> object:
        """Load the merged payload JSON from disk."""
        with payload_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def coerce_payload_for_api(self, payload: object) -> object:
        """Coerce payload fields into API-safe encodings.

        The API expects extra_params to be a JSON string; if it's a dict/list in the
        payload, serialize it.
        """
        if not isinstance(payload, list):
            return payload

        for row in payload:
            if not isinstance(row, dict):
                continue
            extra = row.get("extra_params")
            if isinstance(extra, (dict, list)):
                row["extra_params"] = json.dumps(extra, ensure_ascii=False, separators=(",", ":"))
        return payload

    def post_raw_simulate(self, inv_df_for_api: object) -> dict:
        """POST the request and return the parsed JSON response."""
        r = requests.post(
            self.endpoint_url,
            json={"inv_df": inv_df_for_api},
            timeout=self.timeout_s,
        )
        r.raise_for_status()
        return r.json()

    def normalize_outputs(self, simulator_output: object) -> pd.DataFrame:
        """Flatten simulator output JSON into a DataFrame."""
        return pd.json_normalize(simulator_output, sep=".")

    def normalize_payload(self, payload: object) -> pd.DataFrame:
        """Flatten the original payload JSON into a DataFrame (for inspection/debug)."""
        return pd.json_normalize(payload, sep=".")

    def ordered_item_ids_from_payload(self, payload: object) -> list[object]:
        """Extract unique item_id values in first-seen order from the payload."""
        if not isinstance(payload, list):
            return []

        ordered: list[object] = []
        seen: set[object] = set()
        for row in payload:
            if not isinstance(row, dict):
                continue
            item = row.get("item_id")
            if isinstance(item, (str, int)) and item not in seen:
                ordered.append(item)
                seen.add(item)
        return ordered

    def maybe_remap_item_id_series(self, series: pd.Series, ordered_item_ids: list[object]) -> pd.Series:
        """Map item_id indices (0..N-1) back to original item_id values when detected."""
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

    def remap_item_ids_in_df(self, df: pd.DataFrame, ordered_item_ids: list[object]) -> pd.DataFrame:
        """Apply item_id remapping to all item_id columns in the output DataFrame."""
        if df.empty or not ordered_item_ids:
            return df

        df = df.copy()
        for col in [c for c in df.columns if c == "item_id" or c.endswith(".item_id")]:
            df[col] = self.maybe_remap_item_id_series(df[col], ordered_item_ids)
        return df

    def run_from_payload_path(self, payload_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
        """End-to-end run: load payload, call API, normalize, remap ids.

        Returns:
        - df_out: normalized simulator output (possibly with remapped item_id)
        - df_payload: normalized original payload
        - response: raw response JSON dict
        """
        payload = self.load_payload(payload_path)
        payload_for_api = self.coerce_payload_for_api(payload)
        response = self.post_raw_simulate(payload_for_api)

        simulator_output = response.get("simulator_output")
        df_out = self.normalize_outputs(simulator_output)
        df_payload = self.normalize_payload(payload)

        ordered_item_ids = self.ordered_item_ids_from_payload(payload)
        df_out = self.remap_item_ids_in_df(df_out, ordered_item_ids)

        return df_out, df_payload, response


def main() -> None:
    """Script entrypoint: run the simulation and print small previews."""
    project_root = Path(__file__).resolve().parents[1]
    payload_path = project_root / "data" / "merged" / "payload.json"

    client = NostradamusSimulationClient(
        # endpoint_url="http://localhost:8000/api/v1/simulation/raw_simulate",
        endpoint_url="https://api.nostradamus-api.com/api/v1/simulation/raw_simulate",
        timeout_s=120,
    )

    df_out, df_payload, _response = client.run_from_payload_path(payload_path)

    # Print mapping information if the payload contains item_id values.
    ordered_item_ids = client.ordered_item_ids_from_payload(client.load_payload(payload_path))
    if ordered_item_ids:
        print("item_id index->value mapping:", {i: v for i, v in enumerate(ordered_item_ids)})

    print(df_out.head())
    print(df_payload.head())


if __name__ == "__main__":
    main()
