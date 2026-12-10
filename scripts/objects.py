"""Ordinary editable slide elements."""

from native import (
    node,
    fields,
    brush,
    innertext,
    textbox,
    box,
    num,
    textvalue,
    style,
    image_size,
    uid,
)


def table(parent, item, frame):
    values = item["rows"]
    if (
        not values
        or not isinstance(values[0], list)
        or not values[0]
        or any(not isinstance(r, list) or len(r) != len(values[0]) for r in values)
    ):
        raise ValueError("table rows must form a non-empty rectangle")
    rows, cols = len(values), len(values[0])
    t = node(parent, "Table")
    skin = node(t, "Skin")
    node(skin, "TableSkin", "Gray")
    head = item.get("header", "#D1E9DE")
    paper = item.get("fill", "#FFFFFF")
    stroke = item.get("stroke", "#A6BFB4")
    ink = item.get("color", "#173E34")
    size = item.get("size", 26)
    brush(skin, "HeaderFill", head)
    skins = node(skin, "RowSkins")
    for _ in range(2):
        brush(node(skins, "RowSkinDetail"), "Fill", paper)
    node(skin, "StrokeThickness", 1)
    brush(skin, "Stroke", stroke)
    brush(skin, "HeaderForeground", ink)
    node(skin, "HeaderFontSize", size)
    widths = item.get("weights", [1] * cols)
    if len(widths) != cols:
        raise ValueError("table weights must match column count")
    for v in widths:
        num(v, "column weight", True)
    ws = node(t, "ColumnWidths")
    for v in widths:
        node(ws, "Item", frame[2] * v / sum(widths))
    outer = node(t, "Rows")
    for i, values_row in enumerate(values):
        r = node(outer, "Row")
        node(r, "Height", frame[3] / rows)
        cells = node(r, "Cells")
        for value in values_row:
            cell = node(cells, "Cell")
            innertext(
                cell,
                "Text",
                str(value),
                {"size": size, "color": ink, "bold": i == 0, "align": "Center"},
            )
            fields(
                cell,
                HMerged=False,
                VMerged=False,
                RowSpan=1,
                ColumnSpan=1,
                IsErasable=False,
            )
            edges = node(cell, "TableCellBoundsOutlineExtension")
            for side in ("Left", "Top", "Right", "Bottom"):
                e = node(edges, side + "Outline")
                node(e, "Thickness", 1)
                brush(e, "Foreground", stroke)
    fields(t, CellHPadding=8, CellVPadding=3)
    return t


def shape(parent, item, w, h):
    t = node(parent, "Shape")
    k = item.get("shape", "rect")
    names = {"rect": "Rectangle", "ellipse": "Circle"}
    if k not in names:
        raise ValueError("shape must be rect or ellipse")
    node(node(node(t, "Geometry"), "PresetGeometry"), "GeometryType", names[k])
    outline = (
        f"M0,0 L{w},0 {w},{h} 0,{h} Z"
        if k == "rect"
        else f"M0,{h / 2} A{w / 2},{h / 2} 0 1 0 {w},{h / 2} A{w / 2},{h / 2} 0 1 0 0,{h / 2} Z"
    )
    node(t, "Path", outline)
    brush(t, "Background", item.get("fill", "#D2E7DD"))
    brush(t, "Foreground", item.get("stroke", "#00000000"))
    fields(
        t,
        Thickness=item.get("thickness", 0),
        LineType="Normal",
        Opacity=1,
        TextWidth=w,
        TextMargin="0,0,0,0",
        TextContainerMargin="0,0,0,0",
        IsTextLocationCustomize=False,
    )
    node(node(t, "PenSetting"), "IsArrowDash", True)
    return t


def element(parent, item, resources, animations):
    k = item["type"]
    frame = item["box"]
    if not isinstance(frame, list) or len(frame) != 4:
        raise ValueError(k + " needs box [x,y,w,h]")
    x, y, w, h = frame
    if k == "text":
        t = textbox(parent, "Text", textvalue(item["text"]), style(item))
    elif k == "shape":
        t = shape(parent, item, w, h)
    elif k == "group":
        if not item.get("children"):
            raise ValueError("group needs children")
        t = node(parent, "Group")
        children = node(t, "Elements")
        for sub in item["children"]:
            element(children, sub, resources, animations)
    elif k == "table":
        t = table(parent, item, frame)
    elif k == "picture":
        uri, ext, data, name = resources.file(
            item["src"], ("png", "jpg", "jpeg", "gif")
        )
        iw, ih = image_size(data, ext)
        t = fields(node(parent, "Picture"), Source=uri, PictureName=name, Alpha=1)
        node(node(t, "DisplayRegion"), "Rectangle", f"0,0,{ih},{iw}")
        fields(node(t, "Style"), StyleType="None", PicturePresetStyle="None")
        fields(node(t, "MetaData"), PictureSize=f"{iw},{ih}", FileSize=len(data))
    elif k in ("audio", "video"):
        uri, ext, data, name = resources.file(
            item["src"], ("mp3", "wav") if k == "audio" else ("mp4",)
        )
        t = node(parent, k.title())
        if k == "audio":
            node(t, "IsHidden", False)
        else:
            fields(t, NaturalVideoRotation=0, NaturalVideoRotationAdapted=False)
        vol = num(item.get("volume", 0.8), "volume")
        if not 0 <= vol <= 1:
            raise ValueError("volume outside 0..1")
        fields(t, MediaName=name, Source=uri, ClipStart=0, Volume=vol)
        node(t, "PlayPoints")
    else:
        raise ValueError("unknown element type " + str(k))
    box(t, frame, rotation=item.get("rotation", 0))
    if k in ("audio", "video"):
        fields(
            node(t, "ElementBehavior"),
            IsLoopPlay=False,
            IsAutoPlay=False,
            IsCrossSlidePlay=False,
            StopPlayPageNumber=0,
        )
    if "click" in item:
        order = item["click"]
        if type(order) is not int or order < 1 or order in animations:
            raise ValueError("click needs a unique positive order per slide")
        a = node(node(t, "Animations"), "Animation")
        id_ = uid()
        fields(
            a,
            Type="FadeIn",
            Id=id_,
            Number=order,
            Category="Appearance",
            Trigger="Click",
            TriggerSource="",
            Duration=3500000,
            Delay=0,
            AccelerationRatio=0,
            DecelerationRatio=0,
            RepeatBehavior=1,
        )
        animations[order] = id_
    return t
