"""Collect local distribution licenses for a Windows one-file build."""
from importlib import metadata
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PACKAGES = ('bottle', 'cffi', 'clr_loader', 'grpcio', 'hidapi', 'packaging', 'pillow',
            'protobuf', 'pycparser', 'pythonnet', 'pywebview', 'setuptools',
            'typing_extensions', 'pyinstaller')


def collect():
    yield 'Star Seat Link', HERE.parent / 'LICENSE'
    yield 'Python ' + sys.version.split()[0], Path(sys.base_prefix) / 'LICENSE.txt'
    for package in PACKAGES:
        dist = metadata.distribution(package)
        paths = [f for f in dist.files or () if '.dist-info/' in f.as_posix()
                 and f.name.upper().startswith(('LICENSE', 'NOTICE', 'COPYING', 'AUTHORS'))]
        if package == 'hidapi':
            paths = [f for f in paths if f.name == 'LICENSE-bsd.txt']
        if not paths:
            raise RuntimeError('Missing license for ' + package)
        for entry in sorted(paths):
            yield f'{dist.name} {dist.version} / {entry.as_posix()}', dist.locate_file(entry)
    for path in sorted((HERE / 'notices').glob('*.txt')):
        yield path.stem, path


def generate():
    blocks = ['Star Seat Link and third-party notices',
              'The MIT license covers the project code. Dependencies retain their own terms.',
              'cython-hidapi and HIDAPI use the BSD option. The upstream BSD notice is included for proxy_tools.']
    for name, path in collect():
        text = path.read_text(encoding='utf-8-sig').strip()
        if not text:
            raise RuntimeError('Empty license for ' + name)
        blocks.append(f'===== {name} =====\n\n{text}')
    return '\n\n'.join(blocks) + '\n'


if __name__ == '__main__':
    dest = HERE.parent / 'build' / 'THIRD_PARTY_NOTICES.txt'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(generate(), encoding='utf8')
