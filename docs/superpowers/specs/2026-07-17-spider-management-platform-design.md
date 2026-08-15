# 爬虫管理平台完整设计方案

- 日期：2026-07-17
- 状态：已完成交互式设计确认，等待书面规格复核
- 技术基础：Django、Vue 3、Vite、MySQL
- 推荐架构：前后端分离、控制面与执行面分离，单机起步并保留横向扩展边界

## 1. 产品目标

建设一个面向外部用户的多租户爬虫管理平台。用户能够在所属组织和项目内上传单个 Python 脚本、配置参数与密钥、手动或定时运行脚本、实时查看进度和任务日志、查看采集结果，并异步导出 Excel。平台管理员能够查看平台后端日志、运行指标和审计记录。

第一阶段目标是支持单机生产部署、最多 10 个并发任务、单次任务 1 万至 100 万条结果。上传脚本一律按不可信代码处理。

## 2. 已确认的范围与约束

### 2.1 第一阶段范围

- 外部用户注册和登录。
- 组织、项目、成员和内置角色。
- 上传单个 UTF-8 `.py` 文件。
- 不允许用户在运行期间安装第三方依赖；运行镜像只包含平台审核的依赖。
- 脚本版本不可变，支持发布、历史查看和回滚发布。
- 平台 Python SDK 主动上报进度、日志和结构化结果。
- 手动运行与 Cron 定时运行。
- 普通参数与加密密钥。
- MySQL JSON 结果存储、结果预览和异步 Excel 导出。
- 普通用户只看有权限的任务日志；平台管理员可查看后端日志。
- 允许访问公共互联网，阻止内网、宿主机、链路本地地址和云元数据地址。
- 任务隔离、资源配额、操作审计、监控和备份。

### 2.2 第一阶段不做

- 上传 ZIP 工程、多文件工程或自定义 Dockerfile。
- 用户自行执行 `pip install`。
- 自定义角色编辑器、计费系统、通知渠道和 Webhook 触发。
- 永久开放 API Token。
- 对任意 JSON 字段提供无限制、高性能的组合查询。
- Kubernetes 部署；只保留 Runner 接口迁移能力。
- 以静态代码扫描替代运行时沙箱。

## 3. 总体架构

系统分为控制面和执行面。

### 3.1 控制面

- **Vue 3 + TypeScript + Vite**：提供管理界面。
- **Nginx**：终止 HTTPS、提供前端静态文件、反向代理 REST 和 WebSocket。
- **Django ASGI**：承载业务 API、认证、多租户权限、任务状态、内部数据摄取接口和审计。
- **Django REST Framework**：提供版本化 REST API。
- **Django Channels**：向浏览器推送任务状态、进度和日志事件。
- **Celery Worker**：执行 Excel 导出、保留期清理、统计聚合和非实时后台任务。
- **Celery Beat**：生成 Cron 调度触发事件。
- **MySQL 8.x**：保存业务元数据、状态、审计和结构化采集结果。
- **Redis**：保存任务队列、短期缓存、分布式锁、Channels 层和轻量实时事件；不作为事实数据源。
- **MinIO**：保存脚本版本文件、Excel 导出和其他文件产物。
- **Loki + Promtail**：保存与查询任务日志和平台服务日志。
- **Prometheus + Grafana**：采集运行指标并提供管理员监控面板。

Django API 与 Ingest 使用同一代码库和数据模型，但以不同进程角色部署：公开 API 只接收用户请求，Ingest 只监听内部网络并针对大批次写入单独配置超时、并发和限流。它们不是两个需要独立维护的业务系统。

### 3.2 执行面

独立 Runner Service 是唯一能够创建和停止任务容器的组件。Django、Celery 和浏览器都不能访问 Docker Socket。

Runner 的职责：

- 领取带签名的任务描述并验证其时效、版本和幂等键。
- 校验组织、项目、用户和主机级资源配额。
- 获取固定脚本版本，校验 SHA-256。
- 创建受限的一次性 Docker 容器。
- 捕获 stdout/stderr，解析 SDK 结构化协议。
- 上报心跳、状态、进度、日志和结果批次。
- 执行超时、取消和异常回收。
- 对数据库背压执行限额内的临时落盘。

