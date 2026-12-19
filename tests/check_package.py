"""Run the actual downloadable program with a tiny original dictionary."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_formats import mixed_folder, links, write_book

dist = Path("dist").resolve()
with TemporaryDirectory() as temp:
    root = Path(temp)
    mixed_folder(root)
    write_book(root / "devices.mdx", {"cable": "n. 电缆"})
    if sys.platform == "darwin":
        package, = dist.glob("EuDic-Reverse-Lookup-Mac-*.zip")
        subprocess.run(["ditto", "-x", "-k", str(package), str(root)], check=True)
        app = root / "EuDic Reverse Lookup.app"
        subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)
        exe = app / "Contents/MacOS/EuDic Reverse Lookup"
    else:
        exe = dist / "EuDic-Reverse-Lookup-Windows-x64.exe"
    subprocess.run([str(exe), "--build", str(root), "--destination", str(root)], check=True, timeout=90)
    result = links(root / "中文反查.mdx")
    assert result["布袋"] == ["entry://pouch"] and result["汤勺"] == ["entry://ladle"]
    assert "湿漉漉" not in result
    assert result["USB线"] == ["entry://cable"]
    assert result["网线"] == ["entry://cable", "entry://cable"]
    print("Packaged application generated a working MDX from a renamed dictionary.")
