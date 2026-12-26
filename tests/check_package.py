"""Check the final archive without launching the live application."""
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader

root = Path(__file__).resolve().parents[1]
archive = CArchiveReader(str(root / 'StarSeatLink.exe'))
names = {key.replace('\\', '/').lower() for key in archive.toc}
forbidden = {'lighting.json', 'modifiers.json', 'vkb-link.exe', 'vkb-link.ini'}
for name in names:
    if name.split('/')[-1] in forbidden or name.endswith(('.cfg', '.vkb', '.key', '.pfx')):
        raise SystemExit('Unexpected personal or vendor file in package: ' + name)
for screen in ('game', 'manual', 'leds'):
    if f'web/{screen}/component.js' not in names:
        raise SystemExit('Missing screen: ' + screen)
text = archive.extract('THIRD_PARTY_NOTICES.txt').decode('utf8').replace('\r\n', '\n')
if (root / 'LICENSE').read_text('utf8').strip() not in text:
    raise SystemExit('Missing project license')
for package in ('hidapi', 'grpcio', 'pillow', 'pywebview', 'protobuf', 'WebView2', 'proxy_tools', 'pyinstaller'):
    if '===== ' + package not in text:
        raise SystemExit('Missing notice: ' + package)
print('Archive checks passed')
