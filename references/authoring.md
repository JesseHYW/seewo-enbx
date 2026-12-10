# 课程 JSON

顶层必填 `title` 和 `slides`。画布默认 `[1280,720]`，普通页可设置其他 `size`。活动页使用 1280 × 720。可选 `thumbnail` 为首页预览 PNG 的相对路径。媒体与缩略图均在构建时嵌入。

每页可设置 `background`、`elements`、`activity`。元素按数组顺序绘制，后面的对象在上面。`box` 为画布单位的 `[x,y,宽,高]`，`rotation` 为角度。颜色用 `#RRGGBB` 或 `#AARRGGBB`。

| type | 必填内容 | 可选设置 |
|---|---|---|
| text | text、box | size、color、font、bold、align、vertical。水平可选 Left、Center、Right，垂直可选 Top、Center、Bottom。多行用换行字符。 |
| shape | box | shape 可选 rect、ellipse。可设 fill、stroke、thickness。 |
| picture | box、src | PNG、JPEG、GIF。使用原图宽高比安排 box。 |
| group | box、children | 子对象坐标相对组合左上角。 |
| table | box、rows | rows 为矩形二维数组。weights 为各列的相对宽度。可设 size、header、fill、color、stroke。 |
| audio、video | box、src | MP3 / WAV 音频、MP4 视频。volume 为 0–1。 |

可在元素上设置正整数 `click`，同页每个顺序值只用一次。授课时从小到大点击淡入。需要答案在揭示前不可见时，把完整答案放在带 `click` 的独立元素中。

## 四类活动

每页使用一个 `activity`。四段配置均可直接作为页面的 `activity` 值。分类、配对、填空可选 `prompt` 修改页顶指令。

~~~json
{"type":"classify","groups":[{"name":"哺乳动物","items":["鲸","蝙蝠"]},{"name":"鸟类","items":["企鹅","燕子"]}]}
~~~

分类有两个类别，学生将词卡拖进类别。每类支持 1–12 张卡，卡面文字保持简短。

~~~json
{"type":"match","pairs":[["strong wind","a kite"],["bright sun","a hat"]],"distractors":["a notebook"]}
~~~

每对依次为固定提示和可拖动的答案，干扰项只出现在可拖动一列。配对数和干扰项合计至多 7。授课时将答案拖进提示旁的接收区。

~~~json
{"type":"gap","sentences":[["At eight, it was ",{"answer":"windy"},"."],["At noon, it was ",{"answer":"sunny"},"."]],"distractors":["snowy"]}
~~~

每个内层数组是一段题干，字符串保留必要空格，每个 `answer` 表示一个可接收词卡的空。可编排 1–4 段，答案和干扰项合计至多 12 张。首版每空使用一个答案，各词卡文字需能区分。

~~~json
{"type":"competition","prompt":"Tap weather words.","correct":["rainy","windy"],"incorrect":["jacket"],"difficulty":"Medium"}
~~~

两队各点自己半屏中的正确词条。正项 1–20 个，错项 1–10 个。难度可选 Easy、Medium、Hard。速度、倒计时和计分由希沃授课端控制。

## 复现内置演示

~~~sh
python scripts/enbx.py build examples/weather.json weather.enbx
python scripts/enbx.py inspect weather.enbx
python scripts/enbx.py validate weather.enbx
~~~

按需输出到新文件名。若需要显式替换原输出，可给 `build` 加 `--force`。构建完成并通过校验之后才会发布目标文件。
