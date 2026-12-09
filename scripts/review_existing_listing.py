"""Inventory prior Listing values for review against the current product and template."""

import argparse
import json
import math
import posixpath
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from amazon_template_rules import (
    REFERENCE_RE,
    SECTIONS,
    USER_FILLED_ATTRIBUTES,
    TemplateWorkbook,
    cell_text,
    inspect_template,
)


DRAFT_SHEETS = ("Product Details", "Offer", "Safety&Compliance")
DRAFT_ROWS = ("Field / Attribute", "Definition", "Value", "Status", "Source")
CANDIDATE_ROWS = ("Value Candidate", "Value Candidate Source")
DEFERRED_LABELS = {"product id", "product id type", "warranty description"}


def worksheet_rows(workbook, sheet, last_row):
    return {
        int(row.get("r")): {
            REFERENCE_RE.fullmatch(cell.get("r"))[1]: cell for cell in row.findall("./{*}c")
        }
        for row in workbook.sheet(sheet).findall("./{*}sheetData/{*}row")
        if int(row.get("r")) <= last_row
    }


def literal(cell, workbook):
    if cell is None:
        return None
    kind = cell.get("t", "n")
    if cell.find("./{*}f") is not None or kind == "e":
        return None
    value = cell_text(cell, workbook.shared_strings)
    if value == "":
        return None
    if kind == "b":
        return value == "1"
    if kind == "n" and cell.find("./{*}v") is not None:
        try:
            return int(value)
        except ValueError:
            number = float(value)
            return number if math.isfinite(number) else None
    return value


def template_notes(workbook):
    directory, filename = posixpath.split(workbook.sheet_paths["Template"])
    relationships = posixpath.join(directory, "_rels", filename + ".rels")
    if relationships not in workbook.bundle.namelist():
        return {}
    notes = {}
    for relationship in workbook.xml(workbook.bundle, relationships):
        if not relationship.get("Type", "").endswith("/comments"):
            continue
        target = relationship.get("Target")
        path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join(directory, target))
        for note in workbook.xml(workbook.bundle, path).findall(".//{*}comment"):
            notes[note.get("ref")] = cell_text(note, [])
    return notes


def amazon_baseline(workbook, source_row):
    rows = worksheet_rows(workbook, "Template", source_row + 1)
    notes = template_notes(workbook)
    prior = []
    section = ""
    for column in rows.get(4, {}):
        values = {row: literal(columns.get(column), workbook) for row, columns in rows.items() if row in (3, 4, 5, source_row, 9)}
        section = values.get(3) or section
        key = values.get(5)
        if section not in SECTIONS or not isinstance(key, str) or not key:
            continue
        if key.split("[", 1)[0] in USER_FILLED_ATTRIBUTES:
            continue
        address = f"{column}{source_row}"
        value = values.get(source_row)
        review_note = notes.get(address)
        if source_row == 8 and not literal(rows.get(9, {}).get("B"), workbook):
            review_note = review_note or notes.get(f"{column}9")
            below = values.get(9)
            if isinstance(below, str) and below.casefold().startswith(("候选", "candidate", "not confirmed")):
                review_note = review_note or below
        source_cell = rows.get(source_row, {}).get(column)
        unreadable = source_cell is not None and (
            source_cell.find("./{*}f") is not None or source_cell.get("t") == "e"
        )
        prior.append({
            "section": section,
            "field_key": key,
            "label": values.get(4),
            "cell": address,
            "previous_value": value,
            "previous_note": review_note,
            "source_status": source_status(value, review_note, unreadable),
        })
    if not prior:
        raise ValueError("The Amazon Template sheet has no recognized row-5 field keys in the assigned sections.")
    return prior


def source_status(value, note, unreadable):
    if unreadable:
        return "formula_or_error"
    if note:
        return "note_requires_review"
    return "blank" if value is None else "value"


