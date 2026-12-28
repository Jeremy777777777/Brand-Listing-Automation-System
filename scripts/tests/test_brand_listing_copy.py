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
        for variant, ssd in (("jtd", "1TB SSD"), ("jtd-stylus", "512GB SSD"), (None, "2TB SSD")):
            with self.subTest(variant=variant, ssd=ssd):
                plan = self.gift_plan()
                if variant:
                    plan["giftSet"]["variant"] = variant
                plan["brand_title"].update(
                    ssd=ssd, model="Zenbook S14 UX5406AA", audience="business", compact_display='14" 3K OLED Touch',
                    features=[GIFT_SUFFIX, "Dual Thunderbolt 4", "Wi-Fi 7", "UX5406AA"],
                )
                report, output = self.save_listing(plan)
                self.assertEqual(report["status"], "checked_rules_pass")
                copy = report["brand_title"]
                self.assertEqual(copy, preview_brand_title(plan))
                name, highlight = copy["item_name"], copy["item_highlight"]
                for detail in ("ASUS Zenbook S14", "Business & Student", "Ultra 9 386H", "32GB LPDDR5X", ssd):
                    self.assertIn(detail, name)
                self.assertIn('14" 3K OLED 120Hz', highlight)
                self.assertNotIn("Business", highlight)
                self.assertNotIn("LPDDR5X RAM", name)
                self.assertNotIn("LPDDR5X", highlight)
                for text in (name, highlight, copy["full_title"]):
                    self.assertNotIn("UX5406AA", text)
                self.assertNotIn(GIFT_SUFFIX, name)
                self.assertNotIn(GIFT_SUFFIX, copy["full_title"])
                self.assertIn("Scandinavian White", copy["full_title"])
                self.assertTrue(highlight.endswith(" " + GIFT_SUFFIX))
                self.assertEqual(highlight.count(GIFT_SUFFIX), 1)
                for detail in ("Scandinavian White", "Windows 11 Pro", "Microsoft 365"):
                    self.assertIn(detail, highlight)
                self.assertEqual(copy["item_name_characters"], len(name))
                self.assertEqual(copy["item_highlight_characters"], len(highlight))
                self.assertLessEqual(len(name), 75)
                self.assertLessEqual(len(highlight), 125)
                with ZipFile(output) as package:
                    saved = dict(TemplateWorkbook(package).rows("Template"))[8]
                self.assertEqual((saved["G"], saved["H"]), (name, highlight))
                self.assertEqual(plan["values"]["G8"], "Old title")

    def test_pending_absent_and_other_offers_keep_standard_title(self):
        plan = self.gift_plan()
        offer = plan.pop("giftSet")
        standard = preview_brand_title(plan["brand_title"])
        plan["brand_title"]["features"] = [GIFT_SUFFIX]
        self.assertTrue(standard["item_name"].endswith(", Scandinavian White"))
        for key in ("item_name", "item_highlight", "full_title"):
            self.assertNotIn(GIFT_SUFFIX, standard[key])
        for changes in ({}, {"giftSet": {**offer, "status": "pending"}}, {"giftSet": {**offer, "id": "other"}}):
            with self.subTest(changes=changes):
                report = check_plan(self.rules, {**plan, **changes, "values": self.values})
                self.assertEqual(report["brand_title"], standard)
                self.assertFalse(report["errors"])

    def test_audience_fits_in_item_name_across_form_factors_and_offers(self):
        for kind in ("classic-laptop", "2-in-1-laptop", "all-in-one-desktop", "tower-desktop", "mini"):
            for audience, label in (("Business", "Business & Student"), ("GAMING", "Gaming")):
                for gift in (False, True):
                    with self.subTest(kind=kind, audience=audience, gift=gift):
                        plan = self.gift_plan()
                        if not gift:
                            del plan["giftSet"]
                        plan["brand_title"].update(
                            brand="HP", model="Pro", computer_type=kind, audience=audience,
                            cpu="Intel N100", display="", color="Blue", memory_type="DDR5",
                        )
                        copy = preview_brand_title(plan)
                        name, highlight = copy["item_name"], copy["item_highlight"]
                        self.assertEqual(copy["full_title"].count(label), 1)
                        self.assertEqual(name.count(label), 1)
                        self.assertNotIn(label, highlight)
                        for detail in ("N100", "32GB DDR5", "1TB SSD"):
                            self.assertIn(detail, name)
                        self.assertEqual(name.endswith(", Blue"), not gift)
                        self.assertEqual(highlight.endswith(" " + GIFT_SUFFIX), gift)
                        self.assertLessEqual(len(name), 75)
                        self.assertLessEqual(len(highlight), 125)

    def test_series_and_legacy_features_do_not_duplicate_the_audience(self):
        for audience, model, label in (
            ("gaming", "TUF GAMING A15", "Gaming"),
            ("business", "ExpertBook Business", "Business & Student"),
            ("business", "ExpertBook Business Laptop", "Business & Student"),
            ("business", "ExpertBook Business & Student", "Business & Student"),
        ):
            with self.subTest(model=model):
                plan = self.gift_plan()
                plan["brand_title"].update(audience=audience, model=model, cpu="N100", display="",
                                           features=[audience, label, "Wi-Fi 7"])
                copy = preview_brand_title(plan)
                for key in ("full_title", "item_name"):
                    self.assertEqual(copy[key].count(label), 1)
                    self.assertEqual(copy[key].casefold().count(audience), 1)
                if audience == "gaming":
                    self.assertIn("ASUS TUF Gaming A15", copy["item_name"])
                self.assertNotIn(label, copy["item_highlight"])
                self.assertIn("Wi-Fi 7", copy["item_highlight"])

    def test_long_gift_names_reserve_prefix_and_suffix_in_saved_highlight(self):
        for audience, label in (("business", "Business & Student"), ("gaming", "Gaming")):
            with self.subTest(audience=audience):
                plan = self.gift_plan()
                product = plan["brand_title"]
                product.update(model="Pro Max Tower Desktop T2 Premium SE", computer_type="tower-desktop",
                               memory_type="DDR5", audience=audience)
                fixed = f"{label}, {product['color']}, Windows 11 Pro, Microsoft 365 {GIFT_SUFFIX}"
                feature = "X" * (125 - len(fixed) - 2)
                product["features"] = [feature + "X", feature, "Wi-Fi 7"]
                report, output = self.save_listing(plan)
                self.assertEqual(report["status"], "checked_rules_pass")
                with ZipFile(output) as package:
                    saved = dict(TemplateWorkbook(package).rows("Template"))[8]
                self.assertNotIn(label, saved["G"])
                for detail in ("386H", "32GB DDR5", "1TB SSD"):
                    self.assertIn(detail, saved["G"])
                self.assertEqual(saved["H"], fixed.replace(f"{label}, ", f"{label}, {feature}, "))
                self.assertEqual(len(saved["H"]), 125)
                self.assertEqual(report["brand_title"]["full_title"].count(label), 1)
                product["color"] += "X" * (126 - len(fixed))
                with self.assertRaisesRegex(ValueError, "125 characters"):
                    preview_brand_title(plan)

    def test_gift_can_keep_processor_with_compact_spacing_and_audience_in_highlight(self):
        plan = self.gift_plan()
        plan["brand_title"].update(
            brand="Dell", model="Pro Max Tower Desktop T2 Premium Black", computer_type="tower-desktop",
            audience="business", memory_type="DDR5", fixed_memory=False,
        )
        copy = preview_brand_title(plan)
        self.assertEqual(copy["full_title"].count("Tower Desktop"), 1)
        self.assertTrue(copy["item_name"].endswith("Ultra 9 386H 32GB DDR5/1TB SSD"))
        self.assertTrue(copy["item_highlight"].startswith("Business & Student, "))
        self.assertNotIn("386H", copy["item_highlight"])
        self.assertTrue(copy["item_highlight"].endswith(GIFT_SUFFIX))

    def test_missing_audience_needs_review_and_conflicts_are_rejected(self):
        plan = self.gift_plan()
        report = check_plan(self.rules, plan)
        self.assertEqual(report["status"], "review_required")
        self.assertTrue(any("brand_title.audience" in note for note in report["review"]))
        self.assertNotIn("Gaming", report["brand_title"]["full_title"])
        self.assertNotIn("Business", report["brand_title"]["full_title"])
        plan["brand_title"]["audience"] = "gamng"
        with self.assertRaisesRegex(ValueError, "brand_title.audience"):
            preview_brand_title(plan)
        plan["brand_title"].update(audience="business", model="TUF Gaming A15")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            preview_brand_title(plan)

    def test_hardware_codes_are_removed_but_product_family_and_processor_remain(self):
        plan = self.gift_plan()
        for brand, family, code in (
            ("ASUS", "Zenbook S14", "UX5406AA"),
            ("Lenovo", "Yoga 7i", "14IPH11"),
            ("Lenovo", "IdeaPad Slim 3i", "15IWC11"),
            ("Lenovo", "Yoga Slim 9i", "83CX0005US"),
            ("LG", "gram Book", "16U55U-H.AU77U3"),
        ):
            with self.subTest(code=code):
                plan["brand_title"].update(brand=brand, model=f"{family} {code}", features=[code, "Wi-Fi 7"])
                copy = preview_brand_title(plan)
                self.assertIn(f"{brand} {family}", copy["item_name"])
                self.assertIn("386H", copy["item_name"])
                for field in ("item_name", "item_highlight", "full_title"):
                    self.assertNotIn(code, copy[field])

    def test_oem_identifiers_do_not_displace_graphics_or_processor_specs(self):
        plan = self.gift_plan()
        plan["brand_title"].update(
            model="Zenbook S14 (UX5406AA)", sku="STORE-ID", part_number="BASE-PART",
            features=["STORE-ID", "BASE-PART", "RTX4060Ti", "Wi-Fi 7"],
        )
        copy = preview_brand_title(plan)
        self.assertIn("RTX4060Ti", copy["item_highlight"])
        self.assertIn("386H", copy["item_name"])
        for field in ("item_name", "item_highlight", "full_title"):
            for excluded in ("UX5406AA", "STORE-ID", "BASE-PART", "()"):
                self.assertNotIn(excluded, copy[field])

    def test_explicit_model_number_is_not_title_copy(self):
        plan = self.gift_plan()
        plan["brand_title"].update(model="Zenbook S14 DEMO", model_number="DEMO", features=["DEMO", "Wi-Fi 7"])
        copy = preview_brand_title(plan)
        for field in ("item_name", "item_highlight", "full_title"):
            self.assertNotIn("DEMO", copy[field])
        self.assertIn("Zenbook S14", copy["item_name"])

    def test_template_model_number_is_preserved_and_excluded_from_both_fields(self):
        self.rules["fields"]["P8"] = listing_field("model_number", "Model Number")
        for generated in (True, False):
            with self.subTest(generated=generated):
                plan = self.gift_plan()
                plan["values"].update(P8="DEMO", G8="ASUS Zenbook S14 DEMO", H8="DEMO, Wi-Fi 7, Windows 11 Pro, Microsoft 365")
                if generated:
                    plan["brand_title"].update(model="Zenbook S14 DEMO", features=["DEMO", "Wi-Fi 7"])
                else:
                    del plan["brand_title"]
                _, output = self.save_listing(plan)
                with ZipFile(output) as package:
                    saved = dict(TemplateWorkbook(package).rows("Template"))[8]
                self.assertEqual(saved["P"], "DEMO")
                self.assertNotIn("DEMO", saved["G"] + saved["H"])
                self.assertIn("Zenbook S14", saved["G"])

    def test_manual_title_moves_old_suffix_to_highlight_once_and_preserves_model_field(self):
        plan = self.gift_plan()
        del plan["brand_title"]
        self.rules["fields"]["P8"] = listing_field("model_number", "Model Number")
        name = "ASUS Zenbook S14 Ultra 9 386H, 32GB/1TB SSD"
        body = "Wi-Fi 7, Scandinavian White, Windows 11 Pro, Microsoft 365"
        for old_name, old_highlight in (
            (name, body),
            (f"{name} {GIFT_SUFFIX}", f"UX5406AA, {body}"),
            (f"{name} /w JTD  5-Piece Accessory Bundle", f"{body} {GIFT_SUFFIX} {GIFT_SUFFIX}"),
            (name.replace("S14", "S14 UX5406AA"), f"{body} {GIFT_SUFFIX}"),
        ):
            with self.subTest(old_name=old_name, old_highlight=old_highlight):
                plan["values"].update(G8=old_name, H8=old_highlight, P8="UX5406AA")
                report, output = self.save_listing(plan)
                self.assertFalse(report["errors"])
                with ZipFile(output) as package:
                    saved = dict(TemplateWorkbook(package).rows("Template"))[8]
                self.assertEqual((saved["G"], saved["H"], saved["P"]), (name, f"{body} {GIFT_SUFFIX}", "UX5406AA"))
                self.assertEqual(plan["values"]["G8"], old_name)
                self.assertEqual(plan["values"]["H8"], old_highlight)

    def test_manual_gift_copy_requires_both_fields_and_reserves_the_complete_suffix(self):
        plan = self.gift_plan()
        del plan["brand_title"]
        body = "Scandinavian White, Windows 11 Pro, Microsoft 365"
        limit = 125 - len(" " + GIFT_SUFFIX)
        body = "x" * (limit - len(body) - 2) + ", " + body
        plan["values"].update(G8="ASUS Zenbook S14", H8=body)
        report = check_plan(self.rules, plan)
        self.assertFalse(report["errors"])
        self.assertEqual(report["normalized_copy"]["H8"], f"{body} {GIFT_SUFFIX}")
        for highlight in ("x" + body, GIFT_SUFFIX, ""):
            with self.subTest(highlight=highlight):
                plan["values"]["H8"] = highlight
                self.assertTrue(check_plan(self.rules, plan)["errors"])
        del plan["values"]["H8"]
        self.assertTrue(check_plan(self.rules, plan)["errors"])
        del plan["values"]["G8"]
        plan["values"]["H8"] = body
        self.assertTrue(check_plan(self.rules, plan)["errors"])

    def test_unconfirmed_manual_gift_claim_rejected_in_either_field(self):
        plan = self.gift_plan()
        del plan["brand_title"]
        plan["giftSet"]["status"] = "pending"
        for field in ("G8", "H8"):
            with self.subTest(field=field):
                plan["values"].update(G8="ASUS Zenbook S14", H8="Wi-Fi 7")
                plan["values"][field] += " with JTD 5-Piece Accessory Bundle"
                self.assertTrue(check_plan(self.rules, plan)["errors"])

    def test_long_desktop_model_keeps_specs_in_highlight_and_full_title(self):
        plan = self.gift_plan()
        plan["brand_title"].update(
            brand="Dell", model="Pro Max Tower Desktop T2 Premium",
            computer_type="tower-desktop", memory_type="DDR5", fixed_memory=False,
        )
        copy = check_plan(self.rules, plan)["brand_title"]
        for detail in ("Dell Pro Max Tower Desktop T2 Premium", "386H", "32GB DDR5", "1TB SSD"):
            self.assertIn(detail, copy["item_name"])
        self.assertIn("32GB DDR5 RAM", copy["full_title"])
        self.assertNotIn("OLED", copy["item_name"] + copy["item_highlight"])
        self.assertTrue(copy["item_highlight"].endswith(" " + GIFT_SUFFIX))
        self.assertLessEqual(len(copy["item_name"]), 75)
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
        plan["brand_title"]["audience"] = "business"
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
        self.assertIn("Snapdragon X Plus", report["defaults_applied"]["G8"])
        self.assertNotIn("X1P-42-100", report["defaults_applied"]["G8"])
        self.assertTrue(report["defaults_applied"]["G8"].endswith(", Zabriskie Beige"))
        self.assertTrue(report["defaults_applied"]["H8"].startswith("Business & Student, "))
        self.assertEqual(report["brand_title"]["full_title"].count("Business & Student"), 1)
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

    def test_snapdragon_name_survives_long_processor_and_chassis_code_cleanup(self):
        for gift in (True, False):
            with self.subTest(gift=gift):
                plan = self.gift_plan()
                if not gift:
                    del plan["giftSet"]
                product = plan["brand_title"]
                product.update(
                    model="Zenbook A14 UX3407QA-X1P512", cpu="Snapdragon X Plus X1P-42-100",
                    compact_cpu="X1P-42-100", features=["UX3407QA-X1P512", "X1P-42-100", "Dual USB4"],
                    memory_capacity="16GB", ssd="512GB SSD", color="Zabriskie Beige", display='14" WUXGA OLED',
                )
                copy = preview_brand_title(plan)
                report, output = self.save_listing(plan)
                self.assertEqual(copy, report["brand_title"])
                for detail in ("ASUS Zenbook A14", "Snapdragon X Plus", "16GB LPDDR5X", "512GB SSD"):
                    self.assertIn(detail, copy["item_name"])
                self.assertIn(product["color"], copy["item_highlight"])
                if not gift:
                    self.assertIn(product["color"], copy["item_name"])
                self.assertEqual(copy["item_highlight"].endswith(" " + GIFT_SUFFIX), gift)
                for field in ("item_name", "item_highlight", "full_title"):
                    self.assertNotIn("UX3407QA-X1P512", copy[field])
                    self.assertNotIn("X1P-42-100", copy[field])
                with ZipFile(output) as package:
                    saved = dict(TemplateWorkbook(package).rows("Template"))[8]
                self.assertEqual((saved["G"], saved["H"]), (copy["item_name"], copy["item_highlight"]))
                self.assertEqual(product["cpu"], "Snapdragon X Plus X1P-42-100")

    def test_manual_snapdragon_codes_are_removed_without_guessing_memory_type(self):
        plan = self.gift_plan()
        del plan["brand_title"]
        plan["values"].update(
            G8="ASUS Zenbook A14 UX3407QA-X1P512, Snapdragon X Plus (X1P-42-100), 16GB/512GB SSD",
            H8="X1P-42-100, Dual USB4, Zabriskie Beige, Windows 11 Pro, Microsoft 365",
        )
        report, output = self.save_listing(plan)
        self.assertFalse(report["errors"])
        with ZipFile(output) as package:
            saved = dict(TemplateWorkbook(package).rows("Template"))[8]
        self.assertEqual(saved["G"], "ASUS Zenbook A14, Snapdragon X Plus, 16GB/512GB SSD")
        self.assertEqual(saved["H"], f"Dual USB4, Zabriskie Beige, Windows 11 Pro, Microsoft 365 {GIFT_SUFFIX}")
        self.assertTrue(any("memory type" in note for note in report["review"]))

    def test_item_name_matches_installed_memory_attributes(self):
        for address, label in (("DZ8", "RAM Memory Installed"), ("EA8", "RAM Memory Installed Size Unit"),
                               ("ED8", "RAM Memory Technology")):
            self.rules["fields"][address] = listing_field("ram_memory", label)
        for manual in (False, True):
            with self.subTest(manual=manual):
                plan = self.gift_plan()
                if manual:
                    del plan["brand_title"]
                    plan["values"].update(G8="ASUS Zenbook S14, 32GB LPDDR5X, 1TB SSD", H8="Wi-Fi 7")
                plan["values"].update(DZ8=32, EA8="GB", ED8="LPDDR5X")
                self.assertFalse(check_plan(self.rules, plan)["errors"])
                plan["values"].update(DZ8=16, ED8="DDR5")
                errors = check_plan(self.rules, plan)["errors"]
                self.assertTrue(any("RAM Memory Technology" in message for message in errors))
                self.assertTrue(any("RAM Memory Installed" in message for message in errors))
                if manual:
                    plan["values"]["G8"] = "ASUS Zenbook S14, 16GB/1TB SSD"
                    self.assertTrue(any("memory type" in message for message in check_plan(self.rules, plan)["errors"]))
                    for address in ("DZ8", "EA8", "ED8"):
                        del plan["values"][address]
                    self.assertTrue(any("memory type" in message for message in check_plan(self.rules, plan)["errors"]))

    def test_short_cpu_ids_and_verified_memory_type_are_kept_for_all_offers(self):
        for gift in (False, True):
            for cpu, model, memory_type, fixed in (
                ("Intel Core Ultra 9 386H", "386H", "LPDDR5X", True),
                ("Intel Core Ultra 7 258V", "258V", "LPDDR5", True),
                ("AMD Ryzen AI 7 445", "445", "DDR5", False),
                ("Intel Core 7 350", "350", "DDR4", True),
            ):
                with self.subTest(gift=gift, cpu=cpu, memory_type=memory_type):
                    plan = self.gift_plan()
                    if not gift:
                        del plan["giftSet"]
                    plan["brand_title"].update(
                        model="Sample", cpu=cpu, color="Blue", display="", memory_capacity="16GB",
                        memory_type=memory_type, fixed_memory=fixed,
                    )
                    copy = preview_brand_title(plan)
                    self.assertIn(model, copy["item_name"])
                    self.assertIn("16GB " + memory_type + ("" if fixed else " RAM"), copy["item_name"])
                    self.assertEqual(copy["item_highlight"].endswith(" " + GIFT_SUFFIX), gift)
                    self.assertLessEqual(len(copy["item_name"]), 75)

    def test_gift_name_shortens_separator_or_ram_label_before_memory_type(self):
        plan = self.gift_plan()
        product = plan["brand_title"]
        product.update(model="Zenbook S14 SE", ssd="512GB SSD")
        name = preview_brand_title(plan)["item_name"]
        self.assertEqual(len(name), 75)
        self.assertTrue(name.endswith("32GB LPDDR5X/512GB SSD"))

        product.update(memory_type="DDR5", fixed_memory=False)
        copy = preview_brand_title(plan)
        self.assertTrue(copy["item_name"].endswith("32GB DDR5, 512GB SSD"))
        self.assertIn("32GB DDR5 RAM", copy["full_title"])

    def test_structured_title_cannot_infer_or_drop_memory_type(self):
        for gift in (False, True):
            for fixed in (False, True):
                with self.subTest(gift=gift, fixed=fixed):
                    plan = self.gift_plan()
                    if not gift:
                        del plan["giftSet"]
                    product = plan["brand_title"]
                    product["fixed_memory"] = fixed
                    del product["memory_type"]
                    with self.assertRaisesRegex(ValueError, "memory_type"):
                        preview_brand_title(plan)
                    product["memory_type"] = " "
                    with self.assertRaisesRegex(ValueError, "memory_type"):
                        check_plan(self.rules, plan)
                    product.update(model="X" * 52, memory_type="LPDDR5X", cpu="N100", color="Blue")
                    with self.assertRaisesRegex(ValueError, "75 characters"):
                        preview_brand_title(plan)

    def test_exact_75_character_item_name_retains_full_verified_color(self):
        product = {
            "brand": "ASUS",
            "model": "Zenbook A14",
            "computer_type": "classic-laptop",
            "audience": "gaming",
            "cpu": "Snapdragon X Plus X1P-42-100",
            "compact_cpu": "X1P-42-100",
            "memory_capacity": "16GB",
            "memory_type": "LPDDR5X",
            "fixed_memory": True,
            "ssd": "512GB SSD",
            "color": "Moonlight Silver",
        }
        report = check_plan(self.rules, {"values": self.values, "brand_title": product})
        self.assertEqual(report["status"], "checked_rules_pass")
        title = report["defaults_applied"]["G8"]
        self.assertEqual(len(title), 75)
        self.assertNotIn("Gaming", title)
        self.assertTrue(report["defaults_applied"]["H8"].startswith("Gaming, "))
        self.assertIn("Snapdragon X Plus", title)
        self.assertIn("16GB LPDDR5X", title)
        self.assertTrue(title.endswith(", Moonlight Silver"))

        with self.assertRaisesRegex(ValueError, r"brand_title\.color"):
            brand_title_copy({**product, "color": " "}, "Windows 11 Pro")
        with self.assertRaisesRegex(ValueError, "75 characters"):
            brand_title_copy({**product, "color": "Moonlight Silver X"}, "Windows 11 Pro")

        manual = check_plan(self.rules, {"values": {**self.values, "G8": title}})
        self.assertEqual(manual["status"], "review_required")
        self.assertTrue(any("manufacturer color name" in note for note in manual["review"]))
        self.assertTrue(any("Business & Student or Gaming" in note for note in manual["review"]))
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
