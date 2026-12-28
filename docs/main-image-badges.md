# Brand main image graphics

Enhanced Front and Enhanced Three-Quarter show both seller software badges and the same verified hardware functions shared by the intended variations. Adjust size and placement to the visible display or safe area. Show the exact product in a view that demonstrates the feature, then use an original feature icon and a concise English label for clarity.

- Use registered original icons for functions such as folding, touch input, a backlit keyboard, wireless connectivity, charging, and a physical privacy shutter where the intended variations share those features. Verify the hardware and function on the intended group.
- Record exact CPU and GPU models, configuration and capacity claims, and variation-specific display or performance claims in the listing workflow.
- Use short function labels such as `360° Flip`, `Touchscreen`, and `Backlit Keyboard`. Use a clear product photo and concise verified function text when the library lacks a matching icon.
- Maintain legibility at full size, about 400 px and about 200 px. Preserve factory marks on the actual chassis and prioritize the verified shared functions.

## Required Enhanced Front

Create one standard Enhanced Front for each Brand Virtual ID. Include the applicable CPU family logo, the applicable GPU family logo, Windows 11 Pro, and Microsoft Office as four distinct component and software marks. Preserve factory marks without adding a computer manufacturer logo to the base image. Use the verified factory components to choose original family artwork. A series or tier printed in the original badge is acceptable. Leave exact component identifiers such as `256V`, `140V`, and `840M` off the image, including in any callouts.

Keep both hardware badges distinct and readable at thumbnail size. If a compatible family asset is missing, source and document a genuine badge before approving this image. For integrated graphics, use the graphics family verified in the hardware evidence.

Set the Microsoft Office logo directly on the existing background using a transparent logo layer. Remove the source artwork’s white backing when present and omit any added box, frame, or card. Choose placement and wordmark contrast for the background.

Save the approved PNG to `20_PRODUCTS/<Virtual ID>/02_IMAGES/brand/with office/`. Reuse these folders or create the missing ones and verify the uploaded file in the exact Virtual ID’s folder.

## Gift Set Enhanced Front

Prepare one additional front PNG when the seller confirms this five-piece set for the exact Brand Virtual ID. First generate, review, and deliver the standard Enhanced Front to `02_IMAGES/brand/with office/`. Use that approved file as the base for the gift version.

- For the standard accessory artwork, use `deliverable/gift set/Gift Set Sticker.png`. Check that it shows the mouse, mouse pad, 7-in-1 USB-C hub, multi-head charging cable, and USB-C cable. Keep the base canvas and the computer's size and position, and place the compact group beside the touchpad or near a front corner on screen-only views and desktops.
- For a JTD cable set, set `giftSet.variant` to `jtd`. Bring the approved transparent `Gift Set Box JTD.png` from Drive's `40_DELIVERABLES/gift set` folder into the working `deliverable/gift set` folder. Place the gift box close to the computer's front edge on the left or right side of the touchpad. Keep the keyboard and touchpad fully visible. In a tent view or on a desktop, place the box beside the lower front of the chassis. Allow enough white space around the box on the gift version and preserve the computer's proportions, pose, screen artwork and badges.
- Deliver the gift version as a new PNG to `20_PRODUCTS/<Virtual ID>/02_IMAGES/brand/with gift set/`, as in `VL-XXXX_BRAND_MAIN-ENHANCED-FRONT_WITH-GIFT-SET.png`. Preserve the standard image and any existing original. If the gift PNG filename is already in use, give the new revision a version suffix. Verify both versions’ independent Drive file IDs and parent folders.

### Stylus Pen on a touchscreen

Use `giftSet.variant` = `jtd-stylus` when the offer includes a Stylus Pen. Verify touchscreen support across the intended variations before showing pen contact. A convertible hinge alone cannot establish touch support. Record the shared `touchscreen` feature in the [front brief](listing-gallery-plan.md). Follow the approved VL-1125 gift front for composition.

1. Copy the two transparent PNG layers from Drive’s `10_WORKFLOWS/Brand-Listing-Automation-System/templates/JTD Stylus Pen/` into the local `templates/JTD Stylus Pen/` folder.
2. Use `Gift Set Box JTD - 4 Piece.png` with exactly the mouse, black-stitched JTD mouse pad, 7-in-1 USB-C hub and multi-head charging cable. Keep the box near one side of the touchpad. For tent mode, prefer the lower left of the chassis. Scale the laptop proportionally as needed for a close composition with clear edges.
3. Position `Stylus Pen - White.png` once outside the box. Angle it down from the upper right with its tip on the LCD, aiming at the center of an existing touch ripple. The tail may cross the bezel. Preserve screen artwork, keyboard, touchpad, labels and badges. Check contact and legibility at thumbnail size.
4. Append `_STYLUS-PEN` before `.png` on both gift files. If either name exists, choose an unused version suffix and keep the existing pair.

