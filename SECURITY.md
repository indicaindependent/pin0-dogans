# Security

These Dogans run code on purpose, so the boundaries matter: one sandbox folder, an allow-listed set of tools with no shell, every action a ticket you confirm, the passphrase again for installs, publishing, consoles and deletes, and an audit log.

The sandbox is a folder and an ordinary user account, not a container. Anything you confirm runs with that user's rights. Run `dogan` as a normal user, never as root, and keep the page on loopback or an allow-list.

Report a vulnerability privately from this repository's Security tab ("Report a vulnerability"). Supported: the latest release.