任务容器没有 MySQL、Redis、MinIO、Django或平台级密钥。未来迁移 Kubernetes 时，保持任务描述、Runner 状态机和事件协议不变，只替换容器调度适配器。

### 3.3 一次运行的数据流

1. 用户提交手动运行请求，或 Celery Beat 生成定时触发。
2. Django 校验权限、版本、配置与配额，创建不可变任务快照。
3. 任务进入 Redis 队列，Runner 领取并再次校验。
4. Runner 启动一次性任务容器。
5. 脚本使用 SDK 输出 progress、log 和 record_batch 事件。
6. Runner 将轻量进度和日志通知发送至实时事件链路；将结果批次发送至仅内网可达的 Ingest API。
7. Ingest API 验证短期签名、任务状态、批次幂等键、大小和配额，并批量写入 MySQL。
8. Django Channels 将状态和实时事件推送到 Vue 页面。
9. 任务结束后 Runner 回收容器，Django记录最终状态和审计事件。

## 4. 产品模块与代码边界

前端和后端采用两个完全独立的 Git 仓库。当前仓库 `D:\web_spider` 只存放后端、Runner、SDK、基础设施和后端文档；前端放入另一个本地仓库，默认目录为 `D:\web_spider_frontend`。两个仓库分别管理依赖、环境变量、测试、构建产物、镜像和版本历史，不能共享运行时源码，也不能要求 Django 构建或渲染 Vue 页面。

业务模块边界如下：

```text
D:\web_spider\                 # 后端 Git 仓库（当前仓库）
├─ pyproject.toml
├─ Dockerfile
├─ manage.py
├─ config/                     # Django 配置、ASGI、Celery
├─ apps/
│  ├─ accounts/                # 登录、用户资料、会话
│  ├─ tenants/                 # 组织、项目、成员、RBAC
│  ├─ scripts/                 # 脚本、版本、校验、发布
│  ├─ runtime_configs/         # 参数 Schema、配置、密钥引用、配额
│  ├─ schedules/               # Cron、时区、重叠与错过执行策略
│  ├─ runs/                    # 任务、尝试、状态机、实时事件
│  ├─ results/                 # 结果摄取、分页、字段登记
│  ├─ exports/                 # Excel 导出与文件产物
│  ├─ audit/                   # 追加式审计
│  ├─ operations/              # 健康、后端日志、指标代理
│  └─ common/                  # 错误、幂等、租户查询集、工具
├─ runner/
│  ├─ service/                 # 任务领取、状态机、容器调度
│  ├─ sandbox/                 # Docker 安全策略与网络策略
│  └─ protocol/                # 签名任务、SDK 事件协议
├─ sdk/spider_runtime/          # 注入运行镜像的 Python SDK
├─ infra/                       # 后端 Compose、网关、日志、监控、备份
└─ docs/

D:\web_spider_frontend\        # 前端独立 Git 仓库
├─ package.json
├─ vite.config.ts
├─ Dockerfile
├─ src/
│  ├─ api/ stores/ router/ layouts/
│  ├─ modules/                 # 与后端公开 API 业务域对应
│  └─ shared/                  # 通用表格、状态、权限和日志组件
└─ tests/
```

各 Django app 通过服务层和明确的数据契约协作。视图不直接编排跨域复杂流程；任务状态变化集中在 `runs` 状态机中；所有业务查询默认要求项目上下文。

两个仓库只通过以下公开契约协作：版本化 REST API、WebSocket 事件协议、OpenAPI 文档和 MinIO 短时下载 URL。后端仓库负责发布机器可读的 OpenAPI 契约；前端根据固定契约版本生成或维护 TypeScript API 类型。前端不能直接访问 MySQL、Redis、MinIO 管理接口或 Runner；后端不能导入前端源码、执行 npm 构建或返回业务 HTML 模板。

## 5. 多租户和权限

### 5.1 层级

权限层级为平台、组织、项目。脚本、脚本版本、运行配置、密钥、计划、任务、结果、导出和任务日志都归属于项目。

