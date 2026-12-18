import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from amazon_template_rules import (
    LISTING_TEXT_LIMITS, REQUIRED_LISTING_FIELDS, TemplateWorkbook, brand_title_copy, check_plan,
)
from build_local_listing import build


def listing_field(attribute, label):
    return {
        "field_key": f"{attribute}[marketplace_id=ATVPDKIKX0DER]#1.value",
        "label": label,
        "filled_by": "assistant",
        "required_by_workflow": attribute in REQUIRED_LISTING_FIELDS,
        "max_characters": LISTING_TEXT_LIMITS.get(attribute),
        "max_bytes": 249 if attribute == "generic_keyword" else None,
        "options": [],
        "validation_types": [],
        "definition_match": "exact",
        "definition": {"requirement": "Optional"},
    }


class BrandListingCopyTest(unittest.TestCase):
    def setUp(self):
        self.bullets = ["AG8", "AH8", "AI8", "AJ8", "AK8"]
        self.rules = {
            "product_row": 8,
            "note_row": 9,
            "fields": {
                "H8": listing_field("title_differentiation", "Item Highlight"),
                "AF8": listing_field("product_description", "Product Description"),
                **{address: listing_field("bullet_point", "Bullet Point") for address in self.bullets},
                "AL8": listing_field("generic_keyword", "Generic Keyword"),
                "DC8": listing_field("operating_system", "Operating System"),
            },
        }
        self.values = {address: "• Display: See the display specifications." for address in self.bullets}
        self.values["AL8"] = "work computer"

    def test_save_highlight_description_breaks_and_bold_seller_os_bullet(self):
        self.values.update({
            "H8": "USB-C connectivity and Win11",
            "AF8": (
                "<strong>Product name</strong><br/><br/>\r\n"
                "<strong>Display</strong><br/>Screen details.<br/><br/>"
                "<strong>Win11</strong><br/>Includes Windows 11."
            ),
            "AG8": "• windows 11 pro: Includes Windows 11.",
        })
        expected_description = (
            "Product name</br></br>Display</br>Screen details.</br></br>"
            "Windows 11 Pro</br>Includes Windows 11 Pro."
        )
        with tempfile.NamedTemporaryFile(suffix=".xlsm", delete=False) as source:
            template = Path(source.name)
            self.addCleanup(template.unlink, missing_ok=True)
            with ZipFile(source, "w") as workbook:
                workbook.writestr("xl/workbook.xml", (
                    '<workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<sheets><sheet name="Template" r:id="rId1"/></sheets></workbook>'
                ))
                workbook.writestr("xl/_rels/workbook.xml.rels", (
                    '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>'
                ))
                workbook.writestr("xl/worksheets/sheet1.xml", (
                    '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<sheetData><row r="8"/></sheetData></worksheet>'
                ))
        output = template.with_name(f"{template.stem}-listing.xlsm")
        self.addCleanup(output.unlink, missing_ok=True)
        self.addCleanup(output.with_suffix(".qa.json").unlink, missing_ok=True)
        with patch("build_local_listing.inspect_template", return_value=self.rules):
            report = build(template, {"values": self.values}, output)
        self.assertEqual(report["status"], "checked_rules_pass")
        self.assertEqual(report["normalized_copy"], {
            "H8": "USB-C connectivity and Windows 11 Pro",
            "AF8": expected_description,
            "AG8": "• Windows 11 Pro: Includes Windows 11 Pro.",
        })
        with ZipFile(output) as workbook:
            saved = TemplateWorkbook(workbook)
            cells = dict(saved.rows("Template"))[8]
            self.assertEqual(cells["H"], "USB-C connectivity and Windows 11 Pro")
            self.assertEqual(cells["AF"], expected_description)
            self.assertEqual(cells["AG"], "• Windows 11 Pro: Includes Windows 11 Pro.")
            self.assertEqual(cells["DC"], "Windows 11 Pro")
            runs = saved.sheet("Template").findall(".//{*}c[@r='AG8']/{*}is/{*}r")
            self.assertIsNotNone(runs[0].find("./{*}rPr/{*}b"))
            self.assertIsNone(runs[1].find("./{*}rPr/{*}b"))
        self.assertEqual(self.values["H8"], "USB-C connectivity and Win11")
        self.assertIn("<strong>", self.values["AF8"])
        self.assertIn("windows 11 pro", self.values["AG8"])

    def test_confirmed_five_piece_set_checks_both_copy_mentions(self):
        phrase = "a set of five accessories"
        offer = {
            "id": "five-piece-accessory-set",
            "status": "verified",
            "source": "Confirmed offer for this model",
        }
        description = "Display\nScreen details.\n\nAccessories\nIncludes "
        bullet = "• Included accessories: Comes with "
        values = {
            **self.values,
            "AF8": f"{description}{phrase}.",
            "AH8": f"{bullet}{phrase}.",
        }
        report = check_plan(self.rules, {"values": values, "giftSet": offer})
        self.assertEqual(report["status"], "checked_rules_pass")

        for changes, section in (
            ({"AF8": f"{description}extras."}, "Product Description"),
            ({"AF8": f"{description}{phrase}. Also includes {phrase}."}, "Product Description"),
            ({"AH8": f"{bullet}extras."}, "Bullet Points"),
            ({"AH8": f"{bullet}{phrase}. Also includes {phrase}."}, "Bullet Points"),
            ({"AK8": f"{bullet}{phrase}."}, "Bullet Points"),
        ):
            with self.subTest(changes=changes):
                report = check_plan(self.rules, {"values": {**values, **changes}, "giftSet": offer})
                self.assertEqual(report["status"], "errors_found")
                self.assertEqual(len(report["errors"]), 1)
                self.assertTrue(report["errors"][0].startswith(section))

        for unconfirmed_offer in ({**offer, "status": "pending"}, {**offer, "id": "another-set"}):
            with self.subTest(offer=unconfirmed_offer):
                report = check_plan(self.rules, {"values": self.values, "giftSet": unconfirmed_offer})
                self.assertEqual(report["status"], "checked_rules_pass")

    def test_normalize_plain_line_breaks_and_preserve_canonical_copy(self):
        self.values["AF8"] = "Display\r\nScreen details.\r\n\r\nWindows 11 Pro\nReady to use."
        expected = "Display</br>Screen details.</br></br>Windows 11 Pro</br>Ready to use."
        report = check_plan(self.rules, {"values": self.values})
        self.assertEqual(report["status"], "checked_rules_pass")
        self.assertEqual(report["normalized_copy"], {"AF8": expected})
        self.values["AF8"] = expected
        self.assertEqual(check_plan(self.rules, {"values": self.values})["normalized_copy"], {})

    def test_review_legacy_plain_layout(self):
        self.values["AF8"] = "One paragraph.\n\nAnother paragraph."
        report = check_plan(self.rules, {"values": self.values})
        self.assertEqual(report["status"], "review_required")
        self.assertEqual(report["normalized_copy"]["AF8"], "One paragraph.</br></br>Another paragraph.")
        self.assertTrue(any("short heading" in note for note in report["review"]))

    def test_item_highlight_length_checks_normalized_copy(self):
        windows = " Windows 11"
        self.values["H8"] = "x" * (LISTING_TEXT_LIMITS["title_differentiation"] - len(windows)) + windows
        report = check_plan(self.rules, {"values": self.values})
        self.assertEqual(report["status"], "errors_found")
        self.assertTrue(any(error.startswith("H8 (Item Highlight)") and "125-character limit" in error for error in report["errors"]))

    def test_review_prefilled_item_highlight_before_reusing_it(self):
        self.rules["prefilled_highlights"] = {"H8": "USB-C and Windows 11 Home"}
        report = check_plan(self.rules, {"values": self.values})
        self.assertEqual(report["status"], "errors_found")
        self.assertTrue(any(error.startswith("H8 (Item Highlight)") and "Windows 11 Pro" in error for error in report["errors"]))
        corrected = check_plan(self.rules, {"values": {**self.values, "H8": "USB-C and Windows 11 Pro"}})
        self.assertEqual(corrected["status"], "checked_rules_pass")

    def test_other_editions_flagged_in_customer_copy(self):
        for address, value in (
            ("H8", "USB-C and Windows 11 Home"),
            ("AF8", "System\nThe factory OS was Windows 11 Home."),
            ("AG8", "• System: Ships with Windows 11 Pro Education."),
        ):
            with self.subTest(address=address):
                report = check_plan(self.rules, {"values": {**self.values, address: value}})
                self.assertEqual(report["status"], "errors_found")
                self.assertTrue(any(error.startswith(address) and "Windows 11 Pro" in error for error in report["errors"]))
        report = check_plan(
            self.rules,
            {"values": {**self.values, "DC8": "Windows 11 Pro"}, "candidates": {"DC8": "Factory records show Windows 11 Home."}},
        )
        self.assertIn("Windows 11 Home", report["notes_below"]["DC9"])
        self.assertFalse(report["errors"])

    def test_verified_laptop_title_replaces_old_copy_and_adds_seller_software(self):
        self.rules["fields"]["G8"] = listing_field("item_name", "Item Name")
        self.values.update({
            "G8": "Old title",
            "H8": "Old highlight",
            "AF8": "Display\n14-inch OLED panel.\n\nWindows 11 Pro\nIncludes Windows 11 Pro.",
        })
        product = {
            "brand": "ASUS",
            "model": "Zenbook A14",
            "computer_type": "classic-laptop",
            "audience": "business",
            "cpu": "Snapdragon X Plus X1P-42-100",
            "compact_cpu": "X Plus X1P-42-100",
            "memory_capacity": "16GB",
            "memory_type": "LPDDR5X",
            "fixed_memory": True,
            "ssd": "512GB SSD",
            "display": '14" WUXGA OLED',
            "display_details": "1920 x 1200 at 60Hz",
            "features": ["Copilot+ PC", "Dual USB4"],
            "color": "Zabriskie Beige",
        }
        report = check_plan(self.rules, {"values": self.values, "brand_title": product})
        self.assertFalse(report["errors"])
        self.assertEqual(report["defaults_applied"]["G8"], report["brand_title"]["item_name"])
        self.assertEqual(report["defaults_applied"]["H8"], report["brand_title"]["item_highlight"])
        self.assertTrue(report["defaults_applied"]["G8"].startswith("ASUS Zenbook A14"))
        self.assertTrue(report["defaults_applied"]["G8"].endswith(", Zabriskie Beige"))
        self.assertIn('14" WUXGA OLED', report["defaults_applied"]["H8"])
        self.assertIn("16GB LPDDR5X", report["defaults_applied"]["G8"])
        for key in ("full_title", "item_highlight"):
            self.assertIn("Windows 11 Pro, Microsoft 365", report["brand_title"][key])
        self.assertLessEqual(report["brand_title"]["item_name_characters"], 75)
        self.assertLessEqual(report["brand_title"]["item_highlight_characters"], 125)
        self.assertIn("Includes Microsoft 365.", report["normalized_copy"]["AF8"])
        self.assertEqual(self.values["G8"], "Old title")

    def test_highlight_reserves_color_space_before_optional_features(self):
        product = {
            "brand": "ASUS",
            "model": "Zenbook A14",
            "computer_type": "classic-laptop",
            "cpu": "Snapdragon X Plus X1P-42-100",
            "compact_cpu": "X1P-42-100",
            "memory_capacity": "16GB",
            "memory_type": "LPDDR5X",
            "fixed_memory": True,
            "ssd": "512GB SSD",
            "display": '14" WUXGA OLED',
            "display_details": "1920 x 1200 at 60Hz",
            "features": ["Dual USB4", "2.4 lb Ceraluminum chassis"],
            "color": "Zabriskie Beige",
        }
        copy = brand_title_copy(product, "Windows 11 Pro")
        self.assertTrue(copy["full_title"].endswith("Zabriskie Beige"))
        self.assertTrue(copy["item_highlight"].endswith("Zabriskie Beige, Windows 11 Pro, Microsoft 365"))
        self.assertIn("Dual USB4", copy["item_highlight"])
        self.assertLessEqual(copy["item_highlight_characters"], LISTING_TEXT_LIMITS["title_differentiation"])

    def test_exact_75_character_item_name_retains_full_verified_color(self):
        self.rules["fields"]["G8"] = listing_field("item_name", "Item Name")
        product = {
            "brand": "ASUS",
            "model": "Zenbook A14 UX3407QA-X1P512",
            "computer_type": "classic-laptop",
            "cpu": "Snapdragon X Plus X1P-42-100",
            "compact_cpu": "X1P-42-100",
            "memory_capacity": "16GB",
            "memory_type": "LPDDR5X",
            "fixed_memory": True,
            "ssd": "512GB SSD",
            "color": "Zabriskie Beige",
        }
        report = check_plan(self.rules, {"values": self.values, "brand_title": product})
        self.assertEqual(report["status"], "checked_rules_pass")
        title = report["defaults_applied"]["G8"]
        self.assertEqual(len(title), 75)
        self.assertEqual(title, "ASUS Zenbook A14 UX3407QA-X1P512 X1P-42-100 16GB/512GB SSD, Zabriskie Beige")

        with self.assertRaisesRegex(ValueError, r"brand_title\.color"):
            brand_title_copy({**product, "color": " "}, "Windows 11 Pro")
        with self.assertRaisesRegex(ValueError, "75 characters"):
            brand_title_copy({**product, "color": "Zabriskie Beige X"}, "Windows 11 Pro")

        manual = check_plan(self.rules, {"values": {**self.values, "G8": title}})
        self.assertEqual(manual["status"], "review_required")
        self.assertTrue(any("manufacturer color name" in note for note in manual["review"]))
        too_long = check_plan(self.rules, {"values": {**self.values, "G8": title + " X"}})
        self.assertEqual(too_long["status"], "errors_found")
        self.assertTrue(any("75-character limit" in error for error in too_long["errors"]))

    def test_color_can_shorten_core_ultra_without_dropping_cpu_model(self):
        product = {
            "brand": "ASUS",
            "model": "Zenbook S14 UX5406AA",
            "computer_type": "classic-laptop",
            "cpu": "Intel Core Ultra 9 386H",
            "compact_cpu": "Core Ultra 9 386H",
            "memory_capacity": "32GB",
            "memory_type": "LPDDR5X",
            "fixed_memory": True,
            "ssd": "1TB SSD",
            "color": "Scandinavian White",
        }
        title = brand_title_copy(product, "Windows 11 Pro")
        self.assertIn("Ultra 9 386H", title["item_name"])
        self.assertTrue(title["item_name"].endswith(", Scandinavian White"))
        self.assertLessEqual(title["item_name_characters"], 75)

    def test_tower_bundle_uses_installed_ssd_and_slot_memory(self):
        product = {
            "brand": "Dell",
            "model": "Dell Pro Max Tower",
            "computer_type": "tower-desktop",
            "cpu": "Core Ultra 7 265",
            "memory_capacity": "32GB",
            "memory_type": "DDR5",
            "ssd": "4TB SSD",
            "storage_bundle": "5TB Storage (4TB SSD + 1TB Dock)",
            "display": '27" FHD',
            "features": ["RTX 5070"],
            "color": "Black",
        }
        title = brand_title_copy(product, "Windows 11 Pro")
        self.assertTrue(title["full_title"].startswith("Dell Pro Max Tower Desktop,"))
        self.assertIn("32GB DDR5 RAM", title["full_title"])
        self.assertNotIn("FHD", title["full_title"])
        self.assertNotIn("FHD", title["item_name"])
        self.assertIn("4TB SSD", title["item_name"])
        self.assertIn("5TB Storage (4TB SSD + 1TB Dock)", title["item_highlight"])


if __name__ == "__main__":
    unittest.main()
