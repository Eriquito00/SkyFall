import csv
from pathlib import Path


def save_meteorites_csv(
    meteorites: list[dict], destination: str | Path
) -> None:
    if not meteorites:
        raise ValueError("La API no devolvió meteoritos para exportar.")

    fieldnames = list(dict.fromkeys(
        field for meteorite in meteorites for field in meteorite
    ))
    with Path(destination).open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(meteorites)
