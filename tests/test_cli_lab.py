import json
import sys

from axiom_ml_audit.cli import main
from axiom_ml_audit.lab import benchmark


def test_cli(monkeypatch, capsys, tmp_path):
    p = tmp_path / "x.py"
    p.write_text("model.fit(X_test,y_test)")
    monkeypatch.setattr(sys, "argv", ["axiom-audit", "audit-code", str(p), "--json"])
    assert main() == 0
    assert json.loads(capsys.readouterr().out)["summary"]["by_severity"]["high"] == 1
    monkeypatch.setattr(sys, "argv", ["axiom-audit", "audit", "--train", str(p)])
    assert main() == 2


def test_reproducibility():
    a, b = benchmark(), benchmark()
    assert a["cases"] == b["cases"] and a["experiments"] == b["experiments"]
    assert a["tp"] + a["fp"] + a["tn"] + a["fn"] == len(a["cases"])
