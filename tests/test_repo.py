from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_constitution_and_gate_exist():
    assert (ROOT / "AGENTS.md").is_file()
    assert (ROOT / "scripts" / "gate.sh").is_file()