### 5.2 内置角色

| 角色 | 范围 | 主要权限 |
| --- | --- | --- |
| 平台管理员 | 全平台 | 租户治理、配额、运行镜像、全部任务、后端日志、审计 |
| 组织所有者 | 本组织 | 组织设置、成员、组织下所有项目 |
| 项目管理员 | 本项目 | 成员、脚本、配置、密钥、任务、计划、结果 |
| 开发者 | 本项目 | 上传与发布脚本、替换密钥、运行与调试、查看结果 |
| 操作员 | 本项目 | 运行、停止、重试、管理计划、查看日志和结果 |
| 观察者 | 本项目 | 只读查看脚本元数据、任务、日志和结果 |

密钥明文对所有角色都不回显。开发者或管理员只能创建、替换、禁用和删除密钥。

### 5.3 强制规则

- 所有业务查询同时约束 `organization_id`、`project_id` 和对象权限。
- 权限由 Django 强制执行，前端路由和按钮权限只改善体验。
- 跨租户资源 ID 返回 404，避免泄露对象是否存在。
- 后台任务携带明确租户上下文，不依赖线程局部或当前登录用户。
- 导出和文件下载同样重新校验权限，使用短时签名 URL。

## 6. 脚本、SDK 与配置契约

### 6.1 脚本版本

- 每次上传创建不可变 `script_version`，记录 SHA-256、大小、上传者和校验结果。
- 生命周期：草稿、校验通过、已发布、已归档。
- 任务引用具体版本及当时的参数、密钥引用、资源限制快照。
- 发布新版本不改变历史任务或已创建的任务快照。
- 回滚是重新发布旧版本，不修改版本内容。

### 6.2 SDK 接口

第一阶段 SDK 提供：

```python
from spider_runtime import context, emit_record, log, report_progress

keyword = context.params["keyword"]
token = context.secret("target_token")

report_progress(10, "正在请求列表页")
log.info("已发现候选链接", count=120)
emit_record({"title": "示例", "price": 99.5, "url": "https://example.com/1"})
report_progress(100, "完成")
```

- `report_progress(percent, message)`：百分比范围 0 至 100，消息有长度限制和频率限制。
- `log`：结构化级别日志，平台增加时间、run_id 和 sequence。
- `emit_record(dict)` / `emit_records(list[dict])`：仅接受 JSON 可序列化数据。
- `context.params`：运行参数快照。
- `context.secret(name)`：读取本任务明确选择的用户密钥。
- SDK 将事件编码成带类型、版本、序号和大小的 NDJSON 帧；普通 `print` 作为普通日志处理。

用户代码可以读取其主动选择的用户密钥，因此用户必须对目标站点授权负责。任何平台级凭据都不能进入任务容器。

### 6.3 参数和密钥

- 参数由 JSON Schema 描述，前端据此生成表单，后端再次校验。
- 密钥使用平台主密钥执行信封加密，记录密钥版本，支持轮换。
- 运行时只将选中的密钥注入容器内存文件系统 `/run/secrets`。
- 任务结束立即销毁；日志处理器在写入前脱敏已知密钥值和常见敏感字段。

## 7. 任务和调度状态机

### 7.1 任务状态

主状态：`QUEUED → PREPARING → RUNNING → SUCCEEDED`。

终止或异常状态：`FAILED`、`TIMED_OUT`、`LOST`、`CANCELLING → CANCELLED`。

- 状态转换只能通过集中状态机服务完成。
- 每次转换写入 `task_transitions`，包括操作者、时间和 reason_code。
- 重试创建新的 `task_attempt`，不覆盖历史尝试。
- 任务记录最新进度、进度消息、结果数、错误数、心跳和最终原因。
- 用户停止时先发送 TERM，10 秒后仍未退出则发送 KILL。
- Runner 心跳失联后标记 LOST，协调器回收残留容器。

### 7.2 Cron 调度

