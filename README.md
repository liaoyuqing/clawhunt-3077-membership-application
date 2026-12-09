# Membership Application Intake

官网会员申请单的入库服务：一张 `membership_application` 表、一个申请号分配器、一套
可信的字段校验与去重逻辑，以及 SQLAlchemy 模型 / Alembic 迁移 / pytest 用例。

## 1. 技术栈

- Python 3.11+
- FastAPI 0.115 + Pydantic 2.10
- SQLAlchemy 2.0（Declarative + `TypeDecorator`）
- Alembic 1.14
- PostgreSQL 16（使用 `gen_random_uuid()`、`<@` 数组包含运算符、部分唯一索引能力）

## 2. 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `MEMBERSHIP_DATABASE_URL` | 是 | SQLAlchemy URL，例如 `postgresql+psycopg://user:pass@host:5432/db` |
| `MEMBERSHIP_FIELD_KEY` | 是 | Fernet 密钥（`Fernet.generate_key()` 的 44 字符 base64），用于手机号/微信加密 |
| `MEMBERSHIP_HASH_KEY` | 是 | 至少 32 字符的随机串，用于手机号 HMAC；更换后历史 `mobile_hash` 失效 |
| `MEMBERSHIP_DB_SCHEMA` | 否 | 默认为 `public`，测试与演示使用独立 schema |
| `MEMBERSHIP_DB_ECHO` | 否 | 设为 `1` 打印 SQL |

密钥只从环境变量读取，代码中没有任何默认密钥；缺少变量时启动即抛 `ConfigurationError`。

## 3. 目录

```
app/
  config.py              环境变量与 Settings
  crypto.py              Fernet 字段加密、HMAC 手机号摘要、手机号规范化
  domain/
    enums.py             四个业务枚举
    credit_code.py       GB 32100 统一社会信用代码校验
    company_name.py      企业名规范化
    dedupe.py            dedupe_key 计算
  models/
    base.py              统一业务字段 mixin
    types.py             EncryptedText TypeDecorator
    sequence.py          按日申请号计数器
    application.py       membership_application 模型
  services/
    application_no.py    原子分配 MA+日期+序号
    applications.py      提交用例：校验、判定重复、落库
  schemas.py             请求/响应模型
  db.py                  engine 与 session
  main.py                FastAPI 应用
alembic/                 迁移脚本
docs/field-dictionary.md 字段字典
scripts/                 信用代码样例与端到端演示
tests/                   pytest 用例
```

## 4. 初始化数据库

```bash
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export MEMBERSHIP_DATABASE_URL='postgresql+psycopg://user:pass@<host>:5432/membership'
export MEMBERSHIP_FIELD_KEY="$(python -c 'from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())')"
export MEMBERSHIP_HASH_KEY="$(python -c 'import secrets;print(secrets.token_hex(32))')"
alembic upgrade head
```

迁移会创建 `membership_application_seq`、`membership_application` 与全部索引/约束；
`alembic downgrade base` 会按依赖顺序删除它们。

## 5. 启动与调用

```bash
uvicorn app.main:app --host <bind-host> --port 8000
```

租户信息通过请求头传入（网关统一注入）：

```bash
curl -s -X POST http://<host>:8000/api/v1/membership/applications \
  -H 'Content-Type: application/json' \
  -H 'X-Org-Id: 11111111-1111-4111-8111-111111111111' \
  -H 'X-Site-Id: 22222222-2222-4222-8222-222222222222' \
  -d '{
    "company_name": "星桥（杭州）科技有限公司",
    "unified_credit_code": "91330106MA2B3C4D5D",
    "industry_code": "IND-SOFTWARE",
    "company_size": "51-200",
    "contact_name": "林茂",
    "mobile": "13800138000",
    "interest_types": ["office_space", "events"],
    "referral_source": "search",
    "description": "希望了解会员空间的工位与服务。",
    "consent_version": "2026-11"
  }'
```

响应只返回申请号、企业名、规模、状态与去重键；手机号不会回显，详情接口只返回
`138****8000` 形式的掩码。

## 6. 测试

测试需要一个可写的 PostgreSQL 16 库，会在其中创建并最终删除 `clawhunt_3077_test` 与
`clawhunt_3077_mig` 两个 schema：

```bash
export MEMBERSHIP_DATABASE_URL='postgresql+psycopg://user:pass@<host>:5432/membership'
pytest -q
```

覆盖：信用代码 3 正 3 反、企业名四种写法归一、去重键稳定性、原始列密文、手机号 HMAC、
申请号格式/递增/8 并发/9999 边界、模型与迁移一致性、API 契约、迁移升降级、字段字典完整性。

## 7. 安全说明

- `mobile` 与 `wechat_id` 在 ORM 写入时加密，读取时解密；直接用 SQL 查原始列只能看到
  Fernet token（以 `gAAAAA` 开头），无法反查明文。
- `mobile_hash` 为带密钥的 HMAC，不能离线彩虹表还原；同一号码在同一密钥下稳定，
  因此可以安全地用于去重。
- 服务日志与响应不输出明文手机号、微信号与数据库连接串。

## 8. 完整性核对

`docs/checks/MANIFEST.sha256` 记录除清单与脚本自身外每个文件的 sha256：

```bash
python scripts/manifest.py          # 校验，输出 manifest_ok files=47
python scripts/manifest.py --write  # 内容变更后重新生成
```
