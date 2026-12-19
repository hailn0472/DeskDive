#!/bin/sh
set -eu
cd "$(dirname "$0")"
user_id=$(id -u)
test "$user_id" -gt 0
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
sed "s/@UID@/$user_id/" deskdive-activity.socket >"$dir/deskdive-activity.socket"
sudo install -D -m 0644 activity.py /usr/local/libexec/deskdive-activity.py
sudo install -m 0644 deskdive-activity@.service "$dir/deskdive-activity.socket" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now deskdive-activity.socket
