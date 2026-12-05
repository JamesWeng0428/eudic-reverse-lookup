# EuDic Reverse Lookup · 欧路中文反查

Which English word would you use for 纸巾? EuDic Reverse Lookup adds a Chinese search entry to EuDic. Search for 纸巾 to see **tissue** for blowing your nose, **napkin** at the dinner table, and **paper towel** for a kitchen spill. Select a word to open its English entry in your installed dictionaries.

The macOS and Windows app detects supported bilingual MDX formats in your dictionary folder and builds a file you can import into EuDic. It indexes definitions and marked collocations. It ranks direct matches and related terms separately. A small set of hand-written notes explains everyday distinctions, including quilt, duvet, and comforter. When a phrase has no entry of its own, the link shows which headword it opens. Everything runs locally.

## 下载桌面版 · Download

[打开最新版本下载页](https://github.com/JamesWeng0428/eudic-reverse-lookup/releases/latest)，在 **Assets** 里选择适合自己电脑的文件。应用自带运行环境，全部处理都在本机完成。

| 电脑 | 下载文件 |
| --- | --- |
| Mac，M 系列芯片 | [直接下载 ZIP](https://github.com/JamesWeng0428/eudic-reverse-lookup/releases/latest/download/EuDic-Reverse-Lookup-Mac-Apple-Silicon.zip) |
| Mac，Intel 芯片 | [直接下载 ZIP](https://github.com/JamesWeng0428/eudic-reverse-lookup/releases/latest/download/EuDic-Reverse-Lookup-Mac-Intel.zip) |
| Windows，64 位 Intel / AMD | [直接下载 EXE](https://github.com/JamesWeng0428/eudic-reverse-lookup/releases/latest/download/EuDic-Reverse-Lookup-Windows-x64.exe) |

1. Mac 先解压，再双击 **EuDic Reverse Lookup**。Windows 直接双击下载的应用。
2. 点击 **选择词库文件夹并生成**，选自己的词库目录。子文件夹会一起扫描。程序按词条里的释义结构识别每个 MDX。文件名可以自定，同一本词典的不同版本也可以放在一起。窗口里会列出每个文件是否采用，以及跳过的原因。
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

The builder reads each MDX under the selected folder. It combines supported English–Chinese entries across files and editions, ignores identical copies, and reports files with unreadable data or no recognizable definitions. MDX files with LZO-compressed blocks are supported. MDD files contain resources and are left out of the scan.

| Entry format | What the builder reads |
| --- | --- |
| Oxford bilingual | The ninth-edition definition structure and the OALD10/OALDPE `deft/chn` structure |
| Longman and Collins | LDOCE bilingual definitions, older Longman formatted glosses, and two Collins COBUILD layouts |
| Other English–Chinese MDX | Recognizable definition/translation fields, Chinese text paired with an English definition, or short POS-prefixed glosses such as `n. 茶杯；杯子` |

牛津十版按文件内的结构识别。同名 MDX 可能来自不同制作者。我们用 [OALD10 转换器的公开测试词条](https://github.com/shoujocyber/OALD10-Yomitan-Converter/blob/5f60aed80ede1bf5c09ee49eb341546b1f452b5b/tests/fixtures/synthetic_entries.json) 验证了这一版式。仅有图片、例句、需要口令或使用未知结构的词库可能被跳过。采用某个文件表示其中有可索引释义，覆盖范围以实际解析到的词条为准。

```sh
uv run build_index.py "$HOME/词典"
```

Import the generated **中文反查.mdx** through EuDic’s dictionary manager and place **中文反查** above the example-sentence sources. Keep your English dictionaries enabled. Search for 被子 or 杯子, then select an English word. To choose an output path, pass `--output path/to/index.mdx` to the builder.

## Coverage and tests

Version 1.1 read eight local MDX files and indexed the five containing recognizable English–Chinese definitions. The resulting index contains 154,508 Chinese entries, including all 134,535 from version 1.0. All 106 reference queries passed; all 276,459 links in that build were checked against the accepted dictionaries. Other collections will produce different results.

Run `python -m unittest discover -s tests` in a development environment to exercise mixed layouts with original fixtures. The 106-query benchmark in `test_index.py` is specific to the reference collection. For a smaller collection, try looking up a Chinese definition from one of the files marked **已采用** and opening its English headword.

The desktop packaging recipe and bundled component notices are in `packaging/`. The MDX reader includes GPL-3.0 code and its source is included with the desktop applications. The MIT license covers the code and original usage notes in this repository. Supply your own dictionaries. Publisher dictionaries and generated indexes containing their text are excluded from the release.
