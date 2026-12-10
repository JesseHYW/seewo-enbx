"""Native Seewo activity configs and the corresponding editable slide objects."""

from copy import deepcopy
from random import Random
import math
from native import (
    node,
    fields,
    brush,
    png,
    box,
    textbox,
    innertext,
    imagebrush,
    meta,
    textvalue,
)

THEMES = {
    "classify": ("Classify", "D83A68011B685E3CCBE5F75C2644AF81", 8),
    "match": ("TextMatch", "3D753556DB24031CF7042F57183B97E3", 8),
    "gap": ("GapFilling", "FD4598C2F9F670AF9E8768D6213EBD87", 9),
    "competition": ("GroupCompetition", "EBDC59B6045EB21555EFF593885B235A", 8),
}
PALETTE = {
    "Background": ("#F1F5EA", "#D6E5D7"),
    "Container1": ("#175C57", "#175C57"),
    "Container2": ("#214F74", "#214F74"),
    "Container": ("#12605E", "#12605E"),
    "Material": ("#FCEDC9", "#F2CF80"),
    "Material1": ("#186468", "#154D59"),
    "Material2": ("#975330", "#824528"),
}


def qlist(values, lo, hi, what):
    if not isinstance(values, list) or not lo <= len(values) <= hi:
        raise ValueError(f"{what} needs {lo}..{hi} entries")
    return values


def ranged_list(values, lo, hi, what):
    return [textvalue(v) for v in qlist(values, lo, hi, what)]


def unique(values, what):
    if len(set(values)) != len(values):
        raise ValueError("duplicate " + what)


def tile(resources, slot):
    c1, c2 = PALETTE[slot]
    convert = lambda s: tuple(bytes.fromhex(s[1:]))
    a, b = convert(c1), convert(c2)
    data = png(80, 46, lambda x, y: b if slot != "Background" and y >= 43 else a)
    return resources.add("png", data)


def item(parent, aid, slot, title, rect, uri, sz=30, foreground=None):
    container = slot.startswith("Container")
    e = node(parent, "ActivityItem")
    fields(
        e,
        ResourceType="Container" if container else "Material",
        ActivityId=aid if container else "",
        ResourceId=slot,
    )
    if uri:
        imagebrush(e, "Background", uri)
    elif container:
        brush(e, "Background", "#00000000")
    color = foreground or (
        "#FFFFFF" if container or slot in ("Material1", "Material2") else "#173C3C"
    )
    st = {
        "size": sz,
        "color": color,
        "align": "Center",
        "vertical": "Center",
        "bold": True,
    }
    for name in ("Text", "RichText"):
        innertext(e, name, title, st)
    fields(
        e,
        TextVerticalAlignment="Center",
        TextVerticalOffset=0,
        TextHorizontalAlignment="Center",
        TextHorizontalOffset=0,
        StrokeThickness=0,
        RoundRadius=0,
        TextEditorWidth=rect[2] - 12,
    )
    return box(e, rect)


