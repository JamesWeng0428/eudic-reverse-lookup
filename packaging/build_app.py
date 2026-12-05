"""Run on the target OS with the dependencies in requirements.txt installed."""
from importlib.metadata import distribution
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory

import mdict_utils

ROOT = Path(__file__).resolve().parents[1]
NAME = "EuDic Reverse Lookup"
MAC = sys.platform == "darwin"


def bundle():
    if not MAC and sys.platform != "win32":
        raise SystemExit("Build on macOS or Windows.")
    dist = ROOT / "dist"
    with TemporaryDirectory() as tmp:
        notices = Path(tmp) / "licenses"
        notices.mkdir()
        shutil.copy(ROOT / "LICENSE", notices / "project-MIT.txt")
        shutil.copy(ROOT / "packaging/GPL-3.0.txt", notices)
        for package in ("lxml", "lzokay", "mdict-utils", "pyinstaller"):
            dep = distribution(package)
            for name in dep.files or ():
                if name.name.lower().startswith(("license", "licence", "copying")):
                    shutil.copy(dep.locate_file(name), notices / (package + "-" + name.name))
        python_license = Path(sysconfig.get_path("stdlib")) / "LICENSE.txt"
        if not python_license.exists():
            python_license = Path(sys.base_prefix) / "LICENSE.txt"
        shutil.copy(python_license, notices / "Python-LICENSE.txt")
        # Ship the readable upstream MDX implementation and its notices alongside
        # the frozen code, including the GPL-3.0 reader.
        base = Path(mdict_utils.__file__).parent / "base"
        for source in base.glob("*.py"):
            target = notices / "mdict_utils" / "base" / source.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, target)
        args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                "--windowed", "--name", NAME, "--add-data", f"{ROOT / '用法补充.json'}:.",
                "--add-data", f"{notices}:licenses"]
        if MAC:
            args += ["--osx-bundle-identifier", "com.wengzhiheng.eudic-reverse-lookup"]
        else:
            args.append("--onefile")
        subprocess.run([*args, "desktop.py"], cwd=ROOT, check=True)
    if MAC:
        architecture = {"arm64": "Apple-Silicon", "x86_64": "Intel"}[platform.machine()]
        zip_path = dist / f"EuDic-Reverse-Lookup-Mac-{architecture}.zip"
        subprocess.run(["ditto", "-c", "-k", "--keepParent", "--norsrc",
                        str(dist / (NAME + ".app")), str(zip_path)], check=True)
        print(zip_path)
    else:
        (dist / (NAME + ".exe")).replace(dist / "EuDic-Reverse-Lookup-Windows-x64.exe")


if __name__ == "__main__":
    bundle()
