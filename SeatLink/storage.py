"""Local JSON storage. Replace the destination only after a complete write."""
import json
from pathlib import Path
import shutil
import tempfile

from mappings import Mappings, decode


def write_json(path, data):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=path.parent,
                                          prefix=path.name+'.', suffix='.tmp', delete=False) as fp:
            temp = Path(fp.name)
            json.dump(data, fp, indent=2)
        temp.replace(path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def read_mappings(path, note, demo=False):
    if path.exists():
        try:
            return decode(json.loads(path.read_text('utf-8-sig')))
        except (OSError, ValueError, TypeError, AttributeError):
            message = 'Invalid modifiers.json. All mappings are off.'
            if not demo:
                backup = path.with_suffix('.invalid.json')
                try:
                    if not backup.exists():
                        shutil.copyfile(path, backup)
                        message += f' Copy kept as {backup.name}.'
                except OSError:
                    message += ' Backup failed. Check folder permissions.'
            note(message, 'bad')
    return Mappings()
