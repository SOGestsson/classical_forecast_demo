from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path


@dataclass(frozen=True)
class DailyItemJsonGenerator:
	item_ids: tuple[str, ...] = ("1978X", "2-1510")
	qty: int = 10
	variance: int = 5
	days: int = 365 * 2
	start_date: date | None = None

	def build_records(self) -> list[dict[str, object]]:
		start = self.start_date or date.today()
		records: list[dict[str, object]] = []

		record_id = 1

		for item_id in self.item_ids:
			for day_offset in range(self.days):
				day = start + timedelta(days=day_offset)
				records.append(
					{
						"id": record_id,
						"item_id": item_id,
						"date": day.isoformat(),
						"qty": self.qty,
						"variance": self.variance,
					}
				)
				record_id += 1

		return records

	def write_json(self, output_path: Path) -> Path:
		output_path.parent.mkdir(parents=True, exist_ok=True)
		records = self.build_records()

		with output_path.open("w", encoding="utf-8") as f:
			json.dump(records, f, ensure_ascii=False, indent=2)
			f.write("\n")

		return output_path


@dataclass(frozen=True)
class ItemParamsJsonGenerator:
	item_ids: tuple[str, ...] = ("1978X", "2-1510")
	current_inventory: int = 0
	lead_time: int = 21
	order_freq: int = 30
	backorder: int = 0
	service_level: float = 0.95

	def build_records(self) -> list[dict[str, object]]:
		records: list[dict[str, object]] = []
		for item_id in self.item_ids:
			records.append(
				{
					"item_id": item_id,
					"current_inventory": self.current_inventory,
					"lead_time": self.lead_time,
					"order_freq": self.order_freq,
					"backorder": self.backorder,
					"service_level": self.service_level,
				}
			)
		return records

	def write_json(self, output_path: Path) -> Path:
		output_path.parent.mkdir(parents=True, exist_ok=True)
		records = self.build_records()

		with output_path.open("w", encoding="utf-8") as f:
			json.dump(records, f, ensure_ascii=False, indent=2)
			f.write("\n")

		return output_path


def main() -> None:
	project_root = Path(__file__).resolve().parents[1]
	raw_dir = project_root / "data" / "raw"

	forecast_path = raw_dir / "forecast.json"
	items_path = raw_dir / "item_params.json"

	DailyItemJsonGenerator().write_json(forecast_path)
	ItemParamsJsonGenerator().write_json(items_path)

	print(f"Wrote {forecast_path}")
	print(f"Wrote {items_path}")


if __name__ == "__main__":
	main()
