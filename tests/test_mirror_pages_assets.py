import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / 'scripts' / 'mirror-pages-assets.py'
spec = importlib.util.spec_from_file_location('mirror_pages_assets', MODULE_PATH)
mirror = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mirror)


class MirrorAssetPathTests(unittest.TestCase):
    def test_relative_js_import_resolves_under_asset_directory(self):
        result = mirror.is_local_reference(
            './chunk-A1B2.js',
            'https://vivantgrid.pages.dev/assets/index.js',
            'https://vivantgrid.pages.dev'
        )
        self.assertEqual(result, '/assets/chunk-A1B2.js')

    def test_external_assets_are_ignored(self):
        result = mirror.is_local_reference(
            'https://cdn.example/font.woff2',
            'https://vivantgrid.pages.dev/assets/app.css',
            'https://vivantgrid.pages.dev'
        )
        self.assertIsNone(result)

    def test_data_uris_are_ignored(self):
        self.assertIsNone(mirror.is_local_reference(
            'data:image/png;base64,abc',
            'https://vivantgrid.pages.dev/',
            'https://vivantgrid.pages.dev'
        ))

    def test_path_traversal_is_rejected(self):
        with self.assertRaises(ValueError):
            mirror.safe_relative_path('/assets/../../private.js')

    def test_css_local_urls_are_discovered(self):
        css = b'@font-face{src:url(./font.woff2)} .logo{background:url("../img/logo.svg")}'
        refs = mirror.extract_references(
            Path('assets/app.css'), css,
            'https://vivantgrid.pages.dev/assets/app.css',
            'https://vivantgrid.pages.dev'
        )
        self.assertIn('/assets/font.woff2', refs)
        self.assertIn('/img/logo.svg', refs)

    def test_javascript_split_chunks_are_discovered(self):
        js = b'import("./chunk-ABCD.js"); new URL("./worker.js", import.meta.url)'
        refs = mirror.extract_references(
            Path('assets/app.js'), js,
            'https://vivantgrid.pages.dev/assets/app.js',
            'https://vivantgrid.pages.dev'
        )
        self.assertIn('/assets/chunk-ABCD.js', refs)
        self.assertIn('/assets/worker.js', refs)


if __name__ == '__main__':
    unittest.main()
