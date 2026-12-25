# Listing 图片参考库

[Drive 图片库](https://drive.google.com/drive/folders/1e-Ort0hBf0fb3IQOrlCMoyvuBDd3Un4Q) · [可筛选索引](https://docs.google.com/spreadsheets/d/1kLrvpKyQnSODbkmOX-5gw078tTi7cFv41DaZCeTSBcU/edit) · [GitHub 备份目录](../assets/listing-image-reference-library.json)

先按 `business` 或 `gaming` 定用途，再选择机型。

| 机型 | 目录 | 判断依据 |
| --- | --- | --- |
| Classic Laptop | `laptop/classic-laptop` | 常规翻盖笔记本，包含触屏款和仅能平放的款式 |
| 2-in-1 Laptop | `laptop/2-in-1-laptop` | 可核实支持帐篷、支架或平板等翻转形态 |
| All-in-One Desktop | `desktop/all-in-one-desktop` | 主机与显示屏集成在同一机身内 |
| Tower Desktop | `desktop/tower-desktop` | 独立塔式机箱，使用外接显示屏 |
| Mini PC | `desktop/mini` | 独立小型主机，使用外接显示屏 |

新图存放在 `<用途>/<laptop或desktop>/<机型>/<来源品牌>/<ASIN>`。按实际机身形态归类，核对准确型号或图集里的转轴和机身形态。每个 ASIN 对应一个来源商品，记录实际来源品牌，推荐参考品牌可有多个或留空。Drive 保存原图、索引和来源记录，两个 GitHub 项目保存同一份逐图目录。

## 做图和审阅时查参考

Brand Gaming 采用[索引参考与原创流程](listing-gallery-plan.md#gaming-参考与原创)。只查本索引的 Gaming 分类。缺少合适参考时按目标机型原创，全程不使用「主图风格图库」。Business 保留原流程。

1. 为目标产品按 Business 或 Gaming、上述五种机型之一及当前图位查找参考。先看推荐给目标品牌的图，再看同来源品牌与其他品牌的同图位参考。品牌匹配是排序信号。按具体产品的需求选择最贴合的构图、配色、打光或信息层级。
2. 在设计简报或审阅记录中，写明目标机型、所选参考编号和可借鉴的部分。使用跨品牌参考时，注明要针对目标产品改动的硬件外观、标识、接口或文案。图库没有合适图位时，按现行设计审批流程继续。
3. 使用目标机型的真实素材、已确认的型号和规格、适用的原始品牌标识与原创文案。保留对应图位的白底、屏幕范围、PT05 和接口准确性要求。完整制作前取得该目标机型的样式批准。

在任一个维护仓库中，可用 [目录工具](../scripts/listing_image_reference.py) 的 `--computer-type` 精确筛选。也可用 `--form-factor laptop` 或 `--form-factor desktop` 查整个大类。图位使用该项目的正式文件名。带上目标品牌时，结果会标记品牌推荐、同来源品牌或跨品牌参考。

```text
python scripts/listing_image_reference.py lookup --category business --computer-type all-in-one-desktop --brand Dell --slot PT08.png
```

## 批量收录 Amazon 链接

同一条消息有多个 Amazon 商品链接时，逐条匹配用户给出的用途（Business / Gaming）、来源品牌和机型类别。按每条链接的 ASIN 分组，独立核对商品与分类，收录到对应的 Drive 分类和 ASIN 文件夹。分类无法核实时，单独确认该组。

- 查重范围包含现有图库和本批其他 ASIN 组。同一 ASIN 在本批重复出现、同一 ASIN 已收录，或一张图片与已有条目或同批其他图片重复，都按下节暂停涉及的 ASIN 整组。向用户报告匹配的 ASIN、图集位置或参考编号、可用的图片链接和查重依据，等用户决定后再处理该组。
- 其他通过查重的组照常收录，当次更新 Drive 原图、索引和来源记录，并将已收录条目同步到两个 GitHub 目录。读回核对三处目录一致后，分别报告已收录的组和待用户决定的组。

## 收录前查重与确认

1. 从 Amazon 链接提取 ASIN，核对当前图库、Drive 索引、来源记录和两个 GitHub 目录。整组按 ASIN 对照，逐张按 ASIN 与原图集位置、来源图片标识、原图或归档文件的 SHA-256 查重。比较链接时忽略追踪参数。不同 ASIN 的同一张图也纳入查重。仅型号、系列或构图相似时，可标记为相似参考。
2. 发现同一 ASIN 已收录或有重复图片时，暂停涉及的 ASIN 整组的收录、改动与同步。先向用户列出本次和已有条目的 ASIN、对应参考编号或原图集位置、Drive 图集或图片链接，以及判定重复的依据。
3. 等用户明确决定跳过、保留、替换、合并或补收后，再按其指定范围处理。实际发生变更时，再按下节同步并核对三处目录。

## 新增图库时同步三处

1. 完成上节的收录检查后，保存已授权且实际可查看的图集图片，记录来源、顺序、用途、已确认的分类、机型类别、原始商品 ASIN 和品牌、推荐品牌及可复用的构图、配色、打光和版式。视觉备注省略原商品的规格、容量和原文案。
2. 更新 Drive 分类目录、表格索引和来源记录。核对图片链接、文件 ID、字节和实际父目录。图片、来源归属、推荐标签或可复用说明有变更时，由已验证的记录生成一份便携目录，使用相同字节更新 Drive 图片库的 `GITHUB_REFERENCE_CATALOG.json` 以及 `create-custom-pc-listing` 和 `Brand-Listing-Automation-System` 的 `assets/listing-image-reference-library.json`。
3. 从 Drive 和两个 GitHub 提交各读回一份目录，验证内容完全相同。记录上传核验结果、两个提交和目录校验值。如果某项失败，先读回实际状态再续做。本次 Drive 更新和两个 GitHub 更新均核验后，标记同步完成。
4. 仅删除本次入库下载的图片、构建文件和临时工作副本。清理前确认云端图片可访问且校验成功。有待修复的唯一副本保留到交付可靠。

```text
python scripts/listing_image_reference.py sync-check --drive-copy drive.json --custom-copy custom.json --brand-copy brand.json
```

参考图可来自不同机型。图库条目反映用户选中的视觉范例，目标机型的商品规格、权益和宣称仍按各项目的核实流程。
