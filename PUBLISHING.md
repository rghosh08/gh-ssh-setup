# Publishing `gh-ssh-setup` to PyPI

Two ways to publish: **automated** (push a git tag, GitHub Actions does the rest —
recommended) or **manual** (build + upload from your machine).

---

## Prerequisites (once)

1. **Confirm the name is free.** Search <https://pypi.org/project/gh-ssh-setup/>.
   If it's taken, change `name` in `pyproject.toml` (and the URLs / this file).
2. **Create accounts:** [PyPI](https://pypi.org/account/register/) and, for a dry
   run, [TestPyPI](https://test.pypi.org/account/register/).

---

## Option A — Automated (GitHub Actions + Trusted Publishing)

No API tokens are stored anywhere; PyPI trusts your repo over OIDC.

1. **Push this repo to GitHub** (owner/repo must match the URLs in `pyproject.toml`).
2. **Register the trusted publisher** at
   <https://pypi.org/manage/account/publishing/>:
   - PyPI project name: `gh-ssh-setup`
   - Owner: your GitHub user/org · Repository: `gh-ssh-setup`
   - Workflow filename: `publish.yml`
   - Environment name: `pypi`
3. **Create the `pypi` environment** in GitHub repo *Settings → Environments*
   (matches `environment: name: pypi` in `.github/workflows/publish.yml`).
4. **Release** — bump the version in `pyproject.toml`, commit, then:
   ```bash
   make tag        # tags vX.Y.Z from pyproject and pushes it
   # or manually:
   git tag v0.1.0 && git push origin v0.1.0
   ```
   The `Publish to PyPI` workflow builds, `twine check`s, and uploads. Watch it
   under the repo's **Actions** tab.

Every push/PR also runs `CI` (`.github/workflows/ci.yml`): tests on Python
3.8–3.12 plus a build + `twine check`.

---

## Option B — Manual from your machine

Requires a networked machine (this couldn't run in the sandbox — no PyPI access).

```bash
make dev            # pip install -e ".[dev]"
make test           # pytest
make build          # -> dist/gh_ssh_setup-0.1.0-py3-none-any.whl + .tar.gz
make check          # twine check dist/*
```

Dry run on TestPyPI first (uses a TestPyPI API token when prompted):

```bash
make publish-test
pip install --index-url https://test.pypi.org/simple/ \
            --extra-index-url https://pypi.org/simple/ gh-ssh-setup
```

Then the real thing (uses a PyPI API token from
<https://pypi.org/manage/account/token/>):

```bash
make publish        # twine upload dist/*
```

`twine` reads credentials from `~/.pypirc`, the `TWINE_USERNAME`/`TWINE_PASSWORD`
env vars (use `__token__` as the username and the `pypi-…` token as the
password), or an interactive prompt.

---

## Version bumps

Update `version` in `pyproject.toml` **and** `__version__` in
`src/gh_ssh_setup/__init__.py` (kept in lockstep), following
[SemVer](https://semver.org/). PyPI refuses to overwrite an existing version, so
each release needs a new number.

## Sanity check after publishing

```bash
pipx run gh-ssh-setup --version        # or: pip install gh-ssh-setup
gh-ssh-setup generate --email you@example.com
```
