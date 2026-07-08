"""Pure-Python SSH key generation using ``cryptography`` (no ssh-keygen needed)."""
from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa

SUPPORTED_TYPES = ("ed25519", "rsa")


@dataclass
class KeyPair:
    """A generated key pair on disk."""

    private_path: Path
    public_path: Path
    public_key: str  # full one-line OpenSSH public key, e.g. "ssh-ed25519 AAAA... comment"
    key_type: str
    comment: str

    @property
    def fingerprint_hint(self) -> str:
        return f"{self.key_type} key at {self.private_path}"


def _default_key_path(key_type: str) -> Path:
    name = "id_ed25519" if key_type == "ed25519" else "id_rsa"
    return Path.home() / ".ssh" / name


def _write_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Write with a restrictive umask so the private key is never briefly world-readable.
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)  # 0600


def _write_public(path: Path, data: bytes) -> None:
    path.write_bytes(data)
    os.chmod(path, 0o644)


def generate_key_pair(
    comment: str,
    key_type: str = "ed25519",
    path: Optional[os.PathLike] = None,
    passphrase: Optional[str] = None,
    rsa_bits: int = 4096,
    overwrite: bool = False,
) -> KeyPair:
    """Generate an OpenSSH key pair and write it to disk.

    Args:
        comment: label embedded in the public key (conventionally your email).
        key_type: "ed25519" (recommended) or "rsa".
        path: private key path. Defaults to ~/.ssh/id_<type>.
        passphrase: optional passphrase encrypting the private key.
        rsa_bits: key size when key_type == "rsa".
        overwrite: refuse to clobber an existing key unless True.

    Returns:
        KeyPair describing the written files.
    """
    key_type = key_type.lower()
    if key_type not in SUPPORTED_TYPES:
        raise ValueError(f"key_type must be one of {SUPPORTED_TYPES}, got {key_type!r}")

    private_path = Path(path).expanduser() if path else _default_key_path(key_type)
    public_path = private_path.with_name(private_path.name + ".pub")

    if private_path.exists() and not overwrite:
        raise FileExistsError(
            f"{private_path} already exists. Pass overwrite=True (or --overwrite) to replace it."
        )

    if key_type == "ed25519":
        private_key = ed25519.Ed25519PrivateKey.generate()
    else:
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=rsa_bits)

    if passphrase:
        encryption = serialization.BestAvailableEncryption(passphrase.encode("utf-8"))
    else:
        encryption = serialization.NoEncryption()

    try:
        private_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.OpenSSH,
            encryption_algorithm=encryption,
        )
    except Exception as exc:  # cryptography raises UnsupportedAlgorithm without bcrypt
        if passphrase and "bcrypt" in str(exc).lower():
            raise RuntimeError(
                "Encrypting the private key with a passphrase requires the 'bcrypt' "
                "package. Install it with: pip install bcrypt"
            ) from exc
        raise
    public_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.OpenSSH,
        format=serialization.PublicFormat.OpenSSH,
    )

    # OpenSSH public keys carry a trailing comment (usually the email).
    public_line = public_bytes.decode("ascii").strip()
    if comment:
        public_line = f"{public_line} {comment}"

    _write_private(private_path, private_bytes)
    _write_public(public_path, (public_line + "\n").encode("ascii"))

    return KeyPair(
        private_path=private_path,
        public_path=public_path,
        public_key=public_line,
        key_type=key_type,
        comment=comment,
    )


def read_public_key(public_path: os.PathLike) -> str:
    """Read a ``.pub`` file and return its single-line contents."""
    return Path(public_path).expanduser().read_text(encoding="ascii").strip()
