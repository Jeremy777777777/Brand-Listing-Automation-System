# PC Listing Workflow Original Plan

This project creates listings for original manufacturer configurations from brands such as Dell, HP, and Lenovo. The workflow starts with a product Virtual ID and produces one listing Excel covering the assigned sections and 11 standard product images, plus a separate gift-set front and Gift Set introduction image for confirmed five-piece offers. The workflow verifies the original hardware configuration before research or image generation begins. Brand offers include seller-provided **Windows 11 Pro** and **Microsoft Office**. The two enhanced main images show both software badges alongside verified features shared by the intended variations. Each Virtual ID has one standard Enhanced Front with the verified CPU and GPU family logos and a frameless Office logo. Once the complete base gallery is approved and saved, deliver separate versions with the computer manufacturer’s logo for applicable images.

## Workflow

```mermaid
flowchart TD
    A(["Input · Product Virtual ID"]) --> B["Look up the Virtual ID in ERP<br/>and lock in the product record"]
    B --> S["Select one Service Tag from the product record"]
    S --> C["Check the configuration by serial number<br/>Check 2–3 more if the first lookup is insufficient"]
    C --> V["Choose required checks by PC type<br/>Tower or Mini: 3 fields · Laptop or All-in-One: 5 fields"]
    V --> D{"Do all applicable fields match?"}
    D -->|Mismatch or unable to verify| E["Pause for review<br/>A person manually checks the configuration"]
    D -->|All applicable fields match| F{"1. Classify by PC type"}
    E -->|Actual configuration confirmed| R["Resume using the reviewer-confirmed configuration"]
    R --> F
    F -->|2-in-1 or standard laptop| G["Laptop category"]
    F -->|All-in-One, Tower, or Mini| H["Desktop category"]
    G --> X{"Image update with a completed brand Excel<br/>and unchanged listing information?"}
    H --> X
    X -->|Yes| Y["Reuse the completed Brand Excel<br/>Confirm the model’s Business or Gaming audience for images"]
    X -->|No| J{"2. Research the model’s primary use"}
    J -->|Business| K["Use Business & Student"]
    J -->|Gaming| L["Use Gaming"]
    K --> I["Fill the three assigned Excel sections<br/>Explain candidate values for unverified required fields"]
    L --> I
    I --> Q["Check the title, use cases, verified benefits, and five distinct bullets<br/>Review Item Highlight, Windows 11 Pro, formatting, and Generic Keyword"]
    Q -->|Pass| U["Deliver the current .xlsm to 01_LISTING<br/>Use the existing Drive file ID for revisions"]
    U --> Z["Pick reference candidates by audience, computer type, and image topic<br/>and build the per-image plan with exact-model evidence"]
    Y --> Z
    Z --> M["Generate the base gallery · 3 Main Images and PT01–PT08"]
    M --> P["Review each base image and preserve factory marks and required badges"]
    P -->|Images that meet requirements| W["Upload Enhanced Front to 02_IMAGES/brand/with office<br/>Upload other Brand images to 02_IMAGES/brand"]
    P -->|Missing exact-model imagery| AA["Tell the user which image is pending"]
    AA -->|User provides a source or requests deeper research| Z
    W --> GIFT{"Five-piece accessory set confirmed<br/>for this Virtual ID?"}
    GIFT -->|Yes · Standard front approved and saved| GS{"Which set is confirmed?"}
    GS -->|Cable| GF["Place the approved gift group next to the computer"]
    GS -->|Stylus Pen| GT["Verify shared touchscreen support<br/>Place four items in the box and touch the screen with the separate pen"]
    GT --> GW
    GF --> GW["Review and upload the new PNG<br/>to 02_IMAGES/brand/with gift set"]
    GW --> GI["Apply the approved introduction text to the matching five-piece artwork<br/>Match the background to the same model's gallery"]
    GI --> GL["Review and save a separate introduction PNG<br/>in the same with gift set folder"]
    GL --> N["Verify the complete approved baseGallery in its original folders"]
    GIFT -->|No| N
    N --> O["Create withLogo copies for applicable images<br/>Start with eligible gift fronts and keep variants separate"]
    O --> ORV["Review each logo copy and verify upload readiness"]
    ORV --> OD(["Upload to 02_IMAGES/brand/with logo<br/>Verify saved copies and compare with originals"])
```

