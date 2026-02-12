
from __future__ import annotations

from pathlib import Path

from src.call_api import NostradamusSimulationClient


def main() -> None:
	project_root = Path(__file__).resolve().parent
	payload_path = project_root / "data" / "merged" / "payload.json"

	client = NostradamusSimulationClient()

	df_out, df_payload, response = client.run_from_payload_path(payload_path)

	print("response keys:", sorted(response.keys()))
	print("df_out shape:", df_out.shape)
	print("df_payload shape:", df_payload.shape)
	print(df_out.head())
	print(df_payload.head())


if __name__ == "__main__":
	main()

