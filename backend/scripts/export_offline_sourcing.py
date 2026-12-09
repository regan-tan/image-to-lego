"""Generate offline evidence-based sourcing from application inventory output."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from app.conversion.offline_sourcing import offline_sourcing


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("inventory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.inventory.read_bytes()
    payload = json.loads(source)
    if not payload["valid"]:
        raise ValueError("Inventory is not valid")
    result = offline_sourcing(payload["parts"])
    if result["eligibleQuantity"] + result["excludedQuantity"] != payload["totalPartCount"]:
        raise ValueError("Sourcing quantities do not reconcile")
    result["inventorySha256"] = hashlib.sha256(source).hexdigest()
    result["totalQuantity"] = payload["totalPartCount"]
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "sourcing.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    with (args.output / "sourcing.csv").open("x", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\r\n")
        writer.writerow(
            [
                "Part ID",
                "BrickLink Part ID",
                "Color ID",
                "BrickLink Color ID",
                "Quantity",
                "Part Name",
                "Color Name",
                "Verified part/color",
                "Verification version",
            ]
        )
        for part in result["parts"]:
            bricklink = part["externalIds"]["bricklink"]
            writer.writerow(
                [
                    part["partId"],
                    bricklink["partId"],
                    part["colorId"],
                    bricklink["colorId"],
                    part["quantity"],
                    part["partName"],
                    part["colorName"],
                    "Verified",
                    part["partColorVerificationVersion"],
                ]
            )


if __name__ == "__main__":
    main()
