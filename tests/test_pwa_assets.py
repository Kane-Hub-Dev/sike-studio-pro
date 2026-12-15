"""Basic static PWA contract; browser install UI requires a supporting browser."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_and_worker_are_scoped_to_public_static_assets():
    manifest = json.loads((ROOT / 'public/assets/manifest.webmanifest').read_text())
    assert manifest['name'] == 'SIKE'
    assert manifest['short_name'] == 'SIKE'
    assert manifest['display'] == 'standalone'
    html = (ROOT / 'public/index.html').read_text()
    assert '<title>SIKE</title>' in html
    assert '/assets/sike-icon-16.png' in html and '/assets/sike-icon-32.png' in html
    assert '/assets/sike-icon-180.png' in html and '/assets/icon-192.png' not in html
    assert {icon['src'] for icon in manifest['icons']} == {'/assets/sike-icon-192.png','/assets/sike-icon-512.png'}
    for icon in manifest['icons']:
        assert (ROOT / 'public' / icon['src'].lstrip('/')).is_file()
    worker = (ROOT / 'public/sw.js').read_text()
    assert "req.mode==='navigate'" in worker
    assert "ASSETS.includes(url.pathname)" in worker
    assert "cache:'no-store'" in worker
    assert '/api/' not in worker
