# Use graphics first for verified Main Image features

User decision of December 10, 2026. This is the default for Enhanced Front and Enhanced Three-Quarter in both the Customization and original-manufacturer Brand workflows. Use the same core selling points in both angles and adjust size and placement to the visible display or safe area. Keep the approved visual hierarchy and the product recognizable at thumbnail size.

## Choose which graphic to use

1. Start with the sold configuration and the strongest verified features. Match the actual Windows edition, processor and graphics model, distinguishing integrated from discrete graphics. Use the actual OEM model and market configuration for **Brand**. Use the seller-confirmed sold configuration and applicable options for **Customization**. Verify the CPU, GPU, Windows edition and other claims independently. Preserve the difference between factory specs and seller options.
2. Use the closest applicable genuine brand asset. Prefer an exact model or edition badge, then a matching family, tier or series logo beside the verified full model or edition in short text. The [asset catalog](../assets/branding/library/README.md) shows which facts each file requires. Use the combined Ryzen AI 9 / Radeon badge only when both identities match. It replaces separate CPU and GPU marks when selected. Keep certification and software entitlement claims tied to separate verified facts.
3. For unbranded features, use an [original feature icon](../assets/branding/library/README.md#original-feature-icons) and a short English label where it improves clarity. The starter library covers the hinge, touchscreen, pen input, backlit keyboard, display, camera and privacy, biometric input, memory, storage, charging, wireless and physical ports. Add the verified number, unit or qualifier when the icon alone cannot communicate it. A 360° Flip icon requires evidence of a 360-degree hinge. Touchscreen alone does not establish pen compatibility or a 360-degree hinge.
4. If a suitable graphic is missing, look up a genuine original from the manufacturer, media or partner library, or a verified manufacturer asset distributed by an authorized retailer. Add the source, file hash, matching facts and commercial-use authorization to the shared registry, then use the asset. For a feature with no genuine mark, draw a neutral icon as reusable vector artwork. An unavailable branded asset can use a registered neutral icon plus the exact specification, or concise text when an icon would be ambiguous. Preserve the shape and colors of genuine brand assets.
5. Show the strongest verified cues first. Add other applicable graphics as space allows. Group related marks with their corresponding facts and keep the product and approved scene dominant. Use larger graphics and shorter labels before reducing type below a readable size. Review the actual output at full size, about 400 px and about 200 px, including the more compressed angle.

## Main Image placement

- **MAIN-STRICT:** Show the complete product on pure white, with its genuine factory marks. Added feature callouts, logos, badges and text belong in the enhanced candidates.
- **Enhanced candidates:** Place added marks and labels inside the actual LCD on integrated-display products, or in the existing graphic safe area for screenless products. The existing slot, form-factor and Amazon publishing requirements still apply. Keep commercial brand graphics in the deterministic layout layer.

## Show the laptop's verified hinge range

For a convertible laptop or a laptop with a documented 180° lay-flat hinge, show a supported folded or open position in all three Main Image options. Verify the exact model's hinge range and position against manufacturer material or a verified photo of the actual unit before composing the images. Use exact-model reference views that support the visible hardware and pose.

- **360° convertible:** Use a visible folded position, such as the tent pose approved for VL-1300. Frame the display, base and hinge so the fold reads immediately at thumbnail size.
- **180° lay-flat:** Show the display and base opened flat in the same plane. An elevated or slightly oblique view should show both surfaces and their connection. Use `180° Lay-Flat` when a label is needed. Use tent and tablet modes only for models verified to support those positions, and reserve `360° Flip` for verified 360° hinges.
- **Across the three options:** Keep one complete laptop on pure white for MAIN-STRICT. Choose the angle that best shows the hinge, with only authentic factory marks. Keep Enhanced Front front-facing with enough offset or elevation to reveal the fold. Use a distinct, more oblique view for Enhanced Three-Quarter. Check the pose in each thumbnail. Any hinge icon or label in the enhanced views goes inside the actual LCD and supplements the visible posture.

Record the verified hinge range, pose and evidence in each image recipe. If the range or hardware view is unverified, source the missing evidence before rendering that pose. Depict only positions the exact model can achieve.

## Reuse and verification

Run `python scripts/brand_assets.py verify --repo .` and use `python scripts/brand_assets.py select --repo . --context <verified-facts.json>`. The selector returns compatible assets, so apply the placement and preference order above when choosing among matches. Pass original feature IDs in `verifiedFeatures`. Example context:

```json
{
  "cpuBrand": "AMD",
  "cpuFamily": "Ryzen AI",
  "cpuTier": "9",
  "cpuModel": "Ryzen AI 9 465",
  "gpuBrand": "AMD",
  "gpuFamily": "Radeon Graphics",
  "gpuModel": "Radeon 880M",
  "osFamily": "Windows 11",
  "osEdition": "Windows 11 Pro",
  "verifiedFeatures": ["flip-360", "touchscreen", "backlit-keyboard"]
}
```

In each image recipe, record the approved slot, verified fact or evidence reference, asset ID and source hash, and the final placement. For a new genuine original or derived crop, record the issuer, source page, download URL, file hash and any derivative operation. The user confirmed commercial use for the applicable brand assets. Keep the shared registry, catalog, asset files and selector synchronized between the two GitHub repositories.
