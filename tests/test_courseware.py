"""Portable regression tests; all mutations are in memory."""

import io
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from enbx import write_package
from verify import inspect_file


def archive(slides):
    data = io.BytesIO()
    write_package({"title": "课堂测试", "slides": slides}, ROOT / "examples", data)
    return data


def change_xml(source, name, change):
    output = io.BytesIO()
    with ZipFile(source) as src, ZipFile(output, "w") as dest:
        for entry in src.infolist():
            raw = src.read(entry.filename)
            if entry.filename == name:
                tree = ET.fromstring(raw)
                change(tree)
                raw = ET.tostring(tree, encoding="utf-8")
            dest.writestr(entry.filename, raw)
    return output


class WhiteboardTests(unittest.TestCase):
    def test_multiline_image_and_click(self):
        deck = archive(
            [
                {
                    "elements": [
                        {
                            "type": "text",
                            "text": "First\n第二段",
                            "click": 1,
                            "box": [0, 0, 320, 100],
                        },
                        {
                            "type": "picture",
                            "src": "media/station.png",
                            "box": [10, 135, 310, 240],
                        },
                    ]
                }
            ]
        )
        src = "Slides/Slide_0.xml"
        self.assertEqual(inspect_file(deck)["errors"], [])
        with ZipFile(deck) as z:
            root = ET.fromstring(z.read(src))
            self.assertEqual(root.findtext(".//TextRuns/TextRun/Text"), "First\r\n")
            self.assertEqual(root.findtext(".//DisplayRegion/Rectangle"), "0,0,480,620")
        wrong = change_xml(
            deck,
            src,
            lambda x: setattr(x.find("AnimationOrders/Item"), "text", "absent"),
        )
        self.assertTrue(
            any("animation order" in e for e in inspect_file(wrong)["errors"])
        )
        wrong = change_xml(
            deck,
            "Reference.xml",
            lambda x: setattr(x.find(".//Hash"), "text", "0" * 32),
        )
        self.assertTrue(
            any("hash mismatch" in e for e in inspect_file(wrong)["errors"])
        )

    def test_four_native_games(self):
        games = [
            {
                "type": "classify",
                "groups": [
                    {"name": "A", "items": ["a"]},
                    {"name": "B", "items": ["b"]},
                ],
            },
            {"type": "match", "pairs": [["a", "b"]], "distractors": ["c"]},
            {
                "type": "gap",
                "sentences": [["A ", {"answer": "B"}, "."]],
                "distractors": ["C"],
            },
            {
                "type": "competition",
                "prompt": "Choose A",
                "correct": ["A"],
                "incorrect": ["B"],
                "difficulty": "Hard",
            },
        ]
        deck = archive([{"activity": a} for a in games])
        r = inspect_file(deck)
        self.assertFalse(r["errors"])
        self.assertEqual(
            [p["activity"] for p in r["slides"]],
            ["Classify", "TextMatch", "GapFilling", "GroupCompetition"],
        )
        self.assertEqual(r["slides"][2]["answers"]["distractors"], ["C"])
        with ZipFile(deck) as z:
            self.assertEqual(
                ET.fromstring(z.read("Slides/Slide_3.xml")).findtext(".//Difficulty"),
                "High",
            )
            self.assertIsNotNone(
                ET.fromstring(z.read("Slides/Slide_2.xml")).find(
                    ".//ActivityCharSaveInfo"
                )
            )
        damaged = change_xml(
            deck,
            "Slides/Slide_1.xml",
            lambda x: setattr(x.find(".//TextMatchItem/MatchId"), "text", "missing"),
        )
        self.assertTrue(
            any("missing activity object" in v for v in inspect_file(damaged)["errors"])
        )

    def test_missing_input_points_to_page(self):
        with self.assertRaisesRegex(ValueError, r"slide 2.*element 1"):
            archive(
                [
                    {},
                    {
                        "elements": [
                            {
                                "type": "audio",
                                "src": "missing.mp3",
                                "box": [0, 0, 90, 40],
                            }
                        ]
                    },
                ]
            )

    def test_label_discrepancy_is_visible(self):
        deck = archive(
            [
                {
                    "activity": {
                        "type": "competition",
                        "prompt": "Choose A",
                        "correct": ["A"],
                        "incorrect": ["B"],
                    }
                }
            ]
        )

        def edit(root):
            txt = root.find(".//GroupCompetitionItem[IsCorrect='True']/Text")
            txt.text = "C"

        rep = inspect_file(change_xml(deck, "Slides/Slide_0.xml", edit))
        over = rep["slides"][0]["label_overrides"][0]
        self.assertEqual((over["config_text"], over["card_text"]), ("C", "A"))


if __name__ == "__main__":
    unittest.main()
