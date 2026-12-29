#!/usr/bin/env python3
"""Build a local OpenWrt APK with the host apk tool from ImageBuilder."""

import argparse
from pathlib import Path
import subprocess
import tempfile

from build_ipk import OUT_DIR, PACKAGE, POSTINST, POST_DEINSTALL, VERSION, package_files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path, help="ImageBuilder staging_dir/host/bin/apk")
    args = parser.parse_args()
    base, revision = VERSION.rsplit("-", 1)
    version = f"{base}-r{revision}"
    OUT_DIR.mkdir(exist_ok=True)
    output = OUT_DIR / f"{PACKAGE}-{version}.apk"

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        stage = work / "root"
        paths = []
        for name, kind, mode, content in package_files():
            target = stage / name
            if kind == "dir":
                target.mkdir()
            else:
                target.write_bytes(content)
                paths.append("/" + target.relative_to(stage).as_posix())
            target.chmod(mode)

        metadata = stage / "lib/apk/packages"
        metadata.mkdir(parents=True)
        (metadata / f"{PACKAGE}.list").write_text("\n".join(sorted(paths)) + "\n")
        install = work / "post-install"
        remove = work / "post-deinstall"
        install.write_text(POSTINST)
        remove.write_text(POST_DEINSTALL)

        # OpenWrt's BusyBox supplies flock on APK-based firmware.
        subprocess.run([
            str(args.apk.resolve()), "mkpkg",
            "--info", f"name:{PACKAGE}", "--info", f"version:{version}",
            "--info", "arch:noarch", "--info", "license:MIT",
            "--info", "description:LAN switch for Xbox Download Helper",
            "--info", "depends:uhttpd jshn jsonfilter luci-app-xboxdownload-openwrt",
            "--script", f"post-install:{install}",
            "--script", f"post-upgrade:{install}",
            "--script", f"post-deinstall:{remove}",
            "--files", str(stage), "--output", str(output),
        ], check=True)
    print(f"built {output} ({output.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
