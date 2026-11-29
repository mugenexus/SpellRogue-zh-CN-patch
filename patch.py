"""Install or restore the SpellRogue Simplified Chinese translation patch."""
import argparse
import hashlib
import json
import os
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

import UnityPy


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def game_running():
    if os.name != "nt":
        return False
    output = subprocess.check_output(
        ["tasklist", "/FI", "IMAGENAME eq SpellRogue.exe", "/FO", "CSV", "/NH"],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return b'"spellrogue.exe"' in output.lower()


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
        temporary = Path(stream.name)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def bundle_crc(environment):
    bundle, = environment.files.values()
    serialized, = bundle.files.values()
    return struct.pack("<I", zlib.crc32(serialized.reader.bytes))


def build_patch(original_bundle, original_catalog, changes):
    env = UnityPy.load(original_bundle)
    old_crc = bundle_crc(env)
    remaining_tables = set(changes)
    expected = {}
    for obj in env.objects:
        table = obj.read_typetree()
        name = table["m_Name"]
        if name in changes:
            remaining_tables.remove(name)
            translations = {int(key): value for key, value in changes[name].items()}
            for row in table["m_TableData"]:
                key = row["m_Id"]
                if key in translations:
                    row["m_Localized"] = translations.pop(key)
            for key, value in translations.items():
                table["m_TableData"].append({
                    "m_Id": key, "m_Localized": value, "m_Metadata": {"m_Items": []},
                })
            obj.save_typetree(table)
        expected[obj.path_id] = table
    if remaining_tables or original_catalog.count(old_crc) != 1:
        raise ValueError("找不到预期的语言表或资源校验值。")

    bundle, = env.files.values()
    patched = bundle.save(packer="lz4")
    verified = UnityPy.load(patched)
    if {obj.path_id: obj.read_typetree() for obj in verified.objects} != expected:
        raise ValueError("重新读取资源包时校验失败。")
    return patched, original_catalog.replace(old_crc, bundle_crc(verified))


def replace_pair(paths, previous, target):
    if any(path.read_bytes() != data for path, data in zip(paths, previous)):
        raise ValueError("游戏文件已发生变化，请退出 Steam 更新后重试。")
    atomic_write(paths[0], target[0])
    try:
        atomic_write(paths[1], target[1])
    except OSError:
        atomic_write(paths[0], previous[0])
        raise


def apply(game_dir, action):
    if game_running():
        raise ValueError("请先退出 SpellRogue。")

    config = json.loads(Path(__file__).with_name("translations.json").read_text(encoding="utf-8"))
    aa = game_dir / "SpellRogue_Data" / "StreamingAssets" / "aa"
    paths = (aa / "StandaloneWindows64" / config["bundle"], aa / "catalog.bin")
    backups = tuple(p.with_name(p.name + ".spellrogue-zh-cn.original") for p in paths)
    hashes = (config["source"]["bundle"], config["source"]["catalog"])
    current = tuple(p.read_bytes() for p in paths)
    # Early local builds used the shorter suffix for stock resource backups.
    legacy = tuple(p.with_suffix(p.suffix + ".original") for p in paths)
    available = tuple(backup if backup.exists() else older for backup, older in zip(backups, legacy))
    originals = []
    for data, expected, backup, saved in zip(current, hashes, backups, available):
        if backup.exists() or (sha256(data) != expected and saved.exists()):
            data = saved.read_bytes()
        originals.append(data)
    original = tuple(originals)
    if tuple(map(sha256, original)) != hashes:
        raise ValueError(f"只支持原版 {config['version']} 的简体中文资源。"
                         "如果已装其他补丁，请先恢复原版。")

    patched = build_patch(*original, config["changes"])
    if current not in (original, patched):
        raise ValueError("现有文件含有其他改动或来自不同版本。请先恢复原版。")
    target = patched if action == "install" else original
    if current == target:
        return "已安装此补丁。" if action == "install" else "游戏已是原版。"

    if action == "install":
        for backup, data in zip(backups, original):
            if not backup.exists():
                with backup.open("xb") as stream:
                    stream.write(data)
        if tuple(p.read_bytes() for p in backups) != original:
            raise ValueError("备份校验失败。")
    elif not all(p.exists() for p in available):
        raise ValueError("找不到安装时创建的完整备份。")

    replace_pair(paths, current, target)
    return "简体中文校订已安装。" if action == "install" else "已还原原版文件。"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "restore"])
    parser.add_argument("game_dir", type=Path, help="游戏安装目录，包含 SpellRogue_Data")
    args = parser.parse_args()
    try:
        print(apply(args.game_dir, args.action))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
