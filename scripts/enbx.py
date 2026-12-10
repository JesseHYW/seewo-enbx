"""Author and inspect original EasiNote 5 courseware."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZipFile, ZIP_STORED
from activities import activity
import hashlib
import struct
import uuid
from xml.etree import ElementTree as ET
from native import Resources, node, fields, brush, num, textvalue, xml, image_size
from objects import element
from verify import inspect_file


def write_package(spec, directory, stream):
    title = textvalue(spec["title"])
    size = spec.get("size", [1280, 720])
    w, h = size
    num(w, "canvas width", True)
    num(h, "canvas height", True)
    pages = spec["slides"]
    if not isinstance(pages, list) or not pages:
        raise ValueError("at least one slide is required")
    if not all(isinstance(pg, dict) for pg in pages):
        raise ValueError("each slide must be an object")
    resources = Resources(directory)
    board = fields(node(None, "Board"), SlideWidth=w, SlideHeight=h)
    page_ids = node(board, "Slides")
    node(node(board, "ThemeForBoard"), "ThemeId", -1)
    slides = []
    for i, page in enumerate(pages, 1):
        try:
            sid = str(uuid.uuid4())
            node(page_ids, "Item", sid)
            s = fields(
                node(None, "Slide"),
                Id=sid,
                Width=w,
                Height=h,
                KeepIndependentSize=False,
            )
            brush(s, "Background", page.get("background", "#FFFFFF"))
            es = node(s, "Elements")
            orders = {}
            for idx, item in enumerate(page.get("elements", []), 1):
                if not isinstance(item, dict):
                    raise ValueError(f"element {idx} must be an object")
                try:
                    element(es, item, resources, orders)
                except (KeyError, ValueError, OSError, TypeError, struct.error) as exc:
                    raise ValueError(
                        f"element {idx} ({item.get('type')}) — {exc}"
                    ) from exc
            node(s, "Duration", 5000000)
            if "activity" in page:
                if [w, h] != [1280, 720]:
                    raise ValueError("native activity layouts use 1280 × 720")
                activity(s, es, page["activity"], resources)
            if orders:
                a = node(s, "AnimationOrders")
                for _, v in sorted(orders.items()):
                    node(a, "Item", v)
            node(node(s, "ThemeForSlide"), "ThemeId", -1)
            slides.append(s)
        except (KeyError, ValueError, OSError, TypeError) as exc:
            raise ValueError(f"slide {i} — {exc}") from exc
    now = datetime.now(timezone.utc).strftime("%m/%d/%Y %H:%M:%S")
    doc = fields(
        node(None, "Document"),
        Name=title,
        Creator="",
        LastModifiedBy="",
        CreatedDateTime=now,
        ModifiedDateTime=now,
        CreatedDocumentVersion="1.0",
        DocumentVersion="1.0",
        CreatedAppVersion="5.2.4.11610",
        AppVersion="5.2.4.11610",
    )
    ref = node(None, "Reference")
    rels = node(ref, "Relationships")
    extensions = {"xml"}
    with ZipFile(stream, "w", ZIP_STORED, allowZip64=True) as z:
        z.writestr("Board.xml", xml(board))
        for i, s in enumerate(slides):
            z.writestr(f"Slides/Slide_{i}.xml", xml(s))
        z.writestr("Document.xml", xml(doc))
        for rid, (ext, data) in resources.entries.items():
            name = f"Resources/{rid}.{ext}"
            z.writestr(name, data)
            fields(
                node(rels, "Relationship"),
                Id=rid,
                Target=name.replace("/", "\\"),
                Hash=hashlib.md5(data).hexdigest(),
            )
            extensions.add(ext)
        z.writestr("Reference.xml", xml(ref))
        if spec.get("thumbnail"):
            thumb = (Path(directory) / spec["thumbnail"]).read_bytes()
            image_size(thumb, "png")
            z.writestr("thumbnail.png", thumb)
            extensions.add("png")
        meta_root = node(None, "SaveInfoMetadataFile")
        contracts = node(meta_root, "MetadataContract")
        manifest = json.loads(
            (
                Path(__file__).resolve().parents[1] / "assets" / "contracts.json"
            ).read_text(encoding="utf-8")
        )
        for name, kind, fb in manifest:
            fields(
                node(contracts, "MetadataContract"),
                SaveInfoName=name,
                SaveInfoFriendlyName="",
                SaveInfoType=kind,
                FallbackSaveInfo=fb,
            )
        z.writestr("SaveInfoMetadataFile.xml", xml(meta_root))
        ct = ET.Element(
            "Types",
            {"xmlns": "http://schemas.openxmlformats.org/package/2006/content-types"},
        )
        for ext in sorted(extensions):
            ET.SubElement(ct, "Default", Extension=ext, ContentType="")
        z.writestr("[Content_Types].xml", xml(ct))


def build(spec_path, dest, force=False):
    spec_path = Path(spec_path).resolve()
    dest = Path(dest).resolve()
    if dest.suffix.lower() != ".enbx":
        raise ValueError("output must end in .enbx")
    if dest.exists() and not force:
        raise ValueError("output exists, choose a new name or explicitly use --force")
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    dest.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=dest.parent, suffix=".partial", delete=False) as stream:
        temp = Path(stream.name)
    try:
        write_package(spec, spec_path.parent, temp)
        check = inspect_file(temp)
        if check["errors"]:
            raise ValueError("; ".join(check["errors"][:8]))
        if force:
            os.replace(temp, dest)
        elif os.name == "nt":
            os.rename(temp, dest)
        else:
            os.link(temp, dest)
    finally:
        if temp.exists():
            temp.unlink()
    return check


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("spec", type=Path)
    b.add_argument("destination", type=Path)
    b.add_argument("--force", action="store_true")
    for name in ("inspect", "validate"):
        ap = sub.add_parser(name)
        ap.add_argument("file", type=Path)
        ap.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        if args.cmd == "build":
            result = build(args.spec, args.destination, args.force)
            print(
                f"Built {args.destination} ({len(result['slides'])} slides, {result['resources']} resources)"
            )
            return 0
        result = inspect_file(args.file)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(
                f"{result['title']} | {len(result['slides'])} slides | {result['resources']} resources"
            )
            if args.cmd == "inspect":
                for i, s in enumerate(result["slides"], 1):
                    print(
                        f"{i:02}  {s['part']}  {s['objects']}  {s['animation_count']} animations  {s['activity'] or ''}  {s['sample_text'][:70]}"
                    )
            for severity in ("warnings", "errors"):
                for message in result[severity]:
                    print(f"{severity}: {message}")
            if args.cmd == "validate" and not result["errors"]:
                print("OK — package references and supported objects validated")
        return 1 if result["errors"] else 0
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        BadZipFile,
        ET.ParseError,
        struct.error,
    ) as exc:
        print("ENBX: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
