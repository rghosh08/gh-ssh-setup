"""Helpers for the ssh-agent and ~/.ssh/config, kept OS-aware."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import List, Optional

IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform.startswith("win")


def agent_commands(private_path: Path) -> List[str]:
    """Return the shell commands a user runs to load the key into ssh-agent."""
    if IS_WIN:
        # On Windows the agent is a service; no `eval` needed.
        return [
            "Get-Service ssh-agent | Set-Service -StartupType Automatic",
            "Start-Service ssh-agent",
            f"ssh-add {private_path}",
        ]
    start = 'eval "$(ssh-agent -s)"'
    if IS_MAC:
        return [start, f"ssh-add --apple-use-keychain {private_path}"]
    return [start, f"ssh-add {private_path}"]


def config_snippet(private_path: Path) -> str:
    """A ~/.ssh/config Host block so git always uses this key for github.com."""
    lines = [
        "Host github.com",
        "  HostName github.com",
        "  User git",
        f"  IdentityFile {private_path}",
        "  IdentitiesOnly yes",
    ]
    if IS_MAC:
        lines.insert(3, "  UseKeychain yes")
        lines.insert(3, "  AddKeysToAgent yes")
    return "\n".join(lines)


def add_to_agent(private_path: Path, passphrase: Optional[str] = None) -> str:
    """Load the private key into a running ssh-agent.

    Returns a short status message. Never raises for a normal ssh-add failure;
    the caller can print the message and continue.
    """
    cmd = ["ssh-add"]
    if IS_MAC:
        cmd.append("--apple-use-keychain")
    cmd.append(str(private_path))

    # SSH_ASKPASS is the only non-interactive way to feed a passphrase; if none
    # is set we just let ssh-add prompt on the tty (or succeed for an unencrypted key).
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except FileNotFoundError:
        return "ssh-add not found on PATH; skipped adding key to the agent."
    except subprocess.TimeoutExpired:
        return "ssh-add timed out (is the key passphrase-protected? add it manually)."
    out = (proc.stdout + proc.stderr).strip()
    if proc.returncode == 0:
        return out or f"Added {private_path} to ssh-agent."
    return f"Could not add key to ssh-agent automatically: {out or 'unknown error'}"