- 每个计划保存 Cron 表达式、IANA 时区、启用状态、下一次运行时间、版本和配置引用。
- 默认重叠策略为 `SKIP`；可选 `QUEUE_ONE`，同一计划最多保留一个待执行实例。
- 默认错过执行策略为不补跑；管理员可配置只补最近一次。
- `(schedule_id, scheduled_at)` 建立唯一约束，避免 Beat 重复触发。
- 内部统一使用 UTC，界面按用户或计划时区展示，并测试夏令时边界。

## 8. MySQL 数据模型

核心表域：

- 租户：`organizations`、`organization_memberships`、`projects`、`project_memberships`。
- 脚本：`scripts`、`script_versions`、`runtime_profiles`。
- 配置：`run_configs`、`secrets`、`project_quotas`。
- 调度：`schedules`、`schedule_events`。
- 任务：`task_runs`、`task_attempts`、`task_transitions`、`runner_nodes`。
- 结果：`spider_results`、`task_result_fields`。
- 文件：`exports`、`artifacts`。
- 治理：`audit_events`、`retention_policies`、`usage_counters`。

### 8.1 结果表

`spider_results` 的主要字段：

- `id bigint`。
- `organization_id`、`project_id`、`script_id`、`run_id`。
- `collected_at datetime(6)`。
- `dedupe_key varchar`，可空。
- `payload json`。
- `created_at datetime(6)`。

关键索引：

- `(project_id, run_id, id)`：任务结果游标分页。
- `(script_id, collected_at, id)`：按脚本和时间查询。
- `(run_id, dedupe_key)`：提供 dedupe_key 时的唯一约束；MySQL 中使用单独规范化列而非索引任意 JSON 路径。

第一阶段按 `run_id` 和公共字段查询。若后续确认某些业务字段需要频繁筛选，再通过受控字段声明、生成列和索引实现，禁止把任意客户端 JSON Path 直接拼接到 SQL。

### 8.2 批量写入

- SDK 默认每 500 至 2,000 条或不超过 1 MB 形成批次。
- 每批携带唯一 `batch_id`、run_id、sequence、记录数和校验摘要。
- Ingest API 对 `(run_id, batch_id)` 去重，批量插入。
- 结果交付语义是至少一次；记录级业务去重由可选 dedupe_key 提供。
- 数据批次不进入 Redis。
- MySQL 变慢时 Runner 通过阻塞读取实现背压，并在项目磁盘配额内临时落盘。
- 超过临时配额后任务以 `RESULT_SINK_UNAVAILABLE` 失败，不能无限占用主机磁盘。

## 9. API 与实时协议

### 9.1 公开 REST API

统一前缀 `/api/v1`：

- `/auth/*`：登录、退出、CSRF、当前用户。
- `/organizations/*`、`/projects/*`、`/members/*`：租户和成员。
- `/scripts/*`、`/scripts/{id}/versions/*`：上传、校验、发布、归档。
- `/configs/*`、`/secrets/*`：参数配置和密钥替换。
- `/runs/*`：创建、停止、重试、详情、结果游标分页。
- `/schedules/*`：Cron 增删改查和启停。
- `/exports/*`：创建导出、状态查询和短时下载。
- `/audit/*`：有权限的审计查询。
- `/admin/logs/*`、`/admin/health/*`：平台管理员运维接口。

浏览器采用 Secure、HttpOnly、SameSite Session Cookie 与 CSRF。写接口支持 `Idempotency-Key`。统一错误响应包含 `code`、`message`、`details` 和 `request_id`。

### 9.2 WebSocket

地址：`/ws/v1/runs/{run_id}`。

事件类型：`snapshot`、`status`、`progress`、`log`、`result_count`、`heartbeat`、`terminal`。

每个事件包含协议版本、run_id、sequence 和 timestamp。页面首次加载先取 REST 快照，再建立 WebSocket；断线重连后重新获取快照，不能假设增量事件完整到达。

### 9.3 内部接口

`/internal/v1` 不通过公网 Nginx 暴露。Runner 使用短期任务签名和请求幂等键调用领取、心跳、状态、日志和批量结果接口。内部接口同样执行状态、租户、大小、速率和配额校验。

## 10. Excel 导出

