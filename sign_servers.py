#!/usr/bin/env python3
"""
Ztun cloud manifest signer.
Usage:
  python3 tools/sign_servers.py keygen --out-priv private.key --out-pub public.b64
  python3 tools/sign_servers.py sign \
      --key private.key \
      --profiles raw_profiles.json \
      --version 42 \
      --ttl-hours 168 \
      --out servers.json
"""
import argparse
import base64
import json
import struct
import sys
import time
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

SCHEMA_VERSION = 1


def canonicalize_profiles(profiles: list) -> bytes:
    # Must match CloudManifestVerifier.canonicalizeJsonElement byte-for-byte
    text = json.dumps(profiles, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
    return text.encode("utf-8")


def build_canonical_bytes(
    schema_version: int,
    list_version: int,
    issued_at: int,
    expires_at: int,
    profiles: list,
) -> bytes:
    profiles_bytes = canonicalize_profiles(profiles)
    header = struct.pack(
        ">4sIqqqI",  # 1:magic(4s), 2:schema_version(I), 3:list_version(q), 4:issued_at(q), 5:expires_at(q), 6:profiles_len(I)
        b"ZTUN",
        schema_version,
        list_version,
        issued_at,
        expires_at,
        len(profiles_bytes),
    )
    return header + profiles_bytes


def cmd_keygen(args: argparse.Namespace) -> None:
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()

    priv_raw = priv.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_raw = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )

    Path(args.out_priv).write_text(base64.b64encode(priv_raw).decode("ascii") + "\n")
    Path(args.out_pub).write_text(base64.b64encode(pub_raw).decode("ascii") + "\n")
    print(f"Private key (base64, keep secret): {args.out_priv}")
    print(f"Pinned public key (embed in app):  {base64.b64encode(pub_raw).decode('ascii')}")


def cmd_sign(args: argparse.Namespace) -> None:
    priv_b64 = Path(args.key).read_text().strip()
    priv_raw = base64.b64decode(priv_b64)
    if len(priv_raw) != 32:
        sys.exit(f"Invalid Ed25519 private key length: {len(priv_raw)} (expected 32)")
    priv = Ed25519PrivateKey.from_private_bytes(priv_raw)

    raw_data = json.loads(Path(args.profiles).read_text(encoding="utf-8"))
    if isinstance(raw_data, dict) and "profiles" in raw_data:
        profiles = raw_data["profiles"]
    elif isinstance(raw_data, list):
        profiles = raw_data
    else:
        sys.exit("Input JSON must be a list of Profile objects or {'profiles': [...]}")

    if not profiles:
        sys.exit("Refusing to sign an empty profile list")

    now = int(time.time())
    expires_at = now + (args.ttl_hours * 3600)

    payload = build_canonical_bytes(
        schema_version=SCHEMA_VERSION,
        list_version=args.version,
        issued_at=now,
        expires_at=expires_at,
        profiles=profiles,
    )
    signature = priv.sign(payload)
    # Self-verify immediately
    priv.public_key().verify(signature, payload)

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "list_version": args.version,
        "issued_at": now,
        "expires_at": expires_at,
        "profiles": profiles,
        "signature": base64.b64encode(signature).decode("ascii"),
    }

    out_path = Path(args.out)
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Wrote {out_path} | version={args.version} | profiles={len(profiles)} "
        f"| expires_in={args.ttl_hours}h"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ztun cloud manifest signer")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gen = sub.add_parser("keygen")
    p_gen.add_argument("--out-priv", required=True)
    p_gen.add_argument("--out-pub", required=True)
    p_gen.set_defaults(func=cmd_keygen)

    p_sign = sub.add_parser("sign")
    p_sign.add_argument("--key", required=True, help="Path to base64 32-byte private key")
    p_sign.add_argument("--profiles", required=True, help="Path to profiles JSON")
    p_sign.add_argument("--version", type=int, required=True, help="Monotonic list_version")
    p_sign.add_argument("--ttl-hours", type=int, default=168, help="Validity window in hours")
    p_sign.add_argument("--out", default="servers.json")
    p_sign.set_defaults(func=cmd_sign)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
