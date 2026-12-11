# Listing 图片参考库

[Drive 图片库](https://drive.google.com/drive/folders/1e-Ort0hBf0fb3IQOrlCMoyvuBDd3Un4Q) · [可筛选索引](https://docs.google.com/spreadsheets/d/1kLrvpKyQnSODbkmOX-5gw078tTi7cFv41DaZCeTSBcU/edit) · [GitHub 备份目录](../assets/listing-image-reference-library.json)

在 `business` 和 `gaming` 下分别使用 `desktop`（台式机）与 `laptop`（笔记本）。新收录的图片存放在 `<分类>/<机型类别>/<来源品牌>/<ASIN>`。每个 Amazon 链接以 ASIN 对应一个原始商品，记录它的来源品牌，并单独标记建议参考的目标品牌。推荐可以有多个品牌，也可以留空。同一图库可供不同品牌和产品借鉴。Drive 提供原图、筛选索引和来源记录，两个 GitHub 项目保存同一份逐图目录。现有两组 Dell 图放在 [Business / Laptop / Dell](https://drive.google.com/drive/folders/1jz5bvHtnlBVUsls6GMq_XBFu9-VV7GiC)，推荐优先用于 Dell。

## 做图和审阅时查参考

1. 为目标产品按 Business 或 Gaming、真实机型类别及当前图位查找参考。先看推荐给目标品牌的图，再看同来源品牌与其他品牌的同图位参考。品牌匹配是排序信号。按具体产品的需求选择最贴合的构图、配色、打光或信息层级。
2. 在设计简报或审阅记录中，写明目标机型、所选参考编号和可借鉴的部分。使用跨品牌参考时，注明要针对目标产品改动的硬件外观、标识、接口或文案。图库没有合适图位时，按现行设计审批流程继续。
3. 使用目标机型的真实素材、已确认的型号和规格、适用的原始品牌标识与原创文案。保留对应图位的白底、屏幕范围、PT05 和接口准确性要求。完整制作前取得该目标机型的样式批准。

在任一个维护仓库中，可用 [目录工具](../scripts/listing_image_reference.py) 查找参考。图位使用该项目的正式文件名。带上目标品牌时，结果会标记品牌推荐、同来源品牌或跨品牌参考。

```text
python scripts/listing_image_reference.py lookup --category business --form-factor laptop --brand Dell --slot PT08.png
```

## 收录前查重与确认

1. 从 Amazon 链接提取 ASIN，核对当前图库、Drive 索引、来源记录和两个 GitHub 目录。整组按 ASIN 对照，逐张按 ASIN 与原图集位置、来源图片标识、原图或归档文件的 SHA-256 查重。比较链接时忽略追踪参数。不同 ASIN 的同一张图也纳入查重。仅型号、系列或构图相似时，可标记为相似参考。
2. 发现同一 ASIN 已收录或有重复图片时，暂停涉及条目的收录、改动与同步。先向用户列出本次和已有条目的 ASIN、对应参考编号或原图集位置、Drive 图集或图片链接，以及判定重复的依据。
3. 等用户明确决定跳过、保留、替换、合并或补收后，再按其指定范围处理。实际发生变更时，再按下节同步并核对三处目录。

## 新增图库时同步三处

1. 完成上节的收录检查后，保存已授权且实际可查看的图集图片，记录来源、顺序、用途、已确认的分类、机型类别、原始商品 ASIN 和品牌、推荐品牌及可复用做法。
2. 更新 Drive 分类目录、表格索引和来源记录。核对图片链接、文件 ID、字节和实际父目录。图片、来源归属、推荐标签或可复用说明有变更时，由已验证的记录生成一份便携目录，使用相同字节更新 Drive 图片库的 `GITHUB_REFERENCE_CATALOG.json` 以及 `create-custom-pc-listing` 和 `Brand-Listing-Automation-System` 的 `assets/listing-image-reference-library.json`。
3. 从 Drive 和两个 GitHub 提交各读回一份目录，验证内容完全相同。记录上传核验结果、两个提交和目录校验值。如果某项失败，先读回实际状态再续做。本次 Drive 更新和两个 GitHub 更新均核验后，标记同步完成。
4. 仅删除本次入库下载的图片、构建文件和临时工作副本。清理前确认云端图片可访问且校验成功。有待修复的唯一副本保留到交付可靠。

```text
python scripts/listing_image_reference.py sync-check --drive-copy drive.json --custom-copy custom.json --brand-copy brand.json
```

参考图可来自不同机型。图库条目反映用户选中的视觉范例，目标机型的商品规格、权益和宣称仍按各项目的核实流程。
