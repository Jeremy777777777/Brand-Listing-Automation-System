# Local inputs and outputs

Use the original Excel template for your intended product type, a JSON fill plan based on verified facts, and a fresh output path. Run these commands from the repository root with Python 3.10 or later.

```bash
python scripts/amazon_template_rules.py "<original template.xlsm>" --check "<input.json>"
python scripts/build_local_listing.py "<original template.xlsm>" "<input.json>" "<output>/<product-id>_BRAND_LISTING.xlsm"
```

The plan has a `values` object keyed by cells on the product row. An optional `candidates` object records the evidence for values that require review. See [the Excel template guide](docs/amazon-excel-template-guide.md) and use the matching notebook or desktop template.

The builder writes a new workbook and a `.qa.json` report. It preserves VBA, the other workbook parts and user-owned fields, then reads back the new cells. Review the remaining checks in the report before releasing the workbook.

For images, provide matching local hardware sources and the requested scope and follow the [image workflow](README.md) and [badge rules](docs/main-image-badges.md). Keep all artifacts in the working folder until the chosen delivery destination confirms the complete upload. A person or tool with access to that destination can then archive the results.
