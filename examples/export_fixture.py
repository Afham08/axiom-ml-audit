"""Example: python examples/export_fixture.py target .local/target"""
import argparse
from pathlib import Path
from axiom_ml_audit.lab import SCENARIOS, fixture

parser = argparse.ArgumentParser()
parser.add_argument("scenario", choices=SCENARIOS)
parser.add_argument("destination", type=Path)
args = parser.parse_args()
train, test, options, source = fixture(args.scenario)
args.destination.mkdir(parents=True, exist_ok=False)
train.to_csv(args.destination / "train.csv", index=False)
test.to_csv(args.destination / "test.csv", index=False)
(args.destination / "options.json").write_text(options.model_dump_json(indent=2))
if source:
    (args.destination / source[0]).write_bytes(source[1])

