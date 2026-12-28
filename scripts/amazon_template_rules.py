"""Read field rules from an original Amazon .xlsm and check a proposed fill plan."""

import argparse
import json
import math
import posixpath
import re
import sys
import zipfile
from itertools import product as cartesian_product
from pathlib import Path
from xml.etree import ElementTree as ET


SECTIONS = ("Product Identity", "Product Details", "Safety & Compliance")
PRODUCT_TYPES = {"NOTEBOOK_COMPUTER", "PERSONAL_COMPUTER"}
USER_FILLED_ATTRIBUTES = {"amzn1.volt.ca.product_id_type", "amzn1.volt.ca.product_id_value", "warranty_description"}
# Amazon US non-media title policy, plus the project cap for descriptions.
# https://sellercentral.amazon.com/seller-forums/discussions/t/2f40628c-eb97-4b24-b983-cb1e331e06dc
# https://sellercentral.amazon.com/seller-forums/discussions/t/5477ea7e-c310-4c7d-be0c-d4e7ea845ee9
LISTING_TEXT_LIMITS = {"item_name": 75, "title_differentiation": 125, "product_description": 2000}
# https://sellercentral.amazon.com/help/hub/reference/external/G10471
GENERIC_KEYWORD_BYTE_LIMITS = {"ATVPDKIKX0DER": 249}
REQUIRED_LISTING_FIELDS = {"bullet_point": 5, "generic_keyword": 1, "operating_system": 1}
BRAND_POLICY = Path(__file__).resolve().parents[1] / "assets/listing-gallery-policy.json"
BRAND_RULES = json.loads(BRAND_POLICY.read_text(encoding="utf-8"))
GIFT_POLICY = BRAND_RULES["giftSetFront"]
GIFT_LABEL = GIFT_POLICY["highlightSuffix"].removeprefix("w/ ")
GIFT_LABEL_RE = re.compile(rf"(?<!\w)(?:(?:w/|/w|with)\s+)?{re.escape(GIFT_LABEL)}\b", re.IGNORECASE)
# Keep Snapdragon's family name and short Intel/AMD models in the display copy.
SNAPDRAGON_CODE_RE = re.compile(r"\bX\d[PE]?[-‐‑– ]\d{2}[-‐‑– ]\d{3}\b", re.IGNORECASE)
MEMORY_TYPE_RE = re.compile(r"(?:LP)?DDR\d+X?", re.IGNORECASE)
TITLE_RAM_RE = re.compile(rf"\b(\d+(?:\.\d+)?)\s*(GB|MB|TB)\s+({MEMORY_TYPE_RE.pattern})\b", re.IGNORECASE)
REFRESH_RATE_RE = re.compile(r"\b(?:\d+-)?\d+Hz\b", re.IGNORECASE)
# Legacy model fields sometimes combine the marketing name and an OEM code.
# Restrict fallback matching to chassis/part formats, not CPU IDs, S14, A14, or Wi-Fi 7.
OEM_CODE_RE = re.compile(
    r"(?<![\w-])(?!(?:RTX|GTX|RX)\d)(?:[A-Z]{2,4}\d{4,6}[A-Z]{1,3}(?:-[A-Z0-9]{3,})?|"
    r"\d{2}[A-Z]{3}\d{2}|\d{2}[A-Z]{2}\d{4}[A-Z]{2}|\d{2}-[A-Z]{2}\d{4}[A-Z]{2}|"
    r"\d{2}[A-Z]\d{2}[A-Z]{1,3}-[A-Z]\.[A-Z0-9]{4,})(?![\w-])",
    re.IGNORECASE,
)
BULLET_PREFIX = "• "
# Amazon Product Detail Page Rules allow this line-break tag in the description.
# https://sellercentral.amazon.com/help/hub/reference/external/G200390640
DESCRIPTION_BREAK = "</br>"
WINDOWS_11_COPY_RE = re.compile(
    r"\b(?:windows|win)[ \t]*11\b"
    r"(?:[ \t]+(?P<edition>pro(?:fessional)?(?:[ \t]+(?:for[ \t]+workstations|education|n))?"
    r"|home|enterprise|education|se|iot)\b)?",
    re.IGNORECASE,
)
BRAND_TITLE_TYPES = {
    "classic-laptop": "Laptop",
    "2-in-1-laptop": "2-in-1 Laptop",
    "all-in-one-desktop": "All-in-One Desktop",
    "tower-desktop": "Tower Desktop",
    "mini": "Mini PC",
}
BRAND_TITLE_DISPLAY_TYPES = {"classic-laptop", "2-in-1-laptop", "all-in-one-desktop"}
TITLE_AUDIENCES = {"business": "Business & Student", "gaming": "Gaming"}
TITLE_AUDIENCE_RE = re.compile(
    r"\b(?:(?P<business>Business(?:\s*(?:&|and)\s*Student)?)|(?P<gaming>Gaming))\b", re.IGNORECASE
)
BRAND_PRODUCTIVITY_SOFTWARE = "Microsoft 365"
PRODUCT_ROW = 8
REFERENCE_RE = re.compile(r"([A-Z]+)([0-9]+)$")
RANGE_RE = re.compile(r"(?P<sheet>'(?:[^']|'')+'|[^!]+)!\$?(?P<col>[A-Z]+)\$?(?P<first>\d+)(?::\$?(?P=col)\$?(?P<last>\d+))?$")
VALID_VALUES_LABEL_RE = re.compile(r"^(.*?)\s+-\s+\[\s*(.*?)\s*\]$")
MEASUREMENT_UNITS = {
    "Screen Size": ("Display Size Unit", "Inches"),
    "Lithium Battery Energy Content": ("Lithium Battery Energy Content Unit", "Watt Hours"),
}


