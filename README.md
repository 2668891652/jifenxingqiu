# 积分星球 · 全栈学习项目

这是一个把“真实资金类 App”改造成**纯积分教学项目**的完整示例：

- 后端：**FastAPI + SQLAlchemy 2.0 + Pydantic v2 + SQLite**
- 前端：**Vue 3 + Vite + Pinia + Vue Router + Axios**
- 测试：业务单测 + 真实 HTTP 冒烟测试，全部脚本化

> ⚠️ **纯教学演示**：所有“积分”“收益”“认购”都是数据库里的虚拟积分（最多保留两位小数）。
> 没有真实支付网关和真实资金；充值、提现、转赠只是模拟积分操作，没有加密货币/银行卡；身份认证仅为模拟，不接入真实核验、不采集证件照片，只保存模拟姓名和脱敏号码，
> 也没有贷款、多级分佣、远程 H5 更新等模块。请勿把它改成任何形式的资金盘或投资项目。

---

## 1. 运行起来

### 1.1 后端（FastAPI）

需要 Python 3.12+（3.11 也可以，但建议 3.12+）。

```powershell
cd backend

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

# 建库 + 灌演示数据。注意：会清空当前数据库！
python scripts/seed.py

# 启动
python -m uvicorn app.main:app --reload --port 8000
```

也可以直接运行：

```powershell
cd backend
.\run.ps1
```

`run.ps1` 默认会创建虚拟环境、装依赖、重置并灌种子数据，然后启动服务；
如果不想每次重置数据库，可以加 `-SkipSeed`。

- Swagger 文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/api/health>

默认使用 SQLite（`backend/points.db`）。如果想换 MySQL：

```powershell
# backend/.env
DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/points_platform?charset=utf8mb4
```

再安装 `PyMySQL` 即可，业务代码不需要改。

### 1.2 前端（Vue 3）

```powershell
cd frontend

npm install
npm run dev
```

打开 <http://127.0.0.1:5173>。Vite 已经配置把 `/api` 代理到 `http://127.0.0.1:8000`。

也可以先构建再看构建产物：

```powershell
npm run build
npm run preview
```

### 1.3 演示账号

| 用户ID | 邮箱 | 密码 | 等级 | 说明 |
| --- | --- | --- | --- | --- |
| `514567` | `13900000001@example.com` | `123456` | VIP用户 | 演示用户 A（有历史订单和收益） |
| `672215` | `13900000002@example.com` | `123456` | 普通用户 | 演示用户 B（暂无计划订单） |
| `100001` | `13800000000@example.com` | `admin123` | SVIP用户 | 管理员（可调用 `/admin/stats`、`/admin/settle`） |

