"""Run the actual downloadable program with a tiny original dictionary."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_desktop import fixture, check_cup

dist = Path("dist").resolve()
with TemporaryDirectory() as temp:
    root = Path(temp)
    fixture(root / "个人词库.mdx")
    if sys.platform == "darwin":
        package, = dist.glob("EuDic-Reverse-Lookup-Mac-*.zip")
        subprocess.run(["ditto", "-x", "-k", str(package), str(root)], check=True)
        app = root / "EuDic Reverse Lookup.app"
        subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)
        exe = app / "Contents/MacOS/EuDic Reverse Lookup"
    else:
        exe = dist / "EuDic-Reverse-Lookup-Windows-x64.exe"
    subprocess.run([str(exe), "--build", str(root), "--destination", str(root)], check=True, timeout=90)
    check_cup(root / "中文反查.mdx")
    print("Packaged application generated a working MDX from a renamed dictionary.")
