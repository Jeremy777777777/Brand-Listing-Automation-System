# Listing 图片参考库

[Drive 图片库](https://drive.google.com/drive/folders/1e-Ort0hBf0fb3IQOrlCMoyvuBDd3Un4Q) · [可筛选索引](https://docs.google.com/spreadsheets/d/1kLrvpKyQnSODbkmOX-5gw078tTi7cFv41DaZCeTSBcU/edit)

先按 `business` 或 `gaming` 定用途，再选择机型。

| 机型 | 目录 | 判断依据 |
| --- | --- | --- |
| Classic Laptop | `laptop/classic-laptop` | 常规翻盖笔记本，包含触屏款和仅能平放的款式 |
| 2-in-1 Laptop | `laptop/2-in-1-laptop` | 可核实支持帐篷、支架或平板等翻转形态 |
| All-in-One Desktop | `desktop/all-in-one-desktop` | 主机与显示屏集成在同一机身内 |
| Tower Desktop | `desktop/tower-desktop` | 独立塔式机箱，使用外接显示屏 |
| Mini PC | `desktop/mini` | 独立小型主机，使用外接显示屏 |

新图存放在 `<用途>/<laptop或desktop>/<机型>/<来源品牌>/<ASIN>`。按实际机身形态归类，核对准确型号或图集里的转轴和机身形态。每个 ASIN 对应一个来源商品，记录实际来源品牌，推荐参考品牌可有多个或留空。Drive 统一保存原图、索引和来源登记。

## 做图和审阅时查参考

Brand Gaming 采用[索引参考与原创流程](listing-gallery-plan.md#gaming-参考与原创)。只查本索引的 Gaming 分类。缺少合适参考时按目标机型原创，全程不使用「主图风格图库」。Business 保留原流程。

1. 为目标产品按 Business 或 Gaming、上述五种机型之一及当前图位查找参考。先看推荐给目标品牌的图，再看同来源品牌与其他品牌的同图位参考。品牌匹配是排序信号。按具体产品的需求选择最贴合的构图、配色、打光或信息层级。
2. 在设计简报或审阅记录中，写明目标机型、所选参考编号和可借鉴的部分。使用跨品牌参考时，注明要针对目标产品改动的硬件外观、标识、接口或文案。图库没有合适图位时，按现行设计审批流程继续。
3. 使用目标机型的真实素材、已确认的型号和规格、适用的原始品牌标识与原创文案。保留对应图位的白底、屏幕范围、PT05 和接口准确性要求。完整制作前取得该目标机型的样式批准。

## 实时读取图片索引

制作、审阅与收录均以 Drive 中的「图片索引」为准。每次开始先读取整张索引，按本次读取结果完成选图。图集计划记录 `referenceIndex` 和 `indexReadAt`。读取失败、字段不完整、旧数据或共用链接冲突时，暂停受影响的步骤并说明原因。只有查询成功且确实找不到合适的图，才按本项目的规则采用备选方案。

在 Codex 中优先用已连接的 Google Drive。执行者直接取数，不需要用户导出文件或提供密钥。

1. 用 `get_spreadsheet_metadata` 确认上方表格 ID 和「图片索引」工作表，读取当前行数 `gridProperties.rowCount`。
2. 用 `get_spreadsheet_ranges` 读取该页从 A4 到 N 列末行的一个完整范围，指定 `value_render_option="FORMULA"`，以便取到 I/J 的真实网址。分段读取时核对版本一致、起止行和空行，按行号还原成一个范围。不要只取当前筛选结果。
3. 在本次请求中把元数据的 `spreadsheetId`、行数 `gridRows`、实际读取时间 `readAt`（带时区的 ISO 8601）和原始 `valueRanges` 组成一个 UTF-8 JSON 对象，通过标准输入交给带 `--index-stdin` 的命令。脚本校验表格、范围、表头和时效。超过五分钟重新读表，不能用新时间包装历史数据。示意结构如下。

```text
{"spreadsheetId":"<本次元数据的表格 ID>","gridRows":1000,"readAt":"<本次读取时间>","valueRanges":[{"range":"'图片索引'!A4:N1000","values":[<第 4 行表头>,<各条记录>]}]}
```

独立运行 Python 时，默认通过 [Google Sheets API](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/batchGet) 直接读取同一张表。由运行环境注入有该表读取权限的短期 OAuth 令牌 `GOOGLE_SHEETS_ACCESS_TOKEN`，只需 `spreadsheets.readonly`。禁止将凭据写入命令、日志或仓库。使用连接器标准输入时不需要这个环境变量。

```bash
python scripts/listing_image_reference.py check
python scripts/listing_image_reference.py lookup --category business --computer-type all-in-one-desktop --brand Dell --slot PT08.png
python scripts/listing_gallery_plan.py --brief gallery-brief.json --index-stdin
```

前两条同样可加 `--index-stdin`。按 `--computer-type` 筛选具体机型，或用 `--form-factor laptop` 和 `--form-factor desktop` 查询大类。查询保留每个来源的图位。出图计划按匹配程度排序后，相同原图只占一个候选位置。

## 批量收录 Amazon 链接

**日常收录和修订只操作 Google Drive。** 包括单条或多条商品链接、补图、归类和视觉备注。无需读取或修改 GitHub、提交 PR、合并或生成 JSON 检索目录。旧目录只作历史存档。规则或代码本身的变更才按项目维护流程执行。

1. 逐条解析 ASIN，核对用户标注的用途、来源品牌、商品型号与机身形态。仅在归属有冲突或无法核实时确认该组，其他组继续。保存有权使用且实际可看的商品图，按 Amazon 画廊顺序登记。
2. 结合最新索引、[来源登记](https://drive.google.com/file/d/1z-6gdhi6HPiOHrWXx4oK_d9QDaJPMlgk/view) 和本批其他商品，比对 ASIN 与位置、来源图片标识、原图和存档 SHA-256。忽略追踪参数，核对相似画面。相同画面的缩放、重新编码版本共用原图链接。仅构图相似或机身、配件、图文不同的画面分别存档。无需为重复图询问。
3. 已登记且未变化的图位跳过。保留每个新增来源的位置和独立商品链接，同图只上传一次。若同一图位内容改变，核对旧记录和修改范围后更新该行，保留历史来源，避免覆盖其他来源。写入前复核表格位置和来源登记版本，重试先读回实际状态。
4. 在原表追加或更新完整的 A:N 行，沿用现有格式和链接。第 4 行为表头，第 5 行起为数据。筛选和排序范围要覆盖 A:N，按需扩展行数。日常只显示 A:K。

| 列 | 写入内容 |
| --- | --- |
| A–E | 参考编号（ASIN 加连字符和两位起的图序，如 `B0FBHXJG7K-01`）、用途、机型类别、实际来源品牌、推荐品牌（可空，多项用逗号分隔） |
| F–H | 主题、配色、可借鉴的构图与打光。省略原商品的规格、容量和原文案 |
| I–K | Drive 原图和对应 ASIN 的 Amazon 页面使用直接网址或带字面网址的 HYPERLINK 公式，像素列填存档尺寸如 `1500 × 1500`。共用图在 I 列备注原图编号及来源尺寸 |
| L · targetSlots | 适用图位，英文逗号分隔。使用 `MAIN-STRICT.jpg`、`MAIN-ENHANCED-FRONT-CANDIDATE.png`、`MAIN-ENHANCED-THREE-QUARTER-CANDIDATE.png` 或 `PT01.png` 至 `PT08.png`。共用图沿用适用的图位 |
| M · canonicalReferenceId | 独立图填 A 列自身编号。共用图直接填首份原图编号，禁止串联引用 |
| N · storedSha256 | I 列实际存档文件的 64 位小写 SHA-256，同一张图共用相同值 |

5. 在 Drive 原文件 `REFERENCE_SOURCE_REGISTER.json` 保留已有记录，补齐本次原图和各 ASIN 图序、来源网址、来源尺寸与校验值、复用编号和索引范围。不要为复用位置新增独立图片条目。
6. 逐项读回核对图片的 ID、实际父文件夹、大小和 SHA-256，核对索引、来源登记、商品链接及复用关系。用新读取的索引执行 `check`，按本次范围报告图位、新增、复用和已存在图位。完成后只清理本次临时副本，云端未核验前保留唯一文件。
