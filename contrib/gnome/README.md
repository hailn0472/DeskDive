# GNOME Wayland input for DeskDive MCP

Build with `cargo build --release --locked --features wayland`. On this Ubuntu system, run `./contrib/gnome/install.sh` as the desktop user. It uses sudo to install a systemd socket and isolated sensor. Inspect the files first. Run `deskdive mcp --session wayland --headless --portal-input` and grant monitor, keyboard and pointer access in GNOME. Omit `--portal-input` to use ordinary capture only.

The portal grants access for the current session. Revoke it from GNOME's sharing indicator. No permission token is stored. Keyboard input uses keysyms, so results depend on the active layout. No clipboard integration. Only one shared monitor is supported. GNOME has no native DeskDive HUD. Actions requiring trusted local confirmation remain unavailable.

The sensor requires systemd, seat0, udev and 64-bit Linux. The socket is available only to the installing account and root. While connected, a transient account with input group access reads events and sends only generic activity, Escape presses and heartbeats. It neither logs nor transmits typed keys. It does not change your group memberships. Disconnect, device changes, seat switches or missing heartbeats stop input. Restart MCP after a device change or a pause. Activity while an action runs pauses automation. Double Escape stops it.

To uninstall, remove the MCP flag, close DeskDive and run:

```sh
sudo systemctl disable --now deskdive-activity.socket
sudo rm /etc/systemd/system/deskdive-activity.socket /etc/systemd/system/deskdive-activity@.service /usr/local/libexec/deskdive-activity.py
sudo systemctl daemon-reload
```

## Optional GNOME pause shortcut

For an additional way to pause when evdev misses an Escape event, add
`--gnome-escape` to the MCP command. Install the supplied hidden desktop entry
in `~/.local/share/applications/` with the same file name, and approve the
“Pause DeskDive” shortcut in GNOME. The GlobalShortcuts portal requests Escape.
It can take precedence over Escape in other apps during a session. It does
not register a keyboard watcher or inspect other keys.

The shortcut can only pause DeskDive. It cannot confirm an action, establish
physical input provenance or resume a paused session. It may receive synthetic
Escape presses too. To release the shortcut, stop the MCP process. Omit the flag
on restart to disable it. If the sensor misses physical input, do not rely on
automatic mouse or keyboard takeover. Use the pause shortcut or end GNOME
sharing. Verify typed text when using an input method such as Bamboo.
