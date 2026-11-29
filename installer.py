"""Windows interface for the SpellRogue translation patch."""
import os
import re
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from patch import apply, main as command_line


def steam_libraries():
    import winreg

    keys = (
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
    )
    for hive, key, value in keys:
        try:
            with winreg.OpenKey(hive, key) as handle:
                path, _ = winreg.QueryValueEx(handle, value)
        except OSError:
            continue
        steam = Path(path)
        yield steam
        try:
            folders = (steam / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            continue
        for library in re.findall(r'"path"\s*"([^"]+)"', folders, flags=re.I):
            yield Path(library.replace("\\\\", "\\"))


def is_game_folder(path):
    return (path / "SpellRogue.exe").is_file() and (path / "SpellRogue_Data").is_dir()


def find_game():
    for library in steam_libraries():
        steamapps = library / "steamapps"
        manifest = steamapps / "appmanifest_1990110.acf"
        try:
            content = manifest.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            content = ""
        match = re.search(r'"installdir"\s*"([^"]+)"', content, flags=re.I)
        game = steamapps / "common" / (match[1] if match else "SpellRogue")
        if is_game_folder(game):
            return game
    return None


def show_installer():
    root = tk.Tk()
    root.title("咒运魔骰 · 简体中文校订补丁")
    root.minsize(580, 0)
    root.columnconfigure(0, weight=1)
    panel = ttk.Frame(root, padding=20)
    panel.grid(sticky="nsew")
    panel.columnconfigure(0, weight=1)

    detected = find_game()
    location = tk.StringVar(value=str(detected) if detected else "")
    status = tk.StringVar(value="已找到 Steam 游戏目录。" if detected else "请选择包含 SpellRogue.exe 的游戏目录。")

    def choose_folder():
        selected = filedialog.askdirectory(
            parent=root, title="选择 SpellRogue 游戏目录", initialdir=location.get() or None,
        )
        if selected:
            location.set(os.path.normpath(selected))

    def run(action):
        raw_path = location.get().strip().strip('"')
        path = Path(raw_path)
        if not raw_path or not is_game_folder(path):
            messagebox.showerror("找不到游戏", "请选择包含 SpellRogue.exe 的游戏目录。", parent=root)
            return
        try:
            result = apply(path, action)
        except PermissionError:
            messagebox.showerror(
                "无法写入游戏目录",
                "请先退出游戏和 Steam 更新。如果目录仍无法写入，可右键以管理员身份运行安装器。",
                parent=root,
            )
        except (OSError, ValueError) as error:
            messagebox.showerror("操作失败", str(error), parent=root)
        else:
            status.set(result)
            messagebox.showinfo("操作完成", result, parent=root)

    ttk.Label(panel, text="Steam Windows 版 1.1.1b8 · 请先退出游戏").grid(columnspan=2, sticky="w")
    ttk.Label(panel, text="游戏目录").grid(row=1, sticky="w", pady=(14, 4))
    ttk.Entry(panel, textvariable=location, width=62).grid(row=2, column=0, sticky="ew")
    ttk.Button(panel, text="浏览…", command=choose_folder).grid(row=2, column=1, padx=(8, 0))
    buttons = ttk.Frame(panel)
    buttons.grid(row=3, columnspan=2, sticky="w", pady=(14, 8))
    install = ttk.Button(buttons, text="安装补丁", command=lambda: run("install"))
    install.pack(side="left")
    ttk.Button(buttons, text="还原原版", command=lambda: run("restore")).pack(side="left", padx=8)
    ttk.Label(panel, textvariable=status, wraplength=520).grid(row=4, columnspan=2, sticky="w")
    install.focus_set()
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        command_line()
    else:
        show_installer()
