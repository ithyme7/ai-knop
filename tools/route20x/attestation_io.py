"""Prepare and inspect external reviewer documents; never sign or observe a device."""
import argparse
import json
from pathlib import Path
import sys

from .attested_score import (PLAN_FIELDS, canonical, fields, file_bytes, load_json,
                             order_for, public_key_fingerprint, validate_plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('preregister', 'canonical', 'fingerprint'):
        cmd = modes.add_parser(mode)
        cmd.add_argument('file', type=Path)
    args = parser.parse_args()
    if args.mode == 'fingerprint':
        from cryptography.hazmat.primitives import serialization
        print(public_key_fingerprint(serialization.load_pem_public_key(file_bytes(args.file, 4096))))
        return
    obj = load_json(args.file)
    if args.mode == 'preregister':
        fields(obj, PLAN_FIELDS - {'order'}, 'plan draft must not contain a post-hoc order')
        obj['order'] = order_for(obj['tasks'], obj['order_seed'])
        validate_plan(obj)
        print(json.dumps(obj, indent=2, sort_keys=True))
    else:
        sys.stdout.buffer.write(canonical(obj))


if __name__ == '__main__':
    main()