def grid(n, x, y, w, h, cols):
    rows = math.ceil(n / cols)
    dx, dy = w / cols, h / rows
    return [
        [
            round(x + (i % cols) * dx + 7, 2),
            round(y + (i // cols) * dy + 6, 2),
            round(dx - 14, 2),
            round(dy - 12, 2),
        ]
        for i in range(n)
    ]


def card_layout(n, x, y, w, h, cols, max_w, max_h):
    for bx, by, bw, bh in grid(n, x, y, w, h, cols):
        width, height = min(bw, max_w), min(bh, max_h)
        yield [bx + (bw - width) / 2, by + (bh - height) / 2, width, height]


def shuffled(values, seed):
    values = list(values)
    Random(seed).shuffle(values)
    return values


def setting(a, kind, resources, labels):
    key, aid, index = THEMES[kind]
    node(a, "IsPlayAudio", False)
    config = node(a, "Config")
    st = fields(
        node(a, "ActivitySetting"), Id=aid, Index=index, Key=key, Name="基础模板"
    )
    lst = node(st, "Resources")
    uris = {}
    slots = {
        "classify": ["Container1", "Container2", "Material"],
        "match": ["Container", "Material"],
        "gap": ["Container", "Material"],
        "competition": ["Material1", "Material2"],
    }[kind]
    for slot in ["Background"] + slots:
        uri = None if kind == "gap" and slot == "Container" else tile(resources, slot)
        uris[slot] = uri
        entry = node(lst, "Resource")
        node(
            entry,
            "Type",
            "Background"
            if slot == "Background"
            else ("Container" if slot.startswith("Container") else "Material"),
        )
        if slot != "Background":
            node(entry, "Id", slot)
            content = node(entry, "Content")
            node(content, "FontSize", 30)
            brush(
                content,
                "Foreground",
                "#183C38"
                if slot == "Material" or (kind == "gap" and slot == "Container")
                else "#FFFFFF",
            )
            fields(
                content,
                VerticalAlignment="Center",
                VerticalOffset=0,
                HorizontalAlignment="Center",
                HorizontalOffset=0,
            )
            if kind == "match" and slot == "Container":
                node(node(entry, "HotspotInfo"), "RelativeOffset", 42)
        if uri:
            node(entry, "Source", uri)
    if kind == "classify":
        ps = node(node(st, "Layout"), "Placeholders")
        for j, name in enumerate(labels):
            fields(
                node(ps, "ActivityPlaceholder"),
                Rid="Container" + str(j + 1),
                Type="Container",
                Text=name,
            )
    meta(st)
    fields(a, ComponentId="", ComponentName="")
    meta(a)
    return config, uris


def classify(cfg, es, aid, uris, options):
    groups = qlist(options["groups"], 2, 2, "classify groups")
    bag = []
    cs = node(cfg, "Classifies")
    labels = [textvalue(g["name"]) for g in groups]
    unique(labels, "class label")
    for j, g in enumerate(groups):
        slot = "Container" + str(j + 1)
        o = item(es, aid, slot, labels[j], [85 + j * 590, 85, 520, 210], uris[slot], 40)
        c = fields(node(cs, "Classify"), Id=o.findtext("Id"), Name=labels[j])
        ls = node(c, "Items")
        for answer in ranged_list(g["items"], 1, 12, "items per class"):
            bag.append((answer, ls))
    unique([s for s, _ in bag], "class card")
    cards = shuffled(bag, 7)
    layout = grid(len(cards), 60, 365, 1160, 285, min(5, math.ceil(len(cards) / 2)))
    for (title, ls), rect in zip(cards, layout):
        obj = item(es, aid, "Material", title, rect, uris["Material"])
        fields(node(ls, "Item"), Id=obj.findtext("Id"), Name=title)
    node(cfg, "ClassifyActivityMode", "Classical")


def match(cfg, es, aid, uris, options):
    pairs = qlist(options["pairs"], 1, 7, "pairs")
    extra = ranged_list(options.get("distractors", []), 0, 6, "distractors")
    left = []
    right = []
    items = node(cfg, "MatchItems")
    if len(pairs) + len(extra) > 7:
        raise ValueError("match allows at most 7 pairs including distractors")
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("each pair needs two strings")
        a, b = map(textvalue, pair)
        m = fields(node(items, "TextMatchItem"), Text=a, MatchText=b, IsInvalid=False)
        left.append((a, m))
        right.append((b, m))
    for b in extra:
        right.append(
            (b, fields(node(items, "TextMatchItem"), MatchText=b, IsInvalid=True))
        )
    unique([a for a, _ in left], "match prompt")
    unique([a for a, _ in right], "match answer")
    for cards, slot, key, x in [
        (left, "Container", "Id", 820),
        (shuffled(right, 12), "Material", "MatchId", 65),
    ]:
        for (val, m), rect in zip(
            cards, card_layout(len(cards), x, 98, 385, 512, 1, 340, 82)
        ):
            obj = item(es, aid, slot, val, rect, uris[slot], 30)
            node(m, key, obj.findtext("Id"))


def gap(cfg, es, aid, uris, options):
    paragraphs = qlist(options["sentences"], 1, 4, "gap sentences")
    stem = node(cfg, "Stem")
    ps = node(stem, "Paragraphs")
    answers = []
    texts = []
    parts_by_line = []
    for parts in paragraphs:
        qlist(parts, 1, 25, "sentence parts")
        cs = node(node(ps, "Paragraph"), "Contents")
        line = []
        segments = []
        for part in parts:
            if isinstance(part, str):
                if not part:
                    continue
                node(node(cs, "PlainContent"), "Text", part)
                line.append(part)
                segments.append((part, False))
            else:
                val = textvalue(part["answer"])
                ls = node(node(cs, "FillingContent"), "Items")
                a = fields(node(ls, "FillingItem"), Name=val)
                answers.append((val, a))
                line.append(" ")
                segments.append((" ", True))
        texts.append("".join(line))
        parts_by_line.append(segments)
    if not answers:
        raise ValueError("at least one gap is required")
    invalid = node(cfg, "InvalidItems")
    extra = ranged_list(options.get("distractors", []), 0, 6, "distractors")
    allitems = answers + [
        (v, fields(node(invalid, "FillingItem"), Name=v)) for v in extra
    ]
    unique([v for v, _ in allitems], "gap answer or distractor")
    if len(allitems) > 12:
        raise ValueError("at most 12 gap cards")
    q = item(
        es,
        aid,
        "Container",
        "\n".join(texts),
        [115, 82, 1050, 265],
        None,
        38,
        "#193D37",
    )
    node(stem, "Id", q.findtext("Id"))
    for textnode in [q.find("Text/RichText"), q.find("RichText/RichText")]:
        for idx, (line, parts) in enumerate(
            zip(textnode.findall("TextLines/TextLine"), parts_by_line)
        ):
            runs = line.find("TextRuns")
            prototype = deepcopy(runs[0])
            runs.clear()
            for content, isblank in parts:
                run = deepcopy(prototype)
                run.find("Text").text = content
                if isblank:
                    ext = node(run, "ActivityCharSaveInfo")
                    fields(ext, Size="145,48", LogicalCenter="0,43", UnderlineLevel=" ")
                    brush(ext, "Foreground", "#245D52")
                    node(ext, "Thickness", "0,0,0,2")
                runs.append(run)
            if idx < len(parts_by_line) - 1:
                extra_run = deepcopy(prototype)
                extra_run.find("Text").text = "\r\n"
                runs.append(extra_run)
    shuffled_items = shuffled(allitems, 13)
    for (val, row), rect in zip(
        shuffled_items,
        card_layout(len(allitems), 70, 360, 1140, 255, min(5, len(allitems)), 185, 70),
    ):
        obj = item(es, aid, "Material", val, rect, uris["Material"])
        node(row, "Id", obj.findtext("Id"))


def competition(cfg, es, aid, uris, options):
    prompt = textvalue(options["prompt"])
    good = ranged_list(options["correct"], 1, 20, "correct choices")
    bad = ranged_list(options["incorrect"], 1, 10, "incorrect choices")
    unique(good + bad, "competition choice")
    node(cfg, "InteractiveTheme", prompt)
    lst = node(cfg, "Items")
    cards = shuffled([(v, True) for v in good] + [(v, False) for v in bad], 14)
    for i, ((val, correct), rect) in enumerate(
        zip(
            cards,
            grid(len(cards), 45, 150, 1190, 455, min(5, math.ceil(len(cards) / 2))),
        )
    ):
        slot = "Material" + str(1 + i % 2)
        o = item(es, aid, slot, val, rect, uris[slot])
        fields(
            node(lst, "GroupCompetitionItem"),
            Id=o.findtext("Id"),
            Text=val,
            IsCorrect=correct,
        )
    difficulty = options.get("difficulty", "Medium")
    difficulty = {"Easy": "Low", "Hard": "High"}.get(difficulty, difficulty)
    if difficulty not in ("Low", "Medium", "High"):
        raise ValueError("invalid competition difficulty")
    node(cfg, "Difficulty", difficulty)


def activity(slide, es, options, resources):
    kind = options["type"]
    key, aid, _ = THEMES[kind]
    act = fields(node(slide, "Activity"), Id=aid, Key=key)
    labels = [g["name"] for g in options["groups"]] if kind == "classify" else []
    outer, uris = setting(act, kind, resources, labels)
    cfg = node(outer, key + "Config")
    bg = slide.find("Background")
    bg.clear()
    imagebrush(slide, "_bg", uris["Background"])
    tmp = slide.find("_bg")
    bg.append(tmp[0])
    slide.remove(tmp)
    if kind != "competition":
        prompts = {
            "classify": "把词卡拖进相应的类别",
            "match": "将左侧答案拖到相配提示旁的空位",
            "gap": "选词补全句子，再核对答案",
        }
        heading = textbox(
            es,
            "Text",
            textvalue(options.get("prompt", prompts[kind])),
            {"size": 25, "color": "#28594F", "bold": True, "align": "Center"},
        )
        box(heading, [75, 12, 1130, 48])
    {"classify": classify, "match": match, "gap": gap, "competition": competition}[
        kind
    ](cfg, es, aid, uris, options)
    meta(cfg)