## Gift Set introduction image

Once the Gift Set Enhanced Front is complete and reviewed, create one separate introduction PNG for the same confirmed offer. The standard master defaults to `deliverable/gift set/Gift Set.png`. For JTD, use `Gift Set JTD.png` for the cable set or `Gift Set JTD - Stylus Pen.png` for the pen set from Drive's `40_DELIVERABLES/gift set` folder in the working `deliverable/gift set` folder. The pen master shows all five items together. Keep the multi-head cable and the scene-lit Stylus Pen in place of the standalone USB-C cable. The mouse pad must show the JTD logo and black stitched binding. Confirm that the master artwork matches the offer. For a different accessory brand, set `giftSet.infoAssetLocator` to that brand's approved master. Use the exact Virtual ID’s existing gallery as the palette reference.

Use the master as a visual reference. Keep its layout, typography, colors, software icons, logos, amounts and five accessory photos. Match the background to the gallery. For both JTD variants (`jtd` and `jtd-stylus`), replace any older text in the working copy with the wording below. These instructions apply only to the introduction PNG.

| Position | Approved wording |
| --- | --- |
| Main heading | `Included with This Laptop` for laptops and 2-in-1s, `Included with This Computer` for desktops including all-in-ones |
| Software heading | `Included Software` |
| Software names | `Windows 11 Pro` and `Microsoft 365` |
| Accessory heading | `JTD 5-Piece Accessory Bundle` with `$129 Value` on the right |
| Footer | `All software and accessories shown are included with your purchase.` |

Keep `$199.99` with Windows 11 Pro and `$179.99` below Microsoft 365. Retain the existing `Office Home 2024` small print solely as the retail price reference for `$179.99`. The included product is `Microsoft 365`. Remove `Lifetime Office 365` and any claim of a lifetime subscription.

For a record without `giftSet.variant`, a verified `giftSet.brand` of `JTD` selects the JTD cable introduction master. For another or unspecified accessory brand, use the generic or designated master and the heading `5-Piece Accessory Bundle`. Keep that master’s own amounts and logos. Omit JTD branding.

Check the exported image against the approved text and the matching artwork. Confirm that each line is legible, no old wording shows through, and the correct five accessories, prices and marks remain visible.

Save the introduction image as a new PNG, such as `VL-XXXX_BRAND_GIFT-SET.png`, alongside the gift-set front in `20_PRODUCTS/<Virtual ID>/02_IMAGES/brand/with gift set/`. Preserve both original images and the master. If the name already exists, use a new version suffix. Read back both deliverables and check their separate file IDs, saved bytes and common destination folder.

## Seller-included software badges

The standing Brand seller offer includes Windows 11 Pro and Microsoft Office, as approved on 2026-12-17. The gallery planner uses this offer as the source of both software facts. It adds the following registered badge layers to each enhanced main plan.

| Buyer-facing name | Badge artwork |
| --- | --- |
| Windows 11 Pro | [windows-11-pro-lockup.png](../assets/branding/windows-11-pro-lockup.png) |
| Microsoft Office | [microsoft-office-suite-logo.png](../assets/branding/library/microsoft-office-suite-logo.png) |

Place both badges together or in the same visible area, with a clear reading order and enough room for their original proportions. Keep the label `Microsoft Office` when the offer specifies the suite generically. Use an edition, year, or license term when it is confirmed for the seller's offer.

## Separate manufacturer logo versions

