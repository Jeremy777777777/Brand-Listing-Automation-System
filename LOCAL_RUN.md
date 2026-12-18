# Local inputs and outputs

Use the original Excel template for your intended product type, a JSON fill plan based on verified facts, and a fresh output path. Run these commands from the repository root with Python 3.10 or later.

```bash
python scripts/amazon_template_rules.py "<original template.xlsm>" --check "<input.json>"
python scripts/build_local_listing.py "<original template.xlsm>" "<input.json>" "<output>/<product-id>_BRAND_LISTING.xlsm"
```

The plan has a `values` object keyed by cells on the product row. The checker and builder supply `Windows 11 Pro` for a missing or blank Operating System entry. The builder writes it to the workbook and reads the field back. The QA report records the automatic fill in `defaults_applied`. Include the required `Generic Keyword` and all five Bullet Points. Start each bullet value with the literal `• ` and follow it with a short heading, a colon, and the benefit. An optional `candidates` object records evidence for values that require review. See [the Excel template guide](docs/amazon-excel-template-guide.md) and use the matching notebook or desktop template.

Write Product Description in short sections with each heading on its own line and a blank line between sections. Use JSON `\n` for a line break and `\n\n` for a section break in the fill plan. The builder writes these as Amazon's `</br>` line-break tags. Use `Windows 11 Pro` whenever Item Highlight, Product Description, or Bullet Points mention the seller-delivered Windows 11 system. The checker flags other editions in all three fields. The QA report shows the exact normalized text under `normalized_copy` when the checker has converted line breaks or spelling.

The builder reads back the saved description, native bold bullet headings and their text. It preserves VBA, the other workbook parts and user-owned fields. The `.qa.json` report records the Generic Keyword byte count. Review the saved Item Highlight, description structure, bullet headings, keyword relevance and remaining checks before release. Use the [Drive review and delivery procedure](README.md#review-and-delivery) to replace the active workbook in place and retire superseded copies after verifying the replacement.

For images, record the intended variation group and its common hardware evidence. Use the group's verified shared functions for hardware claims. Place the seller-provided Windows 11 Pro and Microsoft Office badges from the plan in both enhanced main images. On Enhanced Front, include the verified CPU and GPU family logos without exact models and use a transparent Office logo without a frame. Deliver that PNG to the Virtual ID’s `02_IMAGES/brand/with office/` folder. Follow the [image workflow](README.md) and [badge rules](docs/main-image-badges.md). Prepare a [gallery brief](docs/listing-gallery-plan.md) and run `python scripts/listing_gallery_plan.py --brief <gallery-brief.json> --output <gallery-plan.json>` before producing the requested slots. Keep all artifacts in the working folder until the chosen delivery destination confirms the complete upload. A person or tool with access to that destination can then archive the results.
