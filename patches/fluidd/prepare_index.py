"""Offline-only loader insertion for the audited Q2 index.html."""
import argparse
import hashlib
from pathlib import Path

ORIGINAL = "be8f43ba33e387f7b4eb0ca00c9465b793add5207b90cd4a7cf9455a337b6337"
PATCHED = "6713e5f03136f97106fb8b2faf8ae63a8f5f0573143fbc9749e5a39698c09b5d"
ANCHOR = b'    <script type="module" crossorigin src="./assets/index-nyEzQB9T.js"></script>\n'
LOADER = b'    <script defer src="./assets/q2-box.js"></script>\n'


def prepare(data):
    if hashlib.sha256(data).hexdigest() != ORIGINAL or data.count(ANCHOR) != 1:
        raise ValueError("Unsupported original index.html")
    output = data.replace(ANCHOR, ANCHOR + LOADER, 1)
    if hashlib.sha256(output).hexdigest() != PATCHED:
        raise ValueError("Unexpected output hash")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    output = prepare(args.original.read_bytes())
    with args.output.open('xb') as f:
        f.write(output)
    print(PATCHED, args.output)


if __name__ == '__main__':
    main()
