"""Talk to the GitHub REST API using only the standard library (urllib)."""
from __future__ import annotations

import json
import os
import subprocess
from typing import List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_ROOT = "https://api.github.com"


class GitHubError(RuntimeError):
    """Raised when the GitHub API returns an error or is unreachable."""


def _token(explicit: Optional[str]) -> str:
    token = explicit or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise GitHubError(
            "No GitHub token. Pass --token, or set GITHUB_TOKEN / GH_TOKEN.\n"
            "Create a fine-grained or classic PAT with the 'admin:public_key' "
            "(write:public_key) scope at https://github.com/settings/tokens"
        )
    return token


def _request(method: str, path: str, token: str, payload: Optional[dict] = None) -> dict:
    url = path if path.startswith("http") else f"{API_ROOT}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "gh-ssh-setup")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except HTTPError as exc:  # 4xx / 5xx
        detail = exc.read().decode("utf-8", "replace")
        try:
            message = json.loads(detail).get("message", detail)
        except json.JSONDecodeError:
            message = detail
        raise GitHubError(f"GitHub API {exc.code}: {message}") from exc
    except URLError as exc:
        raise GitHubError(f"Could not reach GitHub: {exc.reason}") from exc


def upload_key_to_github(
    public_key: str,
    title: str,
    token: Optional[str] = None,
) -> dict:
    """Add a public SSH key to the authenticated user's account.

    Returns the created key object (contains ``id``, ``title``, ``key``, ``url``).
    Requires a token with the ``admin:public_key`` (write:public_key) scope.
    """
    public_key = public_key.strip()
    result = _request(
        "POST", "/user/keys", _token(token), {"title": title, "key": public_key}
    )
    return result


def list_github_keys(token: Optional[str] = None) -> List[dict]:
    """List the authenticated user's SSH keys."""
    result = _request("GET", "/user/keys", _token(token))
    return result if isinstance(result, list) else []


def get_authenticated_user(token: Optional[str] = None) -> dict:
    """Return the authenticated user (used to confirm the token works)."""
    return _request("GET", "/user", _token(token))


def test_ssh_connection(timeout: int = 15) -> str:
    """Run ``ssh -T git@github.com`` and return its message.

    GitHub returns exit code 1 with a success banner ("Hi <user>! You've
    successfully authenticated..."), so we inspect the text rather than the code.
    """
    try:
        proc = subprocess.run(
            ["ssh", "-T", "-o", "StrictHostKeyChecking=accept-new", "git@github.com"],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        raise GitHubError("ssh client not found on PATH.")
    except subprocess.TimeoutExpired:
        raise GitHubError("ssh connection to github.com timed out.")
    return (proc.stdout + proc.stderr).strip()
