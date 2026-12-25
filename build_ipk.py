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
VERSION = "1.0.0-2026122511"
MTIME = int(time.time())

POSTINST = r"""#!/bin/sh
[ -n "$IPKG_INSTROOT" ] && exit 0

KEYFILE=/etc/xboxswitch.key
if [ ! -s "$KEYFILE" ]; then
	newkey=$(cat /proc/sys/kernel/random/uuid 2>/dev/null | tr -d '-' | cut -c1-16)
	[ -n "$newkey" ] || newkey=$(date +%s | md5sum | cut -c1-16)
	printf '%s\n' "$newkey" > "$KEYFILE"
	chmod 600 "$KEYFILE"
	echo "Xbox 开关访问密钥已生成: $newkey"
else
	echo "保留已有 Xbox 开关访问密钥"
fi

chmod 755 /www-xbox-switch/cgi-bin/xboxdl
chmod 644 /www-xbox-switch/index.html
chmod 644 /www-xbox-switch/apple-touch-icon.png

LAN_IP=$(ubus call network.interface.lan status 2>/dev/null | jsonfilter -e '@["ipv4-address"][0].address' 2>/dev/null)
if [ -z "$LAN_IP" ]; then
	LAN_IP=$(uci -q get network.lan.ipaddr 2>/dev/null | cut -d/ -f1)
fi
if [ -z "$LAN_IP" ]; then
	LAN_IP=0.0.0.0
fi

if ! uci -q get uhttpd.xboxswitch >/dev/null 2>&1; then
	uci -q del uhttpd.xboxswitch
	uci set uhttpd.xboxswitch=uhttpd
	uci set uhttpd.xboxswitch.listen_http="$LAN_IP:18081"
	uci set uhttpd.xboxswitch.home="/www-xbox-switch"
	uci set uhttpd.xboxswitch.cgi_prefix="/cgi-bin"
	uci set uhttpd.xboxswitch.network_timeout="30"
	uci commit uhttpd
	echo "Xbox 开关页面已创建: http://$LAN_IP:18081"
else
	echo "保留已有 uhttpd.xboxswitch 配置"
fi

# Normalize a stale enabled=1 left by earlier tests: if the existing Xbox
# service is not actually ready, clear its autostart flag. A genuinely running
# instance is left alone.
XINIT=/etc/init.d/xboxdownload_openwrt
XRUNDIR=/var/run/xboxdownload_openwrt
if [ -x "$XINIT" ]; then
	xinst=$(cat "$XRUNDIR/instance" 2>/dev/null)
	xready=$(cat "$XRUNDIR/ready" 2>/dev/null)
	xrunning=0
	if [ -n "$xinst" ] && [ "$xinst" = "$xready" ] && /usr/sbin/nft list chain ip xboxdownload_openwrt select_xbox >/dev/null 2>&1; then
		xrunning=1
	fi
	if [ "$xrunning" != 1 ] && [ "$(uci -q get xboxdownload_openwrt.main.enabled 2>/dev/null)" = 1 ]; then
		"$XINIT" stop >/dev/null 2>&1 || true
		uci -q set xboxdownload_openwrt.main.enabled=0
		uci -q commit xboxdownload_openwrt
		echo "检测到 Xbox 下载助手残留的启用状态，已重置 enabled=0；请用手机开关重新开启。"
	fi
fi

rm -rf /tmp/luci-modulecache /tmp/luci-indexcache /tmp/luci-templatecache 2>/dev/null
/etc/init.d/uhttpd restart >/dev/null 2>&1 || true
echo "手机打开 http://$LAN_IP:18081 ，输入访问密钥即可一键开关。"
exit 0
"""

POSTRM = r"""#!/bin/sh
[ -n "$IPKG_INSTROOT" ] && exit 0
case "$1" in
	remove)
		uci -q del uhttpd.xboxswitch >/dev/null 2>&1 || true
		uci commit uhttpd >/dev/null 2>&1 || true
		rm -f /etc/xboxswitch.key
		rm -rf /tmp/luci-modulecache /tmp/luci-indexcache /tmp/luci-templatecache 2>/dev/null
		/etc/init.d/uhttpd restart >/dev/null 2>&1 || true
		;;
esac
exit 0
"""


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


def main() -> None:
    index = (SRC / "index.html").read_bytes()
    cgi = (SRC / "xboxdl").read_bytes()
    icon = (SRC / "apple-touch-icon.png").read_bytes()
    data_entries = [
        ("./", "dir", 0o755, None),
        ("./www-xbox-switch", "dir", 0o755, None),
        ("./www-xbox-switch/cgi-bin", "dir", 0o755, None),
        ("./www-xbox-switch/index.html", "file", 0o644, index),
        ("./www-xbox-switch/cgi-bin/xboxdl", "file", 0o755, cgi),
        ("./www-xbox-switch/apple-touch-icon.png", "file", 0o644, icon),
    ]
    installed_size = len(index) + len(cgi) + len(icon)
    control = (
        f"Package: {PACKAGE}\n"
        f"Version: {VERSION}\n"
        "Source: xbox-switch\n"
        "Section: utils\n"
        "Priority: optional\n"
        "Maintainer: kk0808-pixel\n"
        "Architecture: all\n"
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
