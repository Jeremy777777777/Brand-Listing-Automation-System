# 原厂 PC 的 Amazon Listing Excel 填写指南

每次填写都从对应的 Amazon 展开版模板开始，另存为 `<Virtual ID>_BRAND_LISTING.xlsm`。在副本里填写 **Product Identity、Product Details、Safety & Compliance** 三个区块。用户补齐其余字段，价格和库存等销售数据由用户在另一份文件里处理。

## 选对模板和位置

| PC 类型 | 默认填写模板 | Product Identity | Product Details | Safety & Compliance |
| --- | --- | --- | --- | --- |
| 普通笔记本、2-in-1 | `NOTEBOOK_COMPUTER - Expanded.xlsm` | `G:U` | `AF:LJ` | `OA:SV` |
| All-in-One、Tower、Mini | `PERSONAL_COMPUTER - Expanded.xlsm` | `G:U` | `AF:IB` | `KX:PI` |

以上列范围适用于这两份已检查的模板。遇到更新版模板，重新读取 `Template` 的分组标题、字段标签和字段键，再确定对应列。按分组决定填写范围。左侧 `Listing Identity` 的 `SKU`、`Product Type` 和 `Listing Action` 由用户补齐或确认，其他区块也由用户处理。

`Product Identity` 中的 `Product Id Type`（`J8`）和 `Product Id`（`K8`，例如 UPC 或 Amazon ASIN）由用户填写。`Safety & Compliance` 中各个 `Warranty Description` 也由用户补充，笔记本模板为 `OB8:OD8`，台式机模板为 `KY8:LA8`。AI 填表和候选值计划跳过这些字段，保留用户已填的内容。

两份模板的 `Template` 工作表结构如下。

| 行 | 用途 |
| --- | --- |
| 第 3 行 | 区块标题，按这个标题识别可填写范围。 |
| 第 4 行 | Excel 显示的字段名，例如 `Item Name`、`Brand Name` 和 `Bullet Point`。 |
| 第 5 行 | 隐藏的字段键，用于识别同名字段及其顺序。 |
| 第 6 行 | Amazon 示例。示例值用于理解格式。 |
| 第 7 行 | 原模板的预填提示。 |
| 第 8 行 | 第一条产品记录。只在三个指定区块填写这一行。 |
| 第 9 行 | 第 8 行对应字段的临时依据说明区，使用该字段正下方的同列单元格。 |

第 8 行已有偏好设置预填内容。把范围内的预填值逐项和本次原厂机型核对，尤其是品牌、型号、描述和合规值。范围外的预填值保留给用户复核。保留所有工作表、表头、下拉选项、字段校验、格式及行列位置。

两份展开版的 `Template` 页已经显示三个负责区块内有字段名的列，方便查看同名字段的多个位置及配套单位。五个 `Bullet Point` 在两份模板里都是 `AG:AK`，交付前确认五列都可见。展开版保留原始 Amazon 模板的结构、隐藏行、范围外的列设置和数据校验。字段是否适用仍以 `Data Definitions` 和实际产品证据为准。

## 从各个工作表查填写规则

| 工作表 | 怎么用 |
| --- | --- |
| `Instructions` | 先确认模板要求和填写流程。两份模板都要求正式产品字段用英文。 |
| `Data Definitions` | 在 `Field Name` 找到 `Template` 第 5 行的同一字段键，再看 `Accepted Values`、`Example` 和 `Required?`。依次确认填什么、怎样填、何时必填。 |
| `Valid Values` | 查看同一产品类型和字段的允许选项。枚举按原始英文或原值填写，例如单位使用模板给出的 `Watt Hours`。 |
| `Browse Data` | 将实际机型匹配到对应分类。笔记本有 `2-in-1-laptop-computers` 和 `standard-laptop-computers`，台式机有 `all-in-one-computers`、`mini-computers` 和 `tower-computers`。填写 `Item Type Keyword` 时，在 `Template` 选择相应的完整下拉项。 |
| `Images` | 查阅模板附带的图片要求。`Template` 中的图片 URL 属于单独的 `Images` 区块，由用户处理。 |

**填一个字段时，先查定义，再查允许值，最后匹配证据。** `Required` 必须检查完整性。`Conditionally Required` 先判断当前配置是否触发条件，例如产品是否有适用的电池。`Optional` 只填有依据、适用于本机的内容。同名列用字段键区分，例如多条 `Bullet Point` 各有自己的序号。示例、旧预填值和下拉选项只能说明格式或允许范围，产品事实来自本次研究。下拉列表允许的宽泛选项仍须符合该字段更具体的定义和实际配置。

