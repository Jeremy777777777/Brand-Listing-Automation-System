# 逐张出图计划与参考图检索

新图集在生成前建立 3 张主图与 PT01–PT08 的计划。单张或部分修订只计划用户请求的图位。项目入口仍可只接收 Virtual ID，执行者按本项目的规则核实配置、市场和机身素材，将本次所需的证据与逐张制作任务写入工作目录中的 brief，再运行计划工具。

```text
python scripts/listing_gallery_plan.py --brief <work/gallery-brief.json> --output <work/gallery-plan.json>
```

每次规划和审阅图集时，按本项目的 `assets/listing-gallery-policy.json` 直接查询 Google Drive 的[图片索引](listing-image-reference-library.md)。读取或校验失败时，报告原因并暂停选图，不使用旧目录。只有成功查询后确实缺少合适参考，才采用相应图位的替代方案。指定 `--output` 时必须用新路径，不会覆盖既有计划。两项目沿用同一套参考图检索和品牌素材库。Brand 的计划器按共同硬件功能生成可供变体共用的图集。每张加强主图自动包含卖家提供的 Windows 11 Pro 和 Microsoft Office 标识。每个 Virtual ID 的正面增强主图还要加上已核实的 CPU 和 GPU 系列徽标各一枚。

## 准备 brief

`variationScope` 记录计划复用的一组变体，提供 `description`、`evidence` 和 `status`。用 `verified` 表示组内成员及相同机身、颜色、接口和画面功能已经核实。用 `pending` 保存待核的复用范围和依据，同图用于新变体前按具体成员复核。

- `virtualId`、`brand`、`model` 取目标产品的已核实身份。`category` 和 `computerType` 采用共享图集分类。`configurationScope` 由项目策略决定。若有已核实的 360° 翻折或 180° 平放，再写 `hinge`，分别使用字符串 `"360"` 或 `"180"`，并用 `hingeFactId` 指向支持该姿态的事实。
- 在 `facts` 中为每条事实提供稳定 ID 和 `text`、`source`、`status`、`scope`。状态为 `verified` 或 `pending`。`shared` 用于两方案都适用的硬件事实，`sold` 和 `option` 用于卖家配置，`factory` 用于原厂配置。给图位使用的事实标记 `galleryUse`。`shared-feature` 表示可上图的共同功能，`product-evidence` 表示机身或孔位核对的内部依据。CPU、GPU 具体型号、内存、存储及原厂系统写入各变体的 Listing 记录。正面增强图的 `factIds` 另需引用已核实的 `product-evidence` 硬件事实，在 `graphicContext` 中注明 `cpuBrand`、`cpuFamily`、`gpuBrand`、`gpuFamily`，并按已核实资料补充适用的 `cpuTier`、`cpuSeries`、`gpuTier` 或 `gpuSeries`。增强图的两个卖家软件标识由项目策略自动提供。
- 在 `productSources` 中为目标机型素材提供稳定 ID、`description`、`locator` 和 `status`。状态为 `usable`、`review-only` 或 `missing`。用 `review-only` 表示可以核对机身但刊登使用条件尚待核查，用 `missing` 列出具体缺少的角度或细节。图集参考编号不能代替这部分的本机证据。
- `slots` 的键是标准图位文件名。默认覆盖全部 11 张。局部修订用 `selectedSlots` 声明实际请求范围，只写这些图位的 brief。每张填 `title`、`goal`、`method`、`checks`、`factIds`、`productSourceIds`、`referenceUse` 和 `referenceFallback`。另用 `onImageText` 列出这一图位实际采用的英文标题或标签，纯图片用空数组，Strict 使用空数组。PT08 保留接口类型和各变体共享的连接功能。需要时加 `referenceTerms`（可在图库的主题或复用备注中匹配的原文关键词）和 `blockers`。项目未固定用途的附图需给 `role`，用符合当前系列或原厂卖点的名称。这些灵活图位可用 `referenceSlots` 在 PT01–PT07 中查与主题相符的图库槽位，例如 Brand 的 PT05 若展示隐私，可以指定通常有会议参考的 PT07。

## Gaming 参考与原创

