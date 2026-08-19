#!/usr/bin/env python3
"""Sign / verify a .difypkg plugin package (Dify third-party signature).

This replicates the exact algorithm used by dify-plugin-daemon
(pkg/plugin_packager/signer/withkey/sign_with_key.go and
pkg/plugin_packager/decoder/verifier.go):

  1. For every file in the package (zip central-directory order), compute
     sha256(file_content) and concatenate the raw digests.
  2. Append sha256 of `.verification.dify.json` (a compact JSON like
     {"authorized_category":"community"}) and add the file itself as the
     LAST entry of the zip.
  3. Append the ASCII decimal unix timestamp.
  4. signature = RSA-4096 PKCS#1 v1.5 over sha256(data), base64 encoded.
  5. Store {"signature": "<base64>", "time": <unix>} in the zip comment.

Usage:
  python3 scripts/sign.py sign   ../kimi-code.difypkg -k keys/kimi_code.private.pem [-c community]
  python3 scripts/sign.py verify ../kimi-code.signed.difypkg -k keys/kimi_code.public.pem

Requires: pip install cryptography
"""

import argparse
import base64
import hashlib
import json
import sys
import time
import zipfile

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

VERIFICATION_FILE = ".verification.dify.json"
VALID_CATEGORIES = ("langgenius", "partner", "community")


def load_private_key(path):
    with open(path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def load_public_key(path):
    with open(path, "rb") as f:
        return serialization.load_pem_public_key(f.read())


def sign(pkg_path, key_path, category, output_path=None):
    if category not in VALID_CATEGORIES:
        raise SystemExit(f"invalid authorized_category {category!r}, must be one of {VALID_CATEGORIES}")
    if output_path is None:
        output_path = pkg_path.replace(".difypkg", "") + ".signed.difypkg"

    private_key = load_private_key(key_path)

    with zipfile.ZipFile(pkg_path) as zin:
        entries = [(i.filename, zin.read(i.filename)) for i in zin.infolist()]

    data = b"".join(hashlib.sha256(content).digest() for _, content in entries)

    # .verification.dify.json goes LAST, and its hash is appended too
    verification = json.dumps({"authorized_category": category}, separators=(",", ":")).encode()
    entries.append((VERIFICATION_FILE, verification))
    data += hashlib.sha256(verification).digest()

    ts = int(time.time())
    data += str(ts).encode()

    signature = private_key.sign(data, padding.PKCS1v15(), hashes.SHA256())
    comment = json.dumps(
        {"signature": base64.b64encode(signature).decode(), "time": ts},
        separators=(",", ":"),
    ).encode()

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, content in entries:
            zout.writestr(name, content)
        zout.comment = comment

    print(f"signed: {output_path}")
    print(f"  authorized_category: {category}")
    print(f"  time: {ts}")


def verify(pkg_path, key_path):
    public_key = load_public_key(key_path)
    with zipfile.ZipFile(pkg_path) as z:
        if not z.comment:
            raise SystemExit("package has no signature (empty zip comment)")
        comment = json.loads(z.comment.decode())
        signature = base64.b64decode(comment["signature"])
        data = b"".join(hashlib.sha256(z.read(i.filename)).digest() for i in z.infolist())
        data += str(comment["time"]).encode()
        verification = None
        if VERIFICATION_FILE in z.namelist():
            verification = json.loads(z.read(VERIFICATION_FILE).decode())

    public_key.verify(signature, data, padding.PKCS1v15(), hashes.SHA256())
    print("signature OK")
    print(f"  signed at: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(comment['time']))}")
    if verification:
        print(f"  verification: {verification}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("sign", help="sign a .difypkg")
    ps.add_argument("pkg", help="path to the unsigned .difypkg")
    ps.add_argument("-k", "--key", required=True, help="RSA private key (PEM, PKCS#1)")
    ps.add_argument("-c", "--category", default="community",
                    help=f"authorized category, one of {VALID_CATEGORIES} (default: community)")
    ps.add_argument("-o", "--output", help="output path (default: <name>.signed.difypkg)")

    pv = sub.add_parser("verify", help="verify a signed .difypkg")
    pv.add_argument("pkg", help="path to the signed .difypkg")
    pv.add_argument("-k", "--key", required=True, help="RSA public key (PEM, PKCS#1)")

    args = p.parse_args()
    if args.cmd == "sign":
        sign(args.pkg, args.key, args.category, args.output)
    else:
        try:
            verify(args.pkg, args.key)
        except Exception as e:
            print(f"signature INVALID: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
