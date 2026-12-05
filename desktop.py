"""Double-click desktop generator for EuDic Reverse Lookup."""
import argparse
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from build_index import TITLE, generate


def export_index(source, destination, progress, report=None):
    # Work on the destination volume. Publish only a complete MDX; even two
    # simultaneous runs must never overwrite a dictionary or each other's file.
    with TemporaryDirectory(prefix=".eudic-", dir=destination) as directory:
        pending = Path(directory) / "index.tmp"
        count = generate(source, pending, progress, report)
        progress("正在保存…")
        counter = 1
        while True:
            name = TITLE if counter == 1 else f"{TITLE} ({counter})"
            output = destination / (name + ".mdx")
            try:
                output.touch(exist_ok=False)
            except FileExistsError:
                counter += 1
                continue
            try:
                os.replace(pending, output)
            except OSError:
                output.unlink(missing_ok=True)
                raise
            return output, count


def reveal(path):
    if sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(path)])
    elif sys.platform == "win32":
        subprocess.Popen(["explorer.exe", "/select,", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path.parent)])


class GeneratorWindow:
    def __init__(self, root):
        self.root = root
        root.title("欧路中文反查")
        root.minsize(510, 240)
        panel = ttk.Frame(root, padding=24)
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(0, weight=1)
        ttk.Label(panel, text="生成中文反查词库", font="TkHeadingFont").grid(sticky="w")
        ttk.Label(panel, text="选择含英汉 MDX 的文件夹。应用会扫描子文件夹，在下方列出采用和跳过的词库。", wraplength=455).grid(sticky="w", pady=(6, 14))
        downloads = Path.home() / "Downloads"
        self.destination = downloads if downloads.is_dir() else Path.home()
        self.location = tk.StringVar(value=f"保存到　{self.destination}")
        self.status = tk.StringVar(value="")
        settings = ttk.Frame(panel)
        settings.grid(sticky="ew")
        settings.columnconfigure(0, weight=1)
        ttk.Label(settings, textvariable=self.location, wraplength=340).grid(row=0, column=0, sticky="w")
        self.change = ttk.Button(settings, text="更改位置…", command=self.choose_destination)
        self.change.grid(row=0, column=1)
        self.bar = ttk.Progressbar(panel, mode="indeterminate")
        self.bar.grid(sticky="ew", pady=(16, 8))
        ttk.Label(panel, textvariable=self.status, wraplength=455).grid(sticky="w")
        self.results = ScrolledText(panel, width=54, height=5, wrap="word", state="disabled", font="TkDefaultFont")
        self.results.grid(sticky="ew", pady=(8, 0))
        actions = ttk.Frame(panel)
        actions.grid(sticky="e", pady=(14, 0))
        self.show = ttk.Button(actions, text="显示生成的文件", command=self.show_output)
        self.show.pack(side="left", padx=(0, 8))
        self.show.state(["disabled"])
        self.choose = ttk.Button(actions, text="选择词库文件夹并生成…", command=self.choose_source)
        self.choose.pack(side="left")
        self.choose.focus_set()
        self.output = None
        self.busy = False
        self.closing = Event()
        self.events = Queue()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def choose_destination(self):
        directory = filedialog.askdirectory(parent=self.root, title="将生成的 MDX 保存到", initialdir=self.destination, mustexist=True)
        if directory:
            self.destination = Path(directory)
            self.location.set(f"保存到　{directory}")

    def choose_source(self):
        directory = filedialog.askdirectory(parent=self.root, title="选择含双解 MDX 词库的文件夹", mustexist=True)
        if not directory:
            return
        self.results.configure(state="normal")
        self.results.delete("1.0", "end")
        self.results.configure(state="disabled")
        self.busy = True
        self.output = None
        for button in (self.change, self.choose, self.show):
            button.state(["disabled"])
        self.status.set("正在识别词库…")
        self.bar.start(12)
        Thread(target=self.work, args=(Path(directory), self.destination), daemon=True).start()
        self.root.after(90, self.poll)

    def work(self, source, destination):
        def progress(message):
            if self.closing.is_set():
                raise InterruptedError("已取消")
            self.events.put(("progress", message))
        try:
            result = export_index(source, destination, progress, lambda line: self.events.put(("report", line)))
        except PermissionError:
            self.events.put(("error", "无法读取词库或写入保存位置。请检查文件权限，或点击「更改位置」。"))
        except Exception as exc:
            self.events.put(("error", str(exc) or "无法读取这个 MDX，请检查文件是否完整、版本是否受支持。"))
        else:
            self.events.put(("done", result))

    def poll(self):
        while True:
            try:
                kind, value = self.events.get_nowait()
            except Empty:
                break
            if kind == "report":
                self.results.configure(state="normal")
                self.results.insert("end", value + "\n")
                self.results.see("end")
                self.results.configure(state="disabled")
                continue
            if kind == "progress":
                if not self.closing.is_set():
                    self.status.set(value)
                continue
            self.busy = False
            self.bar.stop()
            if self.closing.is_set():
                self.root.destroy()
                return
            for button in (self.change, self.choose):
                button.state(["!disabled"])
            if kind == "error":
                self.status.set(value)
            else:
                self.output, count = value
                self.show.state(["!disabled"])
                self.status.set(f"已生成 {self.output.name}，共 {count:,} 个中文入口。请在欧路的「词库管理」中导入这个文件。")
        if self.busy:
            self.root.after(90, self.poll)

    def show_output(self):
        try:
            reveal(self.output)
        except OSError:
            self.status.set(f"已保存到 {self.output}")

    def close(self):
        if not self.busy:
            self.root.destroy()
        elif not self.closing.is_set() and messagebox.askyesno("退出生成器", "取消本次生成并退出？", parent=self.root):
            self.closing.set()
            self.status.set("正在结束当前步骤…")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", type=Path, help="Build without opening the folder picker")
    parser.add_argument("--destination", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if args.build:
        export_index(args.build, args.destination, print)
    else:
        root = tk.Tk()
        GeneratorWindow(root)
        root.mainloop()
