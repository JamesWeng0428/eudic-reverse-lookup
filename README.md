# EuDic Reverse Lookup · 欧路中文反查

Which English word would you use for 纸巾? EuDic Reverse Lookup adds a Chinese search entry to EuDic. Search for 纸巾 to see **tissue** for blowing your nose, **napkin** at the dinner table, and **paper towel** for a kitchen spill. Select a word to open its English entry in your installed dictionaries.

The Python builder reads bilingual definitions and marked collocations from local MDX files. It ranks direct matches and related terms separately. A small set of hand-written notes explains everyday distinctions, including quilt, duvet, and comforter. When a phrase has no entry of its own, the link shows which headword it opens. Everything runs locally.

## Try the demo

With Python 3.10+ and [uv](https://docs.astral.sh/uv/), run this from the repository directory.

```sh
uv run demo.py
```

The demo creates three original example records, reads all three source formats, generates `demo.mdx`, and verifies that 杯子 links to cup, glass, and mug. You can import this small index into EuDic to try the links.

## Build an index for your dictionaries

The full build supports the entry layouts of the following three English–Chinese MDX editions. Place one matching file of each kind under a local directory. Subdirectories are supported.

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

The MIT license covers the code and original usage notes in this repository. Supply your own dictionaries. Publisher dictionaries and generated indexes containing their text are excluded from the release.
