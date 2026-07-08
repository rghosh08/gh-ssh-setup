"""Command line interface for gh-ssh-setup."""
from __future__ import annotations

import argparse
import socket
import sys
from pathlib import Path

from . import __version__
from .github_api import (
    GitHubError,
    get_authenticated_user,
    list_github_keys,
    test_ssh_connection,
    upload_key_to_github,
)
from .instructions import manual_steps
from .keygen import KeyPair, generate_key_pair, read_public_key
from .ssh_agent import add_to_agent


def _default_title() -> str:
    try:
        return socket.gethostname() or "my-machine"
    except Exception:
        return "my-machine"


def _err(msg: str) -> int:
    print(f"error: {msg}", file=sys.stderr)
    return 1


def _do_generate(args) -> KeyPair:
    kp = generate_key_pair(
        comment=args.email,
        key_type=args.type,
        path=args.key_path,
        passphrase=args.passphrase,
        rsa_bits=args.rsa_bits,
        overwrite=args.overwrite,
    )
    print(f"✔ Generated {kp.key_type} key")
    print(f"  private: {kp.private_path}")
    print(f"  public : {kp.public_path}\n")
    return kp


def cmd_generate(args) -> int:
    kp = _do_generate(args)
    print(manual_steps(kp, no_agent=args.no_agent))
    return 0


def cmd_upload(args) -> int:
    if args.key_path:
        public_path = Path(args.key_path).expanduser()
        if not public_path.name.endswith(".pub"):
            public_path = public_path.with_name(public_path.name + ".pub")
    else:
        public_path = Path.home() / ".ssh" / "id_ed25519.pub"
    if not public_path.exists():
        return _err(f"public key not found: {public_path}")
    public_key = read_public_key(public_path)
    title = args.title or _default_title()
    created = upload_key_to_github(public_key, title=title, token=args.token)
    print(f"✔ Uploaded key '{created.get('title', title)}' to GitHub (id={created.get('id')})")
    return 0


def cmd_setup(args) -> int:
    """Full end-to-end: generate -> upload via API -> test connection."""
    # Confirm the token works before we generate anything.
    try:
        user = get_authenticated_user(args.token)
    except GitHubError as exc:
        return _err(str(exc))
    print(f"✔ Authenticated to GitHub as {user.get('login')}\n")

    kp = _do_generate(args)

    if not args.no_agent:
        print("→ Adding key to ssh-agent")
        print("  " + add_to_agent(kp.private_path, passphrase=args.passphrase) + "\n")

    title = args.title or _default_title()
    created = upload_key_to_github(kp.public_key, title=title, token=args.token)
    print(f"✔ Added key '{created.get('title', title)}' to GitHub (id={created.get('id')})\n")

    print("→ Testing: ssh -T git@github.com")
    print("  " + test_ssh_connection().replace("\n", "\n  "))
    print("\nDone. You can now git clone/push over SSH:")
    print("  git clone git@github.com:<owner>/<repo>.git")
    return 0


def cmd_list(args) -> int:
    keys = list_github_keys(args.token)
    if not keys:
        print("No SSH keys on this GitHub account.")
        return 0
    print(f"{len(keys)} key(s) on GitHub:")
    for k in keys:
        print(f"  - id={k.get('id')}  {k.get('title')!r}")
    return 0


def cmd_test(args) -> int:
    print(test_ssh_connection())
    return 0


def _add_keygen_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("-e", "--email", default="", help="comment/label for the key (usually your email)")
    p.add_argument("-t", "--type", choices=["ed25519", "rsa"], default="ed25519", help="key type (default: ed25519)")
    p.add_argument("--key-path", help="private key path (default: ~/.ssh/id_<type>)")
    p.add_argument("--passphrase", default=None, help="encrypt the private key with this passphrase")
    p.add_argument("--rsa-bits", type=int, default=4096, help="RSA key size (default: 4096)")
    p.add_argument("--overwrite", action="store_true", help="replace an existing key at the target path")
    p.add_argument("--no-agent", action="store_true", help="skip the ssh-agent step (don't add key / omit agent instructions)")


def _add_token_flag(p: argparse.ArgumentParser) -> None:
    p.add_argument("--token", default=None, help="GitHub PAT (else uses GITHUB_TOKEN / GH_TOKEN)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gh-ssh-setup",
        description="Generate an SSH key and add it to GitHub.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    g = sub.add_parser("generate", help="generate a key and print manual GitHub steps")
    _add_keygen_flags(g)
    g.set_defaults(func=cmd_generate)

    s = sub.add_parser("setup", help="generate + upload via API + test (full automation)")
    _add_keygen_flags(s)
    _add_token_flag(s)
    s.add_argument("--title", help="title shown on GitHub (default: hostname)")
    s.set_defaults(func=cmd_setup)

    u = sub.add_parser("upload", help="upload an existing public key to GitHub via API")
    u.add_argument("--key-path", help="path to public/private key (default: ~/.ssh/id_ed25519.pub)")
    u.add_argument("--title", help="title shown on GitHub (default: hostname)")
    _add_token_flag(u)
    u.set_defaults(func=cmd_upload)

    l = sub.add_parser("list", help="list SSH keys already on the GitHub account")
    _add_token_flag(l)
    l.set_defaults(func=cmd_list)

    t = sub.add_parser("test", help="run ssh -T git@github.com")
    t.set_defaults(func=cmd_test)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (GitHubError, FileExistsError, ValueError) as exc:
        return _err(str(exc))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