Follow the [two-stage delivery sequence](listing-gallery-plan.md#两套图集的交付顺序). Finish, review and verify the complete `baseGallery` in its original folders, including the confirmed gift pair. Preserve those files. Create eligible `withLogo` copies in `20_PRODUCTS/<Virtual ID>/02_IMAGES/brand/with logo/`, starting with the gift-set Enhanced Front. Keep every valid variant separate.

- For laptops and All-in-Ones, integrate one genuine manufacturer logo entirely inside the LCD on each Enhanced Front and Enhanced Three-Quarter. Fit its position and scale to the scene, perspective, typography and selling points. Preserve factory marks, hardware and software badges and feature labels. Reject a detached sticker effect.
- Use transparent manufacturer artwork directly over the screen on every enhanced front, three-quarter view and gift front, including the stylus variant. Preserve the background texture and brightness through letter gaps and cutouts. Never add a black stain, backing plate, shadow, dark halo or local dimming to boost contrast. Retain black parts of the official mark and natural dark areas in the scene. If contrast is poor, move the logo or use an approved light or dark version.
- Compare each final copy with its base at full size, 400 px and 200 px. For a visible stain, restore the underlying artwork from the clean source and reapply the transparent logo. Verify the result independently before recording `noDarkBacking: true` for that file.
- For the [standard gift front with logo](listing-gallery-plan.md#标准赠品正面-logo-版留白), center the computer and gift as one group on the original white canvas. Aim for 92–94% of the width or height, whichever has greater coverage, with at least 2.5% clear on every edge. A wide tent pose leaves more room above and below. Retain the separate stylus composition.
- Apply the [OEM logo check](listing-gallery-plan.md#整机品牌-logo) to every PT01–PT08 copy. Exclude MAIN-STRICT, screenless main images and gift introduction cards from logo production.
- Record the [design intent and visual review](listing-gallery-plan.md#增强主图的-logo-构图验收) independently for each enhanced copy. Check the finished gift front again for box or pen overlap. Record its own file path and SHA256 in the `--logo-review` input. Require `PASSED` for each copy and `withLogo.status` of `READY_FOR_UPLOAD` before upload.
- Verify each new file’s ID, parent and bytes by readback before removing older logo copies for that Virtual ID, slot and variant. Keep the latest official copy and any user-requested alternatives separately. Show the base and logo versions side by side.

## Main Image placement

- **MAIN-STRICT:** Show the complete product on pure white, with its genuine factory marks. Place feature callouts only on the applicable enhanced candidates.
- **Enhanced candidates:** Place added marks and labels inside the actual LCD on integrated-display products, or in the existing graphic safe area for screenless products. The existing slot, form-factor and Amazon publishing requirements still apply. Apply both seller software badges and the registered feature icons as deterministic image layers.

## Show the laptop's verified hinge range

For a convertible laptop or a laptop with a documented 180° lay-flat hinge, show a supported folded or open position in all three Main Image options. Verify the exact model's hinge range and position against manufacturer material or a verified photo of the actual unit before composing the images. Use exact-model reference views that support the visible hardware and pose.

- **360° convertible:** Use a visible folded position, such as the tent pose approved for VL-1300. Frame the display, base and hinge so the fold reads immediately at thumbnail size.
- **180° lay-flat:** Show the display and base opened flat in the same plane. An elevated or slightly oblique view should show both surfaces and their connection. Use `180° Lay-Flat` when a label is needed. Use tent and tablet modes only for models verified to support those positions, and reserve `360° Flip` for verified 360° hinges.
- **Across the three options:** Keep one complete laptop on pure white for MAIN-STRICT. Choose the angle that best shows the hinge, with only authentic factory marks. Keep Enhanced Front front-facing with enough offset or elevation to reveal the fold. Use a distinct, more oblique view for Enhanced Three-Quarter. Check the pose in each thumbnail. Any hinge icon or label in the enhanced views goes inside the actual LCD and supplements the visible posture.

Record the verified hinge range, pose and evidence in each image recipe. If the range or hardware view is unverified, source the missing evidence before rendering that pose. Depict only positions the exact model can achieve.

## Reuse and verification

Run `python scripts/brand_assets.py verify --repo .` and use `python scripts/brand_assets.py select --repo . --context <verified-facts.json>`. The selector returns compatible assets, so apply the placement and preference order above when choosing among matches. The Brand gallery policy supplies the software badges directly. Enhanced Front additionally selects family badges from verified `product-evidence` identities in the gallery brief. Pass original feature IDs in `verifiedFeatures` for hardware feature graphics. Example context:

```json
{
  "verifiedFeatures": ["flip-360", "touchscreen", "backlit-keyboard"]
}
```

In each image recipe, record the approved slot, verified fact or evidence reference, asset ID and source hash, and the final placement. For a new genuine original or derived crop, record the issuer, source page, download URL, file hash and any derivative operation. The user confirmed commercial use for the applicable brand assets. Keep the shared registry, catalog, asset files and selector synchronized between the two GitHub repositories.