登录页输入邮箱和密码即可直接登录。
**登录方式为“邮箱 + 密码”**，不再使用手机号或用户ID直接登录；注册和修改登录密码仍需要邮箱验证码。
验证码配置见 [1.13 邮箱验证码与 Gmail 配置](#113-邮箱验证码与-gmail-配置)；管理员可在“管理后台 → 邮箱配置”填写 Gmail。
等级由认购记录自动计算：小星认购过体验计划和其他计划，所以是 VIP 用户；管理员账号保持 SVIP。

演示账号默认未设置支付密码；首次提现或转赠前，需要到“我的 → 个人资料与安全”设置 6 位支付密码。
注册新账号必须填写有效的邀请码，可以在任意演示账号的“邀请好友”页面查看/复制。
充值、提现提交后都需要管理员审核，审核通过后积分才会变动。
演示账号默认未完成身份认证；认购计划、商城兑换、充值、提现、转赠前，需要先到“个人资料与安全”完成身份认证。
演示账号中默认只有管理员是 SVIP，且管理员没有下级；要测试 SVIP 特权，可先用管理员把某个有下级的账号（如小星、小明）设为 SVIP，再用其下级认购非体验计划（如积分星球计划A/B）。

另外还有 6 个演示用户（密码均为 `123456`），可以在管理后台的“用户”页面看到：

| 用户ID | 邮箱 | 昵称 | 等级 | 积分 | 状态 |
| --- | --- | --- | --- | --- | --- |
| `537730` | `13900000003@example.com` | 小明 | 普通用户 | 1200 | 正常 |
| `577645` | `13900000004@example.com` | 小红 | 普通用户 | 800 | 正常 |
| `695707` | `13900000005@example.com` | 阿杰 | 普通用户 | 2560 | 默认禁用 |
| `754386` | `13900000006@example.com` | 小雨 | 普通用户 | 0 | 正常 |
| `615460` | `13900000007@example.com` | 老王 | 普通用户 | 5000 | 正常 |
| `961064` | `13900000008@example.com` | 小美 | 普通用户 | 360 | 正常 |

> 以上是种子数据初始值；运行期间可以在管理后台调整积分、等级和状态，实际以页面显示为准。

种子数据还会生成 **300 个批量演示用户**：

- 邮箱：`13700000001@example.com` ~ `13700000300@example.com`，密码统一为 `123456`
- 昵称：按姓氏 + 名字组合生成；积分、加入时间按规则分布；初始等级均为普通用户
- 其中约 12 个账号默认禁用，用于测试禁用状态
- 用户ID：在 `184990` ~ `999999` 中随机分配（例如内部 ID 10 → `720657`，内部 ID 309 → `871250`）；加上前面 9 个，共约 **309 个用户**
- 管理后台用户列表已支持“加载更多”分页，可按用户ID/邮箱/昵称搜索
- 批量用户已补邀请关系：按顺序轮流分配给 6 位启用中的演示用户
  （小星、阿月、小明、小红、小雨、老王），每人 50 个直推，每个批量用户都有自己的邀请码

### 1.4 联系我们页面

首页快捷入口和“我的”菜单里的“联系我们”会打开 `/contact` 页面。
页面现在只展示 **一张图片**，由管理员在“管理后台 → 联系图片”上传设置：

- 已移除邮箱、微信、GitHub、答疑时间等所有联系方式
- 管理员上传 JPG / PNG / WebP 图片，前端自动压缩到最大 1200px 后保存
- 图片以 data URL 存在 `site_settings` 表（key=`contact_image`），后端限制原图不超过 2MB
- 未设置图片时显示“管理员暂未设置联系图片”
- 公开接口：`GET /content/contact`；管理接口：`GET /admin/contact`、`PUT /admin/contact`

### 1.5 我的地址

“我的”菜单里的“我的地址”会打开 `/addresses`。支持新增、编辑、删除、设为默认；
第一个地址会自动设为默认，删除默认地址时会自动把另一个地址提升为默认。
地址目前是独立的地址簿练习，尚未接入商城订单或真实物流。

### 1.6 邀请好友

首页横幅或“我的”菜单里的“邀请好友”会打开 `/invite`。
每个用户有一个 8 位邀请码；页面会自动生成一张邀请海报（含邀请码和二维码），
可以复制邀请码或保存海报发给好友。二维码指向 `/register?code=你的邀请码`。
好友注册时邀请码是必填的，不填或填错都无法注册成功。
海报由前端 Canvas 生成，二维码使用 `qrcode-generator`。
海报二维码按当前页面的 origin 生成；如果要用手机扫码，请通过局域网 IP 或公网域名访问前端。
邀请页会展示 **直推人数**、**团队总人数** 和 **团队奖励**：直推是直接邀请的好友数，
团队总人数包含直推和所有层级的间接好友（不含自己）；团队奖励是已入账的团队奖励合计。
邀请页下方有“我的团队”明细，可切换“全部成员 / 直推好友 / 间接成员”：
显示昵称、脱敏邮箱、层级、加入时间，以及间接成员的上级昵称。

**团队奖励（随计划每期产出发放）**：

- 体验计划（`plan_type=trial`）：每期产出时，直推上级额外获得当期收益的 **50%**
- 其他计划（`plan_type=standard`）：每期产出时，直推上级额外获得当期收益的 **10%**，上上级额外获得 **5%**
- **SVIP 特权**：邀请链上任意下级认购其他计划（非体验计划）时，每位 SVIP 上级立即获得 **认购消耗积分的 5%**（不限层级；若链上有多个 SVIP，各自获得 5%）；**体验计划不触发 SVIP 特权奖励**
- 团队产出奖励最多两级，更高层级不参与；SVIP 特权不限层级；注册本身仍不发放邀请积分奖励
- 奖励按当期收益分别计算，四舍五入到两位小数；不足 0.01 时该笔不发放
- 例如普通计划某期产出 10.00 积分：直推上级 +1.00，上上级 +0.50；体验计划某期产出 1.00 积分：直推上级 +0.50
- 团队产出奖励流水类型为 `team_commission`，SVIP 特权奖励流水类型为 `svip_privilege`，可在钱包流水中分别筛选“团队奖励”“SVIP奖励”查看；邀请页的“团队奖励”合计包含这两类

充值、提现、转赠均为模拟，不涉及真实资金。
种子数据里预置了一条演示邀请链：小星 → 小明 → 小红 → 小美。
批量用户也按邀请码分配到了 6 位团队长：小星、阿月、小明、小红、小雨、老王各 50 个直推。
对应的直推 / 团队人数为：小星 51 / 153、阿月 50 / 50、小明 51 / 102、小红 51 / 51、小雨 50 / 50、老王 50 / 50。

### 1.7 管理员后台

使用管理员账号 `13800000000@example.com / admin123` 登录后默认进入 `/admin`；
普通用户看不到入口，直接访问后台路由会被前端拦截，后端管理接口会返回 403。

- **概览**：用户、计划、商品、订单、邀请关系、团队长、已认证用户、待审核充值/提现等统计，团队长排行，一键结算到期收益
- **用户**：按用户ID/邮箱/昵称搜索、分页加载更多、查看积分/直推人数/团队总人数、邀请码/邀请人/身份认证状态、点击“查看团队”查看成员明细（完整邮箱、积分、状态、等级、层级和上级）、修改用户等级、调整积分（会写 `admin_adjust` 流水）、启用/禁用（不能禁用管理员账号）、撤销实名认证（清空认证信息，用户需重新认证）。禁用用户时会立即停止其运行中的计划并取消未到期收益，碎片赠送订单也不退回碎片；重新启用不会恢复已停止的计划，需要重新认购
- **充值提现**：审核用户提交的充值/提现申请，可按状态、类型、用户搜索，通过或拒绝（可填写拒绝原因）；页面顶部可设置充值提示文案，提现申请会显示用户备注
- **计划**：新增、编辑、上架/下架（总份数不能小于已售份数），设置计划类型（体验计划 / 其他计划）和每份赠送星球碎片
- **商品**：新增、编辑、上架/下架，上传/更换商品图片
- **公告**：发布、编辑、删除；用户登录后进入应用会自动弹窗展示最新 5 条公告（置顶优先），公告资讯页仍可查看全部
- **联系图片**：上传/更换/清除“联系我们”页面展示的图片
- **邮箱配置**：在后台配置 Gmail SMTP（发信邮箱、Google 应用专用密码、测试收件邮箱、开发模式）、验证码有效期与重发间隔，并可发送测试邮件；保存后立即生效，无需重启后端

后台路由为 `/admin`，子页面包括 `users`、`wallet`、`tasks`、`products`、`announcements`、`contact`、`email`。

### 1.8 用户等级

用户有 4 个等级：普通用户（`normal`）、体验用户（`trial`）、VIP用户（`vip`）、SVIP用户（`svip`）。

- 新注册用户默认是 **普通用户**。
- 系统按认购记录自动计算等级：
  - 没有任何认购记录 → 普通用户
  - 只认购过体验计划（任务类型为“体验计划”）→ 体验用户
  - 认购过任意其他计划（任务类型为“其他计划”）→ VIP 用户
  - 同时认购过体验计划和其他计划 → VIP 用户
- 认购成功后立即重新计算等级；订单到期后不回退等级（按历史认购记录计算，只要认购过其他计划就保持 VIP）。
- **SVIP 用户只能由管理员设置**：自动规则永远不会产生 SVIP，也不会修改已有的 SVIP。
- **SVIP 特权**：邀请链上任意下级认购其他计划（非体验计划）时，SVIP 上级立即获得认购消耗积分的 5%；体验计划不触发；不限层级，多个 SVIP 祖先各自获得 5%，认购失败不发放。
- 管理员可以在“管理后台 → 用户”的“用户等级”下拉框中手动设置任意等级，也可以调用 `PUT /admin/users/{id}/level`；除 SVIP 外，用户下次认购计划时会按上述规则重新计算。
- 管理员在“管理后台 → 计划”中为计划选择“体验计划”或“其他计划”；旧数据库升级时，标题包含“体验”的旧计划会自动归类为体验计划。
- 升级时会按现有订单重算一次用户等级；种子数据中管理员为 SVIP、小星因有订单为 VIP，其余用户为普通用户。
- 等级只用于身份展示，不影响权限、积分收益或邀请关系。
- “我的”页面个人资料、管理后台用户列表、团队成员明细都会显示用户等级。
- **管理员认购不受份数限制**：管理员账号认购计划时不受最少份数、每人限购和剩余份数限制，只要积分足够即可认购；普通用户仍按份数限制校验。

### 1.9 充值提现审核与转赠

“我的积分”页面顶部提供“充值 / 提现 / 转赠”三个按钮，全部是模拟积分操作，不接真实支付、不产生真实资金：

- **充值申请**：必须上传充值凭证图片（JPG/PNG/WebP，自动压缩，原图不超过 2MB），提交后进入“审核中”，积分不变；管理员通过后才增加积分并写入 `recharge` 流水
- **提现申请**：需先设置支付密码，提交时带 `pay_password`，最低提现 1 个积分；提交后进入“审核中”，积分暂不扣减；
  管理员通过后才扣减积分并写入 `withdraw` 流水
- **提现备注**：用户提交提现时可填写备注（选填，最多 200 字），管理员在审核列表看到“用户备注”，用户自己的申请记录也会显示
- **充值提示**：管理员在“充值提现”页顶部设置充值提示文案；用户打开充值弹窗时看到提示，点击提示区域即可复制
- **充值凭证**：管理员在充值提现审核列表看到充值凭证缩略图，点击可查看大图；凭证保存在 `wallet_requests.proof_image`
- **充值提现记录**：钱包页展示每笔申请的状态（审核中 / 已通过 / 已拒绝）、申请时间、审核时间、拒绝原因
- **提现额度**：审核中的提现会占用可提现额度，避免重复提交超过余额的申请；如果提交后用户又消费了积分，
  管理员通过时可能因余额不足失败，需要拒绝该申请
- **模拟转赠**：即时到账，不经过审核，最低转赠 1 个积分；填写对方用户ID或邮箱和积分，发送方写 `transfer_out`、
  接收方写 `transfer_in` 两条流水；不能转给自己，对方不存在或被禁用会被拒绝；需验证支付密码
- 钱包流水的“充值 / 提现 / 转赠”筛选只展示审核通过后的记录
- 钱包和首页的“近24小时收益”按最近 24 小时内入账的计划收益统计
- 直推/上上级的团队奖励流水可以在钱包流水中筛选“团队奖励”查看
- SVIP 上级的即时 5% 特权奖励可在钱包流水中筛选“SVIP奖励”查看
- 钱包页会展示当前“星球碎片”余额

接口：

- `POST /wallet/recharge`，body：`{"amount": 100.50, "proof_image": "data:image/jpeg;base64,..."}`，凭证图片必填，返回待审核申请
- `POST /wallet/withdraw`，body：`{"amount": 50.25, "pay_password": "123456", "remark": "提现备注"}`，返回待审核申请
- `GET /wallet` 返回当前用户的积分、碎片和充值提示 `recharge_prompt`
- `GET /wallet/requests?page&size&status&kind`：我的充值提现申请与审核状态
- `POST /wallet/transfer`，body：`{"uid": "672215", "amount": 50.50, "remark": "备注", "pay_password": "123456"}`；也可以传 `{"email": "13900000002@example.com", ...}`
- 管理端：
  - `GET /admin/wallet/requests?page&size&status&kind&keyword`：审核列表（充值申请含 `proof_image` 凭证，提现申请含 `remark`）
  - `POST /admin/wallet/requests/{id}/approve`：通过申请
  - `POST /admin/wallet/requests/{id}/reject`，body：`{"reason": "拒绝原因"}`：拒绝申请
  - `GET /admin/recharge-prompt` `PUT /admin/recharge-prompt`，body：`{"text": "充值提示文案"}`：获取/设置充值提示

充值不需要支付密码；提现/转赠未设置支付密码、支付密码错误、低于 1 个积分、重复审核、转赠给自己、对方不存在或对方被禁用都会返回 4000；余额不足返回 4001。

### 1.10 用户 ID

每个用户有一个对外使用的“用户ID”：

- 管理员（内部 ID 1）固定为 `100001`
- 其他用户在 `184990` ~ `999999` 中**随机分配** 6 位用户ID，不按注册顺序连续编号，避免暴露真实用户增长速度
- 同一个内部 ID 始终对应同一个用户ID（使用稳定的可逆置换，不新增数据库字段）；当前示例：内部 ID 2 → `514567`，内部 ID 3 → `672215`

- **查看/复制**：“我的”页面昵称下方会显示用户ID，可一键复制
- **登录**：登录页使用“邮箱 + 密码”，不再支持用户ID直接登录
- **转赠**：填写对方用户ID或邮箱都可以；接口用 `uid` 或 `email` 字段
- **后台**：用户列表、团队成员、团队明细都会显示用户ID；后台搜索支持用户ID、邮箱或昵称
- **接口返回**：登录、注册、`/auth/me`、后台用户列表和团队成员都会同时返回 `id`（内部ID）与 `uid`（展示用户ID）

> 用户ID只用于展示和便捷操作，不是安全凭证；登录仍然需要邮箱和密码。

### 1.11 个人资料与安全

“我的 → 个人资料与安全”会打开 `/settings` 页面，包含：

- **头像**：上传 JPG / PNG / WebP 图片，前端裁剪压缩为 200×200 JPEG 后保存；可恢复默认头像
- **昵称**：修改后显示在首页、个人中心、邀请团队成员和后台用户列表
- **登录密码**：输入原密码、邮箱验证码和新密码后修改；验证码会发送到当前邮箱
- **支付密码**：6 位数字；首次设置直接保存，修改时需验证原支付密码
- **身份认证**：填写姓名和 18 位身份证号，提交后立即变为“已认证”；只保存姓名和脱敏证件号，不保存完整号码；管理员可在后台撤销认证，撤销后用户需重新认证，同时其未结算的体验计划赠送订单会被撤销并把碎片退回上级。提交时会做基本规则校验：姓名 2-30 位中文或英文、不能含数字或符号；身份证号校验地区码、出生日期和最后一位校验码（MOD 11-2）
- **强制校验**：完成身份认证后才能认购计划、商城兑换、充值、提现、转赠；浏览内容、修改资料和邀请好友不受限制
- 提现和转赠必须先设置支付密码，并在操作时验证支付密码；充值不需要
- “我的”和首页头像、团队成员头像都会显示新头像

接口：

- `PUT /auth/me`，body：`{"nickname": "新昵称", "avatar": "data:image/jpeg;base64,..."}`（两个字段可只传一个；`avatar: ""` 表示恢复默认头像）
- `PUT /auth/password`，body：`{"old_password": "...", "new_password": "..."}`
- `PUT /auth/payment-password`，body：`{"new_password": "123456"}`；修改时加上 `"old_password"`
- `POST /auth/identity`，body：`{"real_name": "张三", "id_number": "110101199001011237"}`：提交身份认证；姓名、地区码、出生日期或校验位不符合规则返回 4000，重复提交返回 4000
- `POST /admin/users/{id}/identity/revoke`：管理员撤销指定用户的实名认证，清空姓名、脱敏证件号和认证时间

头像以 base64 data URL 存在 `users.avatar`；支付密码只存哈希，接口只返回 `has_pay_password`，不会返回明文或哈希。
身份认证不接入公安/第三方核验，不采集照片；前端和后端都会做基本的姓名、地区码、出生日期和校验位校验；`users` 只保存 `identity_name`、脱敏后的 `identity_number_masked`、`identity_verified` 和认证时间，完整证件号不落库。

### 1.12 星球碎片

**注册赠送**

- 新用户注册成功后立即赠送 **2 个星球碎片**（`REGISTER_GIFT_FRAGMENTS` 默认 2）
- 老用户补发：旧库升级时会给此前已注册的用户统一补发 2 个星球碎片，并在 `users.fragment_gift_granted` 标记，之后不会重复补发
- 注册赠送的碎片可以在钱包页和“我的”页面看到，也可以用于给直推下级赠送体验计划

**认购计划赠送**

认购积分计划时会赠送“星球碎片”，具体数量由管理员在“管理后台 → 计划”中设置：

- 计划字段：**每份赠送星球碎片**（整数，`0` 表示不赠送）
- 用户认购 `U` 份，获得 `每份赠送碎片 × U` 个碎片
- 认购成功时**立即到账**；认购失败或事务回滚不会赠送
- 订单会保存本次赠送的碎片数（`fragments_gained`），之后管理员修改计划配置不影响历史订单
- 展示位置：
  - 计划卡片显示“赠碎片 N”
  - 计划详情显示“每份赠碎片”和“预计赠送碎片”
  - 订单详情显示本次“赠送碎片”
  - “我的”页面、钱包页、管理后台用户列表显示当前碎片余额
- 种子计划默认赠送：新手体验计划 1、每日积分计划 2、进阶挑战计划 10、限时体验计划 5
- 现有数据库升级后，已有计划默认赠送 `0`，需要在后台计划编辑中设置

**使用星球碎片：给直推下级赠送体验计划**

- 只能由用户本人使用，且赠送方必须已完成身份认证
- 只能赠送给自己的**直推下级**（对方账号需为正常状态），并且**接收方也必须已完成身份认证**；未认证的直推下级不能接收体验计划（列表中会标注“未认证，不可赠送”，接口也会拒绝）
- 不能赠送给自己，也不能赠送给间接下级或其他用户
- 如果接收方后来被管理员撤销认证，或在规则上线前未认证就收到了赠送，仍在运行中的赠送订单会被撤销：未到期收益标记为“已取消”、订单显示“已撤销”、已占用份数释放、消耗的碎片原路退回上级；已经入账的收益不追回
- 被禁用的账号同样停止计划产出：运行中的积分计划/体验计划订单会变为“已撤销”，未到期收益取消，已占用份数释放；碎片赠送的订单也不退回碎片；已入账收益不追回
- 每次消耗 **1 个星球碎片**，选择 1 个上架中的体验计划，赠送 1 个最低认购份数（通常为 1 份）
- 赠送后：下级获得该体验计划的订单并持有体验计划，不扣除下级积分
- 赠送的订单不额外给下级赠送星球碎片（`fragments_gained=0`），订单会标记为碎片赠送（`payment_mode=fragments`、`fragments_cost=1`）
- 下级持有体验计划后，按正常规则产生每 24 小时收益、更新等级；直推上级仍按体验计划的每期产出规则获得 50% 团队奖励；体验计划不触发 SVIP 5% 特权
- 入口：钱包页“星球碎片”卡片 → “赠送给直推下级”，选择直推下级和体验计划

接口：

- `GET /fragments/gift-options`：返回碎片余额、可赠送的直推下级（含 `identity_verified` 标记）、上架中的体验计划、每次消耗碎片数
- `POST /fragments/gift`，body：`{"recipient_uid": "672215", "task_id": 1}`：使用碎片赠送体验计划
- 批量撤销未认证接收方的旧赠送订单：`cd backend; python scripts/revoke_unverified_gifts.py`（只预览）/ `python scripts/revoke_unverified_gifts.py --apply`（执行撤销并退碎片）；脚本可重复执行，不会重复退碎片
- 批量停止已禁用用户的运行中计划：`cd backend; python scripts/stop_disabled_products.py`（只预览）/ `python scripts/stop_disabled_products.py --apply`（执行停止，不退回碎片）；脚本可重复执行

### 1.13 邮箱验证码与 Gmail 配置

账号体系已从手机号改为邮箱。登录只需邮箱和密码，以下两个场景需要邮箱验证码：

- **注册**：邮箱 + 邮箱验证码 + 昵称（可选）+ 邀请码 + 密码
- **修改登录密码**：原密码 + 邮箱验证码 + 新密码（需先登录）

注册邮箱仅接受主流邮箱服务商：

- 国内：`qq.com`、`foxmail.com`、`vip.qq.com`、`163.com`、`126.com`、`yeah.net`、`188.com`、`vip.163.com`、`vip.126.com`、`sina.com`、`sina.cn`、`vip.sina.com`、`sohu.com`、`139.com`、`189.cn`、`21cn.com`、`tom.com`、`aliyun.com`、`wo.cn`
- 国际：`gmail.com`、`outlook.com`、`hotmail.com`、`live.com`、`msn.com`、`icloud.com`、`me.com`、`mac.com`、`yahoo.com`、`yahoo.cn`、`yahoo.com.cn`、`proton.me`、`protonmail.com`
- 其他域名（如 `example.com`、`dingtalk.com`、`euploading.com` 或企业/临时邮箱）在获取注册验证码和注册时都会被拒绝，返回 `4000：仅支持主流邮箱，请使用 QQ、163、126、Gmail、Outlook 等常用邮箱`
- 已有非主流邮箱账号不受影响，仍可正常登录、修改密码和进行其他操作

验证码规则：

- 6 位数字，10 分钟内有效，一次性使用
- 同一邮箱、同一用途 60 秒内不能重复发送；发送新验证码后旧验证码立即失效
- 修改密码时原密码错误不会消耗验证码
- 验证码只保存 SHA-256 哈希，不保存明文
- 账号标识已统一为邮箱：`/auth/login` 只接受邮箱；`/auth/register`、`/auth/login`、`/auth/password` 都要求 `email_code`

接口：

- `POST /auth/email-code`，body：`{"email": "user@qq.com", "purpose": "register"}`；仅用于注册，非主流邮箱会被拒绝
- `POST /auth/change-password-code`：登录后调用，验证码发送到当前账号邮箱
- `POST /auth/register`、`PUT /auth/password` 需要 `email_code` 字段；`POST /auth/login` 只需要 `email` 和 `password`
- 旧数据库启动时自动把 `users.phone` 改名为 `users.email`，原手机号映射为 `<原手机号>@example.com`

**管理员后台配置 Gmail（推荐）**

登录管理员账号后进入 **管理后台 → 邮箱配置**（`/admin/email`）：

1. 在 Google 账号中开启两步验证，生成一个“应用专用密码”（16 位），不要使用 Google 登录密码。
2. 在“邮箱配置”中填写：
   - 发信 Gmail 邮箱
   - Google 应用专用密码
   - 发件人邮箱（可选，留空与发信 Gmail 相同）
   - 测试收件邮箱（可选）
   - SMTP 服务器（默认 `smtp.gmail.com`）和端口（默认 `587`）
   - 验证码有效期（默认 10 分钟）和重发间隔（默认 60 秒）
3. **取消勾选“开发模式”**，点击“保存配置”；保存后立即生效，**不需要重启后端**。
4. 点击“发送测试邮件”验证 Gmail 配置是否可用；测试邮件使用已保存的配置，发送到测试收件邮箱（如填写）或发信 Gmail。

说明：

- **模拟发送到自己的 Gmail**：不填写测试收件邮箱时，验证码发到用户填写的邮箱；`@example.com` 地址会兜底发到发信 Gmail，邮件正文会标注“原收件邮箱”。
- **统一测试收件邮箱**：填写测试收件邮箱后，不管用户填什么邮箱，验证码邮件都实际发送到这个邮箱，方便集中测试。
- 应用专用密码会加密后保存在 `email_settings` 表中，后台接口不会回传或显示明文；留空表示保持原密码不变。更换 Gmail 邮箱时请同时填写新的应用专用密码。
- 后台保存的配置优先于环境变量，立即生效；管理员后台页面会显示当前来源（环境变量 / 管理员后台）。

**环境变量兜底（可选）**

如果管理员尚未在后台保存过配置，后端会使用环境变量或默认值作为初始配置：

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-google-email@gmail.com
SMTP_PASSWORD=your-16-char-app-password
SMTP_FROM=your-google-email@gmail.com
# 可选：把所有验证码都实际发到自己的 Gmail
# EMAIL_TEST_RECIPIENT=your-google-email@gmail.com
EMAIL_CODE_TTL_SECONDS=600
EMAIL_CODE_RESEND_SECONDS=60
```

不要把 `backend/.env` 或应用专用密码提交到仓库。

**开发模式（本地测试）**

- 管理员可在“邮箱配置”中开启开发模式；未配置 Gmail 且后台未保存配置时也默认是开发模式
- 开发模式下不会真实发邮件；验证码会写入后端日志，并在发送接口的 `dev_code` 字段返回，前端自动填入，方便本地测试
- 开发模式下“发送测试邮件”会被拒绝；关闭开发模式并保存 Gmail 邮箱与应用专用密码后，`dev_code` 不再返回；发信失败返回 `4018`

> 说明：登录只需要邮箱和密码；注册和修改登录密码需要邮箱验证码；暂不提供“忘记密码”或修改邮箱功能。收货地址里的收货人联系电话属于地址字段，仍保留为手机号。

### 1.14 商城商品图片

商城商品封面已从 emoji 图标改为图片：

- 商品卡片、商品详情、兑换记录、管理后台商品列表都展示商品图片
- 管理员在“管理后台 → 商品 → 新增/编辑”中上传 JPG / PNG / WebP 图片，前端自动压缩到最大 1200px
- 图片以 data URL 存在 `products.cover` 中（原图不超过 2MB）；后台接口同时兼容站内图片路径（如 `/products/notebook.svg`）和旧 emoji 数据
- 种子商品使用 `frontend/public/products/*.svg` 中的示例图片（贴纸、咖啡、帆布袋、键盘、笔记本、徽章、默认图）
- 旧库启动时自动把商品 emoji 图标迁移为对应的示例图片；之后可在后台自由上传替换
- 商品上下架时会保留当前图片，不会重置封面

接口：

- `POST /admin/products`、`PUT /admin/products/{id}` 的 `cover` 字段：图片 data URL（`data:image/jpeg;base64,...`）或站内图片路径
- `GET /mall/products`、`GET /mall/products/{id}`、`GET /mall/orders` 返回 `cover` / `product_cover` 图片值

---

## 2. 已跑过的测试

| 命令 | 覆盖内容 | 结果 |
| --- | --- | --- |
| `cd backend; python tests/test_settlement.py` | 11 个业务单测：账本、下单、购买后每24小时产出、收益拆分（支持两位小数、不返还本金）、失败回滚、结算幂等、部分结算、商城、历史本金取消、管理员认购不受份数限制 | 11/11 通过 |
| `cd backend; python tests/test_auto_settle.py` | 3 个自动结算单测：到期收益自动入账且幂等、禁用用户不被自动结算、后台循环自动结算到期收益 | 3/3 通过 |
| `cd backend; python tests/test_addresses.py` | 6 个地址单测：默认地址、切换默认、删除提升、归属校验、空值校验 | 6/6 通过 |
| `cd backend; python tests/test_invites.py` | 5 个邀请单测：邀请码唯一、初始状态、邀请记录（不发放奖励）、被邀请人视角、团队多层级人数与成员明细 | 5/5 通过 |
| `cd backend; python tests/test_wallet_ops.py` | 8 个钱包操作单测：充值/提现流水、小数金额充提转、余额不足回滚、转赠双边流水、按用户ID转赠、自转/不存在/禁用校验、转赠余额不足、提现/转赠最低 1 个积分 | 8/8 通过 |
| `cd backend; python tests/test_wallet_reviews.py` | 6 个充值提现审核单测：充值申请审核（含凭证）、提现申请审核、拒绝不改变余额、审核中提现占用额度与审批余额校验、充值必须上传有效凭证、提现申请最低 1 个积分 | 6/6 通过 |
| `cd backend; python tests/test_levels.py` | 4 个等级规则单测：新用户普通、仅体验计划为体验用户、其他计划升级 VIP、SVIP 不被自动规则修改 | 4/4 通过 |
| `cd backend; python tests/test_identity.py` | 7 个身份认证单测：认证与脱敏保存、小写 X 处理、非法输入校验、活动前强制校验、重复认证拒绝、撤销认证并重新认证、姓名/地区码/出生日期/校验位校验 | 7/7 通过 |
| `cd backend; python tests/test_team_commission.py` | 4 个团队奖励单测：体验计划直推 50%、其他计划直推 10% + 上上级 5%、无上级不发、体验计划不给上上级、重复结算不重复发 | 4/4 通过 |
| `cd backend; python tests/test_svip_privilege.py` | 5 个 SVIP 特权单测：任意层级 SVIP 立即得 5%、多个 SVIP 各得 5%、体验计划不触发、非 SVIP/自己认购不发、认购失败不发 | 5/5 通过 |
| `cd backend; python tests/test_fragments.py` | 3 个星球碎片单测：认购按份赠碎片、配置为 0 不赠、认购失败不赠 | 3/3 通过 |
| `cd backend; python tests/test_fragment_gifts.py` | 7 个碎片赠送单测：直推下级获赠体验计划、非直推/自己拒绝、非体验计划/碎片不足拒绝、赠送方未认证拒绝、接收方未认证拒绝、撤销未认证赠送订单并退回碎片、保留已认证接收方订单 | 7/7 通过 |
| `cd backend; python tests/test_contact_image.py` | 3 个联系我们图片单测：设置/读取、清除、非法格式拒绝 | 3/3 通过 |
| `cd backend; python tests/test_email_codes.py` | 6 个邮箱验证码单测：开发模式、Gmail SMTP + 测试收件箱、@example.com 默认发到 SMTP_USER、注册/改密校验、限流与旧码失效、过期与一次性使用 | 6/6 通过 |
| `cd backend; python tests/test_email_domains.py` | 3 个注册邮箱域名单测：主流邮箱通过、非主流/伪造域名拒绝、格式错误与大小写规范化 | 3/3 通过 |
| `cd backend; python tests/test_email_settings.py` | 6 个后台邮箱配置单测：环境变量兜底、密码加密保存与不回传、留空保留密码、开发模式校验、后台配置驱动验证码、测试邮件发送 | 6/6 通过 |
| `cd backend; python tests/test_product_covers.py` | 3 个商品图片单测：图片路径/data URL/旧 emoji 兼容、空值与非法图片拒绝、旧 emoji 封面迁移 | 3/3 通过 |
| `cd backend; python tests/test_recharge_prompt.py` | 3 个充值提示/提现备注单测：提现备注保存与序列化、充值提示设置与清除、超长提示拒绝 | 3/3 通过 |
| `cd backend; python tests/test_register_gift.py` | 1 个注册碎片补发单测：旧库老用户统一补发 2 个碎片且只补发一次 | 1/1 通过 |
| `cd backend; python tests/test_disable_products.py` | 4 个禁用停止产出单测：积分订单停止产出不退还积分、碎片赠送订单停止且不退回碎片、已禁用用户不被结算、已禁用上级不领取团队/SVIP 奖励 | 4/4 通过 |
| 先启动后端，再 `cd backend; python tests/smoke_test.py` | 真实 HTTP 主流程：邮箱 + 密码登录、邮箱验证码注册/改密、非主流邮箱拒绝注册与验证码、注册不赠积分、注册送 2 个星球碎片、邀请码必填注册、头像/昵称修改、未认证拦截、身份信息校验、身份认证与管理员撤销认证、登录密码与支付密码、钱包、提现备注与最低 1 个积分、转赠最低 1 个积分、充值提示、充值凭证、充值提现申请与管理员审核、邮箱/用户ID转赠、计划认购与等级自动变化、管理员认购不受份数限制、星球碎片及直推赠送（含未认证下级拦截、撤销认证后取消赠送订单并退碎片）、禁用后停止运行中的计划、商城商品图片、地址、邀请、弹窗公告、后台管理（含用户分页、联系图片、邮箱配置）与团队明细 | 145/145 通过 |
| `cd frontend; npm run build` | Vue SFC + Vite 生产构建 | 通过 |

`tests/smoke_test.py` 默认请求 `http://127.0.0.1:8000/api/v1`，可以用 `BASE_URL` 覆盖：

```powershell
$env:BASE_URL = "http://127.0.0.1:8000/api/v1"
python tests/smoke_test.py
```

测试会注册一个随机新用户，所以不需要手动清理演示用户数据。

---

## 3. 这个项目最值得学的 7 个点

### ① 积分账本：永远不要直接改余额

所有积分变动都只能走 `backend/app/services/points.py::change_points()`：

```python
user.points = user.points + amount          # 1. 改余额
tx = WalletTransaction(
    user_id=user.id,
    kind=kind,
    amount=amount,
    balance_after=user.points,              # 2. 记录变动后的余额
)
db.add(tx)
```

任何地方都不允许写 `user.points += xxx`，否则余额和流水会对不上。
余额不足时在函数里统一抛出 `BizError(4001)`。

### ② 一个事务里完成一件事

`backend/app/services/orders.py::create_order()` 在一次事务里完成：

1. 校验计划状态、剩余份额、限购、积分（管理员账号跳过份数限制）；
2. 扣积分并写账本；
3. 创建订单；
4. 生成每 24 小时收益计划（认购积分到期不返还）；
5. 路由层 `db.commit()`；任何一步抛异常，依赖里的 `get_db()` 会统一 `rollback()`，不会留下半截数据。

`test_failed_order_leaves_no_trace` 专门验证了失败时“订单、流水、已售份额”都不变。

### ③ 拆分收益不能丢分

单份每24小时收益 = `round_points(单份积分 × 总收益率 ÷ 周期天数)`；
总收益 = `round_points(认购积分 × 总收益率)`。
`round_points` 四舍五入保留两位小数。每 24 小时以 `0.01` 积分为最小单位拆分，
余数分给前几期，保证：

```text
sum(每期收益) == 总收益
```

购买时间就是起算时间：第一期在购买满 24 小时后产出，之后每 24 小时一期，
共 `cycle_days` 期；不会按自然日 0 点对齐。例如在 13:07 购买，第一期在次日 13:07 到期。

例如 333 积分、总收益率 8.61%、周期 7 天：总收益 28.67，拆成 4.10 × 4 天 + 4.09 × 3 天。
积分余额、积分流水、充值/提现/转赠也支持最多两位小数；提现和转赠最低 1 个积分（充值最低 0.01）；旧数据按两位小数读取。
旧版本按“日收益率”配置的计划在升级时会自动换算为总收益率：
`总收益率 = 旧日收益率 × 周期天数`，原计划的预计收益保持不变。

认购时一次性扣除认购积分，到期不再返还本金；订单从购买后满 24 小时开始，每 24 小时入账一期收益，共 `cycle_days` 期。
旧版本遗留的 pending 本金记录会在结算时标记为 `cancelled`，不会继续入账；
已经入账的历史 `principal_back` 流水保留。

代码在 `backend/app/services/orders.py::build_reward_plan()`，测试见
`test_reward_plan_sum_is_exact_when_not_divisible`。

### ④ 读时结算 + 后台自动结算

`backend/app/services/settle.py::settle_due_rewards()`：

- 找到所有 `due_at <= now` 且 `status = pending` 的收益；
- 逐条走 `change_points()` 入账；
- 全部入账且订单到期后，把订单从 `running` 改为 `settled`；
- 重复调用不会重复入账（幂等）。

触发方式：

- **后台自动结算**：应用启动后由 lifespan 启动异步循环，默认每 **30 秒** 调用一次 `settle_due_once()`，把所有已到期的收益自动入账，并同步发放团队奖励/SVIP 奖励；可通过环境变量 `AUTO_SETTLE_INTERVAL_SECONDS` 调整间隔，设为 `0` 可关闭自动结算
- **读时结算**：`/wallet`、`/wallet/transactions`、`/orders`、`/orders/{id}`、`/admin/settle` 仍会先触发一次结算，保证用户打开页面或管理员手动点结算时立即入账

自动结算、读接口和手动结算共用进程内结算锁（`settle_due_rewards_committed()`），单进程下不会并发重复入账；如果以后改为多 worker 或迁移到 PostgreSQL，建议换成 Celery/RQ/Arq 等独立定时任务，并在数据库里用唯一约束/幂等键防重复。

### ⑤ 统一响应信封

成功：

```json
{ "code": 0, "message": "ok", "data": { } }
```

业务失败默认也是 HTTP 200：

```json
{ "code": 4001, "message": "积分余额不足", "data": null }
```

只有 401（未登录/令牌失效）、403（无权限）、422（参数校验失败）、500（未捕获异常）
才使用对应的 HTTP 状态码。前端 `src/api/request.js` 统一拆信封，所以页面只关心 `code === 0` 的数据。

### ⑥ 自己实现 JWT 与密码哈希（为了理解原理）

`backend/app/core/security.py` 只用标准库：

- 密码：`hashlib.pbkdf2_hmac("sha256", ...)` + 随机盐，保存为 `pbkdf2_sha256$迭代次数$盐$哈希`；
- 令牌：HS256 的 JWT（header.payload.signature），用 `hmac.compare_digest` 校验签名和过期时间。

看懂之后，生产项目建议直接换成 `pwdlib`/`passlib` + `PyJWT`，并加刷新令牌、令牌吊销策略。

### ⑦ SQLAlchemy 2.0 的写法

模型全部使用 `DeclarativeBase` / `Mapped[...]` / `mapped_column(...)`；
查询统一用 `select()`，不再用旧式 `Query`。
会话配置了 `expire_on_commit=False`，因此 commit 后还能直接序列化 ORM 对象。

---

## 4. 数据模型（14 张表）

| 表 | 作用 |
| --- | --- |
| `users` | 用户、邮箱、密码哈希、头像、支付密码哈希、身份认证（姓名/脱敏号/状态/时间）、等级、积分余额、星球碎片、注册碎片赠送标记、累计收益、管理员标记 |
| `wallet_transactions` | 积分账本（任何余额变化都有一条） |
| `wallet_requests` | 充值/提现申请：类型、金额、充值凭证图片、用户备注（提现）、审核状态、审核人、拒绝原因与审核时间 |
| `tasks` | 积分计划：周期、单份积分、总收益率、总份数、限购、计划类型（体验计划 / 其他计划）、每份赠送碎片 |
| `orders` | 认购订单：状态、开始/到期时间、预计收益、本次赠送碎片、支付方式（积分 / 碎片赠送）、碎片消耗数 |
| `order_rewards` | 每24小时收益计划（旧版本可能含本金返还），带到期时间与入账状态 |
| `products` | 积分商城商品：图片封面（data URL 或站内图片路径）、积分价格、库存、状态、说明 |
| `exchange_orders` | 兑换记录 |
| `addresses` | 收货地址：收货人、手机号、地区、详细地址、是否默认 |
| `invite_codes` | 每用户一条：邀请码、`invited_by`（谁邀请了这个用户） |
| `announcements` | 公告资讯 |
| `site_settings` | 站点配置键值表（保存 `contact_image` 联系我们图片和 `recharge_prompt` 充值提示） |
| `email_codes` | 邮箱验证码：邮箱、用途（注册 / 改密码）、验证码哈希、过期时间、使用时间 |
| `email_settings` | 管理员后台邮箱配置：SMTP 服务器/端口、发信 Gmail、加密后的应用专用密码、发件人、测试收件邮箱、开发模式、验证码有效期与重发间隔 |

`wallet_transactions.kind` 取值：
`register_gift`、`task_spend`、`task_reward`、`team_commission`、`svip_privilege`、`principal_back`（历史本金）、`mall_spend`、`admin_adjust`、`recharge`、`withdraw`、`transfer_out`、`transfer_in`。

> 说明：旧版本数据里可能仍保留少量 `sign_in` 历史流水，前端会显示为“历史签到”；
> 新版本已经不再产生签到数据。

---

## 5. 接口速览

统一前缀 `/api/v1`，除公开接口外都需要：

```http
Authorization: Bearer <token>
```

| 模块 | 方法 & 路径 | 说明 |
| --- | --- | --- |
| 认证 | `POST /auth/email-code` `POST /auth/register` `POST /auth/login` `GET /auth/me` `POST /auth/identity` | 发送注册邮箱验证码、注册（邀请码 + 验证码必填）、登录（邮箱 + 密码）、当前用户、模拟身份认证 |
| | `POST /auth/change-password-code` `PUT /auth/me` `PUT /auth/password` `PUT /auth/payment-password` | 发送改密验证码、改昵称/头像、改登录密码（原密码 + 验证码 + 新密码）、设置/修改支付密码 |
| 钱包 | `GET /wallet` `GET /wallet/transactions?page&size&kind` | 积分概览、流水（`kind=transfer` 合并转出/转入） |
| | `POST /wallet/recharge` `POST /wallet/withdraw` `GET /wallet/requests` | 提交充值/提现申请（需管理员审核）、我的申请记录；充值须带 `proof_image` 凭证；提现需要 `pay_password`，可带 `remark`；`GET /wallet` 同时返回 `recharge_prompt` |
| | `POST /wallet/transfer` | 模拟转赠，body：`{"uid": "672215", "amount": 50, "remark": "备注", "pay_password": "123456"}`，也可用 `{"email": "..."}` |
| 星球碎片 | `GET /fragments/gift-options` `POST /fragments/gift` | 查询可赠送的直推下级/体验计划、用碎片给直推下级赠送体验计划 |
| 计划 | `GET /tasks` `GET /tasks/tags` `GET /tasks/{id}` | 列表、标签、详情 |
| | `POST /tasks/{id}/subscribe` | 认购，body：`{"units": 1}`；管理员账号不受最少份数、每人限购和剩余份数限制 |
| 订单 | `GET /orders` `GET /orders/{id}` | 列表、详情（含收益明细） |
| 商城 | `GET /mall/products` `GET /mall/products/{id}` | 商品 |
| | `POST /mall/products/{id}/exchange` | 兑换，body：`{"qty": 1}` |
| | `GET /mall/orders` | 兑换记录 |
| 地址 | `GET /addresses` `POST /addresses` `GET /addresses/{id}` | 列表、新增、详情 |
| | `PUT /addresses/{id}` `DELETE /addresses/{id}` `POST /addresses/{id}/default` | 修改、删除、设为默认 |
| 邀请 | `GET /invite/info` | 邀请码、直推/团队人数、团队奖励合计、团队成员明细 |
| 内容 | `GET /content/home` `GET /content/contact` `GET /content/announcements` `GET /content/announcements/popup` `GET /content/announcements/{id}` | 首页、联系我们图片、公告、进入应用弹窗公告（含正文），公开 |
| 管理 | `GET /admin/stats` `POST /admin/settle` | 统计（含邀请关系、团队长排行）、手动结算到期收益（后台也会自动结算） |
| | `GET /admin/users` `GET /admin/users/{id}/team` `PUT /admin/users/{id}/level` `PUT /admin/users/{id}/status` `POST /admin/users/{id}/points` `POST /admin/users/{id}/identity/revoke` | 用户列表（支持用户ID/邮箱/昵称搜索）、团队成员明细、设置等级、启用/禁用（禁用返回 `stopped_orders` 并停止运行中计划）、调整积分、撤销实名认证 |
| | `GET /admin/wallet/requests` `POST /admin/wallet/requests/{id}/approve` `POST /admin/wallet/requests/{id}/reject` | 充值提现审核：列表（含提现备注）、通过、拒绝 |
| | `GET /admin/recharge-prompt` `PUT /admin/recharge-prompt` | 获取/设置充值提示文案，body：`{"text": "..."}` |
| | `GET /admin/tasks` `POST /admin/tasks` `PUT /admin/tasks/{id}` | 计划管理 |
| | `GET /admin/products` `POST /admin/products` `PUT /admin/products/{id}` | 商品管理 |
| | `GET /admin/announcements` `POST /admin/announcements` `PUT/DELETE /admin/announcements/{id}` | 公告管理 |
| | `GET /admin/contact` `PUT /admin/contact` | 获取/设置联系我们图片，body：`{"image": "data:image/jpeg;base64,..."}` |
| | `GET /admin/email-settings` `PUT /admin/email-settings` `POST /admin/email-settings/test` | 获取/保存邮箱配置（不返回密码明文）、发送测试邮件 |

失败码：

| code | 含义 |
| --- | --- |
| 4000 | 参数错误 |
| 4001 | 积分余额不足 |
| 4002 | 商品库存不足 |
| 4003 | 超出每人限购 |
| 4004 | 任务剩余份额不足/售罄 |
| 4005 | 资源不存在 |
| 4007 | 任务已下架 |
| 4008 | 认购数量不合法 |
| 4009 | 商品已下架 |
| 4010 | 邮箱已注册 |
| 4011 | 邮箱或密码错误 |
| 4012 | 账号被禁用 |
| 4013 | 邀请码无效 |
| 4014 | 星球碎片不足 |
| 4015 | 邮箱验证码无效或已过期 |
| 4016 | 验证码发送过于频繁 |
| 4017 | 邮箱未注册 |
| 4018 | 验证码发送失败（检查 Gmail 配置） |

---

## 6. 从前面的 APK 到这个项目：都改了什么

| 原 App 的能力 | 本项目如何处理 |
| --- | --- |
| 远程下发 HTML、动态域名、AES 加密订阅 | 删除；Vue 源码就在本仓库，本地构建 |
| 真实充值/提现、银行卡、USDT-TRC20 | 删除；改为纯积分模拟充值、模拟提现、模拟转赠，不接真实支付或资金通道；积分来自充值、计划收益和后台调整（注册不赠送积分，但注册赠送 2 个星球碎片） |
| 实名认证、身份证照片、手持身份证 | 删除真实核验流程；改为模拟身份认证，不采集照片，只保存模拟姓名和脱敏号码；未认证时不能进行积分相关活动 |
| 贷款申请/还款 | 删除 |
| “矿机/项目”高收益 | 改成纯积分的“积分计划”，收益只是最多两位小数的虚拟积分 |
| 两级团队佣金/代理/邀请奖励 | 删掉注册邀请奖励和更高层级分佣；保留邀请码与团队关系，按计划每期产出向直推/上上级发放最多两级团队奖励（体验计划直推 50%；其他计划直推 10%、上上级 5%），并增加 SVIP 下级认购非体验计划 5% 即时特权奖励 |
| 远程版本接口 + 下载 ZIP 更新 | 删除；前后端同仓构建 |
| 调试证书签名、明文流量、硬编码密钥 | APK 层面全部移除；若以后要打包，请使用正式签名和 HTTPS |

原 App 里那些“看起来像金融产品”的页面逻辑，这里只保留**积分账本、事务、订单、收益计划、拆分、结算**这些通用工程知识点。

---

## 7. 目录结构与阅读顺序

代码按“入口 → 路由 → 服务 → 模型/基础设施”分层，测试和一次性脚本与业务代码分离。

**建议阅读顺序：**

- 后端：`app/main.py` → `app/api/v1/router.py` → 各业务路由（`admin.py` 仅汇总 `admin_*` 子路由）→ `app/services/` → `app/models/`、`app/schemas/`、`app/core/`
- 前端：`src/main.js` → `src/router/index.js` → `src/api/` → `src/views/` → `src/components/`、`src/composables/`、`src/utils/`
- 测试与脚本：`backend/tests/test_*.py` 为业务层单测，`backend/tests/smoke_test.py` 为 HTTP 冒烟测试；`backend/scripts/` 放种子与一次性清理脚本

```text
points-platform/
├─ README.md
├─ backend/
│  ├─ requirements.txt
│  ├─ .env.example
│  ├─ run.ps1
│  ├─ tests/
│  │  ├─ _bootstrap.py         # 测试路径引导
│  │  ├─ test_*.py             # 20 个业务层单测（不启动服务）
│  │  └─ smoke_test.py         # HTTP 冒烟测试（需先启动后端）
│  ├─ scripts/
│  │  ├─ _bootstrap.py         # 脚本路径引导
│  │  ├─ seed.py               # 重置数据库 + 演示数据
│  │  ├─ revoke_unverified_gifts.py  # 撤销未认证接收方的体验赠送并退碎片
│  │  └─ stop_disabled_products.py   # 停止已禁用用户的运行中计划
│  └─ app/
│     ├─ main.py               # FastAPI 入口、异常处理、CORS、自动结算循环
│     ├─ core/                 # config / security / deps / errors / responses / levels / user_ids
│     ├─ db/session.py         # 引擎、Session、Base
│     ├─ models/__init__.py    # 数据表模型
│     ├─ schemas/__init__.py   # Pydantic 请求体
│     ├─ services/             # 账本、钱包、下单、结算、商城、地址、邀请、分页、序列化
│     └─ api/v1/               # 业务路由；admin.py 汇总 admin_overview/users/wallet/content
└─ frontend/
   ├─ package.json
   ├─ vite.config.js
   ├─ index.html
   └─ src/
      ├─ main.js / App.vue
      ├─ router/index.js       # 路由 + 登录守卫
      ├─ api/                  # axios 实例 + 接口函数
      ├─ stores/               # Pinia：user、app
      ├─ components/           # 通用组件 + WalletActionModal、WalletGiftModal
      │  ├─ admin/             # AdminUserCard、积分/禁用/撤销认证/团队弹窗
      │  └─ settings/          # 资料、实名、登录密码、支付密码分区组件
      ├─ composables/          # useEmailCode 等
      ├─ views/                # 登录/注册/首页/计划/订单/钱包/商城/地址/邀请/联系我们/我的…
      ├─ views/admin/          # 管理后台：概览、用户、计划、商品、公告、充值提现、邮箱
      ├─ utils/                # 日期、积分格式化、用户等级、邮箱、钱包常量、toast
      └─ styles/base.css       # 手写移动端样式 + 主题变量
```

### 生产部署约定

- 本地与 GitHub 保留完整源码、测试和文档，保持正常开发结构。
- 服务器只部署运行必需文件：`backend/app`、`backend/scripts`、`requirements.txt`、`.env.example` 和前端构建产物 `dist`；不部署 `tests/`、`README.md`、`run.ps1`。
- 前端由 Vite 压缩构建；Nginx 对 JS/CSS/JSON/SVG 开启 gzip（`gzip_comp_level 6`），传输时进一步压缩。
- 后端保持可读的 Python 源码，不做变量混淆或破坏性压缩；业务代码位于 `app/`，一次性运维脚本位于 `scripts/`。

---

## 8. 继续练习的建议

按难度从低到高：

1. 给计划列表加“排序/搜索”，练习 `select().where().order_by()`；
2. 给钱包流水加分页游标（offset 翻页在大数据下会变慢）；
3. 用 `pytest` + `TestClient` 重写冒烟测试；
4. 引入 Alembic 管理数据库迁移；
5. 换成 `AsyncSession`（asyncpg），对比同步会话的事务写法；
6. 用 PostgreSQL + `SELECT ... FOR UPDATE` 处理并发抢购/并发兑换；
7. 给下单/兑换加幂等键，避免网络重试造成重复操作；
8. 把进程内自动结算拆到 Celery/Arq 等独立定时任务，并实现真正按日发放；
9. 增加管理后台（Vue 3 + Element Plus/Naive UI）：发计划、调库存、查账本；
10. 加刷新令牌、登录限流、权限角色、操作审计；
11. 把 SQLite 换成 PostgreSQL，把前端构建产物交给 Nginx，练习部署；
12. 做 Docker Compose：backend + frontend + postgres + redis。

**不要添加**：真实支付/提现、加密货币、保证收益承诺、真实身份证/银行卡采集与核验、多级返佣、规避审核的远程换页逻辑。
这些不是技术难点问题，而是合规和刑事风险问题。

---

## 9. 已知限制（教学项目的边界）

- 使用 SQLite，未做生产级并发压测；高并发请换 PostgreSQL 并使用行锁。
- 只有单进程内存态 JWT，没有刷新令牌、吊销和 2FA；
- 没有通用限流、风控、审计日志（仅对邮箱验证码做了 60 秒发送冷却和一次性使用）；
- 已内置进程内自动结算循环（默认 30 秒），但仍依赖单进程部署；多 worker 部署时应改用独立定时任务；
- 钱包/订单时间以 UTC 存储、前端按本地时区显示；生产环境建议统一时区策略；
- 收货地址只是地址簿练习，不接入真实物流或商城发货；
- 邀请码不发放注册奖励；团队产出奖励最多两级、比例固定（体验计划直推 50%；其他计划直推 10%、上上级 5%），按当期收益四舍五入到两位小数；SVIP 特权为任意层级下级认购非体验计划金额的 5% 即时奖励，体验计划不触发，多个 SVIP 祖先可叠加；没有追回机制，生产环境需谨慎评估这类激励并防止一人多号刷团队关系；
- 管理后台目前只有管理员/普通用户两种角色，没有细粒度 RBAC、审计日志和操作回滚；
- 充值、提现、转赠都是模拟积分操作，没有真实支付、银行卡、真实打款、风控或到账；请不要接入真实资金；
- 充值提现审核由管理员人工操作，待审核提现不冻结积分，审批时会再次校验余额；生产环境应增加资金冻结、行锁与审核审计日志；
- 头像以 base64 data URL 直接存在用户表中，没有对象存储/CDN；生产环境建议改存对象存储；
- 联系我们图片同样以 base64 data URL 存在 `site_settings` 表中，只能设置一张图片，且没有对象存储/CDN；生产环境建议使用对象存储并限制图片尺寸；
- 商城商品图片以 data URL 存在 `products.cover` 中（或使用 `frontend/public/products` 的静态示例图），没有对象存储/CDN；生产环境建议上传对象存储并做压缩、CDN 与访问控制；
- 充值凭证图片以 data URL 存在 `wallet_requests.proof_image` 中，未接入对象存储；生产环境建议使用对象存储并限制凭证访问权限；
- 邮箱验证码依赖 Gmail SMTP（应用专用密码）；管理员可在后台配置，未配置或开启开发模式时验证码直接返回前端并写入日志，仅适合本地演示；应用专用密码用 `SECRET_KEY` 派生的轻量加密保存在 `email_settings` 表，生产环境应使用 KMS/密钥管理、关闭开发模式、使用专用发信服务，并增加 IP/账号级限流和验证码尝试次数限制；
- 登录只需“邮箱 + 密码”，不需要验证码；注册和修改登录密码仍需要邮箱验证码；暂不支持忘记密码、修改邮箱；验证码记录保存在 `email_codes` 表中，没有清理任务；
- 账号体系已改为邮箱，但收货地址中的收货人联系电话仍为手机号（地址字段，不用于登录或验证码）；
- 支付密码目前只用于提现和转赠，未用于计划认购或商城兑换；也暂不支持短信/邮箱找回支付密码；
- 身份认证只是模拟校验，不接入真实核验；已强制用于认购、商城兑换、充值、提现、转赠，浏览和资料修改不限制；目前为一次性认证，未提供管理员重置或重新认证入口；
- 星球碎片目前只能用于给直推下级赠送体验计划（固定消耗 1 碎片、赠送最低份数、赠送订单不额外赠碎片），不能转赠或给自己使用，也没有单独的碎片流水表；历史订单保存了赠送/消耗数量；
- 修改登录密码不会使已签发的 JWT 立即失效，生产环境应配合刷新令牌、吊销或短有效期；
- 积分/收益使用 `Numeric(18, 2)` 保留两位小数；SQLite 下通过浮点转换，演示够用，生产环境建议用 PostgreSQL `NUMERIC` 或整数“分”存储；
- 前端登录令牌放在 `localStorage`，存在 XSS 场景下的泄露风险；
- 默认 `SECRET_KEY` 仅用于本地演示，请改成随机长字符串；
- 所有收益/商品都是虚拟积分和模拟数据，不构成任何投资或消费建议。
