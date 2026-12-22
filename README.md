# Pin 0 Dogans

Add-ons for [Pin 0](https://github.com/indicaindependent/pin0), the private local assistant. A **Dogan** is an add-on you install on the same machine. This package ships two:

- **Calla** builds real web apps on your machine and publishes them locally. It puts Node.js and npm in its own folder (the official tarball, checked against the official SHA-256 list), creates projects from templates (a static site, a Vite app, an Express API), installs, builds and serves them on a port only your allow-listed computers can reach. It can also ask Pin 0's local model to draft the files.
- **Todash** opens a console window on the machine's own screen: Python (in its own virtual environment) or Node.js, inside the sandbox folder.

Pin 0 itself never runs actions. These Dogans do, so they're off until you install them, and **every action waits for your click**. The model can only propose. Installing packages, publishing, opening a console or deleting a project also asks for your passphrase again.

```
you ─► Calla page or `dogan` ─► ticket ─► you confirm ─► sandbox runs it ─► audit log
             ▲
 Pin 0's model drafts files ─┘ (a proposal, never its own yes)
```

## Install
Needs Linux (x64 or arm64), Python 3.10 or newer, and a desktop session for Todash.
```sh
pip install git+https://github.com/indicaindependent/pin0-dogans
dogan setpass          # 12+ characters
dogan doctor           # checks the sandbox, the terminal and the screen
dogan serve            # the Calla page, on 127.0.0.1:8481 by default
```
Settings live in `~/.config/pin0-dogans/config.json` (see [docs/INSTALL.md](docs/INSTALL.md)): the sandbox folder, the page address and allow-list, TLS files (reuse Pin 0's), the local model address, the screen for Todash, and the publish port range.

## Command line
`dogan node-install`, `dogan new NAME static|vite|express`, `dogan install|build|publish|stop|delete NAME`, `dogan todash python|node [--project NAME] [--script FILE]`, `dogan list`. Each one prints what it will do and waits for you to type `yes`.

## What stays true
- One sandbox folder: commands are an allow-list (`node`, `npm`, `npx`, `python`), run without a shell, with a minimal environment and a time limit. File writes can't leave the project folder.
- Published sites serve files only (no directory listing) and answer only allow-listed addresses. Express apps bind to the configured address.
- The page is same-origin only, with a strict Content-Security-Policy and no inline script. Sign-in locks out after 5 failures for 10 minutes.
- Everything that runs goes to `logs/audit.jsonl` in the sandbox.

Run it as an ordinary user, never as root. See [SECURITY.md](SECURITY.md), [CLAIMS.md](CLAIMS.md) and [CHANGELOG.md](CHANGELOG.md). Licence Apache-2.0. Names: [ATTRIBUTION.md](ATTRIBUTION.md).