## Product identification

1. Open the [PC Virtual Products page](https://dev.mystore123.com/computers/virtual?s=-createdAt) in the ERP.
2. Enter the full Virtual ID in the **Search** box at the top of the page and press **Enter**. Supported formats include `VL-XXXX`, `VD-XXXX`, and `VA-XXXX`.
3. Click the Virtual ID in the result that exactly matches the input. Open the product details and use the displayed configuration as the starting point for verification.

A manual test with an existing laptop record confirmed that the search returned the matching Virtual ID and that the product details displayed its configuration.

## Serial number lookup and selection

1. On the matching ERP product's **Overview** tab, find the **Serial Numbers** table. Read the serial numbers from the **Service Tag** column.
2. Start with one Service Tag associated with the Virtual ID. A currently fulfillable unit or a previously fulfilled unit can be used.
3. If the first serial-number lookup provides too little information for the configuration check, query two or three additional distinct Service Tags associated with the same Virtual ID, as available.

The Serial Numbers table and Service Tag column were verified on a live ERP product record.

## Configuration verification

Compare the ERP product record with the configuration obtained through the serial-number lookup. Use the PC type to determine which fields to check. Proceed when all applicable fields match or when the reviewer has verified the actual configuration.

| PC type | Required fields |
| --- | --- |
| 2-in-1 laptop, standard laptop, or All-in-One | Screen size, color, CPU, GPU, and maximum display resolution |
| Tower or Mini | Color, CPU, and GPU |

For a Tower or Mini, skip both screen size and maximum display resolution even when the specifications list a maximum resolution for an external display.

If any required field differs or cannot be verified, pause for manual review. Once the reviewer confirms the actual configuration, use the reviewer-confirmed values for the current run and resume classification. The user updates the ERP record manually as a separate step.

## Classification and research

| PC type | Excel template | Image style options |
| --- | --- | --- |
| 2-in-1 laptop or standard laptop | `NOTEBOOK_COMPUTER - Expanded.xlsm` | Laptop Business or Laptop Gaming |
| All-in-One, Tower, or Mini | `PERSONAL_COMPUTER - Expanded.xlsm` | Desktop Business or Desktop Gaming |

Choose the Excel template by PC type, then research the specific PC and complete the workbook. Start each run from a copy of the matching Expanded `.xlsm` working template. Both Expanded templates retain the original Amazon workbook rules and already show the assigned columns, including all five Bullet Point columns. In either workbook, consult `Data Definitions` and `Valid Values` for field guidance. Preserve the selected Amazon template’s workbook structure and existing field validation. Save the completed workbook in the original `.xlsm` format for use in the Amazon listing interface.

On the `Template` sheet, the listing assistant fills only the assigned fields in **Product Identity**, **Product Details**, and **Safety & Compliance**. The user supplies `Product Id Type` (`J8`) and `Product Id` (`K8`), including any UPC or Amazon ASIN, as well as fields outside the assigned sections. The user handles price, inventory, and similar sales information in a separate file.

Generate the full review title, `Item Name` (`G8`) and `Item Highlight` (`H8`) from `brand_title`. Use the marketed series name in `brand_title.model` and retain CPU names and short model numbers such as `386H`, `258V` and `445`. For Snapdragon processors, omit only the long code so `Snapdragon X Plus X1P-42-100` appears as `Snapdragon X Plus`. Exclude computer model numbers, part numbers and SKUs from all three texts. Pass `brand_title.model_number` separately to remove a code from older copy. Preserve the template’s Model Number field. Keep the verified `brand_title.color`, **Windows 11 Pro** and **Microsoft 365** in the full review title and `H8`. Fill the Color attribute with the matching supported value and flag unmatched dropdown colors for review.

Before writing the title, verify the exact model's primary use. Set `brand_title.audience` to `business` for **Business & Student** or `gaming` for **Gaming**. For every Brand computer type and offer, include the phrase once in the full review title and once across `G8` and `H8`. A series such as `TUF Gaming A15` already includes `Gaming`. Try `G8` first and shorten optional wording. If the phrase still cannot fit, keep the configuration and color placement and begin `H8` with the phrase followed by a comma and a space.

Every `G8` must include the installed memory capacity and verified type. Verify `brand_title.memory_type` against the sold configuration independently of upgradeability. For example, use `16GB LPDDR5X` for fixed LPDDR5X memory and `16GB DDR5 RAM` for replaceable DDR5 memory. If space is tight, shorten optional wording or omit the word `RAM`. Keep the capacity and type together in `G8` even when `H8` has room.

Keep `G8` within 75 characters including spaces. Lead with the brand and series, add the display or form factor as space permits, then list the CPU model and installed RAM and SSD. For standard offers, reserve space for the full manufacturer color in `G8`. For verified five-piece offers, put the color in `H8` instead and reserve 32 of its 125 characters for a space and the exact ending `w/ JTD 5-Piece Accessory Bundle`. Use the remaining space for important verified features after accounting for the color and software. Use the suffix once in `H8` only. Omit it entirely for offers without a confirmed set. [Brand title workflow and examples](docs/amazon-excel-template-guide.md#商品标题与-item-highlight) · [Amazon US title and highlight policy](https://sellercentral.amazon.com/seller-forums/discussions/t/2f40628c-eb97-4b24-b983-cb1e331e06dc)

Write `Product Description` (`AF8`) in short English sections. Put each heading on its own line above the body and leave a blank line between sections. Use the exact model's verified features to explain how buyers can use it. Organize the sections around relevant tasks such as comparing documents, presenting from a convertible, or connecting a monitor at a compact desk. Mention a verified CPU or GPU when it clarifies a practical benefit. Include the seller-provided software in its own section. The builder stores Amazon's `</br>` line breaks in the same cell and checks the resulting text against the 2,000-character project cap. Follow any stricter limit for the category. [Amazon Product Detail Page Rules](https://sellercentral.amazon.com/help/hub/reference/external/G200390640) · [Amazon listing guidance](https://sellercentral.amazon.com/seller-forums/discussions/t/5477ea7e-c310-4c7d-be0c-d4e7ea845ee9)

Write five English Bullet Points in `AG8:AK8`. Begin each cell with the literal `•` followed by a space. Use a short heading followed by a colon and the benefit, and apply native Excel bold to the heading. Lead with the strongest verified buying reason and give each remaining bullet a different benefit of this model. Use proven features such as display usability, portability, input, privacy, and connections. Keep installed RAM and SSD details in the applicable title and specification fields. A verified CPU or GPU model can support a bullet when its relevance to the buyer's task is clear. Review the saved bullets for distinct benefits and evidence before delivery. The user fills all `Warranty Description` entries in the workbook’s Safety & Compliance section. [Amazon US bullet point guidance](https://sellercentral.amazon.com/help/hub/reference/external/GX5L8BF8GLMML6CX?language=en_us)

For a confirmed five-piece offer, record the evidence for the exact Virtual ID in the fill plan’s top-level `giftSet` (`id` = `five-piece-accessory-set`, `status` = `verified`). Both `jtd` and `jtd-stylus` use the same `H8` suffix, as do verified records without a variant. Use `a set of five accessories` once in Product Description and once in one relevant Bullet Point. Refer to the set as a whole without naming the individual accessories. Check both mentions in the saved workbook before delivery. [Gift set copy and fill-plan check](docs/amazon-excel-template-guide.md#五件赠品文案)

Fill `Generic Keyword` (`AL8` in both current templates) for every Brand Listing workbook, including when Data Definitions labels it Optional. Use deduplicated English shopper search terms backed by the verified product and its suitable uses. Prioritize relevant synonyms, abbreviations, and search phrases missing from the title and bullets. Use lowercase text with single spaces. Aim to use as much of the verified marketplace budget as the relevant terms support. For Amazon US, keep the full cell at **249 UTF-8 bytes or fewer**, including spaces in the workbook check. Leave out brand names, ASINs, product identifiers, promotional words, and unsupported terms. [Amazon US search term guidance](https://sellercentral.amazon.com/help/hub/reference/external/G23501)

Every Brand offer ships with the seller-provided **Windows 11 Pro**. Use that exact display name whenever Item Highlight, Product Description, or Bullet Points mention Windows 11. When the system is the topic, use **Windows 11 Pro** as the section or bullet heading. The checker normalizes general Windows 11 mentions and flags other editions in all three fields. The Brand workbook builder also fills **Operating System** with `Windows 11 Pro` whenever the input field is missing or blank, including when the template has an older prefill. Operating System Family, if supplied, uses `Windows`. Keep factory OS specifications in the research evidence. Verify each variation’s actual hardware for its own workbook. Check each proposed value against the field definition and the active template’s allowed values before filling. The [Amazon Excel template guide](docs/amazon-excel-template-guide.md) covers both templates. Run the [template checker](scripts/amazon_template_rules.py) on the JSON fill plan and follow the [local build and review steps](LOCAL_RUN.md) to verify the saved workbook before delivery.

If a required field in any assigned section, including Safety & Compliance, cannot be verified after research, enter the best-supported candidate in the product cell when the evidence supports one. Put the candidate status and supporting evidence in the cell immediately below, in the same column. If cell validation restricts text, attach the explanation as an Excel note to that lower cell while preserving its existing validation. The user reviews the candidate and clears the temporary explanation before preparing the workbook for Amazon upload.

Once a reviewed Excel is available, use the same Business or Gaming classification and the PC type to select the image style. For an image-only update, confirm the audience from the model research and reuse the unchanged workbook.

## Product image sources

Use images of the exact original manufacturer model for every deliverable. Find product imagery through research on Best Buy, Amazon, and manufacturer websites. Use serial-number lookup to identify the exact model and find matching imagery when it provides a useful lead.

The listing assistant sources the original product imagery during research. If an exact-model source is missing, tell the user which image is pending and what reference is needed. Resume that image when the user supplies a matching source or asks for deeper research.

## Image design rules

The decisions in this project control product scope, slot assignment, research, reviews, and delivery. The rules below carry over the applicable image-production standards and visual references from `create-custom-pc-listing`.

For each gallery plan and review, read the current [图片索引 in Google Drive](docs/listing-image-reference-library.md). Search by Business or Gaming, exact computer type and requested image slot. If access or validation fails, report the problem and stop before selecting references or applying a fallback. For each target product, prioritize recommended brands and consider cross-brand design references. Rebuild the selected design with the target model's real images and confirmed factory specifications. [Reference intake](docs/listing-image-reference-library.md#批量收录-amazon-链接) updates only the ASIN folders, index and source register in Drive. Reuse links for duplicate images and retain each source position once. No GitHub update is needed.

Before creating images, define which variations share the pictured chassis, color, controls, port layout, and featured capabilities. Build the [per-image gallery plan](docs/listing-gallery-plan.md) from that common evidence. Hardware copy and overlays show shared functions. Use verified CPU and GPU family logos on Enhanced Front. Record exact component models, RAM and SSD capacities, and variation-specific display or performance specs in the listing records. Keep authentic marks physically present on the product.

### Seller software in Brand images

The seller established **Windows 11 Pro** and **Microsoft Office** as standard inclusions for every Brand offer on 2026-12-17. Apply both badges to every Enhanced Front and Enhanced Three-Quarter image. Take the software claims from the standing seller offer and record original factory configuration from the hardware evidence. Use the suite name `Microsoft Office` and state a specific edition, year, or license term only when it is established for that offer. [Required software badge artwork](docs/main-image-badges.md#seller-included-software-badges)

### Main and Side Images

- **Computer manufacturer logo** — Follow the [two-stage delivery sequence](docs/listing-gallery-plan.md#两套图集的交付顺序). Preserve factory marks and required badges throughout. Finish and save the reviewed `baseGallery` without adding an OEM logo. Then create `withLogo` copies, starting with applicable gift fronts. On laptops and All-in-Ones, integrate one genuine manufacturer logo entirely inside the LCD of each Enhanced Front and Enhanced Three-Quarter. Adapt its position and scale to each scene and record [how it fits the design](docs/listing-gallery-plan.md#增强主图的-logo-构图验收). On every PT01–PT08, including port maps and product-free layouts, integrate one logo into the brand area, product name or feature heading. Exclude MAIN-STRICT, screenless main images and gift introduction cards.
- **MAIN-STRICT** defaults to a straight-on front view on pure white. For convertible and verified 180° lay-flat laptops, use the angle that shows the supported hinge position most clearly. Show the complete original machine at its true proportions. Preserve factory marks and keep the image free of added copy, badges, Windows graphics, and marketing overlays. Laptops show the computer alone. Tower, Mini, and All-in-One presentations include a keyboard and mouse in all Main Image versions and ordinary full-product Side Images. Use verified accessories or a documented same-brand visual reference when the exact units are unknown. [Image specification](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/image-spec.md#deliverables-and-ownership) · [Accessory policy](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/confirmed-catalog-defaults.md#L50-L64)
- **Enhanced Front** and **Enhanced Three-Quarter** use separate, accurate views of the exact model. For a PC with an integrated display, keep added scene and information elements inside its real screen. Carry the same core selling points into both angles, with placement adapted to the view. Present shared features through the correct product view and original feature icons with short English function labels. Place the registered Windows 11 Pro and Microsoft Office badges in both views. For Enhanced Front, add distinct CPU and GPU family logos, leave out exact component models, and place the Office logo on the background with a transparent layer and no frame. For a screenless PC, use a separate graphic area clear of the chassis and keep standalone monitors out of the image. [Main Image badge rules](docs/main-image-badges.md) · [Reusable asset catalog](assets/branding/library/README.md) · [Form-factor requirements](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/confirmed-catalog-defaults.md#L107-L113)
- **[Manufacturer logo backgrounds](docs/listing-gallery-plan.md#增强主图的-logo-构图验收)** — Place a transparent mark directly over the screen artwork on every enhanced main view, including each gift variant. Keep the background continuous through the letter gaps. Check each copy for added dark patches, shadows, halos or local dimming before confirming `noDarkBacking`.
- **[Standard gift front with logo](docs/listing-gallery-plan.md#标准赠品正面-logo-版留白)** — Center the computer and gift together at 92–94% coverage on the more filled axis. Check the final PNG's margins in `withLogo.items` during logo review. Keep the stylus composition separate.
- **Convertible and 180° lay-flat laptops** visibly show the verified hinge position in all three Main Images. Use a supported tent pose like VL-1300 for a 360° convertible, or show the screen and base on the same plane for a verified 180° hinge. Make the fold clear at thumbnail size in both enhanced angles. [Hinge posture rule](docs/main-image-badges.md#show-the-laptops-verified-hinge-range)
- **PT01–PT07** each explain a verified feature shared by the intended variations. **PT08** shows actual ports, with labels for connector types and shared functions such as charging or display output. Use the correct physical views and point each label to its opening. Check exact positions and counts during review. [Port-map requirements](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/image-spec.md#L39-L41)

### Five-piece gift-set images

For a confirmed five-piece offer, generate, approve and save the standard Enhanced Front first. Use it as the base for a separate gift version. Place the box beside the touchpad, keeping the keyboard and touchpad visible. In tent mode, position it near a lower chassis corner. Use `giftSet.variant` = `jtd` for the JTD cable set. When a verified touchscreen computer includes a Stylus Pen, use [`jtd-stylus`](docs/main-image-badges.md#stylus-pen-on-a-touchscreen). Follow the VL-1125 layout with four boxed accessories and one separate white pen touching the screen.

After the gift-set front is complete, use the matching five-piece introduction master. For the JTD cable and Stylus Pen sets, apply the [approved introduction text](docs/main-image-badges.md#gift-set-introduction-image) to a copy of `Gift Set JTD.png` or `Gift Set JTD - Stylus Pen.png`, respectively. Replace outdated software wording with `Microsoft 365` and remove any lifetime claim. Keep the layout, colors, amounts, icons and accessories, including the JTD logo and black stitched mouse pad binding. Match the background to the same Virtual ID’s gallery. Use JTD branding only for verified JTD sets.

### Production and review requirements

- Use the exact model, color, and chassis. Check visible controls, keyboard details, ports, and factory marks against reliable exact-model references. Faithful reproduction requires enough authorized reference imagery to verify each visible detail. Follow this project's pending-image procedure when a required view is unsupported. [Faithful product reproduction](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/faithful-product-reproduction.md)
- Preserve the product's proportions and native detail. Use sRGB JPG or PNG with a longest side of 500–10,000 px. Aim for at least 1,000 px when the source detail supports it. The canvas may follow the aspect ratio of the source and layout. [Size and quality specification](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/image-spec.md#L11-L25)
- Verify hardware claims against product evidence and apply both seller software badges in the enhanced main images. Use the applicable original brand assets. Keep buyer-facing function labels in English and retain internal IDs, versions, and configuration records in the working files. Review exact text and hardware detail at full size, feature labels around 400 px, and the product and visual hierarchy at around 200 px. [Customer-facing content](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/customer-facing-image-content.md) · [Physical dimensions](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/dimension-units.md) · [Visual review](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/image-spec.md#L23-L25)

### Parallel style references

Business retains its approved styles and wallpaper sources. For every Gaming form factor, including Mini PCs, use the [Gaming rows in Listing 图片参考索引](https://docs.google.com/spreadsheets/d/1kLrvpKyQnSODbkmOX-5gw078tTi7cFv41DaZCeTSBcU/edit) for visual direction. Create original scenes and layouts for the verified model. Exclude `主图风格图库` and its Spotlight wallpapers from Gaming work, including fallbacks.

| Style | Visual direction |
| --- | --- |
| **Business Daylight** | Bright workplace photography, natural screen scenes, and a clean hierarchy of verified features. [Daylight Business reference](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/business-daylight-enhanced-main.md) |
| **Graphite Business (B17/BG17)** | Laptop style with graphite and navy tones, a prominent accurate product, and focused feature callouts. [Graphite Business reference](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/business-graphite-design-system.md) |
| **Gaming** | Use the [Gaming index workflow](docs/listing-gallery-plan.md#gaming-参考与原创) for enhanced main and supporting images. Adapt lighting, composition and color to the actual product. With no suitable reference, create a fresh design around the verified selling point. |
| **Mini PC (M/MG)** | A compact-chassis visual option for Mini PCs, with clean studio, everyday desktop, technical studio, and gaming editorial directions. [Mini PC design system](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/mini-pc-design-system.md) |

## Review and delivery

The listing assistant handles both reviews against the user’s standards and uploads each deliverable directly after its review passes. Use the folder named for the exact Virtual ID under the company Google Drive’s `20_PRODUCTS` folder. If the product folder is missing, create it under `20_PRODUCTS` using that exact Virtual ID. Create the `01_LISTING` and `02_IMAGES` subfolders if they are missing.

Original-brand and customization deliverables for the same Virtual ID share its product folder. Store both listing workbooks in `01_LISTING` and route images to the child folder for their configuration:

- `20_PRODUCTS/<Virtual ID>/02_IMAGES/brand/with office/` for the approved Enhanced Front with its required component and software badges. Name the PNG using the SKU, as in `VL-XXXX_BRAND_MAIN-ENHANCED-FRONT_WITH-OFFICE.png`.
- `20_PRODUCTS/<Virtual ID>/02_IMAGES/brand/with gift set/` for the two new PNGs for a confirmed five-piece set. Use names such as `VL-XXXX_BRAND_MAIN-ENHANCED-FRONT_WITH-GIFT-SET.png` for the front and `VL-XXXX_BRAND_GIFT-SET.png` for the introduction. For the Stylus Pen pair, append `_STYLUS-PEN` before each extension. Add a version suffix if a name is already in use.
- `20_PRODUCTS/<Virtual ID>/02_IMAGES/brand/` for the remaining base images.
- `20_PRODUCTS/<Virtual ID>/02_IMAGES/brand/with logo/` for separate approved OEM logo versions of eligible images.
- `20_PRODUCTS/<Virtual ID>/02_IMAGES/customization/` for customization images.

Use the lowercase folder names shown above. Reuse existing child folders and create the applicable child if it is missing. For a requested reorganization of existing images, move each file by its Drive ID and verify its new parent and original bytes. This preserves the existing file links. Keep base files in their original locations when creating logo copies.

Place `_BRAND_` between the Virtual ID and the deliverable name in every original-brand Excel and image filename. For example, use `VL-XXXX_BRAND_LISTING.xlsm` for the workbook and `VL-XXXX_BRAND_PT01.png` for a side image.

For a Brand Excel revision, identify the active workbook for the exact Virtual ID in `01_LISTING`. Compare its current revision or checksum with the workbook used for the edit. If it changed, reopen the active revision and apply the requested edits there. Replace the file bytes using the active workbook’s verified Drive file ID. Read back the revised Excel and verify its bytes and `01_LISTING` parent path. Once it passes, move separate, superseded Brand workbooks for the same Virtual ID and configuration to Drive Trash. Check that the matching `01_LISTING` folder contains one active Brand Excel.

For an image update with unchanged product information, reuse the existing completed Brand Excel as model evidence. Check the Windows 11 Pro rule before using a prior workbook as the active sale listing. Generate, review, and upload a versioned file for each image that changes. Keep the other images in place.

1. Before delivering each new or revised listing Excel, read back `G8` and `H8`. Verify the audience phrase appears once in `G8` or, if space is tight, at the start of `H8`. Check the `G8` memory capacity and type, CPU wording, manufacturer color, `H8` ending for confirmed sets, absence of computer identifiers, and limits of 75 and 125 characters including spaces. Once the workbook passes review, deliver it to `20_PRODUCTS/<Virtual ID>/01_LISTING/` and proceed to image generation as applicable.
2. Prepare 11 standard base images for the initial listing. Review each available image and upload those that pass to its folder above, even if another image is still pending. On Enhanced Front also verify the four component and software marks, the transparent Office treatment, and the file’s exact Virtual ID and Drive parent. Review and upload any pending image once it is ready. For a revision, upload only the approved images that changed.
3. For a confirmed five-piece offer, make and review the gift-set front after saving the standard front in `with office`. Then create the background-matched introduction image from the approved Gift Set master. Upload both gift PNGs as separate new files in `with gift set`. Verify their contents and destination and leave the standard front and existing originals in their folders.
4. Verify the complete saved base gallery first. Create and [review each logo copy](docs/listing-gallery-plan.md#整机品牌-logo) independently, keeping all valid variants separate. Upload once `withLogo.status` is `READY_FOR_UPLOAD`. Read back each new file’s ID, parent and bytes before removing superseded logo copies for that Virtual ID, slot and variant. Keep the latest official copy and store user-requested alternatives separately.

## Final package

- 1 listing Excel in `.xlsm` format covering Product Identity, Product Details, and Safety & Compliance
- 3 standard Main Image versions saved in the designated delivery location for the user to choose from
- 2 additional images for a confirmed five-piece offer, the Gift Set Enhanced Front and a gallery-matched Gift Set introduction
- 8 Side Images. Choose PT01–PT07 based on the specific PC’s researched selling points. PT08 is the required ports image.
- Approved logo copies for eligible images, with side-by-side comparisons against their base images.
