"""Build a new original-brand listing from a validated local row-8 plan."""
import argparse
from copy import copy
import json
from pathlib import Path
from xml.dom import minidom
from xml.etree import ElementTree as ET
from xml.parsers.expat import ExpatError
from zipfile import BadZipFile, ZipFile

from amazon_template_rules import (
    REFERENCE_RE, TemplateWorkbook, cell_text, check_plan, inspect_template, reference_parts,
    split_bullet_point,
)


def child_elements(parent, name):
    return [node for node in parent.childNodes if node.nodeType == node.ELEMENT_NODE and node.localName == name]


def worksheet_with_values(sheet, values, bullet_addresses=()):
    document = minidom.parseString(sheet)
    try:
        root = document.documentElement
        namespace = root.namespaceURI

        def element(name):
            tag = f"{root.prefix}:{name}" if root.prefix else name
            return document.createElementNS(namespace, tag)

        def text_element(value):
            text = element("t")
            text.setAttribute("xml:space", "preserve")
            text.appendChild(document.createTextNode(value))
            return text

        data = child_elements(root, "sheetData")[0]
        rows = {int(row.getAttribute("r")): row for row in child_elements(data, "row")}
        for address, value in values.items():
            column, row_number = reference_parts(address)
            row = rows.get(row_number)
            if row is None:
                row = element("row")
                row.setAttribute("r", str(row_number))
                following = next((rows[index] for index in sorted(rows) if index > row_number), None)
                data.insertBefore(row, following)
                rows[row_number] = row
            cells = child_elements(row, "c")
            cell = next((existing for existing in cells if existing.getAttribute("r") == address), None)
            if cell is None:
                cell = element("c")
                cell.setAttribute("r", address)
                following = next((existing for existing in cells
                                  if reference_parts(existing.getAttribute("r"))[0] > column), None)
                row.insertBefore(cell, following)
            if child_elements(cell, "f"):
                raise ValueError(f"{address} contains a formula in the supplied template")
            for node in child_elements(cell, "v") + child_elements(cell, "is"):
                cell.removeChild(node)
            extension = next(iter(child_elements(cell, "extLst")), None)
            if isinstance(value, str):
                cell.setAttribute("t", "inlineStr")
                inline = element("is")
                if address in bullet_addresses:
                    heading, body = split_bullet_point(value)
                    heading_run = element("r")
                    properties = element("rPr")
                    properties.appendChild(element("b"))
                    heading_run.appendChild(properties)
                    heading_run.appendChild(text_element(heading))
                    inline.appendChild(heading_run)
                    body_run = element("r")
                    body_run.appendChild(text_element(body))
                    inline.appendChild(body_run)
                else:
                    inline.appendChild(text_element(value))
                cell.insertBefore(inline, extension)
            else:
                cell.setAttribute("t", "n")
                number = element("v")
                number.appendChild(document.createTextNode(str(value)))
                cell.insertBefore(number, extension)
        return document.toxml(encoding="utf-8")
    finally:
        document.unlink()


def build(template, input_plan, output):
    if output.suffix.lower() != ".xlsm" or output.resolve() == template.resolve():
        raise ValueError("Choose a new .xlsm output path")
    rules = inspect_template(template)
    report = check_plan(rules, input_plan)
    if not input_plan["values"] or report["errors"]:
        raise ValueError("\n".join(report["errors"]) or "Supply at least one assigned field")
    values = {
        **input_plan["values"],
        **report["defaults_applied"],
        **report["normalized_copy"],
        **report["notes_below"],
    }
    bullet_addresses = {
        address for address, field in rules["fields"].items()
        if field["field_key"].startswith("bullet_point[")
    }
    report_path = output.with_suffix(".qa.json")
    if output.exists() or report_path.exists():
        raise FileExistsError("Choose new output and QA paths")
    output.parent.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        with ZipFile(template) as original:
            sheet_path = TemplateWorkbook(original).sheet_paths["Template"]
            updated = worksheet_with_values(original.read(sheet_path), values, bullet_addresses)
            with output.open("xb") as buffer:
                created.append(output)
                with ZipFile(buffer, "w") as package:
                    package.comment = original.comment
                    for member in original.infolist():
                        package.writestr(copy(member), updated if member.filename == sheet_path else original.read(member))
            with ZipFile(output) as package:
                reopened = TemplateWorkbook(package)
                rows = dict(reopened.rows("Template"))
                for address, value in values.items():
                    _, row = reference_parts(address)
                    column = REFERENCE_RE.fullmatch(address)[1]
                    if rows[row].get(column) != str(value):
                        raise ValueError(f"Workbook readback failed for {address}")
                row = reopened.sheet("Template").find(f"./{{*}}sheetData/{{*}}row[@r='{rules['product_row']}']")
                saved_bullets = {cell.get("r"): cell for cell in row.findall("./{*}c") if cell.get("r") in bullet_addresses}
                for address in sorted(bullet_addresses):
                    heading, body = split_bullet_point(values[address])
                    runs = saved_bullets[address].findall("./{*}is/{*}r")
                    if (
                        len(runs) != 2 or cell_text(runs[0], []) != heading or cell_text(runs[1], []) != body
                        or runs[0].find("./{*}rPr/{*}b") is None or runs[1].find("./{*}rPr/{*}b") is not None
                    ):
                        raise ValueError(f"Bold bullet heading readback failed for {address}")
                for name in original.namelist():
                    if name != sheet_path and original.read(name) != package.read(name):
                        raise ValueError(f"Unexpected change to workbook part {name}")
        with report_path.open("x", encoding="utf-8") as result:
            created.append(report_path)
            json.dump(report, result, ensure_ascii=False, indent=2)
            result.write("\n")
    except Exception:
        for file in created:
            file.unlink(missing_ok=True)
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        report = build(args.template, plan, args.output)
    except (ValueError, KeyError, OSError, BadZipFile, ET.ParseError, ExpatError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps({"status": report["status"], "output": str(args.output)}))


if __name__ == "__main__":
    main()
