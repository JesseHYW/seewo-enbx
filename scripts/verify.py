"""Read slide order, object trees, and resource/answer references without extraction."""

from collections import Counter
import hashlib
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def text(n, key):
    return (n.findtext(key) or "").strip()


def walk(es):
    if es is None:
        return
    for entry in es:
        yield entry
        if entry.tag == "Group":
            yield from walk(entry.find("Elements"))


def answers(act):
    key = text(act, "Key")
    c = act.find("Config/" + key + "Config")
    if c is None:
        return [], {}, ["missing config " + key]
    links = []
    result = {}
    if key == "Classify":
        result["groups"] = []
        for g in c.findall("Classifies/Classify"):
            links.append((text(g, "Id"), "Container", text(g, "Name")))
            cards = []
            for a in g.findall("Items/Item"):
                val = text(a, "Name")
                links.append((text(a, "Id"), "Material", val))
                cards.append(val)
            result["groups"].append([text(g, "Name"), cards])
    elif key == "TextMatch":
        result["pairs"] = []
        result["distractors"] = []
        for m in c.findall("MatchItems/TextMatchItem"):
            a, b = text(m, "Text"), text(m, "MatchText")
            links.append((text(m, "MatchId"), "Material", b))
            if text(m, "IsInvalid") == "True":
                result["distractors"].append(b)
            else:
                links.append((text(m, "Id"), "Container", a))
                result["pairs"].append([a, b])
    elif key == "GapFilling":
        stem = c.find("Stem")
        links.append((text(c, "Stem/Id"), "Container", ""))
        result["sentences"] = []
        result["distractors"] = []
        if stem is not None:
            for p in stem.findall("Paragraphs/Paragraph"):
                sentence = []
                for part in p.findall("Contents/*"):
                    if part.tag == "PlainContent":
                        sentence.append(part.findtext("Text") or "")
                    elif part.tag == "FillingContent":
                        opts = []
                        for a in part.findall("Items/FillingItem"):
                            val = text(a, "Name")
                            links.append((text(a, "Id"), "Material", val))
                            opts.append(val)
                        sentence.append({"answers": opts})
                result["sentences"].append(sentence)
        for a in c.findall("InvalidItems/FillingItem"):
            v = text(a, "Name")
            links.append((text(a, "Id"), "Material", v))
            result["distractors"].append(v)
    elif key == "GroupCompetition":
        result = {"prompt": text(c, "InteractiveTheme"), "correct": [], "incorrect": []}
        for a in c.findall("Items/GroupCompetitionItem"):
            v = text(a, "Text")
            links.append((text(a, "Id"), "Material", v))
            result["correct" if text(a, "IsCorrect") == "True" else "incorrect"].append(
                v
            )
    return links, result, []