def column_number(letters):
    number = 0
    for letter in letters:
        number = 26 * number + ord(letter) - ord("A") + 1
    return number


def reference_parts(reference):
    match = REFERENCE_RE.fullmatch(reference.replace("$", ""))
    if not match:
        raise ValueError(f"Unsupported cell reference: {reference}")
    return column_number(match[1]), int(match[2])


def cell_text(cell, shared_strings):
    value = cell.findtext("./{*}v")
    if value is not None:
        return shared_strings[int(value)] if cell.get("t") == "s" else value
    return "".join(text.text or "" for text in cell.iterfind(".//{*}t"))


def split_bullet_point(value):
    """Return the heading run and the body run of a formatted bullet point."""
    if isinstance(value, str) and value.startswith(BULLET_PREFIX):
        heading, separator, body = value[len(BULLET_PREFIX):].partition(": ")
        if (
            separator and heading and heading[0].isalnum() and heading == heading.strip()
            and body and body == body.strip()
        ):
            return BULLET_PREFIX + heading + ":", " " + body
    raise ValueError("start with a literal •, followed by a short heading, a colon, and the benefit")


def format_product_description(value):
    """Convert authored headings and line breaks to the Amazon description format."""
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    value = re.sub(r"<(?:br[ \t]*/?|/br)[ \t]*>[ \t]*\n?", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"</?(?:strong|b)[ \t]*>", "", value, flags=re.IGNORECASE)
    if re.search(r"<(?:/?[a-zA-Z]|[!?])[^>\n]*>", value):
        raise ValueError("use text, headings, and line breaks in the description")
    value = "\n".join(line.strip() for line in value.splitlines()).strip()
    if not value:
        raise ValueError("enter a nonblank description")
    return re.sub(r"\n{3,}", "\n\n", value).replace("\n", DESCRIPTION_BREAK)


def normalize_windows_11(value, sold_os):
    """Use the sold edition for Windows 11 mentions in customer-facing copy."""
    def replace_edition(match):
        edition = match["edition"]
        if edition and edition.casefold() not in {"pro", "professional"}:
            raise ValueError(f"use {sold_os} for the seller-delivered system in customer copy")
        return sold_os

    return WINDOWS_11_COPY_RE.sub(replace_edition, value)


def gift_highlight_suffix(offer):
    """Use the same confirmed offer for titles, description and bullet points."""
    if not isinstance(offer, dict) or offer.get("id") != GIFT_POLICY["offerId"] or offer.get("status") != "verified":
        return ""
    if "variant" in offer and (not isinstance(offer["variant"], str) or offer["variant"] not in GIFT_POLICY["variants"]):
        raise ValueError(f"Unsupported giftSet.variant: {offer['variant']!r}")
    return GIFT_POLICY["highlightSuffix"]


def clean_title_text(value, model_numbers=()):
    """Remove product identifiers and legacy bundle text only from the display copy."""
    text = GIFT_LABEL_RE.sub("", " ".join(value.split()))
    for number in sorted(set(model_numbers), key=len, reverse=True):
        if number:
            text = re.sub(rf"(?<![\w-]){re.escape(number)}(?![\w-])", "", text, flags=re.IGNORECASE)
    text = SNAPDRAGON_CODE_RE.sub("", OEM_CODE_RE.sub("", text))
    text = re.sub(r"\(\s*\)|\[\s*\]", "", text)
    return re.sub(r"(?:\s*,\s*)+", ", ", " ".join(text.split())).strip(" ,")


def title_lead(identity, screen, audience, category=""):
    lead = " ".join(filter(None, (identity, screen, audience, category)))
    # "gram Max 17" with a 17-inch display should show the size once.
    return re.sub(r'\b(\d{2}) \1"', r'\1"', lead)


def gift_item_name(identity, cpu_names, memory_names, ssd, display, short_display, computer_type, audience):
    """Use the 75-character name for the display, processor and installed configuration."""
    limit = LISTING_TEXT_LIMITS["item_name"]
    if computer_type == "2-in-1-laptop" and "2-in-1" not in identity.casefold():
        identity += " 2-in-1"
    screens = list(dict.fromkeys(filter(None, (display, short_display))))
    for screen in screens.copy():
        shorter = re.sub(r"\bTouchscreen\b", "Touch", screen, flags=re.IGNORECASE)
        shorter = REFRESH_RATE_RE.sub("", shorter)
        shorter = " ".join(shorter.split())
        if shorter and shorter not in screens:
            screens.append(shorter)
    # Try both placements before using the existing long-series CPU fallback.
    placements = tuple(dict.fromkeys((audience, "")))
    for label, screen in cartesian_product(placements, (*screens, "")):
        lead = title_lead(identity, screen, label)
        for memory, processor in cartesian_product(memory_names, cpu_names):
            names = [f"{lead}, {processor}, {memory}, {ssd}", f"{lead}, {processor}, {memory}/{ssd}"]
            if label or not screen:
                names.append(f"{lead} {processor} {memory}/{ssd}")
            for name in names:
                if len(name) <= limit:
                    return name, screen, ()
    for label, memory in cartesian_product(placements, memory_names):
        name = f"{title_lead(identity, '', label)}, {memory}/{ssd}"
        if len(name) <= limit:
            return name, "", (cpu_names[0],)
    raise ValueError("Item Name must fit the brand, series, memory capacity and type, and SSD in 75 characters.")


