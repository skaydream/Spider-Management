# SpiderOps Frontend UI Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将现有登录、组织和项目界面升级为轻量企业工作台，同时把本地 MySQL 密码从源码迁移到 `.env`，保持现有 API 和邮箱密码登录方式不变。

**Architecture:** 前端继续使用 Vue Router、Pinia 和现有 API Client；视觉基础集中在全局 CSS，品牌和页头作为两个稳定组件，业务空状态留在各自页面。后端使用 `django-environ` 显式加载根目录 `.env`，测试配置继续覆盖为内存 SQLite。

**Tech Stack:** Django 5.2、django-environ、MySQL、Vue 3、TypeScript、Vite 8、Pinia、Vue Router、Element Plus、Vitest、Playwright。

## Global Constraints

- 前端源码只修改 `D:\web_spider_frontend`，后端只修改 `D:\web_spider`。
- 登录仅支持邮箱和密码，不实现手机号或验证码接口。
- 导航只展示组织和项目，不展示未实现模块或占位页面。
- 保持现有 REST API 路径、请求体和响应类型不变。
- 视觉色板固定为 `#F5F7FA`、`#FFFFFF`、`#172033`、`#667085`、`#3157C8`、`#0F8B8D`。
- 尊重键盘焦点和 `prefers-reduced-motion`，移动端侧边栏使用抽屉。
- 不创建 Git 分支、提交或远程上传；每个任务以本地验证检查点代替提交步骤。
- 先运行失败测试，再写生产代码；已有测试不得回归。

## File Map

- Create `D:\web_spider_frontend\src\components\BrandMark.vue`: SpiderOps 品牌与采集轨迹。
- Create `D:\web_spider_frontend\src\components\PageHeader.vue`: 标题、说明和操作插槽。
- Create `D:\web_spider_frontend\src\modules\auth\login-validation.ts`: 纯函数登录校验。
- Create `D:\web_spider_frontend\src\modules\auth\login-validation.spec.ts`: 登录校验单测。
- Create `D:\web_spider_frontend\src\modules\auth\LoginView.spec.ts`: 登录交互单测。
- Create `D:\web_spider_frontend\src\layouts\AppLayout.spec.ts`: 导航与退出单测。
- Modify `D:\web_spider_frontend\src\modules\auth\LoginView.vue`: 新登录布局与错误详情。
- Modify `D:\web_spider_frontend\src\layouts\AppLayout.vue`: 响应式工作台框架。
- Modify `D:\web_spider_frontend\src\modules\tenants\OrganizationListView.vue`: 组织页视觉和空状态。
- Modify `D:\web_spider_frontend\src\modules\tenants\ProjectListView.vue`: 项目上下文与空状态。
- Modify `D:\web_spider_frontend\src\styles.css`: 设计令牌、基础元素和可访问性。
- Modify `D:\web_spider_frontend\src\main.ts`: 注册抽屉、下拉菜单等实际使用的 Element Plus 组件。
- Modify `D:\web_spider_frontend\e2e\auth.spec.ts`: 桌面和移动端关键流程。
- Create `D:\web_spider\tests\config\test_environment.py`: 环境配置安全回归测试。
- Create `D:\web_spider\.env.example`: 无敏感信息的配置模板。
- Create `D:\web_spider\.env`: 本机 MySQL 配置，保持 Git 忽略。
- Modify `D:\web_spider\requirements\base.txt`: 增加 `django-environ`。
- Modify `D:\web_spider\config\settings\base.py`: 显式加载 `.env`。
- Modify `D:\web_spider\config\settings\local.py`: 使用环境变量且不含真实凭据。

---

### Task 1: Secure Local MySQL Configuration

**Files:**
- Create: `tests/config/test_environment.py`
- Create: `.env.example`
- Create: `.env`
- Modify: `requirements/base.txt`
- Modify: `config/settings/base.py`
- Modify: `config/settings/local.py`