## Brand 的交付软件

每份 Brand Listing 的卖家交付系统都是 **Windows 11 Pro**。`Operating System` 固定填写 `Windows 11 Pro`。填写计划省略或留空时，生成器自动补齐，以保存后的单元格为准。检查结果的 `defaults_applied` 记录自动填写的字段。`Operating System Family` 使用 `Windows`。

Item Highlight、Product Description 和 Bullet Points 只要提到 Windows 11，顾客看到的版本统一写 **Windows 11 Pro**。以系统为卖点时，用 **Windows 11 Pro** 作为段落标题或 Bullet 的开头小标题，并在正文里写明由卖家随机器交付。检查工具会统一常见简写，并拦截这三处文案中的 Home 等其他版本。沿用的模板预填 Item Highlight 也会经过同样的检查。原厂系统版本归入研究记录，共用的增强主图显示两枚卖家提供的软件徽标。

**Windows 11 Pro** 和 **Microsoft 365** 是每份 Brand Listing 的固定卖点。两项都写入完整审稿标题和 Item Highlight，并在 Product Description 的卖家交付软件段注明。Microsoft 365 的套餐名称、期限和授权细节以卖家确认的实售内容为准。

## 商品标题与 Item Highlight

写标题前，先根据具体机型的主要用途核实 `brand_title.audience`，图集沿用同一分类。普通笔记本、二合一、一体机、塔式机和迷你主机的普通款与赠品款均适用。旧计划缺少用途时仍可预览，校验会标记 `review_required`，交付前需核实并补齐。手填标题也要人工核对用途。

| `brand_title.audience` | 固定用途词 | 标题片段示例 |
| --- | --- | --- |
| `business` | `Business & Student` | `ASUS Zenbook A14 Business & Student Laptop` |
| `gaming` | `Gaming` | `ASUS TUF Gaming A15 Laptop` |

完整英文审稿标题中写一次对应的用途词，`G8` 和 `H8` 两格合计也只写一次。系列名已含完整用途词时直接保留，例如 `TUF Gaming A15` 无需再加 `Gaming`。优先写入 `G8`。精简可选卖点后仍超过 75 个字符时，保留原有配置和色名位置，将完整用途词放在 `H8` 最前面，后接英文逗号和一个空格，例如 `Business & Student, Wi-Fi 7, …`。

所有 Brand Listing 的 `brand_title.model` 都填写市场系列名，例如 `Zenbook S14`。完整英文审稿标题、`G8` 和 `H8` 都不写整机型号编号、料号或 SKU。若旧文案混入 `UX5406AA` 等整机编号，可单独传入 `brand_title.model_number` 供剔除。保留系列名中的数字和模板 `Model Number` 字段的原值。

CPU 名称只去掉骁龙的长编号。例如 `Snapdragon X Plus X1P-42-100` 在上述三处均写作 `Snapdragon X Plus`。保留 `386H`、`258V`、`445` 等短 CPU 型号。