- 点击导出只创建异步导出记录并立即返回 export_id。
- Celery 使用服务端游标分块读取 MySQL。
- 使用 constant-memory 模式生成 `.xlsx`，不能一次性加载全部行。
- `task_result_fields` 维护任务出现过的字段集合；嵌套对象使用点号展开，数组和复杂值写为 JSON 字符串。
- 超出单个 Excel Sheet 行数限制时自动拆分多个 Sheet。
- 完成后上传 MinIO并生成短时签名 URL。
- 导出任务支持状态、进度、失败原因和安全重试。
- 默认 7 天后删除 Excel 文件，删除动作写审计。

## 11. 前端方案

### 11.1 技术选型

- Vue 3、TypeScript、Vite。
- Vue Router、Pinia、Element Plus。
- Axios：统一处理 CSRF、request_id、错误码和重试边界。
- ECharts：运行趋势、成功率、吞吐和资源指标。
- Monaco Editor：仅用于脚本只读预览和版本对比。
- 虚拟列表：渲染大量日志和动态结果表格。

前端独立运行和发布：开发环境由 Vite Dev Server 启动，通过环境变量配置 API/WS 基地址；生产环境构建为静态文件并发布到独立 Nginx 容器或静态站点。推荐在外层网关保持同源访问，例如页面走 `/`、REST 走 `/api/v1`、WebSocket 走 `/ws/v1`，以减少跨域 Cookie 和 CSRF 复杂度。即使同源代理，前后端仍是独立构建和独立部署单元。

### 11.2 页面结构

- 登录与邀请接受。
- 组织/项目切换器。
- 概览：今日运行、运行中、成功率、采集量、趋势、失败排行。
- 脚本中心：上传、状态、版本、最近运行、快捷运行。
- 脚本详情：概览、版本、运行配置、定时计划、运行历史、采集结果。
- 运行抽屉：版本、参数、密钥引用、资源限制和启动确认。
- 任务中心：筛选、状态、进度、触发来源、操作者和批量查看。
- 任务详情：状态、进度、耗时、资源、日志、结果数、停止和重试。
- 调度中心：Cron、时区、下次运行、重叠策略和启停。
- 数据结果：动态列预览、游标分页和导出。
- 导出中心：排队、生成进度、完成、过期、失败和下载。
- 项目成员与角色。
- 审计日志。
- 平台运维：服务健康、后端日志、Runner 和配额。

### 11.3 前端状态规则

- 服务端是任务状态的唯一事实来源。
- REST 提供初始与恢复快照，WebSocket 只用于低延迟更新。
- 日志内容以纯文本渲染，禁止 `v-html`。
- 日志支持跟随、暂停滚动、级别筛选、关键字查找和虚拟化。
- 路由守卫和权限指令只改善界面；接口 403/404 必须被正确处理。
- 上传、启动、停止、替换密钥和下载等操作提供明确确认与结果反馈。

## 12. 安全设计

### 12.1 容器基线

- 生产使用 Linux 主机和 Rootless Docker。
- Runner 由专用系统用户运行，不进入普通 Web 容器。
- 运行镜像由平台构建、扫描、签名并按 digest 锁定。
- 容器使用非 root UID、只读根文件系统、`cap-drop ALL`、`no-new-privileges`、seccomp 和 AppArmor。
- 默认限制：1 CPU、512 MB 内存、128 PID、256 MB tmpfs、最长 60 分钟；平台管理员可在硬上限内配置项目配额。
- 禁止特权模式、宿主机目录挂载、设备挂载和 Docker Socket。
- 工作目录只包含脚本副本和必要只读运行资源。

### 12.2 网络策略

- 任务容器无入站端口，不能加入平台内部网络。
- 仅允许公共互联网出口。
- 在 DNS 解析和连接阶段阻断回环、RFC1918 私网、链路本地、保留地址、宿主机和云元数据地址。
- 防护 DNS rebinding，连接时重新校验解析结果。
- 记录目标域名、流量和异常连接，设置请求速率与总流量配额。
- 针对滥用提供平台封禁、组织限流和审计能力。

### 12.3 应用安全