def draft_baseline(workbook):
    result = []
    for sheet in DRAFT_SHEETS:
        rows = worksheet_rows(workbook, sheet, 7)
        headings = tuple(literal(rows.get(row, {}).get("A"), workbook) for row in range(1, 8))
        if headings[:5] != DRAFT_ROWS or headings[5:] not in (CANDIDATE_ROWS, (None, None)):
            raise ValueError(f"Unrecognized field, evidence or candidate rows on {sheet}.")
        if sheet == "Offer":
            continue
        for column, cell in rows.get(1, {}).items():
            label = literal(cell, workbook)
            if column == "A" or not isinstance(label, str) or label.strip().casefold() in DEFERRED_LABELS:
                continue
            value, status, evidence, candidate, candidate_source = (
                literal(rows.get(row, {}).get(column), workbook) for row in range(3, 8)
            )
            result.append({
                "sheet": sheet,
                "label": label,
                "value_cell": f"{column}3",
                "previous_value": value,
                "previous_status": status,
                "previous_source": evidence,
                "previous_candidate": candidate,
                "previous_candidate_source": candidate_source,
                "review_required": True,
            })
    if not result:
        raise ValueError("The Listing Draft has no recognized technical fields.")
    return result


def compare_amazon_fields(prior, rules):
    source_keys = defaultdict(list)
    target_keys = defaultdict(list)
    for field in prior:
        source_keys[field["section"], field["field_key"]].append(field)
    for address, field in rules["fields"].items():
        if field["filled_by"] == "assistant":
            target_keys[field["section"], field["field_key"]].append(address)

    result = []
    for address, field in rules["fields"].items():
        if field["filled_by"] != "assistant":
            continue
        key = field["section"], field["field_key"]
        matches = source_keys[key]
        unique_match = key[1] and len(matches) == len(target_keys[key]) == 1
        previous = matches[0] if unique_match else None
        value = previous["previous_value"] if previous else None
        findings = []
        if not key[1] or len(matches) > 1 or len(target_keys[key]) > 1:
            findings.append("ambiguous_field_key")
        elif not previous:
            findings.append("missing_from_source")
        elif previous["source_status"] != "value":
            findings.append(previous["source_status"])
        if value is not None and field["options"] and str(value) not in field["options"]:
            findings.append("outside_current_allowed_values")
        if "list" in field["validation_types"] and field["option_source"] != "Template dropdown":
            findings.append("inspect_active_dropdown")
        limit = field["max_characters"]
        if value is not None and limit is not None and (not isinstance(value, str) or len(value) > limit):
            findings.append("check_text_length_or_type")
        if value is None and (field["definition"] or {}).get("requirement") == "Required":
            findings.append("required_value_needs_evidence")
        result.append({
            "target_cell": address,
            "section": field["section"],
            "label": field["label"],
            "field_key": field["field_key"],
            "source": previous,
            "source_cells_with_key": [match["cell"] for match in matches],
            "findings": findings,
            "review_required": True,
        })
    unmapped = [
        field for field in prior if (field["section"], field["field_key"]) not in target_keys
    ]
    return {"fields": result, "source_only_fields": unmapped}


def review(source, template=None, source_row=8):
    if source.suffix.casefold() not in (".xlsx", ".xlsm"):
        raise ValueError("Use the original Excel .xlsx or .xlsm file.")
    if source_row < 8:
        raise ValueError("The Amazon source product row must be 8 or later.")
    with ZipFile(source) as bundle:
        workbook = TemplateWorkbook(bundle)
        formats = set(workbook.sheet_paths)
        if "Template" in formats:
            kind = "amazon_template"
            prior = amazon_baseline(workbook, source_row)
            report = {"fields": prior} if template is None else compare_amazon_fields(prior, inspect_template(template))
        elif set(DRAFT_SHEETS) <= formats:
            if source_row != 8:
                raise ValueError("--source-row applies only to Amazon Template workbooks.")
            kind = "listing_draft"
            report = {"fields": draft_baseline(workbook)}
            if template is not None:
                report["target_field_mapping"] = "review_definitions_and_map_manually"
                report["target_product_type"] = inspect_template(template)["product_type"]
        else:
            raise ValueError("Expected an Amazon Template sheet or a Listing Draft with the three standard data sheets.")
    return {"source_format": kind, "status": "evidence_review_required", **report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--template", type=Path, help="Current Amazon .xlsm for the original-brand listing")
    parser.add_argument("--source-row", type=int, default=8, help="Selected product row in an Amazon source workbook")
    args = parser.parse_args()
    try:
        report = review(args.source, args.template, args.source_row)
    except (KeyError, ValueError, OSError, BadZipFile, ET.ParseError) as error:
        parser.exit(2, f"Cannot review existing listing: {error}\n")
    print(json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
