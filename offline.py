# Copyright (c) 2026 Yu Junzhan
# SPDX-License-Identifier: MIT
"""Transfer an ESP32 Arduino core between Windows PCs using a trusted folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import threading
import queue


def default_data():
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "Arduino15"


def check_tree(root):
    if not root.is_dir():
        raise ValueError(f"找不到目录 / missing folder: {root}")
    for item in [root, *root.rglob("*")]:
        if item.is_symlink() or item.is_junction():
            raise ValueError(f"不支持链接 / link found: {item}")
        if not (item.is_file() or item.is_dir()):
            raise ValueError(f"不支持的文件 / unsupported entry: {item}")


def versions(root):
    return sorted(p.parent.name for p in root.glob("hardware/esp32/*/platform.txt")
                  if p.with_name("boards.txt").is_file())


def inventory(root):
    check_tree(root)
    if not versions(root) or not (root / "tools").is_dir():
        raise ValueError("缺少 boards.txt、platform.txt 或 tools")
    hashes = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            with path.open("rb") as f:
                hashes[path.relative_to(root).as_posix()] = hashlib.file_digest(f, "sha256").hexdigest()
    return {"format": 1, "os": platform.system(), "machine": platform.machine(),
            "cores": versions(root), "files": hashes}


def transfer(data, folder, install=False):
    data, folder = Path(data).resolve(), Path(folder).resolve()
    local = data / "packages" / "esp32"
    src, dst = (folder / "esp32", local) if install else (local, folder)
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(f"目标已存在，拒绝覆盖 / target exists: {dst}")
    if dst.is_relative_to(src.resolve()):
        raise ValueError("目标不能位于源目录中")
    if install:
        expected = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        if inventory(src) != expected:
            raise ValueError("文件校验失败或系统架构不同")
    else:
        expected = inventory(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as temp:
        stage = Path(temp) / "stage"
        target = stage if install else stage / "esp32"
        shutil.copytree(src, target)
        if inventory(target) != expected:
            raise ValueError("复制后校验失败")
        if not install:
            (stage / "manifest.json").write_text(json.dumps(expected, ensure_ascii=False),
                                                  encoding="utf-8")
        if dst.exists():
            raise FileExistsError(str(dst))
        stage.rename(dst)
    return f"完成 / OK: {dst} ({len(expected['files'])} files)"


def find_cli():
    for base in [Path(os.environ.get("LOCALAPPDATA", "")) / "Programs",
                 Path(os.environ.get("ProgramFiles", "C:/Program Files"))]:
        path = base / "Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe"
        if path.is_file():
            return str(path)
    return shutil.which("arduino-cli")


def run(action, data, folder, fqbn="esp32:esp32:esp32"):
    data = Path(data)
    core = data / "packages/esp32"
    if action == "info":
        return f"Arduino15: {data}\nESP32: {versions(core)}\nCLI: {find_cli()}"
    if action == "test":
        cli = find_cli()
        if not cli:
            raise ValueError("未找到 Arduino CLI，请在 IDE 中手动编译 Blink")
        sketch = Path(__file__).resolve().parent / "Probe"
        env = dict(os.environ, ARDUINO_DIRECTORIES_DATA=str(data.resolve()))
        result = subprocess.run([cli, "compile", "--jobs", "2", "--fqbn", fqbn, str(sketch)],
                                env=env, capture_output=True, text=True, errors="replace")
        output = (result.stdout + result.stderr)[-2500:]
        if result.returncode:
            raise RuntimeError(output or "编译失败")
        return "编译成功 / compiled\n" + output
    if not folder:
        raise ValueError("请填写离线目录路径")
    return transfer(data, folder, install=action == "install")


def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    window = tk.Tk()
    window.title("ESP32 Offline · Yu Junzhan")
    window.geometry("720x470")
    box = ttk.Frame(window, padding=20)
    box.pack(fill="both", expand=True)
    box.columnconfigure(1, weight=1)
    box.rowconfigure(5, weight=1)
    data = tk.StringVar(value=str(default_data()))
    folder = tk.StringVar()
    board = tk.StringVar(value="esp32:esp32:esp32")

    def browse(var):
        path = filedialog.askdirectory()
        if path:
            var.set(path)

    for row, (label, var) in enumerate([("Arduino15", data), ("离线目录", folder), ("开发板 FQBN", board)]):
        ttk.Label(box, text=label).grid(row=row, column=0, sticky="w")
        ttk.Entry(box, textvariable=var).grid(row=row, column=1, sticky="ew", padx=8, pady=5)
        if row < 2:
            ttk.Button(box, text="浏览", command=lambda v=var: browse(v)).grid(row=row, column=2)
    ttk.Label(box, text="导出时填写尚不存在的新目录。导入前关闭 IDE，仅使用自己制作的可信副本。").grid(
        row=3, columnspan=3, sticky="w", pady=10)
    bar = ttk.Frame(box)
    bar.grid(row=4, columnspan=3, sticky="w")
    log = tk.Text(box, wrap="word", height=11, background="#112236", foreground="#e7f6f7", padx=10, pady=10)
    log.grid(row=5, columnspan=3, sticky="nsew", pady=12)
    events = queue.Queue()

    def worker(args):
        try:
            events.put(run(*args))
        except Exception as exc:
            events.put("错误 / Error: " + str(exc))

    def poll():
        try:
            log.insert("end", events.get_nowait() + "\n")
            log.see("end")
            for button in bar.winfo_children():
                button.configure(state="normal")
        except queue.Empty:
            window.after(150, poll)

    def start(action):
        if not data.get().strip():
            return messagebox.showwarning("路径", "请先填写 Arduino15 路径")
        if action == "install" and not messagebox.askyesno("导入", f"确认从可信目录导入到 {data.get()}？"):
            return
        for button in bar.winfo_children():
            button.configure(state="disabled")
        log.insert("end", action + " ...\n")
        args = (action, data.get(), folder.get(), board.get())
        threading.Thread(target=worker, args=(args,)).start()
        poll()

    for label, action in [("检测环境", "info"), ("导出", "export"), ("校验并安装", "install"), ("编译测试", "test")]:
        ttk.Button(bar, text=label, command=lambda a=action: start(a)).pack(side="left", padx=3)
    window.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", nargs="?", choices=["info", "export", "install", "test"])
    parser.add_argument("--data", type=Path, default=default_data())
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--fqbn", default="esp32:esp32:esp32")
    args = parser.parse_args()
    if args.action:
        try:
            print(run(args.action, args.data, args.folder, args.fqbn))
        except Exception as error:
            parser.exit(1, str(error) + "\n")
    else:
        gui()
