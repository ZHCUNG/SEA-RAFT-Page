"""Export the reference and reflection-padding measurements without other models."""
import csv
import io
import json
from pathlib import Path


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def flatten(row):
    flat = {}
    for key, v in row.items():
        if isinstance(v, list):
            flat.update({f'{key}{i}': x for i, x in enumerate(v)})
        else:
            flat[key] = v
    return flat


def reference_tables(results):
    sea = json.loads((results / "sea.json").read_text(encoding="utf8"))
    checks = json.loads((results / "check.json").read_text(encoding="utf8"))
    return {
        "sea.csv": csv_bytes([flatten(row) for row in sea["trials"]]),
        "check.csv": csv_bytes([flatten(row) for row in checks]),
        "benchmark.csv": csv_bytes([
            dict(model="sea", size=bench["input"], iteration=i, latency_ms=ms)
            for bench in sea["bench"] for i, ms in enumerate(bench["times"], 1)
        ]),
    }


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent / "results"
    for name, data in reference_tables(folder).items():
        (folder / name).write_bytes(data)
        print("Wrote", name)
