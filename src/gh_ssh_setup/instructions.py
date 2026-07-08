"""Human-readable, copy-paste instructions for adding a key to GitHub by hand."""
from __future__ import annotations

from .keygen import KeyPair
from .ssh_agent import agent_commands, config_snippet


def manual_steps(kp: KeyPair, no_agent: bool = False) -> str:
    """Render the manual steps to add ``kp`` to GitHub.

    Args:
        kp: the generated key pair.
        no_agent: if True, omit the ssh-agent step (for setups that load keys
            another way, e.g. an SSH config with AddKeysToAgent).
    """
    sep = "=" * 68
    sub = "-" * 68
    lines = [
        sep,
        "  Add your new SSH key to GitHub — manual steps",
        sep,
        "",
        f"  Key type : {kp.key_type}",
        f"  Private  : {kp.private_path}   (keep this secret — never share it)",
        f"  Public   : {kp.public_path}",
        "",
    ]

    step = 1
    if not no_agent:
        lines += [
            sub,
            f"  {step}. Start the ssh-agent and add your private key",
            sub,
        ]
        lines += [f"     {c}" for c in agent_commands(kp.private_path)]
        lines.append("")
        step += 1

    lines += [
        sub,
        f"  {step}. Copy your PUBLIC key to the clipboard",
        sub,
        f"     macOS : pbcopy < {kp.public_path}",
        f"     Linux : xclip -sel clip < {kp.public_path}   (or: cat {kp.public_path})",
        f"     Win   : clip < {kp.public_path}",
        "",
        "     Your public key (this is the safe-to-share half):",
        "",
        f"       {kp.public_key}",
        "",
    ]
    step += 1

    lines += [
        sub,
        f"  {step}. Add it on GitHub",
        sub,
        "     - Open  https://github.com/settings/ssh/new",
        "       (Settings -> SSH and GPG keys -> New SSH key)",
        '     - Title : anything memorable, e.g. "laptop-2026"',
        '     - Key type : "Authentication Key"',
        "     - Paste the public key above, then click 'Add SSH key'.",
        "",
    ]
    step += 1

    lines += [
        sub,
        f"  {step}. Test the connection",
        sub,
        "     ssh -T git@github.com",
        '     Expected: "Hi <username>! You have successfully authenticated..."',
        "",
    ]
    step += 1

    lines += [
        sub,
        f"  {step}. (Optional) Pin this key for github.com in ~/.ssh/config",
        sub,
    ]
    lines += [f"     {ln}" for ln in config_snippet(kp.private_path).splitlines()]
    lines += [
        "",
        sub,
        "  Tip: to skip the copy/paste, let this tool add the key for you:",
        sub,
        "     export GITHUB_TOKEN=<a PAT with admin:public_key scope>",
        f'     gh-ssh-setup upload --key-path {kp.public_path} --title "laptop-2026"',
        sep,
    ]
    return "\n".join(lines)
