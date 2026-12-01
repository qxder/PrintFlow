"""Package a portable PrintFlow folder and a ZIP without installing system components."""

from importlib.metadata import distribution
from pathlib import Path
import platform
import re
import shutil
import sys

import PyInstaller.__main__

from printflow import __version__
from printflow.brand import printflow_icon


def licenses(project: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(project / "LICENSE", target / "PrintFlow.txt")
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", target / "Python.txt")
    tk = Path(sys.base_prefix) / "tcl" / "tk8.6" / "license.terms"
    shutil.copyfile(tk, target / "Tcl-Tk.txt")
    packages = ("numpy", "pillow", "pypdf", "pypdfium2", "tkinterdnd2", "pyinstaller")
    for package in packages:
        info = distribution(package)
        for entry in info.files or []:
            parts = entry.parts
            if any(part.endswith(".dist-info") for part in parts) and (
                    "licenses" in parts or re.search(r"(?i)license|notice|copying", entry.name)):
                relative = parts[parts.index("licenses") + 1:] if "licenses" in parts else (entry.name,)
                destination = target.joinpath(package, *relative)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(info.locate_file(entry), destination)
    shutil.copyfile(project / "packaging" / "tkdnd-license.txt", target / "TkDnD.txt")


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("Build the Windows distribution on Windows.")
    project = Path(__file__).resolve().parents[1]
    scratch = project / "tmp" / "windows-build"
    artifacts = project / "artifacts"
    scratch.mkdir(parents=True, exist_ok=True)
    artifacts.mkdir(parents=True, exist_ok=True)
    icon = scratch / "PrintFlow.ico"
    printflow_icon().save(icon, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    PyInstaller.__main__.run([
        "--name", "PrintFlow", "--windowed", "--onedir", "--noconfirm",
        "--distpath", str(artifacts), "--workpath", str(scratch / "work"), "--specpath", str(scratch),
        "--icon", str(icon), "--manifest", str(project / "packaging" / "printflow.manifest"),
        "--copy-metadata", "printflow", "--paths", str(project / "src"),
        str(project / "packaging" / "launch.py"),
    ])
    folder = artifacts / "PrintFlow"
    licenses(project, folder / "licenses")
    machine = platform.machine().lower()
    architecture = {"amd64": "x64", "x86_64": "x64"}.get(machine, machine)
    archive = artifacts / f"PrintFlow-{__version__}-windows-{architecture}"
    shutil.make_archive(str(archive), "zip", artifacts, folder.name)
    print(folder / "PrintFlow.exe")


if __name__ == "__main__":
    main()
