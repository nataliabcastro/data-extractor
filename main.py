"""Command-line entry point: python main.py examples/email1.txt"""
import argparse
from pathlib import Path

from extractor import extract


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract structured data from emails and meeting notes.")
    parser.add_argument("file", help="Path to a .txt file")
    args = parser.parse_args()

    path = Path(args.file)
    text = path.read_text(encoding="utf-8")
    result = extract(text)

    json_output = result.model_dump_json(indent=2)
    print(json_output)

    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    destination = output_dir / f"{path.stem}.json"
    destination.write_text(json_output, encoding="utf-8")
    print(f"\nSaved to {destination}")


if __name__ == "__main__":
    main()