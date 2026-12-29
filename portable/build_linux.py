"""Build the portable archive, and a .deb on Debian-family builders."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from recovery import VERSION

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "dist"
OUT.mkdir(exist_ok=True)
name = "WUT-Link-" + VERSION + "-Linux"
sources = ("wut_link.py", "recovery.py", "platforms_wifi.py", "portal.py",
           "desktop.py", "glass.py", "traffic.py", "remote_client.py", "README.md")
with tarfile.open(OUT / (name + ".tar.gz"), "w:gz") as archive:
    for entry in sources:
        info = archive.gettarinfo(str(HERE / entry), name + "/" + entry)
        info.uid, info.gid = 0, 0
        info.uname = info.gname = "root"
        info.mode = 0o755 if entry == "wut_link.py" else 0o644
        with (HERE / entry).open("rb") as stream:
            archive.addfile(info, stream)

if sys.platform != "linux":
    sys.exit(0)
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp) / "pkg"
    program = root / "usr/lib/wut-link"
    for sub in ("DEBIAN", "usr/bin", "usr/share/applications", "usr/share/doc/wut-link", "usr/lib/wut-link"):
        (root / sub).mkdir(parents=True)
    (root / "DEBIAN/control").write_text(f"""Package: wut-link
Version: {VERSION}
Section: net
Priority: optional
Architecture: all
Maintainer: PengyuLaider <292341680+PengyuLaider@users.noreply.github.com>
Depends: python3 (>= 3.10), network-manager, curl
Recommends: python3-tk, python3-pil, python3-pil.imagetk, libsecret-tools
Suggests: chromium, fonts-noto-cjk
Homepage: https://github.com/PengyuLaider/WUT-Link
Description: WHUT Wi-Fi sign-in and failover monitor
 Desktop and command line application for NetworkManager-managed Wi-Fi.
""", encoding="utf8")
    (root / "usr/share/applications/wut-link.desktop").write_text("""[Desktop Entry]
Type=Application
Name=WUT Link
Name[zh_CN]=WUT Link 校园网助手
Exec=/usr/bin/wut-link
Icon=wut-link
Terminal=false
Categories=Network;Utility;
""", encoding="utf8")
    icons = root / "usr/share/icons/hicolor/scalable/apps"
    icons.mkdir(parents=True)
    shutil.copyfile(HERE.parent / "docs/images/wut-link.svg", icons / "wut-link.svg")
    for entry in sources:
        target = root / "usr/share/doc/wut-link" if entry == "README.md" else program
        shutil.copyfile(HERE / entry, target / entry)
    wrapper = root / "usr/bin/wut-link"
    wrapper.write_text('#!/bin/sh\nexec /usr/bin/python3 -B /usr/lib/wut-link/wut_link.py "$@"\n')
    os.chmod(wrapper, 0o755)
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", root,
                    OUT / ("wut-link_" + VERSION + "_all.deb")], check=True)
