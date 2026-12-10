# seewo-enbx · 希沃白板 5 课件制作

把课程 JSON 生成为可编辑的 `.enbx` 课件，支持图文、音视频、原生表格、单击揭示，以及分类、配对、选词填空和分组竞争四类课堂活动。构建和校验只需要 Python 3.9 或更高版本的标准库。

## 作为 Codex 技能安装

下载本仓库 ZIP，解压后将包含 `SKILL.md` 的文件夹命名为 `seewo-enbx`，放入个人 skills 目录。Windows 下的安装位置为 `~/.codex/skills/seewo-enbx/`。

打开新的 Codex 会话，输入 `$seewo-enbx` 并说明年级、教学目标和希望学生完成的操作。

## 试做「校园气象站」

在仓库根目录运行以下命令。示例自带图片、听力和短片。

```sh
python scripts/enbx.py build examples/weather.json weather.enbx
python scripts/enbx.py validate weather.enbx
python scripts/enbx.py inspect weather.enbx
```

用希沃白板 5 打开 `weather.enbx`，进入授课模式体验点击揭示、媒体播放和课堂活动。制作自己的课件时，可从 [示例 JSON](examples/weather.json) 开始，按[课程描述格式](references/authoring.md)替换内容与媒体。

[技能使用说明](SKILL.md) · [文件结构与兼容性核验记录](references/format.md)
