"""Inspect the signed metadata of an MG1359 USB update with python3-cryptography."""

import argparse
import base64
import hashlib
import json
import os
import sys
from pathlib import Path

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding


def decode_segment(segment):
    return base64.b64decode(segment + b"=" * (-len(segment) % 4), altchars=b"-_", validate=True)


def inspect_image(path):
    with path.open("rb") as image:
        file_size = os.fstat(image.fileno()).st_size
        prefix = image.read(4)
        length = int.from_bytes(prefix, "big")
        if len(prefix) != 4 or not 0 < length <= min(1024 * 1024, file_size - 4):
            raise ValueError("invalid manifest length")
        token = image.read(length)
        header, body, signature = token.split(b".")
        if json.loads(decode_segment(header)).get("alg") != "RS512":
            raise ValueError("expected an RS512 manifest")
        claims = json.loads(decode_segment(body))
        signer = x509.load_pem_x509_certificate(claims["crt"].encode())
        issuer = x509.load_pem_x509_certificate(claims["int"].encode())
        signer.public_key().verify(
            decode_segment(signature), header + b"." + body, padding.PKCS1v15(), hashes.SHA512()
        )
        signer.verify_directly_issued_by(issuer)
        offset = image.tell()
        file_hash = hashlib.sha256(prefix + token)
        encoded_hash = hashlib.sha256()
        for chunk in iter(lambda: image.read(1024 * 1024), b""):
            file_hash.update(chunk)
            encoded_hash.update(chunk)

    public_fields = ("sub", "upn", "opd", "upf", "siz", "blk", "aud", "hsh")
    return {
        "filename": path.name,
        "size": file_size,
        "sha256": file_hash.hexdigest(),
        "manifest_bytes": length,
        "claims": {key: claims[key] for key in public_fields},
        "signed_metadata": {
            "algorithm": "RS512",
            "signature_verified_with_embedded_signer": True,
            "signer_subject": signer.subject.rfc4514_string(),
            "signer_verified_with_embedded_issuer": True,
            "issuer_subject": issuer.subject.rfc4514_string(),
            "independent_root_validated": False,
        },
        "encoded_body": {
            "offset": offset,
            "bytes": file_size - offset,
            "sha256": encoded_hash.hexdigest(),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        result = inspect_image(args.image)
    except InvalidSignature:
        sys.exit("Invalid signature on manifest or signing certificate.")
    except (KeyError, OSError, ValueError) as error:
        sys.exit(f"Could not inspect image: {error}")
    print(json.dumps(result, indent=2))
