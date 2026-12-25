---
name: spotlight-listing-wallpapers
description: Collect Windows desktop Spotlight wallpapers, inspect their real pixel dimensions, and prepare approved square JPGs for the listing main-image asset library. Use when asked to collect, refresh, crop, or archive wallpaper assets (收集壁纸、更新主图风格图库、裁方图).
---

# Spotlight listing wallpaper collection

Use `80_TEMPLATES/主图风格图库` for collected wallpapers. Brand Business can use approved wallpapers in the allowed area of an enhanced image, such as the product LCD. For **Brand Gaming**, exclude this wallpaper collection completely, even when a matching reference is missing. Follow the [Gaming index workflow](../../../docs/listing-gallery-plan.md#gaming-参考与原创) to create original artwork from Gaming references in `80_TEMPLATES/LISTING_IMAGE_REFERENCE_LIBRARY`. Keep `MAIN-STRICT` on pure white with authentic product marks only.

## Collect and prepare

1. Start with the user's source folder or the Windows desktop Spotlight cache under `%LOCALAPPDATA%\Packages\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\LocalCache\Microsoft\IrisService`. If the path differs, inspect `HKCU:\Control Panel\Desktop` for the current wallpaper and locate its cache. Capture originals without writing to the cache. Use the actual file inventory because Windows rotates the collection.
2. Audit decoded dimensions. The current library default is **2000 × 2000 JPG**. A 4K landscape image with a 2160-pixel short edge can be cropped to a square and then downsampled. Treat files below the target short edge as ineligible for that target. The cache can contain 1080 × 1920 versions and 1 × 1 placeholders.
3. Review thumbnails and adjust the crop toward the focal subject when a center crop clips it. Crop from the original, then downsample once. Use [the PowerShell helper](scripts/Prepare-SpotlightWallpapers.ps1) for a read-only audit, original backup, or validated square export. Only publish assets covered by the user's confirmed commercial-use permission. Keep uncertain sources in the backup pending confirmation.

```powershell
# PowerShell 7 on Windows. Run from the skill folder.
./scripts/Prepare-SpotlightWallpapers.ps1
./scripts/Prepare-SpotlightWallpapers.ps1 -InputFolder 'wallpaper-backup' -SquareFolder 'square-output'
```

Use `-BackupFolder` to copy the source collection. Set `-TargetSize` for an explicitly requested size. For focal review, pass `-CropPositions` with keys matching the audit's `relativePath` values and `x`/`y` fractions between `0` and `1`. A coordinate selects how far to shift the crop along the available width or height. Both default to `0.5`. For example, `@{'forest.jpg' = @{x = 0.3; y = 0.5}}` favors the left side of a landscape frame.

## Refresh the Drive library

1. Resolve the project and folder IDs through Drive. Read the current files and compare names and checksums before writing. On an authorized refresh, upload new approved JPGs and update the bytes of matching assets by their verified file ID. Reuse an identical file. Resolve same-name conflicts against the original backup before replacing any bytes.
2. When cleaning an intake, move its ineligible files to the project's wallpaper archive, for example `90_ARCHIVE/Spotlight 壁纸归档`. Add the archive folder as a parent and remove only the verified source parent. Preserve other files in the library and any unrelated parents.
3. Read both folders back. Verify delivery counts, file IDs, and checksums against the locally verified square exports. Report the number of ready assets, the archive location if used, and any unresolved items. For large batches, reconcile the live folder before retrying files without a clear upload result.
