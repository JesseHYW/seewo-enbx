# 希沃白板 5 的保存结构

这些规则来自 5.2.4.11610 的本地课件、安装包内活动配置、授课实测及希沃重新导出的 ENBX，用于维护生成器。

| 部分 | 写入和读取规则 |
|---|---|
| ZIP 容器 | 原样写入 XML 与二进制媒体。样本采用 ZIP_STORED，XML 为带 BOM 的 UTF-8。 |
| Board.xml | SlideWidth、SlideHeight 定义画布。Slides/Item 中的 ID 给出页序，需对应各页的 Slide/Id。 |
| Slides/Slide_n.xml | Elements 按堆叠顺序保存对象。只沿 Group/Elements 递归展开组合，形状路径也有名为 Elements 的子节点。 |
| Reference.xml、Resources/ | 对象保存 id://资源ID。Relationship 保存 Id、Target、Hash。Target 在 XML 内用反斜杠，ZIP 条目用正斜杠。样本的 Hash 是媒体字节的 MD5，资源 ID 单独分配。同一文件可被多个对象复用。 |
| Document.xml | 保存课件名、文档版本与应用版本。新制课件自行生成元数据。 |
| DocumentExtraInfo.xml | 希沃编辑或云来源相关的附加信息，原生新制课件可独立打开。 |
| SaveInfoMetadataFile.xml | 保存序列化类型及回退信息。assets/contracts.json 记录本技能使用的兼容类型。 |
| [Content_Types].xml、thumbnail.png | 前者按扩展名登记，后者为可选的首页预览。 |

## 三处易错的画面字段

- 富文本同时包含 TextLines/TextLine/TextRuns/TextRun 和整段 RichText/Text。每个非末段最后一个 run 应含 CRLF，逻辑换行里的回车需编码成 XML 字符引用。LineProperty 的长度按 UTF-16 代码单元计算。
- 图片 MetaData/PictureSize 的顺序是宽、高，而完整 DisplayRegion/Rectangle 为 `0,0,原图高,原图宽`。非正方形照片能直接检出裁切轴写反的问题。
- 单击揭示的 Animation 属于具体元素，Slide/AnimationOrders/Item 依播放顺序引用动画 ID。复合动画还可能有子动画，不能把它们当作新的独立点击。

## 活动答案与真实对象的连接

| Key | 配置与页面对象的连接 |
|---|---|
| Classify | Classify/Id 对应容器。该类别 Items/Item/Id 对应应投进该容器的材料对象。 |
| TextMatch | 每对 TextMatchItem/Id 对应固定提示，MatchId 对应可拖动答案。IsInvalid=True 的干扰项只有答案端。基本主题的接收区位于固定提示左侧，要给吸附后的词卡留出位置。 |
| GapFilling | Stem/Id 对应显示题干的容器。题干内的 FillingItem/Id 和 InvalidItems 内的 Id 都应找到材料对象。题干富文本使用 ActivityCharSaveInfo 创建真实拖放热区。 |
| GroupCompetition | InteractiveTheme 是开场题目。每个 GroupCompetitionItem 的 Id 对应一张材料卡，IsCorrect 为正误。希沃在授课中安排左右两边的题卡、时间与分数。 |

备课端用 ID 识别题卡。实测在画布把分组竞争正确词 sunny 改成 icy 后另存并重开，活动编辑器的正确项显示 icy，XML 内的 Text 字段仍可保留 sunny。inspect 的 answers 给出配置文字，label_overrides 列出同一 ID 的卡面与配置差异。教师可在「编辑课堂活动」中核对正确项与干扰项。

Activity/Key 指定玩法。Activity/Id 与 ActivitySetting/Id 是主题标识。本技能保留基础主题的标识，用自行绘制并嵌入的图像呈现卡片。生成端只读取技能包和教师指定的文件。

参考课件有 18 页、100 个媒体资源和 116 个独立动画。第 7 页的两类名词、17 张词卡及引用全部对应。另用希沃对原创八页课件执行本地导出，读回四类活动配置及各自的关联对象、图文、表格、音视频和动画顺序。打开不同版本时以目标教室电脑的实际播放结果为准。
