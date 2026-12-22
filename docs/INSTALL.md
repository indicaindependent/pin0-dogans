# Install and settings

1. Install as your normal desktop user: `pip install git+https://github.com/indicaindependent/pin0-dogans`.
2. `dogan setpass`, then `dogan doctor`. Fix anything marked WARN.
3. Optional settings in `~/.config/pin0-dogans/config.json` (only the keys you change):
```json
{
  "sandbox": "~/pin0-dogans",
  "bind": "127.0.0.1", "port": 8481, "allow": ["127.0.0.1"],
  "tls_cert": "/path/to/pin0/web/tls/cert.pem", "tls_key": "/path/to/pin0/web/tls/key.pem",
  "model_url": "http://127.0.0.1:<PIN0_VOICE_PORT>/v1/chat/completions",
  "display": ":0",
  "publish_bind": "127.0.0.1", "publish_ports": [8490, 8499]
}
```
To use the page from another computer on your network, set `bind` to the machine's LAN address, put that computer's address in `allow`, turn on TLS with Pin 0's certificate, and allow the port in your firewall for that address only.
4. `dogan node-install` (or the button on the page) puts Node.js LTS in the sandbox.
5. `dogan serve`.

Todash needs a terminal program (`x-terminal-emulator`, `gnome-terminal`, `konsole`, `xfce4-terminal` or `xterm`) and a running desktop on the configured screen. It runs as the user who started `dogan`.

Remove: `pip uninstall pin0-dogans`, then delete the sandbox folder and `~/.config/pin0-dogans`. Nothing else is left behind.
