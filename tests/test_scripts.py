from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def test_cmd_scripts_use_crlf():
    for path in SCRIPTS.glob("*.cmd"):
        data = path.read_bytes()
        assert data.count(b"\n") == data.count(b"\r\n"), path.name