- 上传仅接受 UTF-8 `.py`，限制文件大小、文件名和编码，计算哈希并执行语法、AST 与恶意文件扫描。
- AST 或导入检查用于反馈和治理，不被视为安全边界。
- 所有对象访问执行租户鉴权。
- 登录、敏感操作和下载执行速率限制。
- 使用 CSP、安全 Cookie、CSRF、严格 CORS 和常规 Web 安全响应头。
- 密钥信封加密、主密钥轮换、任务级注入和日志脱敏。
- 依赖使用锁文件和哈希，CI 执行依赖与镜像漏洞扫描。

Docker 隔离弱于 microVM。若未来并发规模、租户风险或合规要求提高，应将 Runner 迁移至 Kubernetes，并评估 gVisor、Kata Containers 或 Firecracker 类隔离。

## 13. 日志、监控和审计

- Loki 保存任务日志和 Nginx、Django、Celery、Runner 等平台日志。
- 日志标签仅使用低基数字段；run_id 等高基数字段进入结构化内容或谨慎索引。
- 普通用户只能查询有权限项目的任务日志。
- 平台管理员通过 Django 授权代理查询后端日志；Grafana 不向普通用户开放。
- Prometheus 采集队列深度、任务状态、成功率、耗时、结果吞吐、容器资源、Runner 心跳及 MySQL/Redis/MinIO 健康。
- 关键告警：Runner 失联、队列持续增长、磁盘不足、MySQL 连接耗尽、任务失败率突增、导出积压和备份失败。
- 审计事件追加写入 MySQL，覆盖登录、成员变更、脚本发布、密钥替换、运行、停止、下载和管理操作。

默认保留策略：任务日志 30 天、平台日志 14 天、审计 180 天、结果 90 天、Excel 7 天。平台管理员可配置保留策略；删除与导出操作写入审计。

## 14. 异常处理与恢复

- 任务创建和调度触发使用幂等键。
- 批量结果使用 batch_id 去重。
- Runner 定期心跳；协调器扫描失联任务和孤儿容器。
- WebSocket 断线不会影响任务执行。
- MySQL 故障触发背压和受限临时落盘，禁止无限缓存。
- Redis 丢失时可从 MySQL 重建事实状态；运行中的短期事件允许丢失，页面通过快照恢复。
- MinIO 上传失败使导出保持失败状态并可安全重试。
- 所有失败保存稳定 reason_code、阶段、退出码和脱敏摘要。
- 所有 HTTP 请求、后台任务和 Runner 操作传播 request_id/correlation_id。

## 15. 部署与运维

### 15.1 单机部署拓扑

生产使用一台资源充足的 Linux 主机：

- 后端仓库 Docker Compose：Django API/ASGI、Django Ingest、Celery Worker、Celery Beat、MySQL、Redis、MinIO、Loki、Promtail、Prometheus、Grafana。
- 前端仓库：独立构建 Vue 静态资源和前端 Nginx 镜像，不由后端 Compose 构建。
- 宿主机专用系统用户：Runner Service 与 Rootless Docker。
- 任务容器使用独立网络与存储配额，不加入控制面网络。
- MySQL、MinIO、Loki 和 Prometheus 使用独立持久卷。

前端镜像只包含编译后的静态资源和 Nginx 配置；后端镜像只包含 Python 应用与运行依赖。两者来自不同仓库，拥有独立版本号和发布流水线，可单独回滚。部署时由外层 Nginx 或负载均衡器将页面流量转给前端，将 `/api` 与 `/ws` 转给后端。

建议初始资源基线为 8 核 CPU、32 GB 内存和足够的 SSD 容量，最终规格必须根据脚本内存、结果大小、日志量和保留期压测确定，而不是把该基线当作固定保证。

### 15.2 备份

- MySQL 每日全量备份并保留增量/二进制日志，以满足恢复点要求。
- MinIO 脚本版本和必要产物执行定期备份。
- Redis 不作为必须恢复的数据源。
- 备份加密并存放在不同故障域。
- 定期执行自动校验和人工恢复演练；只有成功恢复过的备份才算有效。

### 15.3 发布

