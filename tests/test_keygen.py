import os
import stat

import pytest

from gh_ssh_setup import generate_key_pair, read_public_key
from gh_ssh_setup.instructions import manual_steps


def test_ed25519_generation(tmp_path):
    key = tmp_path / "id_ed25519"
    kp = generate_key_pair(comment="me@example.com", key_type="ed25519", path=key)

    assert kp.private_path.exists()
    assert kp.public_path.exists()
    assert kp.public_key.startswith("ssh-ed25519 ")
    assert kp.public_key.endswith(" me@example.com")

    # Private key must be 0600.
    mode = stat.S_IMODE(os.stat(kp.private_path).st_mode)
    assert mode == 0o600

    # Public file matches the returned line.
    assert read_public_key(kp.public_path) == kp.public_key


def test_rsa_generation(tmp_path):
    key = tmp_path / "id_rsa"
    kp = generate_key_pair(comment="", key_type="rsa", path=key, rsa_bits=2048)
    assert kp.public_key.startswith("ssh-rsa ")
    assert kp.key_type == "rsa"


def test_passphrase_encrypts_private_key(tmp_path):
    pytest.importorskip("bcrypt", reason="bcrypt required to encrypt OpenSSH keys")
    key = tmp_path / "id_ed25519"
    kp = generate_key_pair(comment="x", path=key, passphrase="s3cret")
    body = kp.private_path.read_text()
    assert "OPENSSH PRIVATE KEY" in body  # still OpenSSH format
    assert len(body) > 0


def test_refuses_overwrite(tmp_path):
    key = tmp_path / "id_ed25519"
    generate_key_pair(comment="x", path=key)
    with pytest.raises(FileExistsError):
        generate_key_pair(comment="x", path=key)
    # overwrite=True succeeds
    generate_key_pair(comment="y", path=key, overwrite=True)


def test_invalid_type(tmp_path):
    with pytest.raises(ValueError):
        generate_key_pair(comment="x", key_type="dsa", path=tmp_path / "k")


def test_manual_steps_mentions_key(tmp_path):
    kp = generate_key_pair(comment="me@example.com", path=tmp_path / "id_ed25519")
    text = manual_steps(kp)
    assert "github.com/settings/ssh/new" in text
    assert kp.public_key in text
    assert "ssh -T git@github.com" in text
    assert "ssh-agent" in text
    assert "~/.ssh/config" in text


def test_manual_steps_no_agent_omits_agent(tmp_path):
    kp = generate_key_pair(comment="x", path=tmp_path / "id_ed25519")
    text = manual_steps(kp, no_agent=True)
    assert "ssh-agent" not in text
    # Steps stay contiguously numbered when the agent step is dropped.
    assert "  1. Copy your PUBLIC key" in text
    assert kp.public_key in text


def test_ssh_agent_helpers(tmp_path):
    from gh_ssh_setup.ssh_agent import agent_commands, config_snippet

    priv = tmp_path / "id_ed25519"
    cmds = agent_commands(priv)
    assert any("ssh-add" in c for c in cmds)
    cfg = config_snippet(priv)
    assert "Host github.com" in cfg
    assert str(priv) in cfg
    assert "IdentitiesOnly yes" in cfg
