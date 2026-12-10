# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Build a portable copy of the same verified public files served by Pages."""
import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from stage import POLICY, ROOT, assemble, require, verify_site


def portable(output, restore_to=None):
    output = output.parent.resolve() / output.name
    if restore_to is not None:
        restore_to = restore_to.parent.resolve() / restore_to.name
        require(not os.path.lexists(restore_to) and not restore_to.resolve().is_relative_to(ROOT) and restore_to != output,
                "choose a new restoration directory outside the checkout")
    policy = json.loads(POLICY.read_bytes())
    files, held = assemble(ROOT, policy)
    require("research/full-text/admission.json" in files, "no admitted full-text edition")
    require(not os.path.lexists(output) and not output.is_relative_to(ROOT), "use a new file outside the checkout")
    with TemporaryDirectory(dir=output.parent) as tmp:
        archive = Path(tmp) / "library.zip"
        restored = Path(tmp) / "restored"
        restored.mkdir()
        with ZipFile(archive, "w") as package:
            for name in sorted(files):
                info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                package.writestr(info, files[name], compress_type=ZIP_DEFLATED, compresslevel=6)
        with ZipFile(archive) as package:
            require(package.namelist() == sorted(files), "portable members differ from public stage")
            for name in sorted(files):
                data = package.read(name)
                require(data == files[name], "portable bytes differ for " + name)
                dest = restored / name
                require(dest.resolve().is_relative_to(restored), "unsafe restore path")
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("xb") as file:
                    file.write(data)
        links = verify_site(restored, files, held, set(policy["public_collection_dois"]))
        receipt = {"members": len(files), "internal_links_checked": links, "bytes": archive.stat().st_size,
                   "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "fresh_restoration": "PASS"}
        if restore_to is None:
            os.link(archive, output)
        else:
            restore_to.mkdir(mode=0o700)
            try:
                shutil.copytree(restored, restore_to, dirs_exist_ok=True)
                verify_site(restore_to, files, held, set(policy["public_collection_dois"]))
                os.link(archive, output)
            except BaseException:
                shutil.rmtree(restore_to)
                raise
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_zip", type=Path)
    parser.add_argument("--restore-to", type=Path, help="retain the verified fresh restoration for browser acceptance")
    args = parser.parse_args()
    print(json.dumps(portable(args.new_zip, args.restore_to)))