- 前端 CI 独立执行格式检查、TypeScript 检查、Vitest、Playwright、依赖扫描和静态镜像构建。
- 后端 CI 独立执行格式检查、类型检查、pytest、迁移检查、依赖扫描和 Python 镜像构建。
- 前后端集成流水线基于固定 API 契约版本运行端到端测试，不以共享源码作为集成方式。
- 数据库迁移在应用发布前执行兼容性检查和备份。
- 镜像使用不可变标签与 digest，保留可回滚版本。
- 单机维护窗口内滚动重启控制面；运行中任务由 Runner 独立维持或按发布策略排空。

## 16. 测试与验收标准

### 16.1 测试层次

- 后端单元/集成：pytest、Django 测试工具和真实依赖容器。
- 前端单元：Vitest，覆盖 Store、权限、错误和实时事件归并。
- 端到端：Playwright，覆盖上传、发布、运行、进度、日志、停止、结果和导出。
- Runner 集成：真实 Docker，覆盖超时、OOM、恶意输出、取消、崩溃和孤儿回收。
- 安全：跨租户访问、SSRF、DNS rebinding、路径穿越、XSS、CSRF、日志注入、资源耗尽和敏感信息泄露。
- 故障注入：MySQL 变慢、Redis 重启、MinIO 失败、Runner 失联和 WebSocket 断开。

### 16.2 第一阶段验收

- 不同组织之间无法通过猜测 ID、文件 URL、WebSocket 或导出接口访问数据。
- 最多 10 个任务同时运行时，调度、停止和进度更新稳定。
- 单任务写入 100 万条合理大小的 JSON 结果时，内存保持在设定上限内，结果数量正确。
- 百万行 Excel 导出不把 Django 或 Celery 进程内存推至不可接受水平，并能正确拆分 Sheet。
- 任务容器无法访问平台内部服务、宿主机、私网和云元数据地址。
- Runner 被终止后，任务最终进入 LOST，残留容器被协调器回收。
- 页面断网重连后，任务状态与服务端一致。
- 后端日志、任务日志和审计记录符合角色权限且不包含已知密钥明文。
- MySQL 和 MinIO 备份能够在演练环境成功恢复。

## 17. 分阶段交付

1. **P0 基础平台**：工程骨架、CI、登录、组织、项目、成员、RBAC、统一错误和审计。
2. **P1 脚本管理**：上传、校验、不可变版本、发布、参数 Schema、加密密钥和 MinIO。
3. **P2 安全执行**：Runner、Rootless Docker、网络策略、手动运行、SDK、状态机、进度和任务日志。
4. **P3 数据与调度**：批量结果摄取、结果预览、Cron、Excel 导出和保留策略。
5. **P4 生产加固**：后端日志、指标、告警、备份恢复、安全测试、故障注入和百万级压测。

每一阶段都应独立通过测试和演示后再进入下一阶段。P2 的沙箱安全验收是向外部用户开放之前的硬门槛。

后续不应为整个平台编写一个不可执行的超大实施计划，而应依次为 P0 至 P4 建立独立实施计划和验收检查点；前一阶段通过后再展开下一阶段。

## 18. 关键取舍

- 选择独立 Runner，而不是让 Celery 直接执行脚本，以隔离宿主机执行权限。
- 选择单机 Docker Compose，而不是第一阶段直接采用 Kubernetes，以匹配 10 个以内并发规模。
- 选择 MySQL JSON 统一结果表，而不是每个脚本建表，以保证租户治理和数据库结构稳定。
- 选择 Loki 保存高频日志，而不是持续写 MySQL，以避免日志写放大影响业务数据。
- 选择 MinIO 保存脚本和 Excel，而不是 MySQL BLOB，以便文件生命周期、下载和未来扩展。
- 选择 SDK 主动上报进度，而不是自动猜测，以获得准确且可解释的进度。
- 选择 Session Cookie + CSRF，而不是第一阶段开放长期 Token，以降低浏览器端凭据泄露风险。
- 选择公共互联网出口加内网阻断，而不是完全开放网络，以兼顾爬虫通用性和平台安全。
