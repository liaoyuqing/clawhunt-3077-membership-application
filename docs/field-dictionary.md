# membership_application 字段字典

本文件与 `app/models/application.py`、`app/models/sequence.py` 和
`alembic/versions/0001_membership_application.py` 一一对应，`tests/test_field_dictionary.py`
会在测试中逐列核对，任何一列缺失都会让测试失败。

约定：

- 金额与计数一律使用整数，本表没有金额字段；`expected_seats` 是整数席位。
- 时间列均为 `timestamptz`，由数据库 `now()` 写入；业务日（申请号中的日期）固定按 UTC+8 计算。
- 租户列 `org_id`、`site_id` 来自请求头，不由客户端报文提交。
- 枚举以 `varchar` 存储并用 `CHECK` 约束兜底，便于后续增删枚举值而不用改类型。

## 统一业务字段（所有业务表共用）

| 字段 | 类型 | 可空 | 含义与规则 |
| --- | --- | --- | --- |
| `id` | `uuid` | 否 | 主键，应用侧 `uuid4`，数据库缺省 `gen_random_uuid()` |
| `org_id` | `uuid` | 否 | 租户组织 id，来自 `X-Org-Id` 请求头；所有查询按它隔离 |
| `site_id` | `uuid` | 否 | 来源站点 id，来自 `X-Site-Id` 请求头 |
| `created_at` | `timestamptz` | 否 | 创建时间，数据库 `now()` |
| `created_by` | `uuid` | 是 | 操作人；官网匿名提交没有登录人，因此允许为空 |
| `updated_at` | `timestamptz` | 否 | 更新时间，数据库 `now()` |
| `deleted_at` | `timestamptz` | 是 | 软删除标记，非空即视为已删除，查询一律过滤 |

## 本单业务字段

| 字段 | 类型 | 可空 | 含义与规则 |
| --- | --- | --- | --- |
| `application_no` | `varchar(14)` | 否 | 申请号，`MA` + `YYYYMMDD` + 4 位当日序号，唯一索引 `uq_ma_application_no`，`CHECK` 正则 `^MA[0-9]{12}$` |
| `company_name` | `varchar(200)` | 否 | 企业名称原文，保留用户输入，长度 1–200 |
| `company_name_normalized` | `varchar(200)` | 否 | 规范化企业名：NFKC、全角括号转半角、去除所有空白、ASCII 字母大写；用于展示检索与去重 |
| `unified_credit_code` | `varchar(18)` | 是 | 统一社会信用代码；填写时必须是 18 位、字符集合法、第 3–8 位为数字、GB 32100 校验码正确；入库前统一大写 |
| `industry_code` | `varchar(32)` | 否 | 行业编码，由站点字典提供，`^[A-Za-z0-9][A-Za-z0-9_.-]{1,31}$` |
| `company_size` | `varchar(16)` | 否 | 企业规模枚举：`1-10`、`11-50`、`51-200`、`201-500`、`500_plus`，`CHECK ck_ma_company_size` |
| `founded_year` | `smallint` | 是 | 成立年份，1900–2100 |
| `contact_name` | `varchar(64)` | 否 | 联系人姓名 |
| `contact_title` | `varchar(64)` | 是 | 联系人职务 |
| `mobile` | `text` | 否 | 手机号，**Fernet 密文**；明文带 `mobile:` 前缀后由 `EncryptedText` 加密，读取时校验 token 前缀与前缀并解密，非 Fernet 值拒绝加载；原文不落库 |
| `mobile_hash` | `varchar(80)` | 否 | `v1:` + `HMAC-SHA256(MEMBERSHIP_HASH_KEYS[0], 规范化手机号)` 的 64 位小写十六进制，用于去重与检索，不可逆；版本前缀使摘要算法可升级 |
| `wechat_id` | `text` | 是 | 微信号，**Fernet 密文**，可空；明文带 `wechat_id:` 前缀，跨列复制会被拒绝；空值保持 `NULL` 而不是空串密文 |
| `interest_types` | `varchar(32)[]` | 否 | 意向多选：`office_space`、`resource_matching`、`events`、`academy`、`services`；1–5 个且不重复，`CHECK` 用 `<@` 限定取值域 |
| `expected_seats` | `smallint` | 是 | 预计工位数，1–9999 |
| `expected_move_in_month` | `varchar(7)` | 是 | 预计入驻月份 `YYYY-MM`，月份 01–12 |
| `referral_source` | `varchar(16)` | 否 | 来源枚举：`search`、`friend`、`event`、`media`、`other` |
| `referrer_note` | `varchar(200)` | 是 | 推荐人说明 |
| `description` | `varchar(500)` | 否 | 需求描述，1–500 字符；超过 500 由接口 422 拒绝，数据库 `CHECK ck_ma_description_length` 兜底 |
| `attachment_media_id` | `uuid` | 是 | 附件媒体 id，指向媒体服务，本表不存文件本体 |
| `consent_version` | `varchar(16)` | 否 | 用户同意的隐私条款版本号 |
| `utm_source` | `varchar(100)` | 是 | 投放来源 |
| `utm_medium` | `varchar(100)` | 是 | 投放媒介 |
| `utm_campaign` | `varchar(100)` | 是 | 投放活动 |
| `status` | `varchar(16)` | 否 | 枚举：`submitted`、`synced_to_lead`、`sync_failed`、`duplicate`、`withdrawn`；默认 `submitted`，`CHECK ck_ma_status` |
| `lead_id` | `uuid` | 是 | 同步到线索系统后的线索 id，未同步为空 |
| `dedupe_key` | `varchar(64)` | 否 | 去重键：`SHA-256(mobile_hash + "|" + 企业标识)` 的 64 位小写十六进制；企业标识优先 `UCC:<信用代码>`，否则 `NAME:<规范化企业名>` |

## 申请号序列表 membership_application_seq

| 字段 | 类型 | 可空 | 含义与规则 |
| --- | --- | --- | --- |
| `day` | `date` | 否 | 业务日（UTC+8），主键 |
| `last_seq` | `integer` | 否 | 当日已分配的最大序号，`CHECK ck_ma_seq_last_seq (last_seq >= 1)` |

序号通过单条 `INSERT ... ON CONFLICT (day) DO UPDATE SET last_seq = last_seq + 1 RETURNING last_seq`
原子分配，单日上限 9999，超过时抛 `ApplicationNumberExhausted`，不会回绕或复用。
`last_seq` 只增不减，事务回滚会连带回滚序号，因此不会出现空洞被重复使用的问题。

## 去重规则

1. 手机号先规范化（去空格、短横线、`+86` 前缀），再做 HMAC 得到 `v1:<64 位 hex>` 形式的 `mobile_hash`。
2. 企业标识：有信用代码用 `UCC:<18 位大写代码>`；没有则用 `NAME:<规范化企业名>`。
3. `dedupe_key = sha256(f"{mobile_hash}|{company_key}")`。
4. 提交时若存在同 `dedupe_key`、状态不是 `withdrawn`、且未软删除的记录，新记录状态置为
   `duplicate`，仍保留原始报文与新的 `application_no`，便于运营合并。
