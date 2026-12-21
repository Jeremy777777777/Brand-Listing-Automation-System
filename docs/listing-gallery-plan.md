# 逐张出图计划与参考图检索

新图集在生成前建立 3 张主图与 PT01–PT08 的计划。单张或部分修订只计划用户请求的图位。项目入口仍可只接收 Virtual ID，执行者按本项目的规则核实配置、市场和机身素材，将本次所需的证据与逐张制作任务写入工作目录中的 brief，再运行计划工具。

```text
python scripts/listing_gallery_plan.py --brief <work/gallery-brief.json> --output <work/gallery-plan.json>
```

默认读取本项目的 `assets/listing-gallery-policy.json` 和已同步的图集目录。指定 `--output` 时必须用新路径，不会覆盖既有计划。两项目沿用同一套参考图检索和品牌素材库。Brand 的计划器按共同硬件功能生成可供变体共用的图集。每张加强主图自动包含卖家提供的 Windows 11 Pro 和 Microsoft Office 标识。每个 Virtual ID 的正面增强主图还要加上已核实的 CPU 和 GPU 系列徽标各一枚。

## 准备 brief

`variationScope` 记录计划复用的一组变体，提供 `description`、`evidence` 和 `status`。用 `verified` 表示组内成员及相同机身、颜色、接口和画面功能已经核实。用 `pending` 保存待核的复用范围和依据，同图用于新变体前按具体成员复核。

- `virtualId`、`brand`、`model` 取目标产品的已核实身份。`category` 和 `computerType` 采用共享图集分类。`configurationScope` 由项目策略决定。若有已核实的 360° 翻折或 180° 平放，再写 `hinge`，分别使用字符串 `"360"` 或 `"180"`，并用 `hingeFactId` 指向支持该姿态的事实。
- 在 `facts` 中为每条事实提供稳定 ID 和 `text`、`source`、`status`、`scope`。状态为 `verified` 或 `pending`。`shared` 用于两方案都适用的硬件事实，`sold` 和 `option` 用于卖家配置，`factory` 用于原厂配置。给图位使用的事实标记 `galleryUse`。`shared-feature` 表示可上图的共同功能，`product-evidence` 表示机身或孔位核对的内部依据。CPU、GPU 具体型号、内存、存储及原厂系统写入各变体的 Listing 记录。正面增强图的 `factIds` 另需引用已核实的 `product-evidence` 硬件事实，在 `graphicContext` 中注明 `cpuBrand`、`cpuFamily`、`gpuBrand`、`gpuFamily`，并按已核实资料补充适用的 `cpuTier`、`cpuSeries`、`gpuTier` 或 `gpuSeries`。增强图的两个卖家软件标识由项目策略自动提供。
- 在 `productSources` 中为目标机型素材提供稳定 ID、`description`、`locator` 和 `status`。状态为 `usable`、`review-only` 或 `missing`。用 `review-only` 表示可以核对机身但刊登使用条件尚待核查，用 `missing` 列出具体缺少的角度或细节。图集参考编号不能代替这部分的本机证据。
- `slots` 的键是标准图位文件名。默认覆盖全部 11 张。局部修订用 `selectedSlots` 声明实际请求范围，只写这些图位的 brief。每张填 `title`、`goal`、`method`、`checks`、`factIds`、`productSourceIds`、`referenceUse` 和 `referenceFallback`。另用 `onImageText` 列出这一图位实际采用的英文标题或标签，纯图片用空数组，Strict 使用空数组。PT08 保留接口类型和各变体共享的连接功能。需要时加 `referenceTerms`（可在图库的主题或复用备注中匹配的原文关键词）和 `blockers`。项目未固定用途的附图需给 `role`，用符合当前系列或原厂卖点的名称。这些灵活图位可用 `referenceSlots` 在 PT01–PT07 中查与主题相符的图库槽位，例如 Brand 的 PT05 若展示隐私，可以指定通常有会议参考的 PT07。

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

工具先按用途、准确机型类别和图位检索。提供关键词时，按匹配词数量优先，再按品牌推荐、同来源品牌、跨品牌排序。同分保持目录顺序。需要翻折或平放的主图额外匹配对应姿态。每张记录一张选用的视觉参考、最多两张备选及其理由。没有合适候选时记录该图位的替代方案，例如已有用户认可的构图或经核实的本机原图。

打开候选图复核 `referenceUse`，核对构图、视角和内容是否与当前目标一致。图库中的产品、配件、文字和徽标只用于识别来源和提炼视觉参考。当前型号的机身、规格和声明来自本次核实的事实和产品素材。若图库条目与本项目规则冲突，限定可以借鉴的部分或重新确定候选。

## 两张加强主图逐项计划图形

Enhanced Front 和 Enhanced Three-Quarter 共用按优先级排列的 `enhancedSellingPoints`。每项写 `id`、`label`、经核实的共同功能 `factIds`、`assetKinds: ["FEATURE_ICON"]`、对应的 `feature` 和英文 `shortText`。每张另写 `graphicLayout` 交代摆放。

在已核实的 `facts` 上用 `graphicContext.verifiedFeatures` 标明功能。工具按共享素材库选匹配图标，必要时以简短功能文字补足含义。无图标时用已核实的功能短文字。成图时逐项核对共有功能、软件徽标、文字和屏幕画面。

两张加强主图分别从项目策略取得 Windows 11 Pro 和 Microsoft Office 两个卖家软件卖点。它们在 `facts` 中记录为 `sold`，证据来自卖家的统一销售决定。工具将两项徽标加入各图的 `graphicsPlan.sellingPoints`，并在 `onImageText` 中记录两项可见名称。使用原图标识本身呈现字样。正面增强图额外从硬件依据选 CPU 和 GPU 系列徽标，不附加具体型号文字。Office 的 `renderTreatment` 要求透明底、无框，源素材的白底需清除。若缺少适用的系列徽标，先补充并登记真实素材，再批准该主图。

`graphicsPlan` 逐项输出资产编号、名称、路径、校验值和上图短文字，并记录本角度排版及放置区域。带屏机型使用真实屏幕，屏外机型沿用其规则指定的安全区域。制作时使用登记的原始图形图层，核对本机版本及缩略图可读性。

`PLANNED` 表示已形成制作方案。`REVIEW_REQUIRED` 表示有列出的缺项，例如本机角度或刊登素材条件；标记只作用于涉及的图位。计划是生成前的工作记录。成图仍需通过本项目的实际视觉、事实和交付检查。有图位级 `deliveryFolder` 时按该目录交付。正面增强主图存为 PNG，放进对应型号的 `02_IMAGES/brand/with office/`。赠品主图与介绍图分别按 `giftSetFront.deliveryFolder` 和 `giftSetInfo.deliveryFolder` 交付，两张使用独立文件名。其余标准图位沿用项目级 `deliveryFolder`。把消费者可见图片、产品 brief 和产品计划按本项目的交付规则保存，GitHub 只维护共用工具、项目策略和工作流说明。
