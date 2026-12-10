# Listing 图片参考库

[Drive 图片库](https://drive.google.com/drive/folders/1e-Ort0hBf0fb3IQOrlCMoyvuBDd3Un4Q) · [可筛选索引](https://docs.google.com/spreadsheets/d/1kLrvpKyQnSODbkmOX-5gw078tTi7cFv41DaZCeTSBcU/edit) · [GitHub 备份目录](../assets/listing-image-reference-library.json)

在 `business` 和 `gaming` 下分别使用 `desktop`（台式机）与 `laptop`（笔记本）。图片存放在 `<分类>/<机型类别>/<ASIN>`。Drive 提供图片原链接、日常筛选索引和来源记录。两个 GitHub 项目保存相同的逐图 JSON 目录，其中包括设计分类、机型类别、图位、可复用做法、Drive 图片链接、Amazon 来源和校验值。

## 做图前查参考

1. 根据目标商品的定位先选 `business` 或 `gaming`，再按实际形态选 `desktop` 或 `laptop`。优先采用用户对参考图的分类，按实际机型确认机型类别。
2. 在同一分类和机型类别里，按当前图位找参考，例如增强正面主图、PT04 显示效果、PT06 键盘或 PT08 接口。记录参考图编号，以及这次借用的配色、镜头、构图或信息层级。遇到空分类、空机型类别或空图位，记录图库暂无合适条目并沿用该类型已适用的设计与审批流程。
3. 使用目标机型真实的正面、三分之四或局部视图，以及已确认的型号、配置和适用的原始品牌标识。按目标实际屏幕、键盘和接口调整合成图，重写买家文案。保留对应图位的白底、屏幕范围、PT05 和接口准确性要求。用户批准目标机型预览后，再进入完整制作。

在任一个维护仓库中，可用 [目录工具](../scripts/listing_image_reference.py) 查找参考。图位使用该项目的正式文件名。

```text
python scripts/listing_image_reference.py lookup --category business --form-factor laptop --slot PT08.png
```

## 新增图库时同步三处

1. 读取当前图库、Drive 索引、来源记录和两个 GitHub 目录。按 ASIN、图集位置和来源校验值查重。保存已授权且实际可查看的图集图片，记录来源、顺序、用途、已确认的分类和机型类别。
2. 更新 Drive 分类目录、表格索引和来源记录。核对图片链接、文件 ID、字节和实际父目录。由已经验证的记录生成一份便携目录，使用相同字节更新 Drive 图片库的 `GITHUB_REFERENCE_CATALOG.json` 以及 `create-custom-pc-listing` 和 `Brand-Listing-Automation-System` 的 `assets/listing-image-reference-library.json`。
3. 从 Drive 和两个 GitHub 提交各读回一份目录，验证内容完全相同。记录上传核验结果、两个提交和目录校验值。如果某项失败，先读回实际状态再续做。三处核验齐全后完成入库。
4. 仅删除本次入库下载的图片、构建文件和临时工作副本。清理前确认云端图片可访问且校验成功。有待修复的唯一副本保留到交付可靠。

```text
python scripts/listing_image_reference.py sync-check --drive-copy drive.json --custom-copy custom.json --brand-copy brand.json
```

参考图可来自不同机型。图库条目反映用户选中的视觉范例，目标机型的商品规格、权益和宣称仍按各项目的核实流程。