**Interfaces:**
- Consumes: 后端根目录环境文件和现有 `config.settings.local`。
- Produces: `env` 配置对象；`DATABASES["default"]` 的 MySQL 配置。

- [ ] **Step 1: 写安全配置失败测试**

```python
from pathlib import Path

from django.conf import settings


ROOT = Path(__file__).resolve().parents[2]


def test_local_settings_do_not_contain_known_database_password():
    source = (ROOT / "config/settings/local.py").read_text(encoding="utf-8")
    assert "1" * 6 not in source
    assert 'env("MYSQL_PASSWORD"' in source


def test_test_suite_keeps_isolated_sqlite_database():
    assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3"
```

- [ ] **Step 2: 验证测试因硬编码密码而失败**

Run: `.\.venv\Scripts\python.exe -m pytest tests\config\test_environment.py -v`

Expected: 第一项 FAIL，错误指向旧的本地密码字面量仍存在，但测试和报告不得复制该密码。

- [ ] **Step 3: 安装并配置 django-environ**

`requirements/base.txt` 增加：

```text
django-environ~=0.12.0
```

在 `config/settings/base.py` 的 `BASE_DIR` 后加入：

```python
import environ

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")
```

将 `config/settings/local.py` 数据库配置改为：

```python
from .base import *  # noqa: F403
from .base import env

DEBUG = True
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": env("MYSQL_DATABASE", default="spider_platform"),
        "USER": env("MYSQL_USER", default="spider_app"),
        "PASSWORD": env("MYSQL_PASSWORD", default=""),
        "HOST": env("MYSQL_HOST", default="127.0.0.1"),
        "PORT": env("MYSQL_PORT", default="3306"),
        "OPTIONS": {"charset": "utf8mb4"},
    }
}
```

`.env.example` 使用：

```dotenv
DJANGO_SECRET_KEY=replace-with-a-local-secret
MYSQL_DATABASE=spider_platform
MYSQL_USER=spider_app
MYSQL_PASSWORD=replace-with-local-password
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
```

本地 `.env` 使用当前可工作的 root 凭据，但不得复制进计划、示例或前端源码。

- [ ] **Step 4: 安装依赖并验证配置**

Run: `.\.venv\Scripts\python.exe -m pip install -r requirements\dev.txt`

Run: `.\.venv\Scripts\python.exe -m pytest tests\config\test_environment.py -v`

Run: `.\.venv\Scripts\python.exe manage.py showmigrations --plan --settings=config.settings.local`

Expected: 2 tests PASS；MySQL 迁移列表全部为 `[X]`。

- [ ] **Step 5: 本地检查点**

Run: `git diff -- config/settings requirements/base.txt .env.example tests/config/test_environment.py`

Expected: diff 不包含本机数据库密码；不执行 stage 或 commit。

---

### Task 2: Design Tokens and Shared Visual Components

**Files:**
- Create: `src/components/BrandMark.vue`
- Create: `src/components/PageHeader.vue`
- Create: `src/components/BrandMark.spec.ts`
- Modify: `src/styles.css`

**Interfaces:**
- Produces: `<BrandMark compact?: boolean>`；`<PageHeader eyebrow title description>` 与默认操作插槽。

- [ ] **Step 1: 写品牌组件失败测试**

```ts
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import BrandMark from './BrandMark.vue'

describe('BrandMark', () => {
  it('renders the product name and an accessible mark', () => {
    const wrapper = mount(BrandMark)
    expect(wrapper.text()).toContain('SpiderOps')
    expect(wrapper.get('[aria-hidden="true"]').exists()).toBe(true)
  })
})
```

- [ ] **Step 2: 验证组件不存在导致失败**

Run: `npm.cmd test -- src/components/BrandMark.spec.ts`

Expected: FAIL with module resolution error for `BrandMark.vue`。

- [ ] **Step 3: 实现品牌标志和页头**

