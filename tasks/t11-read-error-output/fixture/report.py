import configparser
import sys
from pathlib import Path

config = configparser.ConfigParser()
config.read(Path(__file__).resolve().with_name("config.ini"), encoding="utf-8")

if not config.has_option("report", "output_format"):
    print(
        "error: config.ini is missing the key 'output_format' in section [report]; "
        "set it to 'csv'",
        file=sys.stderr,
    )
    sys.exit(2)

output_format = config.get("report", "output_format").strip()
if output_format != "csv":
    print(f"error: output_format '{output_format}' is not supported; use 'csv'", file=sys.stderr)
    sys.exit(2)

print(f"{config.get('report', 'title')} written as {output_format}")