Gaming 电脑的增强主图和附图从 [Listing 图片参考索引](https://docs.google.com/spreadsheets/d/1kLrvpKyQnSODbkmOX-5gw078tTi7cFv41DaZCeTSBcU/edit) 的 `gaming` 分类取材。打开索引中选定编号对应的图片，观察构图、配色、光感和信息层级。结合本机的真实素材和已核实卖点重新创作。禁止使用「主图风格图库」或其中的 Spotlight 壁纸，包括无匹配时的备选。Business 的选图和壁纸规则保持原样。

- 按具体机型和图位检索。用 `referenceUse` 说明借鉴什么，用 `method` 说明本机的新设计。增强图的 `graphicLayout` 分别说明各视角的布局。计划在 `references` 下记录索引、选中编号、链接、主题、配色和设计要求。
- 斜角增强图缺少直接匹配时，`frontStyle` 只提供正面参考的配色和光感。按真实斜角和屏幕透视重排，斜角实物证据仍须独立核实。无合适参考时按本机与该图位的目标原创。Gaming 可省略 `referenceFallback`，旧值会被忽略。
- 主图的白底、真实屏幕边界、无屏安全区、整机 Logo 和原有徽标要求继续生效。引用图里出现的破框效果、赠品、参数、角色或其他品牌标记不能直接照搬。Strict 只展示真实产品和原厂标识。PT08 按本机真实端口制作。

## 整机品牌 Logo

以目标电脑的 `brand` 为准。保留机身原有标记，另外使用一枚已核实的整机厂商原版 Logo。机身标记、品牌名称文字、图库参考图上的标志、软硬件徽标和赠品品牌都不能代替这枚 Logo。

| 图位 | 必查内容 |
| --- | --- |
| PT01–PT08 | 每张附图都要放，包括无电脑的说明页、无屏机型附图和接口图。各图位分别填写 `oemLogoPlacement`，可选品牌区 `BRAND_AREA`、产品名称旁 `PRODUCT_IDENTITY` 或功能标题旁 `FEATURE_HEADER`。保留原色、比例和清晰度，避开机身、卖点和端口引线。 |
| 带屏增强正面和斜角 | 笔记本、二合一和一体机两张图自动指定 `LCD`。按各自视角把整枚 Logo 融入实际屏幕，不能贴在边框或屏外。正面的 CPU、GPU 系列徽标和两张图的软件徽标照常保留。赠品主图保留已审核的屏内 Logo，避免遮挡和重复。 |
| 白底 Strict、塔式和 Mini 的增强主图 | 沿用原规则，不增加整机品牌 Logo，不填 `oemLogoPlacement`。 |

### 增强主图的 Logo 构图验收

带屏机型的增强正面、增强斜角及 `with gift set/` 里的加强正面主图都必须通过构图验收。设计屏幕画面时就考虑品牌 Logo 的作用，让它与主视觉、留白、标题或卖点形成清晰的阅读顺序。Logo 须完整位于实际屏幕内。具体位置、尺寸、对齐、视觉权重和组合方式按机型与视角自由设计。保持品牌原稿的比例与辨识度。

索引里的 `B0HCC1N8CY-01` 用上方字标引出标题和下方卖点，`B0HCZPWFRK-01` 用大幅圆形标识呼应背景曲线。它们展示了两种不同的构图思路，其他排法同样可以通过。引用时仍需遵守目标产品的图位和文案规则。

**制作前**，在每个带屏增强主图的图位 brief 中分别添加 `oemLogoDesign`。用自由文字描述 `role`（视觉作用）和 `composition`（与画面元素如何配合）。两项都会写入 `graphicsPlan.oemLogo.design`。赠品版沿用标准正面的设计意图。

```json
{
  "oemLogoDesign": {
    "role": "先让买家识别品牌，再引导视线读到触屏卖点。",
    "composition": "让背景的斜向光带收在字标旁，用同一片暗色留白衔接触屏图标与文字。"
  }
}
```

**交付前**，执行者逐张查看最终文件的原图与缩略图。确认标识与画面自然协调，缩小后品牌和卖点仍有清晰主次。如有孤立贴标感、抢占卖点或与背景冲突，填写 `designIntegrated: false` 并重新设计。对每一张通过的增强主图，在下方复核记录的图位对象中补充两项，例如

```json
{
  "designIntegrated": true,
  "integrationEvidence": "光带在字标处收束，字标和触屏文字共享左侧留白，缩略图中主次清楚。"
}
```

赠品版用 `giftSetFront.outputFileName` 单独记录。查看加上礼盒或笔之后的整体画面，说明此时品牌、卖点与赠品的视觉关系。只写“通过”或“Logo 可见”不合格。缺设计说明、缺成图依据或未确认融合时，相关图位标为 `REVIEW_REQUIRED`。视觉判断由看图的执行者完成，脚本核验记录和文件。附图、白底主图、无屏机型主图和赠品介绍图的原验收规则保持不变。

### 制作前

在 brief 顶层登记一次整机品牌原稿。核实来源和品牌后填 `verified`。原稿和成图的相对路径均以 brief 所在目录为准。用文件实际 SHA256 小写值替换示例中的占位文字。位图检查使用 Pillow。

```json
{
  "oemLogo": {
    "brand": "Dell",
    "status": "verified",
    "path": "art/dell.svg",
    "sha256": "<原稿 SHA256>"
  }
}
```

例如在 `slots["PT08.png"]` 中加 `"oemLogoPlacement": "FEATURE_HEADER"`。计划器逐图输出 `oemLogo` 和验收要求。原稿缺失、品牌不符、摘要不匹配或位置不合规时，相关图位标记为 `REVIEW_REQUIRED`。素材和位置齐全时，成图复核状态仍为 `PENDING`。

### 交付前

执行者打开每张最终文件，在原尺寸和缩略图下核对品牌、完整性、位置和清晰度。按实际看到的结果记录 `placement`、清晰完整可见的 `visible` 和额外添加的枚数 `addedCount`。只计算整机品牌图层，排除机身原标。下面是单独修订 PT08 的记录格式。

```json
{
  "virtualId": "VL-XXXX",
  "slots": {
    "PT08.png": {
      "brand": "Dell", "placement": "FEATURE_HEADER", "visible": true, "addedCount": 1,
      "logoSha256": "<原稿 SHA256>",
      "path": "out/VL-XXXX_BRAND_PT08.png", "sha256": "<成图 SHA256>"
    }
  }
}
```

```text
python scripts/listing_gallery_plan.py --brief work/gallery-brief.json --logo-review work/reviews.json --output work/reviewed-plan.json
```

带屏机型的标准图集要复核十个图位，另有赠品加强正面主图时加验这一张，共十一张。无屏图集仍复核八个图位。局部修订仅复核本次涉及的图位。脚本核对复核记录与实际文件，Logo 的视觉判断由看图的执行者完成。漏审、错位、同一成图重复报审或文件变动时，命令写出结果并以非零状态列出待复核图位。只有 `oemLogo.reviewStatus` 为 `PASSED` 且其余检查通过的图位才能交付。改图后重新看图并复核。

## 五件赠品主图与介绍图

只有明确附送这套五件赠品的 Virtual ID 才启用赠品版。使用 `giftSet` 记录实际销售方案的确认依据。普通上架省略该字段。

```json
{
  "giftSet": {
    "id": "five-piece-accessory-set",
    "status": "verified",
    "source": "该型号实际附送五件套的卖家确认记录"
  }
}
```

确认赠品是含独立 USB-C 线的 JTD 套装时，在 `giftSet` 中填写 `"variant": "jtd"`。从 Drive 的 `40_DELIVERABLES/gift set` 将获批的 `Gift Set Box JTD.png` 和 `Gift Set JTD.png` 取到工作区的 `deliverable/gift set`，并核对文件名。通用赠品素材默认用 `deliverable/gift set/Gift Set Sticker.png`。已批准的实物素材存放在其他位置时，可填 `giftSet.assetLocator`。仍待确认的方案用 `pending`，该赠品图会标记为 `REVIEW_REQUIRED`，标准图照常审核。

标准正面增强主图仍是原有图位。计划在 `giftSetFront` 记录独立的赠品图、依赖图位、素材和交付路径。先生成、审核并保存标准图到 `02_IMAGES/brand/with office/`，再用该标准图做赠品版。局部修订若要重做赠品版，需将 Enhanced Front 纳入本次计划并先确认标准底图。

**只对 `02_IMAGES/brand/with gift set/` 中的加强正面主图增加独立的屏内 Logo 复核。** 带屏机型叠加赠品后，打开这张最终 PNG，核对实际屏幕内仍有且仅有一枚完整、清晰的整机品牌 Logo。赠品盒或触控笔不能遮挡它，配件上的 JTD 标识不能替代它。独立的 Gift Set 介绍图沿用原有规则。

在 `--logo-review` 的 `slots` 中，用本次计划的 `giftSetFront.outputFileName` 作为键，例如 `VL-XXXX_BRAND_MAIN-ENHANCED-FRONT_WITH-GIFT-SET.png`。带笔版使用对应的 `_STYLUS-PEN.png` 文件名。按上面的成图复核格式填写，保留相同的 `brand`、`logoSha256` 和 `LCD` 位置，另填赠品成图自己的 `path` 和 `sha256`。有版本后缀时填写实际路径。标准正面图的复核结果独立保留，赠品版须等 `giftSetFront.oemLogo.reviewStatus` 为 `PASSED` 并通过其余检查才可交付。

通用赠品版保持原画布、机身大小与位置，并将五件实物放在触控板一侧。JTD 版把整个赠品盒靠近触控板左侧或右侧的机身前角，完整露出键盘和触控板，需要时为赠品版留出白底空间。台式机或触控板未露出的姿态将赠品放在靠近机身底部的一侧。核对机身和原有画面。使用新文件名将 PNG 放进该型号的 `02_IMAGES/brand/with gift set/`，保留标准版及原图。

### 赠品介绍图

若赠品主图有待核实的缺项，介绍图也标记为 `REVIEW_REQUIRED`。赠品主图审核通过后，按 `giftSetInfo` 制作一张独立的 Gift Set 介绍图。从 `deliverable/gift set/` 选取与实际赠品一致的底稿。通用版默认用 `Gift Set.png`，JTD 线材版用 `Gift Set JTD.png`，带笔版用 `Gift Set JTD - Stylus Pen.png`。两版 JTD 都要核对鼠标垫的 JTD 标志和黑色锁边。其他品牌或其他位置的获批底稿可用 `giftSet.infoAssetLocator` 指定。

若旧记录未填 `giftSet.variant`，但已核实赠品品牌为 JTD，可在 `giftSet` 中填写 `"brand": "JTD"`，计划器会选用 JTD 线材版介绍图底稿。其他品牌或未注明品牌时，使用通用或指定底稿，配件标题为 `5-Piece Accessory Bundle`，沿用对应底稿的金额和标志，不添加 JTD 名称或标志。

策略中的 `giftSetFront.infoCard.copy` 提供介绍图文案。`giftSetInfo` 中的 `backgroundPaletteOnly` 为 `false`，制作时按 `generationPrompt` 替换旧文字，用 `onImageText` 核对成图文字，按 `preserve` 及 `checks` 核对需保留的内容和审核项。

两版 JTD 介绍图均可沿用旧底稿的视觉设计。在副本上应用[介绍图定稿文案](main-image-badges.md#gift-set-introduction-image)，保留版式、字体、配色、图标及五件实物，背景与同型号图集协调。逐项核对成图。

- 笔记本和二合一电脑用 `Included with This Laptop`，台式机和一体机用 `Included with This Computer`。
- 软件栏标题为 `Included Software`，下方保留 `Windows 11 Pro` 及 `$199.99`，将 `Lifetime Office 365` 改为 `Microsoft 365`。保留下方的 `$179.99` 及原有 `Office Home 2024` 零售价参考小字，不得将 Office Home 2024 列为随附软件或承诺终身订阅。
- 配件标题为 `JTD 5-Piece Accessory Bundle`，右侧保留 `$129 Value`。
- 底部完整写入 `All software and accessories shown are included with your purchase.`，保留句号。

确认文字清晰且无旧字残留。两张图都以新文件存入该型号的 `02_IMAGES/brand/with gift set/`，保留现有原图和底稿。

### 触屏电脑搭配 Stylus Pen

确认销售套装带笔时，填写 `giftSet.variant` 为 `jtd-stylus`，沿用 `five-piece-accessory-set` 和实际销售依据。仅确认电脑有触屏时，仍按实际赠品清单选套装。下面是正面增强主图 `factIds` 应引用的屏幕事实示例，制作时填写本型号的真实来源。

```json
{
  "display": {
    "text": "各适用变体均有触摸屏",
    "source": "该型号的原厂屏幕规格及变体核对记录",
    "status": "verified",
    "scope": "shared",
    "galleryUse": "shared-feature",
    "graphicContext": {"verifiedFeatures": ["touchscreen"]}
  }
}
```

机身翻折角度不能证明有触屏。套装、触屏事实或变体范围待核实时，两张赠品图均标为 `REVIEW_REQUIRED`。使用此方案时清除旧线材套装的 `assetLocator` 和 `infoAssetLocator`，由计划选择配套底稿。

- 主图参照 VL-1125 的带笔版，取工作流 `templates/JTD Stylus Pen/` 下的四件盒装图和白色笔图层。按 `giftSetFront.boxedItems` 核对鼠标、黑色锁边 JTD 鼠标垫、7 合 1 扩展坞和多头充电线。帐篷模式优先把盒子靠在机身左下角，普通笔记本靠触控板一侧。按 `giftSetFront.stylus.placement` 让唯一一支笔从右上方斜向屏幕，笔尖接触屏幕，有波纹时对准中心。
- Gift 图使用 `40_DELIVERABLES/gift set/Gift Set JTD - Stylus Pen.png`，把四件配件和触控笔完整列成五件套，保留笔身的环境光色。套装保留多头充电线，去掉单独的 USB-C 线。
- 两张文件名都在扩展名前加 `_STYLUS-PEN`。同名时另加版本后缀，上传后核对新文件的目录、内容和独立 ID，保留原有版本。

## 怎么选图和读结果

工具先按用途、准确机型类别和图位检索。提供关键词时，按匹配词数量优先，再按品牌推荐、同来源品牌、跨品牌排序。同分保持索引顺序。需要翻折或平放的主图额外匹配对应姿态。每张记录一张选用的视觉参考、最多两张备选及其理由。没有合适候选时记录该图位的替代方案，例如已有用户认可的构图或经核实的本机原图。

打开候选图复核 `referenceUse`，核对构图、视角和内容是否与当前目标一致。图库中的产品、配件、文字和徽标只用于识别来源和提炼视觉参考。当前型号的机身、规格和声明来自本次核实的事实和产品素材。若图库条目与本项目规则冲突，限定可以借鉴的部分或重新确定候选。

## 两张加强主图逐项计划图形

Enhanced Front 和 Enhanced Three-Quarter 共用按优先级排列的 `enhancedSellingPoints`。每项写 `id`、`label`、经核实的共同功能 `factIds`、`assetKinds: ["FEATURE_ICON"]`、对应的 `feature` 和英文 `shortText`。每张另写 `graphicLayout` 交代摆放。

在已核实的 `facts` 上用 `graphicContext.verifiedFeatures` 标明功能。工具按共享素材库选匹配图标，必要时以简短功能文字补足含义。无图标时用已核实的功能短文字。成图时逐项核对共有功能、软件徽标、文字和屏幕画面。

两张加强主图分别从项目策略取得 Windows 11 Pro 和 Microsoft Office 两个卖家软件卖点。它们在 `facts` 中记录为 `sold`，证据来自卖家的统一销售决定。工具将两项徽标加入各图的 `graphicsPlan.sellingPoints`，并在 `onImageText` 中记录两项可见名称。使用原图标识本身呈现字样。正面增强图额外从硬件依据选 CPU 和 GPU 系列徽标，不附加具体型号文字。Office 的 `renderTreatment` 要求透明底、无框，源素材的白底需清除。若缺少适用的系列徽标，先补充并登记真实素材，再批准该主图。

`graphicsPlan` 逐项输出资产编号、名称、路径、校验值和上图短文字，并记录本角度排版及放置区域。带屏机型使用真实屏幕，屏外机型沿用其规则指定的安全区域。制作时使用登记的原始图形图层，核对本机版本及缩略图可读性。

`PLANNED` 表示已形成制作方案。`REVIEW_REQUIRED` 表示有列出的缺项，例如本机角度或刊登素材条件；标记只作用于涉及的图位。计划是生成前的工作记录。成图仍需通过本项目的实际视觉、事实和交付检查。有图位级 `deliveryFolder` 时按该目录交付。正面增强主图存为 PNG，放进对应型号的 `02_IMAGES/brand/with office/`。赠品主图与介绍图分别按 `giftSetFront.deliveryFolder` 和 `giftSetInfo.deliveryFolder` 交付，两张使用独立文件名。其余标准图位沿用项目级 `deliveryFolder`。把消费者可见图片、产品 brief 和产品计划按本项目的交付规则保存，GitHub 只维护共用工具、项目策略和工作流说明。
