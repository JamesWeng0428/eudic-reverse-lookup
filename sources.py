"""Enumerate local MDX files and read the compression types used by common editions."""
from collections import defaultdict
from hashlib import sha256

import lzokay
from mdict_utils.base import readmdict


class _Lzo:
    @staticmethod
    def decompress(data):
        # readmdict supplies the five-byte python-lzo header around a raw LZO1X block.
        return lzokay.decompress(data[5:], int.from_bytes(data[1:5], "big"))


if readmdict.lzo is None:
    readmdict.lzo = _Lzo
def MDX(filename):
    # Do not pass an arbitrary length field from a damaged file to the MDX reader.
    with open(filename, "rb") as stream:
        raw = stream.read(4)
        stream.seek(0, 2)
        if len(raw) != 4 or not 0 < int.from_bytes(raw, "big") <= stream.tell() - 4:
            raise ValueError("MDX 文件头无效或文件不完整")
    return readmdict.MDX(filename)


def fingerprint(path):
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.digest()


def dictionary_files(root):
    if not root.is_dir():
        raise ValueError("请选择一个可以读取的词库文件夹。")
    paths = sorted(p for p in root.rglob("*") if p.suffix.casefold() == ".mdx" and p.is_file())
    if not paths:
        raise ValueError("文件夹里没有 MDX 词库。可以选择包含词库子文件夹的上级目录。")
    return paths


def distinct_files(paths, report):
    sizes = defaultdict(list)
    for path in paths:
        try:
            sizes[path.stat().st_size].append(path)
        except OSError as exc:
            report(path, f"跳过 · 无法打开文件（{exc.strerror}）")
    for group in sizes.values():
        hashes = {}
        for path in group:
            if len(group) > 1:
                try:
                    digest = fingerprint(path)
                except OSError as exc:
                    report(path, f"跳过 · 无法读取文件（{exc.strerror}）")
                    continue
                if digest in hashes:
                    report(path, f"跳过 · 与 {hashes[digest].name} 文件内容相同")
                    continue
                hashes[digest] = path
            yield path