- **完整英文审稿标题** 依次写品牌和系列、内置屏幕和机型类别、CPU、已装内存和 SSD，再写显卡、接口、Copilot+ PC 等已核实的卖点，最后列出 Windows 11 Pro、Microsoft 365 和原厂色名。审稿标题不写赠品。
- **普通笔记本、2-in-1 和 All-in-One** 在系列名后集中写已核实的屏幕尺寸、分辨率、面板、刷新率和触控。根据实际配置和标题空间选用，例如 `14" WUXGA OLED` 或 `14" 3K OLED 120Hz Touchscreen`。**Tower 和 Mini** 在系列名后标出实际机型类别，并优先用处理器、显卡和已装容量表达配置。
- **所有 `G8` 均须写明内存容量和实际类型**。依据实售配置核对 `brand_title.memory_capacity` 和 `brand_title.memory_type`，不能凭能否升级推断类型。`fixed_memory` 只决定写法。已核实为板载 LPDDR5X 时优先写 `16GB LPDDR5X`，可更换的 DDR5 内存优先写 `16GB DDR5 RAM`。篇幅紧张时可省略单词 `RAM` 或精简其他卖点，不能删去容量或类型，也不能把其中一项移至 `H8`。存储按实际安装的 SSD 写，附带外部存储的套餐才使用总容量及拆分说明，例如 `5TB Storage (4TB SSD + 1TB Dock)`。
- **Amazon `Item Name`（`G8`）** 最多 **75 个字符，含空格**。普通款保留品牌、系列名、CPU 名称及短型号、内存容量和类型、内部 SSD 和完整原厂色名。预留色名空间后，再按篇幅选择屏幕卖点。
- **五件赠品款** 的 `G8` 依次写品牌、系列、屏幕卖点或机型类别、CPU 名称及短型号、内存容量和类型、SSD 容量。可用 `32GB LPDDR5X/1TB SSD` 紧凑排列。色名和赠品信息放在 `H8`。
- **`Item Highlight`（`H8`）** 最多 **125 个字符，含空格**。赠品款为[固定后缀](#五件赠品文案)和前面的一个空格预留 32 个字符。先为需要放在开头的用途词、原厂色名、Windows 11 Pro 和 Microsoft 365 留足空间，再利用剩余空间在色名前添加接口、连接能力等重要卖点。 [Amazon 美国站标题与 Item Highlights 公告](https://sellercentral.amazon.com/seller-forums/discussions/t/2f40628c-eb97-4b24-b983-cb1e331e06dc)

核对当前实售机型的机身颜色后，把准确色名填入 `brand_title.color`。各处统一使用原厂色名，例如 `Zabriskie Beige`。另核对模板的 `Color` 属性，当前笔记本模板为 `BE8`，台式机模板为 `BA8`。下拉允许通用色名时使用有依据的对应值，例如 `Luna Grey` 对应 `Gray`。下拉没有合适选项时，完整审稿标题和亮点仍写准确色名，属性按现有待确认流程处理。实售颜色待核实时，先确认原厂色名，再完成标题交付。

新建或修订 Brand Listing 时，用填写计划的 `brand_title` 对象提供下列信息。启用该对象后，校验和生成程序会使用生成的 G8、H8 并在 QA 中记录完整审稿标题。选择实物的 `computer_type`，适用值为 `classic-laptop`、`2-in-1-laptop`、`all-in-one-desktop`、`tower-desktop` 和 `mini`。`compact_cpu` 可提供保留短型号的简写，例如 `Core Ultra 9 386H`。使用 `--brand-title` 预览时，普通款可以直接传入下方的产品 JSON。预览赠品款时，传入含顶层 `brand_title` 和 `giftSet` 的 `fill-plan.json`。

```json
{
  "brand": "ASUS",
  "model": "Zenbook A14",
  "computer_type": "classic-laptop",
  "audience": "business",
  "display": "14\" WUXGA OLED",
  "display_details": "1920 x 1200 at 60Hz",
  "cpu": "Snapdragon X Plus",
  "memory_capacity": "16GB",
  "memory_type": "LPDDR5X",
  "fixed_memory": true,
  "ssd": "512GB SSD",
  "features": ["Copilot+ PC", "Dual USB4"],
  "color": "Zabriskie Beige"
}
```

上例的 `G8` 已用 74 个字符，因此保留配置和 `Zabriskie Beige`，将 `Business & Student` 放在 `H8` 开头。

```text
python scripts/amazon_template_rules.py "NOTEBOOK_COMPUTER - Expanded.xlsm" --brand-title verified-product.json
python scripts/amazon_template_rules.py "NOTEBOOK_COMPUTER - Expanded.xlsm" --brand-title fill-plan.json
```

## 原厂版的五条 Bullet Points

在 `AG8:AK8` 各写一条英文 Bullet Point，五格均为流程必填。每格以真正的圆点 `•` 加一个空格开头，后面写简短小标题、冒号和卖点正文。填写计划可用 `• Display: ...` 的结构。保存时给小标题加原生 Excel 字符级粗体，正文用常规字重。保修由用户在单独的 `Warranty Description` 字段补充。 [Amazon 美国站卖点指南](https://sellercentral.amazon.com/help/hub/reference/external/GX5L8BF8GLMML6CX?language=en_us)

- 第一条写该型号最有购买价值的实际用途。五条各讲一个不同的好处，每个好处都要有已核实的本机功能支撑。按机型选取屏幕、便携、翻转、键盘、摄像头隐私或连接等真实卖点。
- 已安装的 RAM 和 SSD 容量放在适用的标题与规格字段。五条卖点留给买家用得上的信息，避免写成内存和存储配置清单。
- CPU 和 GPU 可以写已核实的品牌、系列或具体型号。提到它们时，说明它们与哪项使用场景有关。性能、软件兼容性和加速能力必须有相应证据。
- 例如，已核实支持 360° 翻转的机型可写 `• 360-degree hinge: Switch from typing in laptop mode to sharing slides in stand mode.`。

## Generic Keyword 后台搜索词

每份原厂版工作簿都要填 `Generic Keyword`。两份当前模板均为 `AL8`，以第 5 行的 `generic_keyword` 字段键确认位置。Amazon 模板可将它标为 Optional，Brand Listing 交付仍将它作为必填项。

- 从已核实的机型、配置、功能和适用场景中选词。优先用买家会搜、标题和卖点中尚未覆盖的相关同义词、常用缩写和用途短语。
- 使用小写英文和单个空格，按词去重。排除品牌名、ASIN、型号等商品标识、促销词和无关或未经核实的词。
- 美国站的当期规则为少于 250 字节。填写检查按整个单元格的 UTF-8 字节数计算，含空格，最多 **249 字节**。优先写最相关的词，再用有价值的词尽量接近上限。相关词用完即可。换站点时先核对该站搜索词规则和适用字节额度。 [Amazon 美国站搜索词指南](https://sellercentral.amazon.com/help/hub/reference/external/G23501) · [Amazon 商品可发现性指南](https://sellercentral.amazon.com/help/hub/reference/external/G10471)

## Product Description 商品描述

在 `AF8` 写英文分段描述。每段的小标题单独占一行，下一行写正文，各段之间留一行空白。可用独立一行的准确商品名称开场。按该型号的实际使用场景安排段落，用已核实的卖点解释具体好处。例如，说明大屏如何帮助并排查看文档、翻转机身如何方便分享演示，或小机箱怎样给桌面腾出空间。需要说明某个用途时，可以写已核实的 CPU 或 GPU 型号及其作用。配置数字以标题与规格字段为主。卖家交付软件段写明 Windows 11 Pro 和 Microsoft 365。

填写计划可以直接用换行，也可以沿用含 `<br/>` 和 `<strong>` 的描述草稿。生成器保留标题和正文，用 Amazon 支持的 `</br>` 写入实际换行，用 `</br></br>` 留出段间空白。详情页的小标题通过单独占行和段间留白突出。以下是一个单元格的排版示意。

```text
[Product name]</br></br>[Feature heading]</br>[Feature text]</br></br>[Next heading]</br>[Next section text]
```

项目默认按保存后的 **2,000 字符**检查商品描述，含空格和换行标签。实际类目若给出更低的上限，以较低者为准。交付前回读保存的单元格，核对小标题、正文、段间空白和每项使用场景的依据。 [Amazon 刊登填写指引](https://sellercentral.amazon.com/seller-forums/discussions/t/5477ea7e-c310-4c7d-be0c-d4e7ea845ee9) · [Amazon 商品详情页规则](https://sellercentral.amazon.com/help/hub/reference/external/G200390640)

## 五件赠品文案

仅当顶层 `giftSet.id` 为 `five-piece-accessory-set` 且 `giftSet.status` 为 `verified` 时，在 `H8` 末尾写一次 `w/ JTD 5-Piece Accessory Bundle`。线缆版 `jtd`、触控笔版 `jtd-stylus` 和未填写 `variant` 的已核实旧记录都适用。`G8` 和完整审稿标题均不写赠品。无赠品或尚未核实时，所有字段均省略该后缀。

以 VL-1295 的 1TB 版本按 Business 分类为例，字符数包含空格。

| 字段 | 字符数 | 英文文案 |
| --- | ---: | --- |
| `G8` | 74 | `ASUS Zenbook S14 Business & Student Core Ultra 9 386H 32GB LPDDR5X/1TB SSD` |
| `H8` | 121 | `14" 3K OLED 120Hz Touchscreen, Wi-Fi 7, Scandinavian White, Windows 11 Pro, Microsoft 365 w/ JTD 5-Piece Accessory Bundle` |

确认该 Virtual ID 随单赠送这套五件赠品后，在 `Product Description`（`AF8`）正文中写一次 `a set of five accessories`，再在五条 `Bullet Points`（`AG8:AK8`）中选一条相关的卖点写一次。用一句自然的英文说明随单附送，例如 `Includes a set of five accessories.`。两处都用整套赠品来表述，无需逐件列名。

将该型号已核实的赠品记录从图集 brief 复制到 `fill-plan.json` 的顶层 `giftSet`。使用同一个赠品 ID、状态及证据来源。以下是字段示意，实际计划使用该型号的实售证据。

```json
{
  "giftSet": {
    "id": "five-piece-accessory-set",
    "status": "verified",
    "source": "Seller-confirmed offer for this Virtual ID"
  }
}
```

对于已核实的赠品款，检查工具会将手填 `G8` 中的旧后缀移到 `H8` 末尾。若超长，请精简可选卖点，保留完整后缀。交付前回读 `G8`、`H8`，确认 `G8` 有内存容量和类型，两格均无整机编号或骁龙长编号，并核对 CPU 名称、赠品位置、原厂色名和字符数。检查工具还会核对赠品短语在商品描述和五条卖点中是否各出现一次。确认赠品措辞放在相关卖点正文，并沿用现有的五条卖点结构。

## 候选值和下方注释

1. 必填项完成研究后仍无法核实，且有合理证据时，把**最有依据的候选值**放进第 8 行的目标格。`Safety & Compliance` 同样按这个规则准备待复核的内容。候选值仍须符合字段类型和允许值。有独立单位列时分开填写数字和单位，例如笔记本的电池能量和单位分别是 `PD8`、`PE8`，台式机对应 `LU8`、`LV8`。
2. 在该格正下方的同列第 9 行注明「候选 · 待确认」、来源、适用机型和仍待确认的原因。例如 `PD8` 的证据放 `PD9`。没有合理候选依据时，正式格先留空，在下方说明缺什么证据。
3. 下方格允许文本时可直接填写说明。若下拉或数值校验不接受说明文本，就把 Excel **备注（Note）**加在正下方那一格，保留原有校验。
4. 用户复核候选值，补齐其余字段，清除临时说明文字或备注。清理时只清除说明，不删除整行或调整模板。`Safety & Compliance` 候选值需先确认或更正，再准备上传 Amazon。

## 给 AI 使用的填写和检查流程

每次以当前使用的展开版 `.xlsm` 为来源提取字段。检查工具会按字段键读取 `Data Definitions`，查找 `Valid Values` 对应行，并尽可能解析 `Template` 对该机型实际生效的下拉项。字段清单包含单元格、所属区块、字段键、填写方、定义、必填状态和允许值。检查工具会拦下 AI 对用户字段的填写，并把这些字段从 AI 的必填检查中排除。 [字段规则读取与检查工具](https://github.com/Jeremy777777777/Brand-Listing-Automation-System/blob/main/scripts/amazon_template_rules.py)

```text
python scripts/amazon_template_rules.py "NOTEBOOK_COMPUTER - Expanded.xlsm"
python scripts/amazon_template_rules.py "PERSONAL_COMPUTER - Expanded.xlsm" --field L8 --field LU8 --field LV8
python scripts/amazon_template_rules.py "NOTEBOOK_COMPUTER - Expanded.xlsm" --check fill-plan.json
```

AI 先生成 `fill-plan.json`，用 `values` 列出准备写入第 8 行的英文或数字，用 `candidates` 为相应字段提供依据。下方只展示计划的两个字段，实际检查需要提交完整的填写计划。

```json
{
  "values": {
    "PD8": 50,
    "PE8": "Watt Hours"
  },
  "candidates": {
    "PD8": "示例：同一配置的原厂规格列出 50 Wh，仍需确认实际安装的电池。"
  }
}
```

工具通过 `notes_below` 指出说明应落在哪一格。`normalized_copy` 记录经转换后实际保存的手填标题、亮点、描述与卖点文案。工具检查范围、下拉、类型、单位、商品描述的换行、三处文案的 Windows 11 Pro 写法，以及五条卖点的圆点与小标题。工具也会检查关键词是否去重并符合上限，通过 `generic_keyword_bytes` 记录完整字节数。`errors_found` 先修正，`review_required` 先处理候选或人工核对事项。

使用 `scripts/build_local_listing.py` 保存 `.xlsm` 时，生成程序会回读 Item Name、Item Highlight、描述和五条卖点，核对文案、实际的换行标签和 Bullet 的 Excel 原生粗体。交付前对照机型用途复核完整审稿标题和保存后的 `G8`、`H8`，确认用途词拼写、位置和次数正确，手填标题也要检查。核对描述是否围绕实际用途、五条卖点是否各有依据并各讲一个好处，以及搜索词相关性、五列可见性和文字显示。再复核条件必填项、Excel 本身的校验和用户负责的字段，由用户清除备注并准备上传。

修订已经交付的 Brand Excel 时，按[交付和替换流程](../README.md#review-and-delivery)使用原 Drive 文件 ID。新版核验通过后，将同款另存的过时 Brand Excel 移到回收站，每款在 `01_LISTING` 保留一份现用 Brand Excel。