def inspect_file(file):
    result = {
        "title": "",
        "canvas": [],
        "resources": 0,
        "slides": [],
        "errors": [],
        "warnings": [],
    }
    err = result["errors"]
    warn = result["warnings"]
    with ZipFile(file) as z:
        names = z.namelist()
        name_set = set(names)
        roots = {}
        if len(names) != len(name_set):
            err.append("duplicate ZIP member")
        for n in names:
            if (
                n.startswith(("/", "\\"))
                or ".." in PurePosixPath(n.replace("\\", "/")).parts
            ):
                err.append("invalid member " + n)
            if n.endswith(".xml"):
                info = z.getinfo(n)
                if info.file_size > 48 * 1024 * 1024:
                    raise ValueError("oversized XML: " + n)
                data = z.read(n)
                if b"<!DOCTYPE" in data.upper():
                    raise ValueError("unexpected document type: " + n)
                roots[n] = ET.fromstring(data)
        for n in ("Board.xml", "Document.xml", "Reference.xml", "[Content_Types].xml"):
            if n not in roots:
                err.append("missing " + n)
        if err:
            return result
        board = roots["Board.xml"]
        result["title"] = text(roots["Document.xml"], "Name")
        result["canvas"] = [text(board, "SlideWidth"), text(board, "SlideHeight")]
        ref = roots["Reference.xml"]
        ids = set()
        targets = set()
        for r in ref.findall("Relationships/Relationship"):
            rid = text(r, "Id")
            target = text(r, "Target").replace("\\", "/")
            digest = text(r, "Hash")
            if not rid or rid in ids:
                err.append("empty or duplicate resource ID " + rid)
            ids.add(rid)
            targets.add(target)
            if target not in name_set:
                err.append("missing media " + target)
                continue
            if digest:
                md5 = hashlib.md5()
                with z.open(target) as stream:
                    for piece in iter(lambda: stream.read(1024 * 1024), b""):
                        md5.update(piece)
                if md5.hexdigest().lower() != digest.lower():
                    err.append("media hash mismatch " + target)
        result["resources"] = len(ids)
        parts = {}
        for n, s in roots.items():
            if n.startswith("Slides/") and s.tag == "Slide":
                sid = text(s, "Id")
                if sid in parts:
                    err.append("duplicate slide ID " + sid)
                parts[sid] = (n, s)
        order = [(v.text or "").strip() for v in board.findall("Slides/Item")]
        if not order:
            err.append("empty board")
        if len(order) != len(set(order)) or set(order) != set(parts):
            err.append("board order and slide IDs disagree")
        for ix, sid in enumerate(order, 1):
            if sid not in parts:
                continue
            name, s = parts[sid]
            label = f"slide {ix}"
            objects = list(walk(s.find("Elements")))
            lookup = {}
            anim = []
            counts = Counter()
            summaries = []
            for o in objects:
                k = o.tag
                oid = text(o, "Id")
                counts[k] += 1
                if not oid or oid in lookup:
                    err.append(label + " duplicate/missing element ID " + oid)
                if k in ("Picture", "Audio", "Video") and not text(o, "Source"):
                    err.append(label + " missing " + k + " media source")
                lookup[oid] = o
                anim.extend(text(a, "Id") for a in o.findall("Animations/Animation"))
                val = (
                    text(o, "RichText/Text")
                    or text(o, "InlineText/RichText/Text")
                    or text(o, "Text/RichText/Text")
                )
                media = text(o, "Source")
                summary = {
                    "kind": k,
                    "id": oid,
                    "box": [text(o, b) for b in ("X", "Y", "Width", "Height")],
                }
                if val:
                    summary["text"] = val
                if media:
                    summary["source"] = media
                if k == "Table":
                    summary["rows"] = [
                        [
                            text(cell, "Text/RichText/Text")
                            for cell in row.findall("Cells/Cell")
                        ]
                        for row in o.findall("Rows/Row")
                    ]
                summaries.append(summary)
            aorder = [v.text for v in s.findall("AnimationOrders/Item")]
            if len(anim) != len(set(anim)) or Counter(anim) != Counter(aorder):
                err.append(label + " animation order does not match element animations")
            for v in s.iter():
                val = (v.text or "").strip()
                if val.startswith("id://") and val[5:] not in ids:
                    err.append(label + " unresolved " + val)
            act = s.find("Activity")
            key = text(act, "Key") if act is not None else None
            answer = None
            label_overrides = []
            if act is not None:
                if key not in (
                    "Classify",
                    "TextMatch",
                    "GapFilling",
                    "GroupCompetition",
                ):
                    warn.append(
                        label + " activity recognized but not validated: " + str(key)
                    )
                else:
                    links, answer, problems = answers(act)
                    err.extend(label + " " + m for m in problems)
                    if not links:
                        err.append(label + " empty native activity")
                    if text(act, "ActivitySetting/Key") != key:
                        err.append(label + " activity setting key mismatch")
                    if not text(act, "Id") or text(act, "Id") != text(
                        act, "ActivitySetting/Id"
                    ):
                        err.append(label + " activity theme ID mismatch")
                    for refid, kind, title in links:
                        ob = lookup.get(refid)
                        if ob is None:
                            err.append(
                                label
                                + " missing activity object for "
                                + str(title)
                                + " "
                                + refid
                            )
                            continue
                        if text(ob, "ResourceType") != kind:
                            err.append(
                                label + " activity object type mismatch " + refid
                            )
                        visible = (
                            text(ob, "Text/RichText/Text").replace("\r", "").strip()
                        )
                        expected = title.replace("\r", "").strip()
                        if expected and visible and visible != expected:
                            label_overrides.append(
                                {
                                    "object_id": refid,
                                    "role": kind,
                                    "config_text": title,
                                    "card_text": visible,
                                }
                            )
                            warn.append(
                                label
                                + " card label differs from answer config: "
                                + title
                            )
            result["slides"].append(
                {
                    "part": name,
                    "id": sid,
                    "objects": dict(counts),
                    "elements": summaries,
                    "sample_text": next(
                        (o["text"] for o in summaries if "text" in o), ""
                    ),
                    "animation_count": len(anim),
                    "activity": key,
                    "answers": answer,
                    "label_overrides": label_overrides,
                }
            )
        orphans = {
            n for n in names if n.startswith("Resources/") and not n.endswith("/")
        } - targets
        if orphans:
            warn.append(str(len(orphans)) + " media files not listed in Reference.xml")
    return result
