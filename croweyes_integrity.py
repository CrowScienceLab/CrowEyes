"""Local provenance check only. Never fingerprints the computer or user files."""
from hashlib import sha256
import json

RECEIPT_SHA256 = '82599f312d08de693356e068d9df29c9eec37ea01628d408fa0d1c24a285f95c'


def verify_origin(receipt, app_mark, editor_mark):
    if not app_mark or app_mark != editor_mark:
        return False
    try:
        with receipt.open('rb') as stream:
            data = stream.read(16385).replace(b'\r\n', b'\n')
        return (len(data) <= 16384 and sha256(data).hexdigest() == RECEIPT_SHA256
                and json.loads(data)['origin'] == app_mark)
    except (ValueError, KeyError, TypeError, OSError):
        return False