def brand_title_copy(product, sold_os, *, gift_suffix="", model_numbers=()):
    """Format verified hardware as review copy and the Amazon title/highlight pair."""
    if not isinstance(product, dict):
        raise ValueError("brand_title must be an object with verified product specifications")

    def phrase(key):
        value = product.get(key, "")
        if not isinstance(value, str):
            raise ValueError(f"brand_title.{key} must be text")
        return " ".join(value.split())

    brand, model, cpu, capacity, ssd = (
        phrase(key) for key in ("brand", "model", "cpu", "memory_capacity", "ssd")
    )
    model_numbers = (*model_numbers, phrase("model_number"), phrase("part_number"), phrase("sku"))
    model = clean_title_text(model, model_numbers)
    cpu = clean_title_text(cpu)
    if not all((brand, model, cpu, capacity, ssd)):
        raise ValueError("brand_title needs the brand, exact model, CPU, installed memory and installed SSD")
    computer_type = phrase("computer_type")
    if computer_type not in BRAND_TITLE_TYPES:
        raise ValueError(f"Select a brand_title.computer_type from {', '.join(BRAND_TITLE_TYPES)}")
    audience = phrase("audience").casefold()
    if audience and audience not in TITLE_AUDIENCES:
        raise ValueError("Select business or gaming for brand_title.audience")
    label = TITLE_AUDIENCES.get(audience, "")
    category = BRAND_TITLE_TYPES[computer_type]
    display = clean_title_text(phrase("display"), model_numbers) if computer_type in BRAND_TITLE_DISPLAY_TYPES else ""
    short_display = clean_title_text(phrase("compact_display"), model_numbers) if display else ""
    compact_cpu = clean_title_text(phrase("compact_cpu"))
    if re.search(r"\bSnapdragon\b", cpu, re.IGNORECASE):
        # An older compact_cpu may consist entirely of the code, or omit "Snapdragon".
        compact_cpu = re.sub(r"^Qualcomm ", "", cpu, flags=re.IGNORECASE)
    if compact_cpu and compact_cpu.split()[-1].casefold() != cpu.split()[-1].casefold():
        raise ValueError("brand_title.compact_cpu must retain the verified processor model")
    memory_type = phrase("memory_type").upper()
    fixed_memory = product.get("fixed_memory", False)
    if not isinstance(fixed_memory, bool):
        raise ValueError("brand_title.fixed_memory must be true or false")
    if not MEMORY_TYPE_RE.fullmatch(memory_type):
        raise ValueError("Supply the verified brand_title.memory_type, for example DDR4, DDR5, LPDDR4X or LPDDR5X")
    typed_capacity = f"{capacity} {memory_type}"
    if not TITLE_RAM_RE.fullmatch(typed_capacity):
        raise ValueError("Use the installed brand_title.memory_capacity with its unit, for example 16GB")
    memory = typed_capacity if fixed_memory else f"{typed_capacity} RAM"
    memory_names = tuple(dict.fromkeys((memory, typed_capacity)))
    bundle = clean_title_text(phrase("storage_bundle"), model_numbers)
    if bundle and ssd.casefold() not in bundle.casefold():
        raise ValueError("The storage bundle must identify the actual internal SSD")
    features = product.get("features", [])
    if not isinstance(features, list) or any(not isinstance(value, str) or not value.strip() for value in features):
        raise ValueError("brand_title.features must be a list of verified selling points")
    features = [clean_title_text(value, model_numbers) for value in features]
    if label:
        # Standalone audience tags from older plans are handled by the title formatter.
        features = [value for value in features if not TITLE_AUDIENCE_RE.fullmatch(value)]
        if audience == "business":
            # A trailing legacy "Business [Laptop]" is a descriptor, not the series.
            model = re.sub(rf"\s+Business(?:\s*(?:&|and)\s*Student)?(?: {re.escape(category)})?$",
                           "", model, flags=re.IGNORECASE)
        # Keep the marketing series intact, including the word in "TUF Gaming A15".
        model = TITLE_AUDIENCE_RE.sub(lambda match: TITLE_AUDIENCES[match.lastgroup], model)
    color = phrase("color")
    if not color:
        raise ValueError("brand_title.color must contain the verified manufacturer color name for the sold model")
    identity = model if model.casefold().startswith(brand.casefold() + " ") else f"{brand} {model}"
    if re.search(rf"\b{re.escape(category)}\b", identity, re.IGNORECASE):
        category = ""
    elif identity.casefold().endswith(" " + category.partition(" ")[0].casefold()):
        category = category.partition(" ")[2]
    extra_label = "" if TITLE_AUDIENCE_RE.search(identity) else label
    software = (sold_os, BRAND_PRODUCTIVITY_SOFTWARE)
    short_cpu = re.sub(r"^(?:Intel |AMD )", "", cpu, flags=re.IGNORECASE)
    short_ultra = re.sub(r"^Core (?=Ultra )", "", short_cpu, flags=re.IGNORECASE)
    cpu_names = tuple(dict.fromkeys(filter(None, (cpu, compact_cpu, short_cpu, short_ultra))))
    moved = ()
    if gift_suffix:
        item_name, screen_in_name, moved = gift_item_name(
            identity, cpu_names, memory_names, ssd, display, short_display, computer_type, extra_label
        )
    else:
        color_suffix = f", {color}"
        name_limit = LISTING_TEXT_LIMITS["item_name"] - len(color_suffix)
        variants = cartesian_product(
            dict.fromkeys((extra_label, "")),
            memory_names,
            dict.fromkeys((display, short_display, "")),
            cpu_names,
        )
        for label_in_name, memory_in_name, screen_in_name, cpu_in_name in variants:
            lead = title_lead(identity, screen_in_name, label_in_name)
            categorized_lead = " ".join(filter(None, (lead, category)))
            names = (
                f"{categorized_lead}, {cpu_in_name}, {memory_in_name}, {ssd}",
                f"{lead}, {cpu_in_name}, {memory_in_name}, {ssd}",
                f"{lead}, {cpu_in_name}, {memory_in_name}/{ssd}",
                f"{lead} {cpu_in_name} {memory_in_name}/{ssd}",
            )
            item_name = next((name + color_suffix for name in names if len(name) <= name_limit), "")
            if item_name:
                break
        else:
            raise ValueError(
                "Item Name must fit the exact model, core configuration and verified color in 75 characters. "
                "Supply a shorter verified compact_cpu that keeps the processor model."
            )

    prefix = f"{label}, " if label and not TITLE_AUDIENCE_RE.search(item_name) else ""
    required_highlights = (*moved, color, *software)
    ending = f" {gift_suffix}" if gift_suffix else ""
    highlight_limit = LISTING_TEXT_LIMITS["title_differentiation"] - len(prefix) - len(ending)
    if len(", ".join(required_highlights)) > highlight_limit:
        raise ValueError("Item Highlight must fit the audience, required specs, color, software "
                         "and any gift suffix in 125 characters")

    full_lead = title_lead(identity, display, extra_label, category)
    full_title = ", ".join(filter(None, (full_lead, cpu, memory, bundle or ssd, *features, *software, color)))
    if GIFT_LABEL_RE.search(full_title):
        raise ValueError("Keep the JTD accessory label out of product specifications. Use giftSet instead.")
    refresh = REFRESH_RATE_RE.search(display)
    optional_highlights = (
        display if screen_in_name != display and not (gift_suffix and screen_in_name) else "",
        refresh[0] if gift_suffix and screen_in_name and refresh and refresh[0] not in screen_in_name else "",
        clean_title_text(phrase("display_details"), model_numbers) if display else "",
        bundle, *features,
    )
    picked = []
    seen = {value.casefold() for value in required_highlights}
    for value in optional_highlights:
        if value and value.casefold() not in seen:
            candidate = ", ".join((*picked, value, *required_highlights))
            if len(candidate) <= highlight_limit:
                picked.append(value)
                seen.add(value.casefold())
    item_highlight = prefix + ", ".join((*picked, *required_highlights)) + ending
    if label:
        for text in (full_title, f"{item_name}, {item_highlight}"):
            if [match[0] for match in TITLE_AUDIENCE_RE.finditer(text)] != [label]:
                raise ValueError(f"Check the series and features for conflicting or repeated audience text. Expected {label} once.")
    return {
        "full_title": full_title,
        "item_name": item_name,
        "item_highlight": item_highlight,
        "item_name_characters": len(item_name),
        "item_highlight_characters": len(item_highlight),
    }


