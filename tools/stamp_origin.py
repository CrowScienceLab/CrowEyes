"""Regenerate the review source receipt deliberately before packaging."""
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MARK = 'Crow Science Lab / CrowEyes / CE-24-6AD8E39B'


def make_receipt():
    files = sorted(ROOT.glob('croweyes_*.py')) + [ROOT / 'CrowEyes_Image_Viewer_2.0.py']
    sources = {}
    for path in files:
        if path.name == 'croweyes_integrity.py':
            continue  # Contains the hash of this receipt.
        content = path.read_bytes().replace(b'\r\n', b'\n')
        if path.name in ('CrowEyes_Image_Viewer_2.0.py','croweyes_inline.py') and MARK.encode() not in content:
            raise ValueError('Original CrowEyes attribution missing')
        sources[path.name] = sha256(content).hexdigest()
    version = json.loads((ROOT/'version.json').read_text())['version']
    payload = dict(origin=MARK, version=version, sources=sources)
    return (json.dumps(payload,indent=2,sort_keys=True)+'\n').encode()


if __name__ == '__main__':
    data = make_receipt()
    digest = sha256(data).hexdigest()
    verifier = ROOT/'croweyes_integrity.py'
    code = verifier.read_text(encoding='utf-8')
    code,count = re.subn(r"^RECEIPT_SHA256 = '[0-9a-f]*'$",f"RECEIPT_SHA256 = '{digest}'",code,flags=re.M)
    if count != 1:
        raise ValueError('Missing digest pin')
    (ROOT/'assets/croweyes.origin').write_bytes(data)
    verifier.write_text(code,encoding='utf-8')
    print(digest)
