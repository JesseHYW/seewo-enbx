---
name: seewo-enbx
description: 直接生成希沃白板 5 可编辑、可授课的 ENBX 课件，支持图文、音视频、表格、点击揭示和四类原生课堂活动。用于教师按教学要求新制课件，或查看、校验已有 ENBX 的页面和资源结构。
---

# 制作希沃白板课件

把教师的年级、学科、目标、已有教学材料和课堂操作要求编排成页面。直接使用本技能的 Python 工具，交付可打开的 `.enbx` 文件。运行需要 Python 3.9 或更高版本，构建、检查和校验均使用标准库。

## 制作

1. 读 [课程描述格式](references/authoring.md)。[校园气象站](examples/weather.json) 是可运行的完整例子，自带图片、听力和短片。有来源材料时保留题目和正确答案。缺少指定录音或图片时说明具体缺件，避免声称已嵌入。
2. 写 UTF-8 JSON。每页给出学习任务，对需要继续备课的内容使用文字、图形、组合或原生表格。把媒体文件放在相对课程 JSON 的位置。设置各答案出现的点击顺序。需要判题时写活动配置，并核对每个正解与干扰项。
3. 在技能目录运行以下命令。若从其他位置运行，把脚本路径换成该技能的实际绝对路径。课程 JSON 与媒体文件可以保存在任意工作目录。

~~~sh
python scripts/enbx.py build lesson.json lesson.enbx
python scripts/enbx.py validate lesson.enbx
~~~

4. 用希沃白板打开成品。备课视图检查文字换行、图片裁切和表格，授课视图操作点击揭示、播放媒体、拖放和判分。交付时如实区分文件校验与软件实测。直接提供课件链接，并指出教师在哪几页可以操作互动。

## 分析与故障定位

~~~sh
python scripts/enbx.py inspect example.enbx
python scripts/enbx.py inspect example.enbx --json
python scripts/enbx.py validate example.enbx --json
~~~

JSON 检查结果按实际页序列出对象类型、位置、文字、表格、媒体 ID、动画数量及四类活动的答案。遇到原生格式兼容问题时查阅 [结构与核验记录](references/format.md)。

在其他教师的 Codex 中使用时，把 ZIP 中完整的 `seewo-enbx` 文件夹解压到个人 skills 目录，保留 `SKILL.md`、脚本和资源的相对位置。在新会话中通过 `$seewo-enbx` 调用。支持读取技能目录并执行 Python 的其他 agent 也可使用同一套文件。
