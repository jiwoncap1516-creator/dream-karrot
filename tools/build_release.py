#!/usr/bin/env python3
"""Package this static PWA from an explicit source list; no store data or keys."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ['index.html', 'sw.js', 'manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png']
SOURCE = RUNTIME + ['.gitignore', 'README.md', 'RELEASE_v40.md', 'DB_SCHEMA.md', 'requirements-dev.txt',
                    'RELEASE_v41.md', 'RELEASE_v45.md', 'RELEASE_v46.md', 'RELEASE_v47.md', 'RELEASE_v48.md', 'RELEASE_v49.md', 'RELEASE_v50.md', 'RELEASE_v51.md', 'RELEASE_v52.md', 'tests/test_v40.py', 'tests/test_daily_sales.py', 'tests/test_meta_new_device.py', 'tests/README.md', 'tools/build_release.py']
EVIDENCE = ['tests/results.json', 'tests/test_manifest.json', 'tests/audit_run.log', 'tests/daily_results.json', 'tests/daily_manifest.json', 'tests/daily_benchmark.json', 'tests/meta_new_device_results.json']

def archive(path, names):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in names:
            z.write(ROOT / name, name)
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise RuntimeError('ZIP validation failed')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT / 'releases')
    parser.add_argument('--require-tests', action='store_true')
    parser.add_argument('--require-daily-tests', action='store_true')
    args = parser.parse_args()
    for name in SOURCE:
        if not (ROOT / name).is_file():
            raise SystemExit('Missing source file: ' + name)
    index = (ROOT / 'index.html').read_bytes()
    version = re.search(r'data-app-version="(\d+)"', index.decode()).group(1)
    json.loads((ROOT / 'manifest.webmanifest').read_text())
    if args.require_tests:
        results = json.loads((ROOT / 'tests/results.json').read_text())
        manifest = json.loads((ROOT / 'tests/test_manifest.json').read_text())
        if not results or not all(r.get('passed') for r in results):
            raise SystemExit('Regression tests have not passed')
        if manifest['source_sha256'] != hashlib.sha256(index).hexdigest():
            raise SystemExit('The source changed after the regression test; run tests again')
    if args.require_daily_tests:
        results = json.loads((ROOT / 'tests/daily_results.json').read_text())
        manifest = json.loads((ROOT / 'tests/daily_manifest.json').read_text())
        if len(results) < 180 or manifest.get('checks') != len(results) or not all(r.get('passed') for r in results):
            raise SystemExit('Daily sales regression tests have not passed')
        if manifest['source_sha256'] != hashlib.sha256(index).hexdigest():
            raise SystemExit('The source changed after the daily sales tests; run tests again')
        if manifest.get('test_sha256') != hashlib.sha256((ROOT/'tests/test_daily_sales.py').read_bytes()).hexdigest():
            raise SystemExit('The test suite changed; run the complete suite again')
        if set(manifest.get('timezones',[])) != {'Asia/Seoul','UTC','America/Los_Angeles'}:
            raise SystemExit('The release requires all three timezones; quick tests are insufficient')
    args.out.mkdir(parents=True, exist_ok=True)
    full = args.out / ('DREAM_KARROT_v' + version + '_SOURCE.zip')
    update = args.out / ('DREAM_KARROT_v' + version + '_UPDATE.zip')
    archive(full, SOURCE + [name for name in EVIDENCE if (ROOT / name).is_file()])
    archive(update, ['index.html', 'sw.js', 'README.md', 'RELEASE_v'+version+'.md'])
    for path in [full, update]:
        print(json.dumps({'file': str(path.resolve()), 'bytes': path.stat().st_size}, ensure_ascii=False))

if __name__ == '__main__':
    main()