def preview_brand_title(data):
    """Accept a complete fill plan as well as the original standalone product JSON."""
    if not isinstance(data, dict):
        raise ValueError("Provide a product or Brand Listing fill plan")
    suffix = gift_highlight_suffix(data.get("giftSet"))
    return brand_title_copy(data.get("brand_title", data), BRAND_RULES["soldOperatingSystem"], gift_suffix=suffix)


class TemplateWorkbook:
    def __init__(self, bundle):
        workbook = self.xml(bundle, "xl/workbook.xml")
        relationships = self.xml(bundle, "xl/_rels/workbook.xml.rels")
        targets = {relationship.get("Id"): relationship.get("Target") for relationship in relationships}
        self.sheet_paths = {}
        for sheet in workbook.findall("./{*}sheets/{*}sheet"):
            rel_id = next(value for key, value in sheet.attrib.items() if key.endswith("}id"))
            target = targets[rel_id]
            path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl", target))
            self.sheet_paths[sheet.get("name")] = path
        self.defined_names = {
            item.get("name").casefold(): item.text or ""
            for item in workbook.findall("./{*}definedNames/{*}definedName")
            if item.get("localSheetId") is None
        }
        self.shared_strings = []
        if "xl/sharedStrings.xml" in bundle.namelist():
            self.shared_strings = [cell_text(item, []) for item in self.xml(bundle, "xl/sharedStrings.xml")]
        self.bundle = bundle
        self.sheet_cache = {}
        self.column_cache = {}

    @staticmethod
    def xml(bundle, path):
        return ET.fromstring(bundle.read(path))

    def sheet(self, name):
        if name not in self.sheet_cache:
            self.sheet_cache[name] = self.xml(self.bundle, self.sheet_paths[name])
        return self.sheet_cache[name]

    def rows(self, name):
        for row in self.sheet(name).findall("./{*}sheetData/{*}row"):
            cells = {}
            for cell in row.findall("./{*}c"):
                value = cell_text(cell, self.shared_strings)
                if value:
                    cells[REFERENCE_RE.fullmatch(cell.get("r"))[1]] = value
            yield int(row.get("r")), cells

    def range_values(self, formula):
        match = RANGE_RE.fullmatch(formula)
        if not match:
            return ()
        sheet = match["sheet"].strip("'").replace("''", "'")
        if sheet not in self.sheet_paths:
            return ()
        if sheet not in self.column_cache:
            table = {}
            for row, cells in self.rows(sheet):
                for column, value in cells.items():
                    table.setdefault(column, {})[row] = value
            self.column_cache[sheet] = table
        column = self.column_cache[sheet].get(match["col"], {})
        first = int(match["first"])
        last = int(match["last"] or first)
        return tuple(value for row, value in column.items() if first <= row <= last)

    def dropdown_values(self, formula, product_type):
        formula = formula.strip().removeprefix("=")
        if formula.startswith('"') and formula.endswith('"'):
            return tuple(formula[1:-1].split(","))
        if formula.startswith("INDIRECT("):
            key = re.search(r'&\s*"([^"]+)"\s*\)$', formula)
            if not key:
                return ()
            formula = product_type + key[1]
        return self.range_values(self.defined_names.get(formula.casefold(), formula))