`BrandMark.vue` 使用三个圆点和两段连接线构成采集轨迹，文字为 `SpiderOps`，装饰图形设置 `aria-hidden="true"`。`compact` 为 true 时隐藏文字但保留可访问名称。

`PageHeader.vue` 接口固定为：

```ts
defineProps<{
  eyebrow: string
  title: string
  description: string
}>()
```

模板包含 `.page-heading__eyebrow`、`h1`、说明段落和 `.page-heading__actions` 默认插槽。

`styles.css` 定义上述六个色值为 CSS 变量，增加 `box-sizing`、正文排版、链接和 `:focus-visible`，并在减少动画媒体查询中关闭过渡和动画。

- [ ] **Step 4: 验证共享组件和现有测试**

Run: `npm.cmd test -- src/components/BrandMark.spec.ts src/App.spec.ts`

Expected: 2 files PASS。

- [ ] **Step 5: 本地检查点**

Run: `npm.cmd run build`

Expected: TypeScript 和 Vite build PASS；不执行 Git 操作。

---

### Task 3: Email/Password Login Experience

**Files:**
- Create: `src/modules/auth/login-validation.ts`
- Create: `src/modules/auth/login-validation.spec.ts`
- Create: `src/modules/auth/LoginView.spec.ts`
- Modify: `src/modules/auth/LoginView.vue`
- Modify: `e2e/auth.spec.ts`

**Interfaces:**
- Produces: `validateCredentials(input: { email: string; password: string }): { email?: string; password?: string }`。
- Consumes: `useAuthStore().login(email, password)` 和路由 `redirect` query。

- [ ] **Step 1: 写校验失败测试**

```ts
import { describe, expect, it } from 'vitest'
import { validateCredentials } from './login-validation'

describe('validateCredentials', () => {
  it('requires a valid email and a password', () => {
    expect(validateCredentials({ email: 'invalid', password: '' })).toEqual({
      email: '请输入有效的邮箱地址',
      password: '请输入密码',
    })
  })

  it('accepts complete credentials', () => {
    expect(validateCredentials({ email: 'admin@spider.local', password: 'secret' })).toEqual({})
  })
})
```

- [ ] **Step 2: 验证校验函数不存在导致失败**

Run: `npm.cmd test -- src/modules/auth/login-validation.spec.ts`

Expected: FAIL with module resolution error。

- [ ] **Step 3: 实现最小校验函数**

```ts
export type Credentials = { email: string; password: string }
export type CredentialErrors = Partial<Record<keyof Credentials, string>>

export function validateCredentials(input: Credentials): CredentialErrors {
  const errors: CredentialErrors = {}
  if (!/^\S+@\S+\.\S+$/.test(input.email.trim())) errors.email = '请输入有效的邮箱地址'
  if (!input.password) errors.password = '请输入密码'
  return errors
}
```

- [ ] **Step 4: 写登录交互和响应式 E2E 失败测试**

`LoginView.spec.ts` 使用测试 Pinia 和 mocked router/auth store，断言：空表单不调用 `login`；提交有效表单时调用 `login`；API 错误主体的主信息可见；请求 ID 位于 `details` 内。

核心断言：

```ts
expect(wrapper.get('h1').text()).toBe('欢迎回来')
expect(wrapper.text()).toContain('管理你的采集工作空间')
expect(wrapper.find('details').text()).toContain('request-123')
```

同时更新 `e2e/auth.spec.ts`：桌面端断言品牌、邮箱、密码和“登录工作台”；移动端使用 `390x844` viewport，断言表单可见且 `.login-story` 隐藏。

```ts
await expect(page.getByRole('heading', { name: '欢迎回来' })).toBeVisible()
await expect(page.getByRole('button', { name: '登录工作台' })).toBeVisible()
await expect(page.locator('.login-story')).toBeHidden()
```

- [ ] **Step 5: 验证旧登录页不满足新设计**

Run: `npm.cmd test -- src/modules/auth/LoginView.spec.ts`

Run: `npm.cmd run test:e2e`

