# EuDic Reverse Lookup · 欧路中文反查

Which English word would you use for 纸巾? EuDic Reverse Lookup adds a Chinese search entry to EuDic. Search for 纸巾 to see **tissue** for blowing your nose, **napkin** at the dinner table, and **paper towel** for a kitchen spill. Select a word to open its English entry in your installed dictionaries.

The Python builder reads bilingual definitions and marked collocations from local MDX files. It ranks direct matches and related terms separately. A small set of hand-written notes explains everyday distinctions, including quilt, duvet, and comforter. When a phrase has no entry of its own, the link shows which headword it opens. Everything runs locally.

## 下载桌面版 · Download

[打开最新版本下载页](https://github.com/JamesWeng0428/eudic-reverse-lookup/releases/latest)，在 **Assets** 里选择适合自己电脑的文件。应用自带运行环境，全部处理都在本机完成。

| 电脑 | 下载文件 |
| --- | --- |
| Mac，M 系列芯片 | [直接下载 ZIP](https://github.com/JamesWeng0428/eudic-reverse-lookup/releases/latest/download/EuDic-Reverse-Lookup-Mac-Apple-Silicon.zip) |
| Mac，Intel 芯片 | [直接下载 ZIP](https://github.com/JamesWeng0428/eudic-reverse-lookup/releases/latest/download/EuDic-Reverse-Lookup-Mac-Intel.zip) |
| Windows，64 位 Intel / AMD | [直接下载 EXE](https://github.com/JamesWeng0428/eudic-reverse-lookup/releases/latest/download/EuDic-Reverse-Lookup-Windows-x64.exe) |

1. Mac 先解压，再双击 **EuDic Reverse Lookup**。Windows 直接双击下载的应用。
2. 点击 **选择词库文件夹并生成**，选自己的词库目录。子文件夹会一起扫描。支持下表三种双解 MDX 版式，有其中一本即可。改过名的文件会抽查前 512 个词条识别版式。
3. 完成后点 **显示生成的文件**，把 **中文反查.mdx** 导入欧路的 **词库管理**，再把它排到「听力原声例句」前。回到搜索框试试「杯子」。

默认保存位置是「下载」，也可以在窗口中更改。重复生成会另存一份，保留旧文件。查到哪些表达取决于你选的词库，点开英文词条需要在欧路中启用对应的原词库。

Mac 版采用本地签名，尚未经过 Apple 公证。如果首次打开时 macOS 提示无法验证开发者，请先确认文件来自本项目，再参阅 [Apple 的单个应用打开说明](https://support.apple.com/zh-cn/102445)。Windows 版尚无发布者签名，首次运行时也可能出现系统提示。

## Try the demo

With Python 3.10+ and [uv](https://docs.astral.sh/uv/), run this from the repository directory.

```sh
uv run demo.py
```

The demo creates three original example records, reads all three source formats, generates `demo.mdx`, and verifies that 杯子 links to cup, glass, and mug. You can import this small index into EuDic to try the links.

## Build an index for your dictionaries

The full build supports the entry layouts of the following three English–Chinese MDX editions. Place one or more supported editions under a local directory, with a single file per edition. Subdirectories are supported.

| Source layout | Filename pattern |
| --- | --- |
| Collins bilingual | `柯林斯双解.mdx` |
| Longman LDOCE 6 bilingual | `LDOCE6*.mdx` |
| Oxford Advanced Learner’s 9 bilingual | `*第9版*.mdx` |

```sh
uv run build_index.py "$HOME/词典"
uv run test_index.py 中文反查.mdx --sources "$HOME/词典"
```

Import the generated **中文反查.mdx** through EuDic’s dictionary manager and place **中文反查** above the example-sentence sources. Keep your English dictionaries enabled. Search for 被子 or 杯子, then select an English word. To choose an output path, pass `--output path/to/index.mdx` to the builder.

## Coverage and tests

On the developer’s three local editions, the index contained 134,535 Chinese entries. The test suite checked all 246,648 link destinations against the source headwords and passed 106 vocabulary queries. The query set includes everyday objects and reviewed examples. These figures describe that build; other MDX packages may use different HTML or contain different words. Some valid translations may be missing.

The desktop packaging recipe and bundled component notices are in `packaging/`. The MDX reader includes GPL-3.0 code and its source is included with the desktop applications. The MIT license covers the code and original usage notes in this repository. Supply your own dictionaries. Publisher dictionaries and generated indexes containing their text are excluded from the release.
