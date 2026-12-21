import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from amazon_template_rules import (
    LISTING_TEXT_LIMITS, REQUIRED_LISTING_FIELDS, TemplateWorkbook, brand_title_copy,
    check_plan, preview_brand_title,
)
from build_local_listing import build


GIFT_SUFFIX = "w/ JTD 5-Piece Accessory Bundle"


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
                "G8": listing_field("item_name", "Item Name"),
                "H8": listing_field("title_differentiation", "Item Highlight"),
                "AF8": listing_field("product_description", "Product Description"),
                **{address: listing_field("bullet_point", "Bullet Point") for address in self.bullets},
                "AL8": listing_field("generic_keyword", "Generic Keyword"),
                "DC8": listing_field("operating_system", "Operating System"),
            },
        }
        self.values = {address: "• Display: See the display specifications." for address in self.bullets}
        self.values["AL8"] = "work computer"

    def save_listing(self, plan):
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
            return build(template, plan, output), output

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
        report, output = self.save_listing({"values": self.values})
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

    def gift_plan(self):
        return {
            "values": {
                **self.values, "G8": "Old title",
                "AF8": "Laptop\n\nAccessories\nIncludes a set of five accessories.",
                "AH8": "• Included accessories: Comes with a set of five accessories.",
            },
            "giftSet": {"id": "five-piece-accessory-set", "status": "verified", "source": "Test offer"},
            "brand_title": {
                "brand": "ASUS", "model": "Zenbook S14", "computer_type": "classic-laptop",
                "cpu": "Intel Core Ultra 9 386H", "memory_capacity": "32GB", "memory_type": "LPDDR5X",
                "fixed_memory": True, "ssd": "1TB SSD", "display": '14" 3K OLED 120Hz Touchscreen',
                "color": "Scandinavian White",
            },
        }

    def test_gift_titles_match_preview_and_saved_workbook(self):
        for variant, ssd, in_title in (
            ("jtd", "1TB SSD", "1TB SSD"), ("jtd-stylus", "512GB SSD", "512GB"), (None, "2TB SSD", "2TB SSD"),
        ):
            with self.subTest(variant=variant, ssd=ssd):
                plan = self.gift_plan()
                if variant:
                    plan["giftSet"]["variant"] = variant
                plan["brand_title"].update(ssd=ssd, features=[GIFT_SUFFIX, "Dual Thunderbolt 4"])
                expected = f"ASUS Zenbook S14 Ultra 9 386H, 32GB/{in_title} {GIFT_SUFFIX}"
                report, output = self.save_listing(plan)
                self.assertEqual(report["status"], "checked_rules_pass")
                copy = report["brand_title"]
                self.assertEqual(copy, preview_brand_title(plan))
                self.assertEqual(copy["item_name"], expected)
                self.assertEqual(copy["item_name_characters"], 73 if ssd == "512GB SSD" else 75)
                self.assertTrue(copy["full_title"].endswith("Scandinavian White " + GIFT_SUFFIX))
                self.assertEqual(copy["full_title"].count(GIFT_SUFFIX), 1)
                self.assertNotIn(GIFT_SUFFIX, copy["item_highlight"])
                self.assertIn("Scandinavian White, Windows 11 Pro, Microsoft 365", copy["item_highlight"])
                self.assertLessEqual(len(copy["item_highlight"]), 125)
                if ssd != in_title:
                    self.assertIn(ssd, copy["item_highlight"])
                with ZipFile(output) as package:
                    saved = dict(TemplateWorkbook(package).rows("Template"))[8]
                self.assertEqual(saved["G"], expected)
                self.assertEqual(saved["H"], copy["item_highlight"])
                self.assertEqual(plan["values"]["G8"], "Old title")

    def test_pending_absent_and_other_offers_keep_standard_title(self):
        plan = self.gift_plan()
        offer = plan.pop("giftSet")
        standard = preview_brand_title(plan["brand_title"])
        plan["brand_title"]["features"] = [GIFT_SUFFIX]
        self.assertTrue(standard["item_name"].endswith(", Scandinavian White"))
        for changes in ({}, {"giftSet": {**offer, "status": "pending"}}, {"giftSet": {**offer, "id": "other"}}):
            with self.subTest(changes=changes):
                report = check_plan(self.rules, {**plan, **changes, "values": self.values})
                self.assertEqual(report["brand_title"], standard)
                self.assertFalse(report["errors"])

    def test_gift_title_moves_cpu_and_keeps_verified_model(self):
        plan = self.gift_plan()
        plan["brand_title"]["model"] = "Zenbook S14 UX5406AA"
        copy = check_plan(self.rules, plan)["brand_title"]
        self.assertEqual(copy["item_name"], f"ASUS Zenbook S14 UX5406AA, 32GB/1TB SSD {GIFT_SUFFIX}")
        self.assertIn("Intel Core Ultra 9 386H", copy["item_highlight"])
        plan["brand_title"].update(model="X1", cpu="N100", color="Blue")
        self.assertTrue(check_plan(self.rules, plan)["brand_title"]["item_name"].endswith("Blue " + GIFT_SUFFIX))
        plan["brand_title"]["model"] = "X" * 44
        with self.assertRaisesRegex(ValueError, "gift suffix"):
            check_plan(self.rules, plan)

    def test_manual_title_suffix_is_idempotent_and_checked_after_normalization(self):
        plan = self.gift_plan()
        del plan["brand_title"]
        name = "ASUS Zenbook S14"
        expected = f"{name} {GIFT_SUFFIX}"
        for title in (name, expected, f"{expected} {GIFT_SUFFIX}", f"{name} /w JTD  5-Piece Accessory Bundle"):
            with self.subTest(title=title):
                plan["values"]["G8"] = title
                report, output = self.save_listing(plan)
                self.assertFalse(report["errors"])
                with ZipFile(output) as package:
                    self.assertEqual(dict(TemplateWorkbook(package).rows("Template"))[8]["G"], expected)
        for title in ("X" * 44, GIFT_SUFFIX):
            plan["values"]["G8"] = title
            self.assertTrue(check_plan(self.rules, plan)["errors"])
        del plan["values"]["G8"]
        self.assertTrue(check_plan(self.rules, plan)["errors"])
        plan["values"]["G8"] = expected
        plan["values"]["H8"] = GIFT_SUFFIX
        self.assertTrue(check_plan(self.rules, plan)["errors"])
        del plan["values"]["H8"]
        plan["giftSet"]["status"] = "pending"
        plan["values"]["G8"] = expected.replace("w/", "with")
        self.assertTrue(check_plan(self.rules, plan)["errors"])

    def test_long_desktop_model_keeps_specs_in_highlight_and_full_title(self):
        plan = self.gift_plan()
        plan["brand_title"].update(
            brand="Dell", model="Pro Max Tower Desktop T2 Premium",
            computer_type="tower-desktop", memory_type="DDR5", fixed_memory=False,
        )
        copy = check_plan(self.rules, plan)["brand_title"]
        self.assertEqual(copy["item_name"], f"Dell Pro Max Tower Desktop T2 Premium {GIFT_SUFFIX}")
        for detail in ("Intel Core Ultra 9 386H", "32GB DDR5 RAM", "1TB SSD", "Scandinavian White"):
            self.assertEqual(copy["item_highlight"].count(detail), 1)
            self.assertIn(detail, copy["full_title"])
        self.assertLessEqual(len(copy["item_highlight"]), 125)
        plan["giftSet"]["variant"] = "unknown"
        with self.assertRaisesRegex(ValueError, "giftSet.variant"):
            check_plan(self.rules, plan)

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
        plan = {"values": values, "giftSet": offer, "brand_title": self.gift_plan()["brand_title"]}
        report = check_plan(self.rules, plan)
        self.assertEqual(report["status"], "checked_rules_pass")

        for changes, section in (
            ({"AF8": f"{description}extras."}, "Product Description"),
            ({"AF8": f"{description}{phrase}. Also includes {phrase}."}, "Product Description"),
            ({"AH8": f"{bullet}extras."}, "Bullet Points"),
            ({"AH8": f"{bullet}{phrase}. Also includes {phrase}."}, "Bullet Points"),
            ({"AK8": f"{bullet}{phrase}."}, "Bullet Points"),
        ):
            with self.subTest(changes=changes):
                report = check_plan(self.rules, {**plan, "values": {**values, **changes}})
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
