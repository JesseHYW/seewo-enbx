"""Small ENBX serialization primitives. Standard library only."""

import hashlib
import math
import re
import struct
import uuid
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET


def node(parent, name, value=None):
    element = ET.SubElement(parent, name) if parent is not None else ET.Element(name)
    if value is not None:
        element.text = (
            ("True" if value else "False") if isinstance(value, bool) else str(value)
        )
    return element


def fields(parent, **values):
    for name, value in values.items():
        node(parent, name, value)
    return parent


def uid():
    return uuid.uuid4().hex


def rgb(value):
    v = str(value).lstrip("#")
    if not re.fullmatch(r"(?:[\da-fA-F]{6}|[\da-fA-F]{8})", v):
        raise ValueError("invalid color " + str(value))
    return "#" + ("FF" if len(v) == 6 else "") + v.upper()


def brush(parent, name, color):
    node(node(parent, name), "ColorBrush", rgb(color))


def xml(root):
    ET.indent(root, space="  ")
    return b"\xef\xbb\xbf" + ET.tostring(root, encoding="utf-8").replace(
        b"\r", b"&#xD;"
    ).replace(b"\n", b"\r\n")


def num(value, label="number", positive=False):
    if (
        isinstance(value, bool)
        or not isinstance(value, (float, int))
        or not math.isfinite(value)
        or (positive and value <= 0)
    ):
        raise ValueError("invalid " + label + ": " + str(value))
    return value


def textvalue(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", value)
    ):
        raise ValueError("expected non-empty XML text")
    return value


def meta(parent, importance=None):
    m = fields(node(parent, "SaveInfoMetadata"), SupportsFallback=True)
    if importance:
        node(m, "ImportanceLevel", importance)


def box(element, frame, identity=None, rotation=0):
    if len(frame) != 4:
        raise ValueError("box needs [x,y,width,height]")
    x, y, w, h = frame
    fields(
        element,
        Id=identity or uid(),
        X=num(x),
        Y=num(y),
        Width=num(w, "width", True),
        Height=num(h, "height", True),
        Rotation=num(rotation),
        IsLocked=False,
        CanClone=False,
        HasMask=False,
        RotateOrigin="0.5,0.5",
    )
    meta(element, "Important")
    return element


def rich(
    parent,
    value,
    size=30,
    color="#203B3A",
    bold=False,
    align="Left",
    font="Microsoft YaHei",
    vertical="Center",
):
    if align not in ("Left", "Center", "Right") or vertical not in (
        "Top",
        "Center",
        "Bottom",
    ):
        raise ValueError("invalid alignment")
    if not isinstance(value, str):
        raise ValueError("expected text string")
    if value and value.strip():
        textvalue(value)
    size = num(size, "font size", True)
    r = fields(
        node(parent, "RichText"),
        SizeToContent="Manual",
        ArrangingType="Horizontal",
        VerticalTextAlignment=vertical,
    )
    lines = node(r, "TextLines")
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = value.split("\n")
    for idx, string in enumerate(paragraphs):
        line = fields(
            node(lines, "TextLine"),
            LineSpacing=1,
            FixedLineSpacing="NaN",
            TextAlignment=align,
        )
        for kind, content in [
            ("TextRuns", string + ("\r\n" if idx < len(paragraphs) - 1 else "")),
            ("DefaultRunProperty", ""),
        ]:
            run = fields(
                node(node(line, kind), "TextRun"),
                Text=content,
                FontSize=size,
                FontVariants="Normal",
                FontStyle="Normal",
                FontWeight="Bold" if bold else "Normal",
            )
            node(node(run, "FontFamily"), "Source", font)
            brush(run, "Background", "#00FFFFFF")
            brush(run, "Foreground", color)
            node(run, "Opacity", 1)
        fields(line, MarginLeft=0, Indent=0)
        node(node(line, "TextMarkerStyle"), "FontSize", 0)
        fields(line, SpaceBefore=0, SpaceAfter=0)
        fields(
            node(node(line, "Lines"), "LineProperty"),
            StartOffset=0,
            Length=len(string.encode("utf-16-le")) // 2,
        )
        fields(
            line,
            Direction="LeftToRight",
            IndentLevel=0,
            TextMarker="None",
            IndentType="FirstLine",
        )
    node(r, "Text", value.replace("\n", "\r\n"))
    return r


def textbox(parent, name, value, style):
    t = node(parent, name)
    rich(t, value, **style)
    fields(t, BorderThickness=0, BorderType="None")
    return t


def style(options):
    return {
        key: options[key]
        for key in ("size", "color", "bold", "align", "font", "vertical")
        if key in options
    }


def innertext(parent, name, value, styledata):
    t = textbox(parent, name, value, styledata)
    fields(
        t,
        X=0,
        Y=0,
        Width=0,
        Height=0,
        Rotation=0,
        IsLocked=False,
        CanClone=False,
        HasMask=False,
    )
    meta(t, "Important")
    return t


def imagebrush(parent, name, uri):
    b = node(node(parent, name), "ImageBrush")
    fields(
        b,
        Source=uri,
        Stretch="Fill",
        TileMode="None",
        Opacity=1,
        ViewboxUnits="RelativeToBoundingBox",
        ViewportUnits="RelativeToBoundingBox",
        Viewbox="0,0,1,1",
        Viewport="0,0,1,1",
        RelativeMatrixTransform="1,0,0,1,0,0",
    )
    return b


def png(w, h, pixel):
    def chunk(typ, data):
        return (
            struct.pack(">I", len(data))
            + typ
            + data
            + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        )

    scan = b"".join(
        b"\0" + b"".join(bytes(pixel(x, y)) for x in range(w)) for y in range(h)
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(scan, 9))
        + chunk(b"IEND", b"")
    )


def image_size(data, ext):
    if ext == "png" and data.startswith(b"\x89PNG\r\n\x1a\n"):
        return struct.unpack(">II", data[16:24])
    if ext == "gif" and data.startswith((b"GIF87a", b"GIF89a")):
        return struct.unpack("<HH", data[6:10])
    if ext in ("jpg", "jpeg") and data[:2] == b"\xff\xd8":
        pos = 2
        while pos + 4 <= len(data):
            if data[pos] != 255:
                pos += 1
                continue
            code = data[pos + 1]
            pos += 2
            if code == 255:
                pos -= 1
                continue
            if code in (0xD8, 0xD9, 1) or 0xD0 <= code <= 0xD7:
                continue
            length = int.from_bytes(data[pos : pos + 2], "big")
            if length < 2:
                break
            if code in (
                0xC0,
                0xC1,
                0xC2,
                0xC3,
                0xC5,
                0xC6,
                0xC7,
                0xC9,
                0xCA,
                0xCB,
                0xCD,
                0xCE,
                0xCF,
            ):
                h, w = struct.unpack(">HH", data[pos + 3 : pos + 7])
                return w, h
            pos += length
    raise ValueError("invalid or unsupported picture: " + ext)


class Resources:
    def __init__(self, base):
        self.base = Path(base)
        self.entries = {}
        self.dedup = {}

    def add(self, ext, data):
        key = (ext, hashlib.sha256(data).digest())
        if key not in self.dedup:
            rid = uid()
            self.dedup[key] = rid
            self.entries[rid] = (ext, data)
        return "id://" + self.dedup[key]

    def file(self, where, allowed):
        p = self.base / where
        ext = p.suffix[1:].lower()
        if ext not in allowed:
            raise ValueError("unsupported media type: " + str(where))
        data = p.read_bytes()
        if not data:
            raise ValueError("empty media: " + str(p))
        return self.add(ext, data), ext, data, p.name