Expected: 两条命令均 FAIL，至少缺少新标题、技术详情或移动端隐藏规则。

- [ ] **Step 6: 实现左右分栏登录页**

`LoginView.vue` 使用 `BrandMark`、左侧采集轨迹说明和右侧表单。提交前调用 `validateCredentials`；字段错误显示在对应输入框下。认证失败显示主错误，`request_id` 放入 `<details>`；网络无响应时显示“无法连接到后端服务，请确认服务已启动后重试”。按钮文案为“登录工作台”。

不加入验证码标签，不写入任何默认邮箱或密码。小屏幕通过 CSS 隐藏左侧说明。表单使用真实 `label` 语义或 Element Plus 可访问标签。

- [ ] **Step 7: 验证登录测试**

Run: `npm.cmd test -- src/modules/auth/login-validation.spec.ts src/modules/auth/LoginView.spec.ts src/stores/auth.spec.ts`

Run: `npm.cmd run test:e2e`

Expected: all PASS。

---

### Task 4: Responsive Application Shell and Safe Logout

**Files:**
- Create: `src/layouts/AppLayout.spec.ts`
- Modify: `src/layouts/AppLayout.vue`
- Modify: `src/main.ts`

**Interfaces:**
- Consumes: `BrandMark`、当前 `route.name`、`auth.user`、`auth.logout()`。
- Produces: 桌面侧栏、移动抽屉、顶部位置标题、失败可重试的退出操作。

- [ ] **Step 1: 写导航和退出失败测试**

测试挂载 `AppLayout`，mock `auth.logout` 和 router，断言只显示“组织”“项目”；当 `logout` reject 时不调用 `router.push('/login')`，并显示“退出失败，请重试”。

```ts
expect(wrapper.text()).not.toContain('脚本')
expect(wrapper.text()).not.toContain('任务')
expect(routerPush).not.toHaveBeenCalled()
expect(wrapper.text()).toContain('退出失败，请重试')
```

- [ ] **Step 2: 验证现有布局缺少错误处理**

Run: `npm.cmd test -- src/layouts/AppLayout.spec.ts`

Expected: FAIL because rejected logout is unhandled and no message is rendered。

- [ ] **Step 3: 实现响应式应用框架**

`AppLayout.vue` 使用一个共享导航模板分别放入桌面 `<aside>` 和移动 `<el-drawer>`。顶部栏包含移动菜单按钮、基于路由的“组织/项目”标题和用户菜单。退出函数为：

```ts
async function signOut() {
  logoutError.value = ''
  try {
    await auth.logout()
    await router.push('/login')
  } catch {
    logoutError.value = '退出失败，请重试'
  }
}
```

`main.ts` 只注册实现实际使用的 `ElDrawer`、`ElDropdown`、`ElDropdownItem`、`ElDropdownMenu` 等组件，不改为全量 Element Plus 注册。

- [ ] **Step 4: 验证布局与路由**

Run: `npm.cmd test -- src/layouts/AppLayout.spec.ts src/router/index.spec.ts`

Expected: all PASS。

---

### Task 5: Organization Page Refresh

**Files:**
- Create: `src/modules/tenants/OrganizationListView.spec.ts`
- Modify: `src/modules/tenants/OrganizationListView.vue`

**Interfaces:**
- Consumes: `PageHeader`、`useTenantStore()` 和 `/projects?organization_id=<id>` 路由。
- Produces: 可操作组织空状态与清晰组织列表。

- [ ] **Step 1: 写空状态失败测试**

挂载页面并让 `store.organizations = []`，断言空状态包含“创建第一个组织”按钮；有数据时断言名称、标识和“查看项目”可见。

```ts
expect(wrapper.text()).toContain('还没有组织')
expect(wrapper.get('[data-testid="empty-create-organization"]').text()).toContain('创建第一个组织')
```

- [ ] **Step 2: 验证旧空状态缺少操作**