def definitions(workbook):
    return {
        values["B"]: {
            "row": row,
            "label": values.get("C", ""),
            "accepted_values": values.get("D", ""),
            "example": values.get("E", ""),
            "requirement": values.get("F", ""),
        }
        for row, values in workbook.rows("Data Definitions")
        if row > 2 and "B" in values and "C" in values
    }


def visible_values(workbook, product_type):
    lists = {}
    group = ""
    for row, values in workbook.rows("Valid Values"):
        group = values.get("A", group)
        match = VALID_VALUES_LABEL_RE.fullmatch(values.get("B", ""))
        if match and match[2].strip() in {"", product_type}:
            items = tuple(value for col, value in values.items() if column_number(col) > 2)
            if items:
                lists.setdefault((group, match[1].strip()), []).append((row, items))
    return lists


def validations_by_column(workbook):
    validations = {}
    for rule in workbook.sheet("Template").iter():
        if rule.tag.rsplit("}", 1)[-1] != "dataValidation":
            continue
        targets = rule.get("sqref") or rule.findtext("./{*}sqref") or ""
        formula = rule.findtext("./{*}formula1/{*}f") or rule.findtext("./{*}formula1") or ""
        for target in targets.split():
            first, _, last = target.partition(":")
            left, top = reference_parts(first)
            right, bottom = reference_parts(last or first)
            if top <= PRODUCT_ROW <= bottom:
                for column in range(left, right + 1):
                    validations.setdefault(column, []).append((rule.get("type", "custom"), formula))
    return validations


def inspect_template(path):
    if path.suffix.casefold() != ".xlsm":
        raise ValueError("Use the original .xlsm template for the selected PC category.")
    with zipfile.ZipFile(path) as bundle:
        workbook = TemplateWorkbook(bundle)
        top = {}
        for row, cells in workbook.rows("Template"):
            if row > PRODUCT_ROW:
                break
            top[row] = cells
        product_type = top[PRODUCT_ROW].get("B")
        if product_type not in PRODUCT_TYPES:
            raise ValueError("B8 must select NOTEBOOK_COMPUTER or PERSONAL_COMPUTER in the user-supplied template.")
        field_definitions = definitions(workbook)
        visible_lists = visible_values(workbook, product_type)
        template_validations = validations_by_column(workbook)
        fields = {}
        prefilled_highlights = {}
        group = ""
        for column, label in top[4].items():
            group = top[3].get(column, group)
            if group not in SECTIONS:
                continue
            key = top[5].get(column, "")
            field_attribute = key.split("[", 1)[0]
            if field_attribute == "title_differentiation" and column in top[PRODUCT_ROW]:
                prefilled_highlights[f"{column}{PRODUCT_ROW}"] = top[PRODUCT_ROW][column]
            marketplace = re.search(r"\[marketplace_id=([^\]]+)\]", key)
            max_bytes = (
                GENERIC_KEYWORD_BYTE_LIMITS.get(marketplace[1])
                if field_attribute == "generic_keyword" and marketplace else None
            )
            definition = field_definitions.get(key)
            definition_match = "exact" if definition else "missing"
            if not definition:
                first_occurrence = re.sub(r"#\d+", "#1", key)
                first_definition = field_definitions.get(first_occurrence)
                if first_definition and first_definition["label"] == label:
                    definition, definition_match = first_definition.copy(), "repeated_field_reference"
                    if definition["requirement"] == "Required":
                        definition["requirement"] = "Review repeated entry"
            rules = template_validations.get(column_number(column), [])
            restrictions = tuple(dict.fromkeys(kind for kind, _ in rules))
            options = []
            option_source = None
            native_lists = [workbook.dropdown_values(formula, product_type) for kind, formula in rules if kind == "list"]
            reference_rows = visible_lists.get((group, label), [])
            if native_lists and all(choices == native_lists[0] for choices in native_lists) and native_lists[0]:
                options, option_source = list(dict.fromkeys(native_lists[0])), "Template dropdown"
            elif len(reference_rows) == 1:
                options, option_source = list(dict.fromkeys(reference_rows[0][1])), "Valid Values"
            fields[f"{column}{PRODUCT_ROW}"] = {
                "section": group,
                "label": label,
                "field_key": key,
                "filled_by": "user" if field_attribute in USER_FILLED_ATTRIBUTES else "assistant",
                "max_characters": LISTING_TEXT_LIMITS.get(field_attribute),
                "max_bytes": max_bytes,
                "required_by_workflow": field_attribute in REQUIRED_LISTING_FIELDS,
                "definition_match": definition_match,
                "definition": definition,
                "validation_types": restrictions,
                "option_source": option_source,
                "options": options,
                "valid_values_rows": [row for row, _ in reference_rows],
            }
        browse = {cells["A"]: cells["B"] for row, cells in workbook.rows("Browse Data") if row > 1 and "A" in cells and "B" in cells}
        return {"product_type": product_type, "product_row": PRODUCT_ROW, "note_row": PRODUCT_ROW + 1,
                "sections": SECTIONS, "browse_nodes": browse, "fields": fields,
                "prefilled_highlights": prefilled_highlights}


