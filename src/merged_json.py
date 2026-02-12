from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ForecastItemParamsMerger:
	forecast_path: Path
	item_params_path: Path
	output_path: Path

	def _load_json_list(self, path: Path) -> list[dict[str, object]]:
		with path.open("r", encoding="utf-8") as f:
			data = json.load(f)
		if not isinstance(data, list):
			raise ValueError(f"Expected JSON array in {path}, got {type(data).__name__}")
		return data

	def merge(self) -> list[dict[str, object]]:
		forecast_rows = self._load_json_list(self.forecast_path)
		params_rows = self._load_json_list(self.item_params_path)

		params_by_item_raw: dict[object, dict[str, object]] = {}
		params_by_item_str: dict[str, dict[str, object]] = {}
		for row in params_rows:
			item_id = row.get("item_id")
			if not isinstance(item_id, (str, int)):
				raise ValueError("item_params.json rows must have 'item_id' as string or int")
			params_by_item_raw[item_id] = row
			params_by_item_str[str(item_id)] = row

		day_index_by_item: dict[str, int] = {}
		merged: list[dict[str, object]] = []

		for row in forecast_rows:
			item_id = row.get("item_id")
			if not isinstance(item_id, (str, int)):
				raise ValueError("forecast.json rows must have 'item_id' as string or int")

			params = params_by_item_raw.get(item_id) or params_by_item_str.get(str(item_id))
			if params is None:
				raise ValueError(f"No item params found for item_id={item_id!r}")

			idx = day_index_by_item.get(item_id, 0)
			day_index_by_item[item_id] = idx + 1

			order_freq = params.get("order_freq")
			if not isinstance(order_freq, int) or order_freq <= 0:
				raise ValueError(f"Invalid order_freq for item_id={item_id!r}: {order_freq!r}")
			order_day = 1 if (idx % order_freq == 0) else 0

			day = row.get("date")
			if not isinstance(day, str):
				raise ValueError("forecast.json rows must have string 'date'")

			forecast_val = row.get("qty")
			variance_val = row.get("variance")

			extra_payload = {
				"extra_params": [
					{
						"current_inventory": params.get("current_inventory"),
						"lead_time": params.get("lead_time"),
						"order_freq": params.get("order_freq"),
						"backorder": params.get("backorder"),
						"service_level": params.get("service_level"),
					}
				]
			}

			merged.append(
				{
					"item_id": item_id,
					"day": day,
					"forecast": forecast_val,
					"variance": variance_val,
					"actual_sale": None,
					"order_day": order_day,
					"delivery": 0,
					"extra_params": extra_payload,
				}
			)

		return merged

	def write(self) -> Path:
		self.output_path.parent.mkdir(parents=True, exist_ok=True)
		merged = self.merge()
		with self.output_path.open("w", encoding="utf-8") as f:
			json.dump(merged, f, ensure_ascii=False, indent=2)
			f.write("\n")
		return self.output_path


def main() -> None:
	project_root = Path(__file__).resolve().parents[1]
	forecast_path = project_root / "data" / "raw" / "forecast.json"
	item_params_path = project_root / "data" / "raw" / "item_params.json"
	output_path = project_root / "data" / "merged" / "payload.json"

	merger = ForecastItemParamsMerger(
		forecast_path=forecast_path,
		item_params_path=item_params_path,
		output_path=output_path,
	)
	merger.write()
	print(f"Wrote {output_path}")


if __name__ == "__main__":
	main()
