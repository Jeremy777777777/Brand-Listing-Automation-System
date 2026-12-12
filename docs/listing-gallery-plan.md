# 逐张出图计划与参考图检索

新图集在生成前建立 3 张主图与 PT01–PT08 的计划。单张或部分修订只计划用户请求的图位。项目入口仍可只接收 Virtual ID，执行者按本项目的规则核实配置、市场和机身素材，将本次所需的证据与逐张制作任务写入工作目录中的 brief，再运行计划工具。

```text
python scripts/listing_gallery_plan.py --brief <work/gallery-brief.json> --output <work/gallery-plan.json>
```

默认读取本项目的 `assets/listing-gallery-policy.json` 和已同步的图集目录。指定 `--output` 时必须用新路径，不会覆盖既有计划。两项目共享查询及计划代码。选用各自的项目规则文件，保留原有系列的计划、审阅、发布和归档流程。

## 准备 brief

- `virtualId`、`brand`、`model` 取目标产品的已核实身份。`category` 和 `computerType` 采用共享图集分类。`configurationScope` 由项目策略决定。若有已核实的 360° 翻折或 180° 平放，再写 `hinge`，分别使用字符串 `"360"` 或 `"180"`，并用 `hingeFactId` 指向支持该姿态的事实。
- 在 `facts` 中为每条事实提供稳定 ID 和 `text`、`source`、`status`、`scope`。状态为 `verified` 或 `pending`。`shared` 用于两方案都适用的硬件事实，`sold` 和 `option` 用于卖家配置，`factory` 用于原厂配置。`configurationFactIds` 用于计划开头的目标配置摘要。证据有冲突时保留待核实项或记录如何解决，不把其他版本的配置带进来。
- 在 `productSources` 中为目标机型素材提供稳定 ID、`description`、`locator` 和 `status`。状态为 `usable`、`review-only` 或 `missing`。用 `review-only` 表示可以核对机身但刊登使用条件尚待核查，用 `missing` 列出具体缺少的角度或细节。图集参考编号不能代替这部分的本机证据。
- `slots` 的键是标准图位文件名。默认覆盖全部 11 张。局部修订用 `selectedSlots` 声明实际请求范围，只写这些图位的 brief。每张填 `title`、`goal`、`method`、`checks`、`factIds`、`productSourceIds`、`referenceUse` 和 `referenceFallback`。需要时加 `referenceTerms`（可在图库的主题或复用备注中匹配的原文关键词）和 `blockers`。项目未固定用途的附图需给 `role`，用符合当前系列或原厂卖点的名称。这些灵活图位可用 `referenceSlots` 在 PT01–PT07 中查与主题相符的图库槽位，例如 Brand 的 PT05 若展示隐私，可以指定通常有会议参考的 PT07。

## 怎么选图和读结果

工具先按用途、准确机型类别和图位检索。提供关键词时，按匹配词数量优先，再按品牌推荐、同来源品牌、跨品牌排序。同分保持目录顺序。需要翻折或平放的主图额外匹配对应姿态。每张记录一张选用的视觉参考、最多两张备选及其理由。没有合适候选时记录该图位的替代方案，例如已有用户认可的构图或经核实的本机原图。

打开候选图复核 `referenceUse`，核对构图、视角和内容是否与当前目标一致。图库中的产品、配件、文字和徽标只用于识别来源和提炼视觉参考。当前型号的机身、规格和声明来自本次核实的事实和产品素材。若图库条目与本项目规则冲突，限定可以借鉴的部分或重新确定候选。

`PLANNED` 表示已形成制作方案。`REVIEW_REQUIRED` 表示有列出的缺项，例如本机角度或刊登素材条件；标记只作用于涉及的图位。计划是生成前的工作记录。成图仍需通过本项目的实际视觉、事实和交付检查。把消费者可见图片、产品 brief 和产品计划按本项目的交付规则保存，GitHub 只维护共用工具、项目策略和工作流说明。