def gift_set_copy_errors(fields, values, phrase):
    literal_phrase = re.compile(r"\b" + re.escape(phrase) + r"\b", re.IGNORECASE)
    counts = {"product_description": 0, "bullet_point": 0}
    for address, field in fields.items():
        attribute = field["field_key"].split("[", 1)[0]
        value = values.get(address)
        if attribute in counts and isinstance(value, str):
            counts[attribute] += len(literal_phrase.findall(value))

    errors = []
    if counts["product_description"] != 1:
        errors.append(f'Product Description: use "{phrase}" exactly once for the confirmed gift set.')
    if counts["bullet_point"] != 1:
        errors.append(f'Bullet Points: use "{phrase}" exactly once across the five bullets for the confirmed gift set.')
    return errors


def check_plan(rules, plan):
    if not isinstance(plan, dict) or not isinstance(plan.get("values"), dict) or not isinstance(plan.get("candidates", {}), dict):
        raise ValueError('Use a JSON object with "values" and optional "candidates" objects keyed by row 8 cell.')
    values = {**rules.get("prefilled_highlights", {}), **plan["values"]}
    candidates = plan.get("candidates", {})
    fields = rules["fields"]
    sold_os = BRAND_RULES["soldOperatingSystem"]
    gift_suffix = gift_highlight_suffix(plan.get("giftSet"))
    model_numbers = tuple(
        str(values[address]).strip() for address, field in fields.items()
        if field["field_key"].split("[", 1)[0] in {"model_number", "part_number", "contribution_sku"}
        and values.get(address)
    )
    defaults = {}
    generated_title = None
    if "brand_title" in plan:
        generated_title = brand_title_copy(
            plan["brand_title"], sold_os, gift_suffix=gift_suffix, model_numbers=model_numbers
        )
        for attribute in ("item_name", "title_differentiation"):
            addresses = [
                address for address, field in fields.items()
                if field["filled_by"] == "assistant" and field["field_key"].split("[", 1)[0] == attribute
            ]
            if len(addresses) != 1:
                raise ValueError(f"The template must expose exactly one assigned {attribute} field")
            value_key = "item_name" if attribute == "item_name" else "item_highlight"
            defaults[addresses[0]] = generated_title[value_key]
    for address, field in fields.items():
        if field["filled_by"] == "assistant" and field["field_key"].split("[", 1)[0] == "operating_system":
            value = values.get(address)
            if value is None or (isinstance(value, str) and not value.strip()):
                defaults[address] = sold_os
    values = {**values, **defaults}
    errors, review, notes = [], [], {}
    listing_text, normalized_copy = {}, {}
    if gift_suffix:
        for attribute, label in (("item_name", "Item Name"), ("title_differentiation", "Item Highlight")):
            if not any(address in values and field["field_key"].split("[", 1)[0] == attribute
                       for address, field in fields.items()):
                errors.append(f"{label}: supply {label} or brand_title for the confirmed gift set.")
    for attribute, expected_count in REQUIRED_LISTING_FIELDS.items():
        count = sum(field["field_key"].split("[", 1)[0] == attribute for field in fields.values())
        if count != expected_count:
            errors.append(f"Template must expose {expected_count} {attribute} field(s) on row 8; found {count}.")
    generic_keyword_bytes = None
    for address, value in values.items():
        field = fields.get(address)
        if not field:
            errors.append(f"{address}: outside the three assigned sections on row 8.")
            continue
        if field["filled_by"] == "user":
            errors.append(f"{address} ({field['label']}): the user supplies this field.")
            continue
        if isinstance(value, str) and (value.startswith("=") or value != value.strip()):
            errors.append(f"{address}: provide a literal value without surrounding whitespace.")
            continue
        if type(value) not in {str, int, float} or value == "" or (isinstance(value, float) and not math.isfinite(value)):
            errors.append(f"{address}: provide an explicit nonblank text or numeric value.")
            continue
        attribute = field["field_key"].split("[", 1)[0]
        if attribute in {"item_name", "title_differentiation"} and generated_title is None and isinstance(value, str):
            if not gift_suffix and GIFT_LABEL_RE.search(" ".join(value.split())):
                errors.append(f"{address} ({field['label']}): the JTD suffix requires a verified giftSet.")
                continue
            normalized = clean_title_text(value, model_numbers)
            if not normalized or normalized.startswith("="):
                errors.append(f"{address} ({field['label']}): provide product copy without codes or the gift suffix.")
                continue
            if attribute == "title_differentiation" and gift_suffix:
                normalized += f" {gift_suffix}"
            if normalized != value:
                normalized_copy[address] = normalized
                value = normalized
        if attribute in {"bullet_point", "product_description", "title_differentiation"} and isinstance(value, str):
            try:
                formatted = format_product_description(value) if attribute == "product_description" else value
                normalized = normalize_windows_11(formatted, sold_os)
                if generated_title is not None and attribute == "product_description":
                    missing_software = [
                        name for name in (sold_os, BRAND_PRODUCTIVITY_SOFTWARE)
                        if name.casefold() not in normalized.casefold()
                    ]
                    if missing_software:
                        software_section = "Included Software" + DESCRIPTION_BREAK + "Includes "
                        normalized += DESCRIPTION_BREAK * 2 + software_section + " and ".join(missing_software) + "."
            except ValueError as error:
                errors.append(f"{address} ({field['label']}): {error}.")
                continue
            if normalized != value:
                normalized_copy[address] = normalized
                value = normalized
        if attribute == "generic_keyword":
            if not isinstance(value, str):
                errors.append(f"{address} (Generic Keyword): enter English search terms as text.")
            else:
                generic_keyword_bytes = len(value.encode("utf-8"))
                max_bytes = field["max_bytes"]
                if max_bytes is None:
                    errors.append(f"{address} (Generic Keyword): configure the verified byte limit for this marketplace.")
                elif generic_keyword_bytes > max_bytes:
                    errors.append(f"{address} (Generic Keyword): {generic_keyword_bytes} UTF-8 bytes exceeds the {max_bytes}-byte limit.")
                words = value.split(" ")
                if value != value.lower() or not all(word.isalnum() for word in words):
                    errors.append(f"{address} (Generic Keyword): use lowercase terms separated by single spaces.")
                elif len(words) != len({word.casefold() for word in words}):
                    errors.append(f"{address} (Generic Keyword): remove duplicate terms.")
        elif attribute == "bullet_point":
            try:
                split_bullet_point(value)
            except ValueError as error:
                errors.append(f"{address} (Bullet Point): {error}.")
        elif attribute == "operating_system" and value != sold_os:
            errors.append(f"{address} (Operating System): Brand listings require {sold_os} as the delivered edition.")
        elif attribute == "operating_system_family" and value != "Windows":
            errors.append(f"{address} (Operating System Family): use Windows for the delivered edition.")
        limit = field["max_characters"]
        if limit is not None:
            if not isinstance(value, str):
                errors.append(f"{address} ({field['label']}): enter text.")
            elif len(value) > limit:
                errors.append(f"{address} ({field['label']}): {len(value)} characters exceeds the {limit}-character limit.")
            else:
                listing_text[attribute] = value
        if field["options"] and str(value) not in field["options"]:
            errors.append(f"{address} ({field['label']}): value is outside {field['option_source']}.")
        if "list" in field["validation_types"] and field["option_source"] != "Template dropdown":
            review.append(f"{address} ({field['label']}): confirm the active Excel dropdown manually.")
        checks = field["validation_types"]
        if ("decimal" in checks or field["label"] in MEASUREMENT_UNITS) and type(value) not in {int, float}:
            errors.append(f"{address} ({field['label']}): enter a number and use the unit field separately.")
        if "whole" in checks and type(value) is not int:
            errors.append(f"{address} ({field['label']}): enter an integer.")
        if field["definition"] is None:
            review.append(f"{address} ({field['label']}): confirm the field definition manually.")
    if "item_name" in listing_text:
        if generated_title is None:
            color_field = "Item Highlight" if gift_suffix else "Item Name"
            review.append(f"{color_field}: confirm the exact manufacturer color name for this sold model before delivery.")
            review.append("Manual title: confirm the model's audience and check for Business & Student or Gaming "
                          "once in Item Name or at the start of Item Highlight.")
        elif not plan["brand_title"].get("audience", "").strip():
            review.append("Verify the model's primary use and set brand_title.audience to business or gaming before delivery.")
    if description := listing_text.get("product_description"):
        sections = description.split(DESCRIPTION_BREAK * 2)
        if len(sections) < 2 or any(DESCRIPTION_BREAK not in section for section in sections[1:]):
            review.append("Product Description: put each short heading on its own line above its text and leave a blank line between sections.")
    for address, field in fields.items():
        if field["filled_by"] == "user":
            continue
        definition = field["definition"]
        if address not in values:
            if field["required_by_workflow"]:
                errors.append(f"{address} ({field['label']}): required by the Brand Listing workflow and missing from the plan.")
            elif field["definition_match"] == "exact" and definition["requirement"] == "Required":
                errors.append(f"{address} ({field['label']}): required by Data Definitions and missing from the plan.")
    addresses_by_label = {}
    for address, field in fields.items():
        addresses_by_label.setdefault(field["label"], address)
    if "item_name" in listing_text:
        ram = TITLE_RAM_RE.search(listing_text["item_name"])
        technology = values.get(addresses_by_label.get("RAM Memory Technology"))
        installed = values.get(addresses_by_label.get("RAM Memory Installed"))
        unit = values.get(addresses_by_label.get("RAM Memory Installed Size Unit"))
        if not ram:
            issues = errors if "RAM Memory Technology" in addresses_by_label else review
            issues.append("Item Name: include the verified installed capacity and memory type together, e.g. 16GB LPDDR5X.")
        else:
            if technology and ram[3].casefold() != str(technology).casefold():
                errors.append("Item Name: memory type must match RAM Memory Technology.")
            if installed and unit:
                units = {"bytes": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3, "tb": 1024**4}
                scale = units.get(str(unit).casefold())
                if (scale and re.fullmatch(r"\d+(?:\.\d+)?", str(installed))
                        and float(installed) * scale != float(ram[1]) * units[ram[2].casefold()]):
                    errors.append("Item Name: capacity must match RAM Memory Installed.")
    for quantity_label, (unit_label, required_unit) in MEASUREMENT_UNITS.items():
        quantity = addresses_by_label.get(quantity_label)
        unit = addresses_by_label.get(unit_label)
        if quantity in values and values.get(unit) != required_unit:
            errors.append(f"{unit}: Data Definitions requires {required_unit} for {quantity_label} in {quantity}.")
        if unit in values and quantity not in values:
            errors.append(f"{unit}: the unit needs a corresponding numeric value in {quantity}.")
    for address, evidence in candidates.items():
        field = fields.get(address)
        if (
            not field or field["filled_by"] == "user" or address not in values
            or not isinstance(evidence, str) or not evidence.strip()
        ):
            errors.append(f"{address}: a candidate needs an assigned field value and an evidence note.")
            continue
        column = REFERENCE_RE.fullmatch(address)[1]
        notes[f"{column}{rules['note_row']}"] = f"候选 · 待确认 | {evidence.strip()}"
        review.append(f"{address} ({field['label']}): resolve the candidate before Amazon submission.")
    if gift_suffix:
        errors.extend(gift_set_copy_errors(fields, {**values, **normalized_copy}, GIFT_POLICY["listingPhrase"]))
        highlight = listing_text.get("title_differentiation")
        if highlight and (not highlight.endswith(" " + gift_suffix) or len(GIFT_LABEL_RE.findall(highlight)) != 1):
            errors.append("Item Highlight: end with the verified JTD gift suffix exactly once.")
    if GIFT_LABEL_RE.search(listing_text.get("item_name", "")):
        errors.append("Item Name: keep the bundle label in Item Highlight only.")
    title_check = (
        f'Check the color in Item Highlight and verify it ends exactly once with "{gift_suffix}".'
        if gift_suffix else "Read back Item Name and verify the exact manufacturer color."
    )
    status = "errors_found" if errors else "review_required" if review else "checked_rules_pass"
    report = {"status": status, "errors": errors, "review": review, "notes_below": notes,
            "defaults_applied": defaults, "normalized_copy": normalized_copy,
            "generic_keyword_bytes": generic_keyword_bytes,
            "remaining_check": f"{title_check} Verify Item Name (75) and Item Highlight (125) including spaces. "
                               "Check for Business & Student or Gaming once in Item Name or at the start of Item Highlight. "
                               "Keep computer model numbers out of both. Review description section breaks, Windows 11 Pro wording, keyword relevance, and all five bold bullet headings in Excel. Then check conditional requirements, Excel validation, and seller-owned fields."}
    if generated_title is not None:
        report["brand_title"] = generated_title
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path, help="The original notebook or desktop .xlsm template")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--field", action="append", help="Return rules for a specific cell such as L8 (repeatable)")
    mode.add_argument("--check", type=Path, help="Check a JSON fill plan without modifying the template")
    mode.add_argument("--brand-title", type=Path, help="Preview Brand copy from a product JSON or a fill plan with giftSet")
    args = parser.parse_args()
    try:
        rules = inspect_template(args.template)
        if args.brand_title:
            data = json.loads(args.brand_title.read_text(encoding="utf-8-sig"))
            report = preview_brand_title(data)
        elif args.check:
            report = check_plan(rules, json.loads(args.check.read_text(encoding="utf-8-sig")))
        else:
            if args.field:
                requested = [cell.upper() for cell in args.field]
                rules["fields"] = {cell: rules["fields"][cell] for cell in requested}
            report = rules
    except (KeyError, ValueError, OSError, ET.ParseError, zipfile.BadZipFile) as error:
        parser.exit(2, f"Cannot read template or plan: {error}\n")
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 1 if args.check and report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
