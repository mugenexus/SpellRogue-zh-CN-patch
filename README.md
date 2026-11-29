# 《咒运魔骰》（SpellRogue）简体中文校订补丁

适用于 Steam Windows 版 **1.1.1b8**，共校订及补译 261 条文本。涵盖法术、魔药、状态、成就、教程、剧情和菜单。

- 明确伤害目标、骰子点数、命中及重复次数、额外效果的触发条件。
- 用每层或每点的规则说明中毒、格挡和暴怒等效果，图鉴缺少当前数值时也能读懂。
- 修正多重喷流、盛怒天空、剧毒迷雾、阿卡西之水等牌面。

## 安装

1. 从 [GitHub 发行版](https://github.com/mugenexus/SpellRogue-zh-CN-patch/releases/latest) 下载文件名含 `Setup` 的 Windows 安装器。
2. 退出游戏并双击安装器。安装器会自动查找 Steam 游戏目录，也可以点「浏览」手动选择包含 `SpellRogue.exe` 的文件夹。
3. 点击「安装补丁」，完成后启动游戏并使用简体中文。要还原时，退出游戏，再打开同一个安装器点击「还原原版」。

安装器自带运行环境，无需另装 Python。

## 命令行安装

准备 Python 3.11 或更新版本，从发行版下载补丁 ZIP 并解压。退出游戏，在补丁目录打开 PowerShell，将下方路径替换成自己电脑上包含 `SpellRogue.exe` 的目录。

```powershell
python -m pip install -r requirements.txt
python patch.py install "D:\SteamLibrary\steamapps\common\SpellRogue"
```

重新启动游戏并使用简体中文。想在法术图标旁同时显示效果名称，可以在游戏的「设置 → 界面」启用「显示关键词名称」。

安装程序会验证原始资源的 SHA-256、备份原文件，并同步更新游戏目录里的资源校验值。若提示版本不匹配，请核对游戏版本和现有补丁。安装需要同一版本的原版资源。

## 命令行还原

退出游戏，在补丁目录执行：

```powershell
python patch.py restore "D:\SteamLibrary\steamapps\common\SpellRogue"
```

请保留游戏目录内安装时生成的 `.spellrogue-zh-cn.original` 文件。Steam 更新或验证文件完整性可能覆盖补丁。游戏升级后，请使用适配新版本的补丁。

这是非官方校订。安装器和补丁都使用你本机的游戏资源。
