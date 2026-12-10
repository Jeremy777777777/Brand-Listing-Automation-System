# 复审已有 Listing 并制作新版

用户提供 Virtual ID 和已有 Excel，或已有 Excel 在该 ID 的 Drive 产品目录可查时，进入本流程。适用于已研究的 `*_LISTING_DRAFT.xlsx`，也适用于已有的 Amazon Listing `.xlsm`。例如，已有自定义版、现在需要原厂版时，从已有研究提取可复用的机型事实，再按该机型的原厂配置版规则填写新版。若用户要求修改的交付物仍是自定义版 Listing Draft，使用 [create-custom-pc-listing 的已有商品修订流程](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/listing-draft-generation.md#已有商品局部修订与版本来源) 更新原工作簿体系和账本。

## 读取原始版本并核对范围

1. 先锁定 ERP 的精确 Virtual ID、已关联的 Service Tag、原厂机型及配置，完成 README 的型号和配置核验。记录本次要改的 Excel 或图片范围。找到同一 ID、匹配 marketplace 的原始 Excel 和对应研究账本、产品事实、来源。记录原文件及版本，先保留原始文件。类似机型只能提供线索。
2. 选择当前匹配机型和 marketplace 的 Amazon Expanded `.xlsm`。运行复审工具，查看旧值、原状态、来源和候选。Amazon 格式按区块和第 5 行完整字段键匹配，可处理列在新模板中移动的情况。自定义版 Draft 按工作表和字段名读取原证据行，结合两边 Definition 人工核对映射、单位和适用条件。遇到重名字段、不同单位或不同定义时，按实际字段逐项确认。参考报告保存在本次研究或临时范围内。

   ```powershell
   python scripts/review_existing_listing.py "existing-listing.xlsx" --template "NOTEBOOK_COMPUTER - Expanded.xlsm"
   ```

3. 逐项记录保留、修正、待确认或不适用的依据。保留适用于同一机型和本次销售配置、有可追溯来源的规格。优先核对实际 CPU、GPU、RAM、SSD、显示规格、颜色、接口和影响合规或图片的字段。保留工厂出货、ERP 当前装机、实际售卖和平台能力的区分。涉及差异、缺口、来源失效和模板新增字段时，按当前研究要求针对性补查。每次实际商品复研仍用核实的完整型号或零件号搜索 Best Buy，记录本次查询、日期、型号匹配、跨来源比较、线索和访问限制。先判定官方与 ERP 的有效适用范围，再用 Best Buy 辅助，之后查看 Amazon 等线索。沿用 [Best Buy 研究记录要求](https://github.com/Jeremy777777777/create-custom-pc-listing/blob/main/references/bestbuy-research.md)。
4. Excel 中的旧值和旧 VERIFIED 状态都是复审输入。继续保留有依据的候选及其限制。自定义版里的升级容量、可选配置、品牌与卖家描述、图片文案及保修条款要重新判定是否适用于原厂商品。价格、库存、UPC／ASIN 和卖家保修由现有卖家规则处理。

## 保存并复核新版 Excel

1. 根据 [Amazon Excel 填写指南](amazon-excel-template-guide.md) 形成当前字段的填写计划。用确认的原厂事实编写或修订标题、亮点、三段描述和五条要点。以当前模板的条件、允许值和单位为准。保留卖家字段。候选在审阅版注明依据及待确认事项，正式上架值和面向买家的文案须依据已确认事实。
2. 以当前 Expanded 模板或已确认仍适用的同商品品牌版为底稿。为第 8 行的目标值准备 `values`，为待核实值附 `candidates`。可用可选的 `clear` 列表明确清掉已经失效的旧技术字段。保留工作簿结构、格式、校验和用户已填内容。对底稿原有的候选备注进行人工复核，再执行写入。以下入口使用 Windows 桌面 Excel 和 PowerShell 7，在独立副本中写入并重新打开核对目标格、清除项和候选备注。

   ```powershell
   ./scripts/write_revised_listing.ps1 -TemplatePath "NOTEBOOK_COMPUTER - Expanded.xlsm" -FillPlanPath "fill-plan.json" -OutputPath "<Virtual ID>_BRAND_LISTING_v2.xlsm"
   ```

   先解决工具报告的错误。工具返回 `review_required` 时按报告地址核对候选、活动下拉、条件必填项和用户字段。检查实际文件及保留的工作表、公式、验证和备注。在没有桌面 Excel 的环境，先运行现有 `--check`，再使用支持保留原模板结构的 Excel 编辑流程写入副本并做相同读回核对。
3. 完成工作簿审核后，将版本化副本交付到既有 `01_LISTING`，核实准确的产品目录、实际文件及读回校验。保存原文件和本次变更依据。若关键事实仍未核实，按审阅状态交付并说明剩余事项。

## 用审核后的事实进入图片流程

列出发生变化的事实、受影响图位和实际需要的新图。批准沿用的机型风格按现有锁定项执行。新产品或重大风格变化先由用户审核实际机型的风格预览。首次原厂图片按 README 的 3 张主图和 PT01–PT08 交付。对现有原厂图做修订时，只重做受影响或用户指定的图。图上只用已确认、适用于当前售卖机的事实。已有源图必须核对是同一机型、颜色和实物结构。主图、接口图和其他副图仍按原工作流逐张 QA、版本化上传到 `02_IMAGES/brand` 并核对读回。若同一 Virtual ID 另有定制版图片，将定制版放在 `02_IMAGES/customization`。某个未确认字段只阻挡依赖它的内容。关键配置的核验问题走 README 的人工复核分支。
