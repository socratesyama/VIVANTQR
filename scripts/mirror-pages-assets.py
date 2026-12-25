#!/usr/bin/env python3
"""Mirror the public Vite bundle referenced by this checkout into _site/."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from collections import deque
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / '_site'
MAX_FILES = 200
MAX_TOTAL_BYTES = 100 * 1024 * 1024
ASSET_EXTENSIONS = {
    '.js', '.mjs', '.css', '.wasm', '.svg', '.png', '.jpg', '.jpeg',
    '.webp', '.gif', '.ico', '.woff', '.woff2', '.ttf', '.otf',
    '.mp4', '.webm', '.json'
}


class EntryPointParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and attrs.get('src'):
            self.references.append(attrs['src'])
        if tag == 'link' and attrs.get('href'):
            rel = set((attrs.get('rel') or '').lower().split())
            if rel.intersection({'stylesheet', 'icon', 'manifest', 'apple-touch-icon'}):
                self.references.append(attrs['href'])


def safe_relative_path(path: str) -> Path:
    decoded = unquote(path).lstrip('/')
    candidate = PurePosixPath(decoded)
    if not decoded or candidate.is_absolute() or any(part in {'..', '.'} for part in candidate.parts):
        raise ValueError(f'Unsafe asset path: {path}')
    return Path(*candidate.parts)


def is_local_reference(reference: str, current_url: str, origin: str):
    reference = reference.strip().strip('"\'')
    if not reference or reference.startswith(('data:', 'blob:', '#', 'javascript:')):
        return None
    resolved = urljoin(current_url, reference)
    parts = urlsplit(resolved)
    origin_parts = urlsplit(origin)
    if (parts.scheme, parts.netloc) != (origin_parts.scheme, origin_parts.netloc):
        return None
    path = unquote(parts.path)
    if not path or Path(path).suffix.lower() not in ASSET_EXTENSIONS:
        return None
    return path


def extract_references(path: Path, content: bytes, source_url: str, origin: str):
    suffix = path.suffix.lower()
    text = content.decode('utf-8', errors='ignore')
    refs = []
    if suffix == '.css':
        matches = re.findall(r'url\(\s*([^)]+?)\s*\)', text, flags=re.IGNORECASE)
        matches += re.findall(r'@import\s+(?:url\()?\s*["\']([^"\']+)', text, flags=re.IGNORECASE)
        for match in matches:
            local = is_local_reference(match, source_url, origin)
            if local:
                refs.append(local)
    elif suffix in {'.js', '.mjs'}:
        pattern = r'["\']((?:\.{1,2}/|/|assets/)[^"\'\s?#]+\.(?:js|mjs|css|wasm|svg|png|jpe?g|webp|gif|ico|woff2?|ttf|otf|mp4|webm|json))(?:\?[^"\']*)?["\']'
        for match in re.findall(pattern, text, flags=re.IGNORECASE):
            local = is_local_reference(match, source_url, origin)
            if local:
                refs.append(local)
    return refs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-origin', default='https://vivantgrid.pages.dev')
    args = parser.parse_args()
    origin = args.source_origin.rstrip('/')
    source_root = origin + '/'

    SITE.mkdir(parents=True, exist_ok=True)
    shell_files = (
        'index.html', 'manifest.webmanifest', 'sw.js', 'icon.svg',
        'icon-180.png', 'icon-192.png', 'icon-512.png', 'robots.txt'
    )
    for name in shell_files:
        source = ROOT / name
        if not source.is_file():
            raise SystemExit(f'Required project file is missing: {name}')
        shutil.copy2(source, SITE / name)

    html_parser = EntryPointParser()
    html_parser.feed((ROOT / 'index.html').read_text(encoding='utf-8'))
    queue = deque()
    for ref in html_parser.references:
        local = is_local_reference(ref, source_root, origin)
        if local:
            queue.append(local)

    sw_text = (ROOT / 'sw.js').read_text(encoding='utf-8')
    sw_pattern = r'["\']([^"\']+\.(?:js|css|wasm|svg|png|jpe?g|webp|gif|ico|woff2?|ttf|otf|mp4|webm|json))["\']'
    for ref in re.findall(sw_pattern, sw_text, re.I):
        local = is_local_reference(ref, source_root, origin)
        if local:
            queue.append(local)

    seen = set()
    total_bytes = 0
    while queue:
        asset_path = queue.popleft()
        if asset_path in seen:
            continue
        seen.add(asset_path)
        if len(seen) > MAX_FILES:
            raise SystemExit(f'Asset crawl exceeded the {MAX_FILES}-file safety limit')

        relative = safe_relative_path(asset_path)
        destination = SITE / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        url = urljoin(source_root, asset_path.lstrip('/'))
        if destination.is_file():
            existing = destination.read_bytes()
            queue.extend(extract_references(relative, existing, url, origin))
            continue

        asset_type = 'script' if Path(asset_path).suffix.lower() in {'.js', '.mjs'} else 'style' if Path(asset_path).suffix.lower() == '.css' else 'empty'
        request = Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
            'Accept': 'text/css,*/*;q=0.1' if asset_type == 'style' else 'application/javascript,*/*;q=0.1' if asset_type == 'script' else '*/*',
            'Sec-Fetch-Dest': asset_type,
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            'Referer': source_root,
        })
        try:
            with urlopen(request, timeout=30) as response:
                content_type = response.headers.get_content_type()
                final_url = response.geturl()
                data = response.read(MAX_TOTAL_BYTES + 1)
                print(f'Fetched response: status={response.status}, type={content_type}, final_url={final_url}')
        except (HTTPError, URLError, TimeoutError) as exc:
            raise SystemExit(f'Failed to fetch required public asset {url}: {exc}') from exc

        total_bytes += len(data)
        if total_bytes > MAX_TOTAL_BYTES:
            raise SystemExit('Asset crawl exceeded the 100 MiB total download limit')
        if content_type == 'text/html' or data.lstrip().lower().startswith((b'<!doctype html', b'<html')):
            preview = data[:240].decode('utf-8', errors='replace').replace('\\n', ' ')
            raise SystemExit(f'Expected an asset but received HTML: {url} (content-type={content_type}, preview={preview!r})')
        destination.write_bytes(data)
        print(f'Fetched {asset_path} ({len(data):,} bytes)')
        queue.extend(extract_references(relative, data, url, origin))

    missing = []
    for ref in html_parser.references:
        local = is_local_reference(ref, source_root, origin)
        if local:
            try:
                target = SITE / safe_relative_path(local)
            except ValueError:
                missing.append(ref)
                continue
            if not target.is_file():
                missing.append(ref)
    if missing:
        raise SystemExit('Missing local entry-point assets: ' + ', '.join(missing))

    manifest = json.loads((SITE / 'manifest.webmanifest').read_text(encoding='utf-8'))
    for icon in manifest.get('icons', []):
        icon_path = SITE / safe_relative_path(icon['src'])
        if not icon_path.is_file():
            raise SystemExit(f'Manifest icon is missing: {icon["src"]}')

    (SITE / '.nojekyll').touch()
    print(f'Mirrored {len(seen)} release assets ({total_bytes:,} bytes) from {origin}')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f'Build error: {exc}', file=sys.stderr)
        raise SystemExit(1)
