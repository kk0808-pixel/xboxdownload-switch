#!/usr/bin/env python3
"""Build the small companion IPK for the existing Xbox download assistant."""

from __future__ import annotations

import gzip
import io
import tarfile
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
SRC = HERE
OUT_DIR = HERE / "dist"
PACKAGE = "xboxdownload-switch"
VERSION = "1.0.0-2026122801"
MTIME = int(time.time())

POSTINST = r"""#!/bin/sh
[ -z "$IPKG_INSTROOT" ] && [ "$IPKG_NO_SCRIPT" != 1 ] || exit 0

set -e
umask 077
KEYFILE=/etc/xboxswitch.key
if [ ! -s "$KEYFILE" ]; then
	newkey=$(tr -d '-' < /proc/sys/kernel/random/uuid)
	[ "${#newkey}" = 32 ] || exit 1
	printf '%s\n' "$newkey" > "$KEYFILE"
fi
chmod 600 "$KEYFILE"

LAN_IP=$(ubus call network.interface.lan status | jsonfilter -e '@["ipv4-address"][0].address')
case "$LAN_IP" in
	''|0.*|127.*|*[!0-9.]*)
		echo '未检测到有效 LAN 地址，停止配置监听器。' >&2
		exit 1 ;;
esac
printf '%s\n' "$LAN_IP" | awk -F. 'NF!=4 {exit 1} {for(i=1;i<=4;i++) if ($i !~ /^[0-9]+$/ || $i>255) exit 1}'
pending=$(uci -q changes uhttpd)
if [ -n "$pending" ]; then
	echo '请先处理 uhttpd 的待提交配置。' >&2
	exit 1
fi
uci -q batch <<EOF
set uhttpd.xboxswitch=uhttpd
set uhttpd.xboxswitch.listen_http=$LAN_IP:18081
set uhttpd.xboxswitch.home=/www-xbox-switch
set uhttpd.xboxswitch.cgi_prefix=/cgi-bin
set uhttpd.xboxswitch.script_timeout=90
set uhttpd.xboxswitch.network_timeout=90
EOF
uci commit uhttpd
/etc/init.d/uhttpd restart
echo "手机打开 http://$LAN_IP:18081 ，访问密钥保存在 /etc/xboxswitch.key。"
exit 0
"""

POST_DEINSTALL = r"""#!/bin/sh
[ -z "$IPKG_INSTROOT" ] && [ "$IPKG_NO_SCRIPT" != 1 ] || exit 0
uci -q del uhttpd.xboxswitch >/dev/null 2>&1 || true
uci commit uhttpd >/dev/null 2>&1 || true
rm -f /etc/xboxswitch.key
/etc/init.d/uhttpd restart >/dev/null 2>&1 || true
exit 0
"""

# opkg also runs postrm on upgrades. apk invokes post-deinstall only on removal.
POSTRM = '#!/bin/sh\n[ "$1" = remove ] || exit 0\n' + POST_DEINSTALL.split('\n', 1)[1]


def add_bytes(tf: tarfile.TarFile, name: str, data: bytes, mode: int) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = mode
    info.uid = 0
    info.gid = 0
    info.uname = "root"
    info.gname = "root"
    info.mtime = MTIME
    tf.addfile(info, io.BytesIO(data))


def add_dir(tf: tarfile.TarFile, name: str, mode: int = 0o755) -> None:
    if not name.endswith("/"):
        name += "/"
    info = tarfile.TarInfo(name)
    info.type = tarfile.DIRTYPE
    info.mode = mode
    info.uid = 0
    info.gid = 0
    info.uname = "root"
    info.gname = "root"
    info.mtime = MTIME
    tf.addfile(info)


def gzip_bytes(raw: bytes) -> bytes:
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        gz.write(raw)
    return buf.getvalue()


def make_tar(entries: list[tuple[str, str, int, bytes | None]]) -> bytes:
    """entries: (name, kind 'dir'|'file', mode, bytes)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tf:
        for name, kind, mode, data in entries:
            if kind == "dir":
                add_dir(tf, name, mode)
            else:
                add_bytes(tf, name, data or b"", mode)
    return gzip_bytes(buf.getvalue())


def package_files() -> list[tuple[str, str, int, bytes | None]]:
    index = (SRC / "index.html").read_bytes()
    cgi = (SRC / "xboxdl").read_bytes()
    icon = (SRC / "apple-touch-icon.png").read_bytes()
    return [
        ("./", "dir", 0o755, None),
        ("./www-xbox-switch", "dir", 0o755, None),
        ("./www-xbox-switch/cgi-bin", "dir", 0o755, None),
        ("./www-xbox-switch/index.html", "file", 0o644, index),
        ("./www-xbox-switch/cgi-bin/xboxdl", "file", 0o755, cgi),
        ("./www-xbox-switch/apple-touch-icon.png", "file", 0o644, icon),
    ]


def main() -> None:
    data_entries = package_files()
    installed_size = sum(len(data) for _, _, _, data in data_entries if data is not None)
    control = (
        f"Package: {PACKAGE}\n"
        f"Version: {VERSION}\n"
        "Source: xbox-switch\n"
        "Section: utils\n"
        "Priority: optional\n"
        "Maintainer: kk0808-pixel\n"
        "Architecture: all\n"
        "Depends: uhttpd, flock, jshn, jsonfilter, luci-app-xboxdownload-openwrt\n"
        f"Installed-Size: {installed_size}\n"
        "Description: Tiny LAN-only mobile one-click switch for the existing Xbox download assistant service.\n"
    ).encode("utf-8")
    control_entries = [
        ("./", "dir", 0o755, None),
        ("./control", "file", 0o644, control),
        ("./postinst", "file", 0o755, POSTINST.encode("utf-8")),
        ("./postrm", "file", 0o755, POSTRM.encode("utf-8")),
    ]
    data_tgz = make_tar(data_entries)
    control_tgz = make_tar(control_entries)
    outer_raw_buf = io.BytesIO()
    with tarfile.open(fileobj=outer_raw_buf, mode="w", format=tarfile.GNU_FORMAT) as tf:
        add_bytes(tf, "./debian-binary", b"2.0\n", 0o644)
        add_bytes(tf, "./data.tar.gz", data_tgz, 0o644)
        add_bytes(tf, "./control.tar.gz", control_tgz, 0o644)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{PACKAGE}_{VERSION}_all.ipk"
    out.write_bytes(gzip_bytes(outer_raw_buf.getvalue()))
    print(f"built {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