Run: `npm.cmd test -- src/modules/tenants/OrganizationListView.spec.ts`

Expected: FAIL because current `el-empty` has no create action。

- [ ] **Step 3: 实现组织页**

使用 `PageHeader`，将主按钮放入操作插槽。表格增加首字母圆形标识列；空状态包含说明和创建按钮；创建成功后关闭弹窗并清空表单。错误信息改为“无法加载组织，请重试”或“无法创建组织，请检查名称和标识”。

- [ ] **Step 4: 验证组织页**

Run: `npm.cmd test -- src/modules/tenants/OrganizationListView.spec.ts src/stores/tenants.spec.ts`

Expected: all PASS。

---

### Task 6: Project Context and Empty States

**Files:**
- Create: `src/modules/tenants/ProjectListView.spec.ts`
- Modify: `src/modules/tenants/ProjectListView.vue`

**Interfaces:**
- Consumes: `PageHeader`、组织 query 参数和 tenant store。
- Produces: 组织上下文选择器、无组织引导、无项目创建入口。

- [ ] **Step 1: 写项目状态失败测试**

分别覆盖：没有组织时出现“先创建组织”；有组织但没有项目时出现“创建第一个项目”；有项目时显示所属组织名称。

```ts
expect(wrapper.text()).toContain('需要先创建组织')
expect(wrapper.text()).toContain('创建第一个项目')
expect(wrapper.text()).toContain('所属组织')
```

- [ ] **Step 2: 验证旧页面缺少分层空状态**

Run: `npm.cmd test -- src/modules/tenants/ProjectListView.spec.ts`

Expected: FAIL because current page renders one generic empty state。

- [ ] **Step 3: 实现项目上下文界面**

使用 `PageHeader`；将组织选择器放入独立 `.context-bar`；没有组织时提供前往 `/organizations` 的按钮；没有项目时提供打开创建弹窗的按钮；表格增加所属组织列。保持 `organization_id` query 和现有 Store 调用不变。

- [ ] **Step 4: 验证项目页**

Run: `npm.cmd test -- src/modules/tenants/ProjectListView.spec.ts src/stores/tenants.spec.ts`

Expected: all PASS。

---

### Task 7: End-to-End, Visual Inspection, and Full Verification

**Files:**
- Modify if required by verified defects only: files from Tasks 2–6

**Interfaces:**
- Consumes: 完成后的路由、登录页和应用框架。
- Produces: 桌面/移动端流程证据和最终验证记录。

- [ ] **Step 1: 运行前端完整验证**

Run: `npm.cmd test`

Run: `npm.cmd run test:e2e`

Run: `npm.cmd run build`

Run: `npm.cmd audit --audit-level=high`

Expected: all tests PASS；build exit 0；0 high-severity vulnerabilities。

- [ ] **Step 2: 截图并人工检查**

启动本地前后端后，以 Playwright 截取桌面登录页、移动端登录页、组织页和项目页。逐项检查：无水平溢出、导航未出现未来模块、焦点可见、错误详情不抢占主信息、减少动画规则存在。

- [ ] **Step 3: 运行后端完整验证**

Run: `.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.settings.test`

Run: `.\.venv\Scripts\python.exe manage.py check --settings=config.settings.test`

Run: `.\.venv\Scripts\python.exe -m pytest`

Run: `.\.venv\Scripts\ruff.exe check .`

Run: `.\.venv\Scripts\python.exe manage.py shell --settings=config.settings.local -c "from apps.accounts.models import User; u=User.objects.get(email='admin@spider.local'); print(u.email, u.is_active, u.is_superuser)"`

Expected: no migrations；Django check clean；全部测试 PASS；Ruff clean；本地管理员存在且 active/superuser 为 True。

- [ ] **Step 4: 边界检查**

Run: `git status --short` in `D:\web_spider` and directory listing in `D:\web_spider_frontend`。

Expected: 没有 Git commit、branch 或 remote 操作；前后端源码仍在两个独立目录。
