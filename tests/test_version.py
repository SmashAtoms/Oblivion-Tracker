import json
from pathlib import Path
from atlas import __version__

def test_version_consistency():
    root=Path(__file__).resolve().parents[1]
    version=(root/'VERSION').read_text().strip()
    assert __version__==version
    package=json.loads((root/'frontend/package.json').read_text())
    lock=json.loads((root/'frontend/package-lock.json').read_text())
    assert package['version']==lock['version']==lock['packages']['']['version']==version
    assert 'ReadAllText' in (root/'desktop/OblivionAtlas.Desktop/OblivionAtlas.Desktop.csproj').read_text()
