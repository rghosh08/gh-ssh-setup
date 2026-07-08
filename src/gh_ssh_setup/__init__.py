"""gh-ssh-setup: generate an SSH key and add it to GitHub.

Public API:
    generate_key_pair      -> create an Ed25519 / RSA OpenSSH key pair on disk
    KeyPair                -> dataclass describing a generated key pair
    upload_key_to_github   -> POST the public key to the GitHub API
    list_github_keys       -> GET the user's existing keys
    manual_steps           -> render the copy-paste instructions
"""
from .keygen import KeyPair, generate_key_pair, read_public_key
from .github_api import (
    GitHubError,
    upload_key_to_github,
    list_github_keys,
    test_ssh_connection,
)
from .instructions import manual_steps

__version__ = "0.1.0"

__all__ = [
    "KeyPair",
    "generate_key_pair",
    "read_public_key",
    "GitHubError",
    "upload_key_to_github",
    "list_github_keys",
    "test_ssh_connection",
    "manual_steps",
    "__version__",
]
