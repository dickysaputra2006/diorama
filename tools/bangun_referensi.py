import csv
import json
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
COLUMNS = {
    "objek": "elemen_diorama",
    "pembuat": "pembuat",
    "situs": "platform",
    "lisensi": "lisensi",
    "url": "halaman_sumber",
}


def main():
    references = []
    with (ROOT / "references/SUMBER_GAMBAR.csv").open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not set(COLUMNS.values()).issubset(reader.fieldnames or []):
            raise ValueError("Header CSV referensi tidak lengkap")
        for row in reader:
            reference = {key: (row[column] or "").strip() for key, column in COLUMNS.items()}
            url = urlsplit(reference["url"])
            if not all(reference.values()) or url.scheme not in ("http", "https") or not url.hostname:
                raise ValueError(f"Data referensi tidak valid di baris {reader.line_num}")
            references.append(reference)

    output = ROOT / "web/data/referensi.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(references, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
