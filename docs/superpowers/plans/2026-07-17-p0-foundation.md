# P0 基础平台 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在两个独立本地 Git 仓库中建立可运行的 Django API 和 Vue/Vite 管理端，并交付认证、组织/项目、RBAC、统一错误、审计与 OpenAPI 契约。

**Architecture:** `D:\web_spider` 是后端仓库，Django 只提供 JSON REST、OpenAPI 和后续 WebSocket 能力；`D:\web_spider_frontend` 是独立 Vue/Vite 仓库，只通过公开 API 契约访问后端。P0 使用 Django Session Cookie + CSRF，生产数据库配置为 MySQL 8.4 LTS，自动化单元测试使用独立 SQLite 测试设置以便当前无 Docker 的 Windows 环境执行。

**Tech Stack:** Python 3.13、Django 5.2 LTS、Django REST Framework、drf-spectacular、pytest；Vue 3、TypeScript、Vite 8、Pinia、Vue Router、Element Plus、Axios、Vitest、Playwright；MySQL 8.4 LTS。

## Global Constraints

- 后端仓库固定为 `D:\web_spider`；不得在其中创建 `frontend/` 或提交任何 Vue 源码。
- 前端仓库固定为 `D:\web_spider_frontend`；必须拥有独立 `.git`、`package.json`、锁文件、测试和 Dockerfile。
- 只在本地写代码和提交；不得创建远程仓库、push 或上传制品。
- Django 不渲染业务 HTML，不调用 npm，不读取前端仓库文件。
- 前端不直连 MySQL、Redis、MinIO 或 Runner；只调用 `/api/v1` 与 `/schema`。
- 业务主键使用 `BigAutoField`；所有时间使用 UTC；跨租户对象访问返回 404。
- P0 不实现脚本上传、任务执行、Cron、结果采集、Excel、Runner、Redis、MinIO 或 Loki。
- 每个任务必须先写失败测试，再写最小实现，并在两个仓库分别提交。
- 当前机器未检测到 Docker；MySQL Compose 配置可以创建，但不能宣称已完成容器验证。

---

## File Map

### 后端仓库 `D:\web_spider`

- `requirements/base.txt`：生产 Python 依赖。
- `requirements/dev.txt`：测试和静态检查依赖。
- `pyproject.toml`：pytest、Ruff 与覆盖率配置。
- `manage.py`：Django CLI 入口。
- `config/settings/base.py`：共享设置。
- `config/settings/local.py`：本地 MySQL 设置。
- `config/settings/test.py`：隔离的 SQLite 测试设置。
- `config/urls.py`：公开路由与 OpenAPI 路由。
- `apps/common/`：request_id、统一错误、健康检查和基础模型。
- `apps/accounts/`：自定义用户和 Session/CSRF API。
- `apps/tenants/`：组织、项目、成员关系、RBAC 与 API。
- `apps/audit/`：追加式审计事件与记录服务。
- `tests/`：跨 app 的 API 和契约测试。
- `infra/compose.yml`：MySQL 8.4 本地依赖定义。
- `artifacts/openapi-v1.json`：后端生成的契约快照，不与前端共享源码。

### 前端仓库 `D:\web_spider_frontend`

- `package.json`：前端脚本和依赖。
- `vite.config.ts`：Vite、测试与 `/api` 代理。
- `src/api/`：Axios、错误模型和 OpenAPI 生成类型。
- `src/stores/auth.ts`：登录态和 CSRF 流程。
- `src/router/index.ts`：公开/受保护路由。
- `src/layouts/AppLayout.vue`：P0 管理端骨架。
- `src/modules/auth/LoginView.vue`：登录页。
- `src/modules/tenants/`：组织/项目选择页。
- `src/shared/`：request_id 错误提示等通用组件。
- `src/**/*.spec.ts`：Vitest 测试。
- `e2e/auth.spec.ts`：Playwright 登录与访问控制。

---

### Task 1: 后端工程骨架与健康检查

**Files:**
- Create: `requirements/base.txt`
- Create: `requirements/dev.txt`
- Create: `pyproject.toml`
- Create: `manage.py`
- Create: `config/__init__.py`
- Create: `config/settings/__init__.py`
- Create: `config/settings/base.py`
- Create: `config/settings/local.py`
- Create: `config/settings/test.py`
- Create: `config/urls.py`
- Create: `config/asgi.py`
- Create: `config/wsgi.py`
- Create: `apps/__init__.py`
- Create: `apps/common/__init__.py`
- Create: `apps/common/apps.py`
- Create: `apps/common/views.py`
- Create: `tests/common/test_health.py`
- Create: `infra/compose.yml`

**Interfaces:**
- Produces: `GET /api/v1/health/live` returning `{"status": "ok"}`.
- Produces: settings modules `config.settings.local` and `config.settings.test`.

- [ ] **Step 1: Write the failing health test**

```python
# tests/common/test_health.py
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_liveness_returns_ok(client):
    response = client.get(reverse("health-live"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Create dependency and tool configuration**

```text
# requirements/base.txt
Django~=5.2.0
djangorestframework~=3.16.0
drf-spectacular~=0.28.0
mysqlclient~=2.2.0
```

```text
# requirements/dev.txt
-r base.txt
pytest~=8.4.0
pytest-django~=4.11.0
pytest-cov~=6.2.0
ruff~=0.12.0
```

```toml
# pyproject.toml
[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "config.settings.test"
python_files = ["test_*.py"]
addopts = "-q --strict-markers"

[tool.ruff]
target-version = "py313"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP"]
```

- [ ] **Step 3: Install backend dependencies**

Run: `python -m venv .venv`

Run: `.\.venv\Scripts\python.exe -m pip install -r requirements/dev.txt`

Expected: installation succeeds and `.\.venv\Scripts\python.exe -m django --version` prints `5.2.x`.

- [ ] **Step 4: Create minimal settings and health endpoint**

```python
# apps/common/views.py
from rest_framework.response import Response
from rest_framework.views import APIView


class LivenessView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response({"status": "ok"})
```

```python
# config/urls.py
from django.contrib import admin
from django.urls import path

from apps.common.views import LivenessView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/live", LivenessView.as_view(), name="health-live"),
]
```

```python
# config/settings/base.py
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "unsafe-local-key")
DEBUG = False
ALLOWED_HOSTS = [item for item in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if item]
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "apps.common",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
AUTH_PASSWORD_VALIDATORS = []
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
REST_FRAMEWORK = {"DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema"}
```

```python
# config/settings/local.py
import os
from .base import *  # noqa: F403

DEBUG = True
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("MYSQL_DATABASE", "spider_platform"),
        "USER": os.environ.get("MYSQL_USER", "spider"),
        "PASSWORD": os.environ.get("MYSQL_PASSWORD", "local-only-password"),
        "HOST": os.environ.get("MYSQL_HOST", "127.0.0.1"),
        "PORT": os.environ.get("MYSQL_PORT", "3306"),
        "OPTIONS": {"charset": "utf8mb4"},
    }
}
```

```python
# config/settings/test.py
from .base import *  # noqa: F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
```

`manage.py`, `config/asgi.py`, and `config/wsgi.py` use the standard Django entrypoints and default to `config.settings.local`. `apps/common/apps.py` defines `CommonConfig(name="apps.common")`.

- [ ] **Step 5: Run the focused test and quality check**

Run: `.\.venv\Scripts\python.exe -m pytest tests/common/test_health.py -v`

Expected: `1 passed`.

Run: `.\.venv\Scripts\python.exe -m ruff check .`

Expected: `All checks passed!`.

- [ ] **Step 6: Add local MySQL 8.4 service definition**

```yaml
# infra/compose.yml
services:
  mysql:
    image: mysql:8.4
    environment:
      MYSQL_DATABASE: spider_platform
      MYSQL_USER: spider
      MYSQL_PASSWORD: local-only-password
      MYSQL_ROOT_PASSWORD: local-root-password
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "-uroot", "-plocal-root-password"]
      interval: 5s
      timeout: 3s
      retries: 20

volumes:
  mysql_data:
```

- [ ] **Step 7: Commit the backend skeleton**

Run: `git add requirements pyproject.toml manage.py config apps tests infra`

Run: `git commit -m "chore: bootstrap Django backend"`

Expected: one local commit; no remote operation.

---

### Task 2: request_id 与统一 API 错误

**Files:**
- Create: `apps/common/middleware.py`
- Create: `apps/common/exceptions.py`
- Create: `tests/common/test_errors.py`
- Modify: `config/settings/base.py`
- Modify: `config/urls.py`

**Interfaces:**
- Produces: response header `X-Request-ID`.
- Produces: error body `{"code": str, "message": str, "details": object, "request_id": str}`.

- [ ] **Step 1: Write failing request ID and error tests**

```python
# tests/common/test_errors.py
def test_response_contains_request_id(client):
    response = client.get("/api/v1/health/live")
    assert response.headers["X-Request-ID"]


def test_unknown_api_route_uses_error_envelope(client):
    response = client.get("/api/v1/not-found")
    assert response.status_code == 404
    assert set(response.json()) == {"code", "message", "details", "request_id"}
    assert response.json()["code"] == "not_found"
```

- [ ] **Step 2: Verify the tests fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/common/test_errors.py -v`

Expected: failures for missing header and non-envelope 404.

- [ ] **Step 3: Implement middleware and DRF exception handler**

```python
# apps/common/middleware.py
from uuid import uuid4


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = request.headers.get("X-Request-ID") or str(uuid4())
        response = self.get_response(request)
        response["X-Request-ID"] = request.request_id
        return response
```

```python
# apps/common/exceptions.py
from rest_framework.exceptions import ErrorDetail
from rest_framework.views import exception_handler as drf_exception_handler


def _plain(value):
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    if isinstance(value, ErrorDetail):
        return str(value)
    return value


def api_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is None:
        return None
    request = context["request"]
    code = "not_found" if response.status_code == 404 else "request_failed"
    response.data = {
        "code": code,
        "message": "请求的资源不存在" if response.status_code == 404 else "请求处理失败",
        "details": _plain(response.data),
        "request_id": request.request_id,
    }
    return response
```

Add `apps.common.middleware.RequestIdMiddleware` after Django security middleware and set `REST_FRAMEWORK["EXCEPTION_HANDLER"]` to `apps.common.exceptions.api_exception_handler`.

```python
# append to apps/common/views.py
from rest_framework.exceptions import NotFound


class ApiNotFoundView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, path):
        raise NotFound()

    post = get
    put = get
    patch = get
    delete = get
```

Append `path("api/v1/<path:path>", ApiNotFoundView.as_view(), name="api-not-found")` as the final URL pattern.

- [ ] **Step 4: Run tests**

Run: `.\.venv\Scripts\python.exe -m pytest tests/common -v`

Expected: all common tests pass.

- [ ] **Step 5: Commit**

Run: `git add apps/common config tests/common`

Run: `git commit -m "feat: add API error envelope"`

---

### Task 3: 自定义用户与 Session/CSRF 认证 API

**Files:**
- Create: `apps/accounts/apps.py`
- Create: `apps/accounts/managers.py`
- Create: `apps/accounts/models.py`
- Create: `apps/accounts/serializers.py`
- Create: `apps/accounts/views.py`
- Create: `apps/accounts/urls.py`
- Create: `apps/accounts/migrations/0001_initial.py`
- Create: `tests/accounts/test_auth_api.py`
- Modify: `config/settings/base.py`
- Modify: `config/urls.py`

**Interfaces:**
- Produces: `User(email: str, display_name: str, is_active: bool)`.
- Produces: `GET /api/v1/auth/csrf`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`.

- [ ] **Step 1: Write failing authentication API tests**

```python
# tests/accounts/test_auth_api.py
import pytest

from apps.accounts.models import User


@pytest.mark.django_db
def test_login_and_me(client):
    User.objects.create_user(email="owner@example.com", password="strong-pass-123")
    login = client.post(
        "/api/v1/auth/login",
        {"email": "owner@example.com", "password": "strong-pass-123"},
        content_type="application/json",
    )
    assert login.status_code == 200
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "owner@example.com"


@pytest.mark.django_db
def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 403
```

- [ ] **Step 2: Verify authentication tests fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/accounts/test_auth_api.py -v`

Expected: collection or import failure because `apps.accounts` does not exist.

- [ ] **Step 3: Implement the custom user model**

```python
# apps/accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UserManager


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    display_name = models.CharField(max_length=100, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()
```

```python
# apps/accounts/managers.py
from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("email is required")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)
```

Set `AUTH_USER_MODEL="accounts.User"` and add `apps.accounts` to `INSTALLED_APPS` before creating migrations.

- [ ] **Step 4: Implement CSRF, login, logout and me views**

```python
# apps/accounts/serializers.py
from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "display_name"]


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False, write_only=True)
```

```python
# apps/accounts/views.py
from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import LoginSerializer, UserSerializer


class CsrfView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response({"csrf_token": get_token(request)})


class LoginView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, **serializer.validated_data)
        if user is None:
            return Response({
                "code": "invalid_credentials",
                "message": "邮箱或密码错误",
                "details": {},
                "request_id": request.request_id,
            }, status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)
```

Map these views under `/api/v1/auth/` in `apps/accounts/urls.py`, then include that URL module from `config/urls.py`.

- [ ] **Step 5: Generate migration and run tests**

Run: `.\.venv\Scripts\python.exe manage.py makemigrations accounts --settings=config.settings.test`

Expected: creates `apps/accounts/migrations/0001_initial.py`.

Run: `.\.venv\Scripts\python.exe -m pytest tests/accounts/test_auth_api.py -v`

Expected: all authentication tests pass.

- [ ] **Step 6: Commit**

Run: `git add apps/accounts config tests/accounts`

Run: `git commit -m "feat: add session authentication API"`

---

### Task 4: 组织、项目和成员模型

**Files:**
- Create: `apps/tenants/apps.py`
- Create: `apps/tenants/models.py`
- Create: `apps/tenants/services.py`
- Create: `apps/tenants/migrations/0001_initial.py`
- Create: `tests/tenants/test_models.py`
- Modify: `config/settings/base.py`

**Interfaces:**
- Produces: `Organization`, `OrganizationMembership`, `Project`, `ProjectMembership`.
- Produces: `create_organization(*, owner: User, name: str, slug: str) -> Organization`.

- [ ] **Step 1: Write failing tenant model tests**

```python
# tests/tenants/test_models.py
import pytest

from apps.accounts.models import User
from apps.tenants.models import OrganizationMembership
from apps.tenants.services import create_organization


@pytest.mark.django_db
def test_create_organization_adds_owner_membership():
    user = User.objects.create_user(email="owner@example.com")
    organization = create_organization(owner=user, name="Acme", slug="acme")
    membership = OrganizationMembership.objects.get(organization=organization, user=user)
    assert membership.role == OrganizationMembership.Role.OWNER


@pytest.mark.django_db
def test_organization_slug_is_unique():
    first = User.objects.create_user(email="first@example.com")
    second = User.objects.create_user(email="second@example.com")
    create_organization(owner=first, name="Acme", slug="acme")
    with pytest.raises(Exception):
        create_organization(owner=second, name="Acme 2", slug="acme")
```

- [ ] **Step 2: Verify tests fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/tenants/test_models.py -v`

Expected: import failure for missing tenant models.

- [ ] **Step 3: Implement tenant models and transactional creation**

```python
# apps/tenants/models.py
from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Organization(TimeStampedModel):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=80, unique=True)


class OrganizationMembership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "所有者"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organization_memberships")
    role = models.CharField(max_length=20, choices=Role.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "user"], name="uniq_org_user")]


class Project(TimeStampedModel):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="projects")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=80)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "slug"], name="uniq_org_project_slug")]


class ProjectMembership(models.Model):
    class Role(models.TextChoices):
        ADMIN = "admin", "管理员"
        DEVELOPER = "developer", "开发者"
        OPERATOR = "operator", "操作员"
        VIEWER = "viewer", "观察者"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="project_memberships")
    role = models.CharField(max_length=20, choices=Role.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["project", "user"], name="uniq_project_user")]
```

```python
# apps/tenants/services.py
from django.db import transaction

from .models import Organization, OrganizationMembership


@transaction.atomic
def create_organization(*, owner, name: str, slug: str) -> Organization:
    organization = Organization.objects.create(name=name, slug=slug)
    OrganizationMembership.objects.create(
        organization=organization,
        user=owner,
        role=OrganizationMembership.Role.OWNER,
    )
    return organization
```

- [ ] **Step 4: Generate migration and run tests**

Run: `.\.venv\Scripts\python.exe manage.py makemigrations tenants --settings=config.settings.test`

Run: `.\.venv\Scripts\python.exe -m pytest tests/tenants/test_models.py -v`

Expected: tenant tests pass.

- [ ] **Step 5: Commit**

Run: `git add apps/tenants config tests/tenants`

Run: `git commit -m "feat: add organization and project models"`

---

### Task 5: 项目 RBAC 与租户 API

**Files:**
- Create: `apps/tenants/permissions.py`
- Create: `apps/tenants/serializers.py`
- Create: `apps/tenants/views.py`
- Create: `apps/tenants/urls.py`
- Create: `tests/tenants/test_api.py`
- Modify: `config/urls.py`

**Interfaces:**
- Produces: `user_can_access_project(user, project) -> bool`.
- Produces: `require_project_role(user, project, allowed_roles) -> None`, raising `Http404` on denial.
- Produces: `/api/v1/organizations` and `/api/v1/projects` list/create endpoints.

- [ ] **Step 1: Write failing isolation and role tests**

```python
# tests/tenants/test_api.py
import pytest

from apps.accounts.models import User
from apps.tenants.models import Project
from apps.tenants.services import create_organization


@pytest.mark.django_db
def test_user_cannot_list_another_organizations_projects(client):
    owner = User.objects.create_user(email="owner@example.com")
    outsider = User.objects.create_user(email="outsider@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    Project.objects.create(organization=organization, name="Private", slug="private")
    client.force_login(outsider)
    response = client.get(f"/api/v1/projects?organization_id={organization.id}")
    assert response.status_code == 200
    assert response.json()["results"] == []


@pytest.mark.django_db
def test_organization_owner_can_create_project(client):
    owner = User.objects.create_user(email="owner@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    client.force_login(owner)
    response = client.post(
        "/api/v1/projects",
        {"organization_id": organization.id, "name": "Crawler", "slug": "crawler"},
        content_type="application/json",
    )
    assert response.status_code == 201
```

- [ ] **Step 2: Verify tests fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/tenants/test_api.py -v`

Expected: 404 because tenant API routes do not exist.

- [ ] **Step 3: Implement membership-scoped querysets and RBAC**

```python
# apps/tenants/permissions.py
from django.db.models import Q
from django.http import Http404

from .models import Project, ProjectMembership


def visible_projects(user):
    if not user.is_authenticated:
        return Project.objects.none()
    return Project.objects.filter(
        Q(organization__memberships__user=user) | Q(memberships__user=user)
    ).distinct()


def require_project_role(user, project, allowed_roles):
    if project.organization.memberships.filter(user=user).exists():
        return
    if not project.memberships.filter(user=user, role__in=allowed_roles).exists():
        raise Http404


def user_can_access_project(user, project):
    return visible_projects(user).filter(pk=project.pk).exists()
```

Create `OrganizationSerializer` and `ProjectSerializer` exposing `id`, `name`, `slug`; the project serializer also exposes read-only `organization_id`.

```python
# apps/tenants/views.py
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Organization, Project
from .permissions import visible_projects
from .serializers import OrganizationSerializer, ProjectSerializer
from .services import create_organization


class OrganizationListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = Organization.objects.filter(memberships__user=request.user).distinct()
        return Response({"results": OrganizationSerializer(items, many=True).data})

    def post(self, request):
        serializer = OrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = create_organization(owner=request.user, **serializer.validated_data)
        return Response(OrganizationSerializer(item).data, status=status.HTTP_201_CREATED)


class ProjectListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = visible_projects(request.user)
        organization_id = request.query_params.get("organization_id")
        if organization_id:
            items = items.filter(organization_id=organization_id)
        return Response({"results": ProjectSerializer(items, many=True).data})

    def post(self, request):
        organization = get_object_or_404(
            Organization.objects.filter(memberships__user=request.user),
            pk=request.data.get("organization_id"),
        )
        serializer = ProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = Project.objects.create(organization=organization, **serializer.validated_data)
        return Response(ProjectSerializer(item).data, status=status.HTTP_201_CREATED)
```

Map both views without trailing slash at `/api/v1/organizations` and `/api/v1/projects`.

- [ ] **Step 4: Run tenant tests**

Run: `.\.venv\Scripts\python.exe -m pytest tests/tenants -v`

Expected: model, isolation and role tests pass.

- [ ] **Step 5: Commit**

Run: `git add apps/tenants config tests/tenants`

Run: `git commit -m "feat: enforce tenant RBAC"`

---

### Task 6: 追加式审计事件

**Files:**
- Create: `apps/audit/apps.py`
- Create: `apps/audit/models.py`
- Create: `apps/audit/services.py`
- Create: `apps/audit/migrations/0001_initial.py`
- Create: `tests/audit/test_services.py`
- Modify: organization/project creation and login views to call audit service.

**Interfaces:**
- Produces: `record_audit(*, actor, action: str, organization=None, project=None, target_type: str, target_id: str, metadata: dict, request_id: str) -> AuditEvent`.

- [ ] **Step 1: Write failing audit test**

```python
# tests/audit/test_services.py
import pytest

from apps.accounts.models import User
from apps.audit.models import AuditEvent
from apps.audit.services import record_audit


@pytest.mark.django_db
def test_record_audit_persists_request_context():
    actor = User.objects.create_user(email="owner@example.com")
    event = record_audit(
        actor=actor,
        action="auth.login",
        target_type="user",
        target_id=str(actor.id),
        metadata={"method": "session"},
        request_id="req-123",
    )
    assert AuditEvent.objects.get(id=event.id).request_id == "req-123"
```

- [ ] **Step 2: Verify test fails**

Run: `.\.venv\Scripts\python.exe -m pytest tests/audit/test_services.py -v`

Expected: import failure for `apps.audit`.

- [ ] **Step 3: Implement append-only audit model and service**

```python
# apps/audit/models.py
from django.conf import settings
from django.db import models


class AuditEvent(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=100)
    organization = models.ForeignKey("tenants.Organization", null=True, blank=True, on_delete=models.SET_NULL)
    project = models.ForeignKey("tenants.Project", null=True, blank=True, on_delete=models.SET_NULL)
    target_type = models.CharField(max_length=80)
    target_id = models.CharField(max_length=80)
    metadata = models.JSONField(default=dict)
    request_id = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
```

```python
# apps/audit/services.py
from .models import AuditEvent


def record_audit(*, actor, action, target_type, target_id, metadata, request_id, organization=None, project=None):
    return AuditEvent.objects.create(
        actor=actor,
        action=action,
        organization=organization,
        project=project,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata,
        request_id=request_id,
    )
```

- [ ] **Step 4: Record successful login and tenant creation**

After successful login call `record_audit(actor=user, action="auth.login", target_type="user", target_id=str(user.id), metadata={"method": "session"}, request_id=request.request_id)`. Organization and project create views call the same service with actions `organization.created` and `project.created`, their tenant foreign keys, and empty metadata. Do not record passwords, session IDs, CSRF tokens or secrets.

- [ ] **Step 5: Run audit and regression tests**

Run: `.\.venv\Scripts\python.exe -m pytest tests/audit tests/accounts tests/tenants -v`

Expected: all tests pass and audit assertions observe one event per successful action.

- [ ] **Step 6: Commit**

Run: `git add apps/audit apps/accounts apps/tenants tests/audit`

Run: `git commit -m "feat: add append-only audit events"`

---

### Task 7: OpenAPI 契约与后端总体验证

**Files:**
- Create: `tests/contracts/test_openapi.py`
- Create: `scripts/export_openapi.py`
- Create: `artifacts/.gitkeep`
- Modify: `config/settings/base.py`
- Modify: `config/urls.py`

**Interfaces:**
- Produces: `GET /schema` OpenAPI JSON.
- Produces: `artifacts/openapi-v1.json` through a deterministic export command.

- [ ] **Step 1: Write failing contract test**

```python
# tests/contracts/test_openapi.py
def test_openapi_contains_p0_routes(client):
    response = client.get("/schema", HTTP_ACCEPT="application/json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/me" in paths
    assert "/api/v1/organizations" in paths
    assert "/api/v1/projects" in paths
```

- [ ] **Step 2: Verify test fails**

Run: `.\.venv\Scripts\python.exe -m pytest tests/contracts/test_openapi.py -v`

Expected: 404 for `/schema`.

- [ ] **Step 3: Add schema configuration and deterministic exporter**

Use `SpectacularAPIView` at `/schema`; set `SPECTACULAR_SETTINGS={"TITLE": "Spider Platform API", "VERSION": "1.0.0"}`.

```python
# scripts/export_openapi.py
import json
import os
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.test")

import django  # noqa: E402

django.setup()

from drf_spectacular.generators import SchemaGenerator  # noqa: E402

schema = SchemaGenerator().get_schema(request=None, public=True)
target = Path(__file__).resolve().parents[1] / "artifacts" / "openapi-v1.json"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
print(target)
```

- [ ] **Step 4: Run full backend verification**

Run: `.\.venv\Scripts\python.exe -m pytest --cov=apps --cov-report=term-missing`

Expected: all tests pass; P0 app coverage is at least 85%.

Run: `.\.venv\Scripts\python.exe -m ruff check .`

Expected: `All checks passed!`.

Run: `.\.venv\Scripts\python.exe scripts/export_openapi.py`

Expected: `artifacts/openapi-v1.json` exists and contains the four required route groups.

- [ ] **Step 5: Commit**

Run: `git add config scripts artifacts tests/contracts`

Run: `git commit -m "feat: publish P0 OpenAPI contract"`

---

### Task 8: 创建独立 Vue/Vite 前端仓库

**Files:**
- Create in `D:\web_spider_frontend`: `.gitignore`, `.editorconfig`, `package.json`, `package-lock.json`, `tsconfig.json`, `tsconfig.app.json`, `vite.config.ts`, `index.html`, `src/main.ts`, `src/App.vue`, `src/styles.css`, `src/App.spec.ts`, `Dockerfile`, `nginx.conf`.

**Interfaces:**
- Consumes: Node.js 24 installed locally.
- Produces: independent frontend repository with `npm run dev`, `npm run test`, and `npm run build`.

- [ ] **Step 1: Create and initialize the separate local repository**

Run from `D:\`: `New-Item -ItemType Directory -Force D:\web_spider_frontend`

Run from `D:\web_spider_frontend`: `git init -b main`

Expected: `D:\web_spider_frontend\.git` exists and `git status` shows no backend files.

- [ ] **Step 2: Create package manifest**

```json
{
  "name": "web-spider-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "engines": {"node": ">=22.12"},
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc -b && vite build",
    "test": "vitest run",
    "test:watch": "vitest",
    "api:types": "openapi-typescript http://127.0.0.1:8000/schema -o src/api/schema.d.ts"
  },
  "dependencies": {
    "axios": "^1.13.0",
    "element-plus": "^2.11.0",
    "pinia": "^3.0.0",
    "vue": "^3.5.0",
    "vue-router": "^4.6.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^6.0.0",
    "@vue/test-utils": "^2.4.0",
    "jsdom": "^27.0.0",
    "openapi-typescript": "^7.10.0",
    "typescript": "^5.9.0",
    "vite": "^8.1.0",
    "vitest": "^4.0.0",
    "vue-tsc": "^3.1.0"
  }
}
```

- [ ] **Step 3: Write the failing application shell test**

```typescript
// src/App.spec.ts
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import App from './App.vue'

describe('App', () => {
  it('renders the platform name', () => {
    expect(mount(App).text()).toContain('SpiderOps')
  })
})
```

- [ ] **Step 4: Install dependencies and verify the test fails**

Run: `npm.cmd install`

Run: `npm.cmd run test`

Expected: failure because `src/App.vue` does not exist.

- [ ] **Step 5: Create minimal Vue application and Vite config**

```vue
<!-- src/App.vue -->
<template>
  <main class="app-shell">
    <h1>SpiderOps</h1>
    <RouterView />
  </main>
</template>
```

```typescript
// src/main.ts
import { createPinia } from 'pinia'
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import './styles.css'
import App from './App.vue'

createApp(App).use(createPinia()).use(ElementPlus).mount('#app')
```

`vite.config.ts` must enable Vue, jsdom tests, and proxy `/api` plus `/schema` to `http://127.0.0.1:8000`. Task 9 adds Vue Router after protected routes exist.

- [ ] **Step 6: Verify frontend tests and build**

Run: `npm.cmd run test`

Expected: application shell test passes.

Run: `npm.cmd run build`

Expected: `dist/index.html` exists with no TypeScript errors.

- [ ] **Step 7: Add independent production image**

The Dockerfile must use a Node build stage and an Nginx runtime stage. `nginx.conf` must serve the SPA with `try_files $uri $uri/ /index.html`; it must not bundle or copy backend source.

- [ ] **Step 8: Commit only in the frontend repository**

Run: `git add .`

Run: `git commit -m "chore: bootstrap Vue frontend"`

Expected: commit exists only in `D:\web_spider_frontend`; backend `git status` is unchanged.

---

### Task 9: 前端 API、认证 Store 与路由保护

**Files:**
- Create: `D:\web_spider_frontend\src\api\client.ts`
- Create: `D:\web_spider_frontend\src\api\errors.ts`
- Generate: `D:\web_spider_frontend\src\api\schema.d.ts`
- Create: `D:\web_spider_frontend\src\stores\auth.ts`
- Create: `D:\web_spider_frontend\src\router\index.ts`
- Create: `D:\web_spider_frontend\src\modules\auth\LoginView.vue`
- Create: `D:\web_spider_frontend\src\layouts\AppLayout.vue`
- Create: `D:\web_spider_frontend\src\stores\auth.spec.ts`

**Interfaces:**
- Consumes: backend `/api/v1/auth/csrf`, `/login`, `/logout`, `/me` and common error envelope.
- Produces: `useAuthStore()` with `bootstrap()`, `login(email, password)`, `logout()`.

- [ ] **Step 1: Generate API types from the running backend**

Run in backend: `.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --settings=config.settings.test`

Run in frontend: `npm.cmd run api:types`

Expected: `src/api/schema.d.ts` contains `/api/v1/auth/login` and `/api/v1/projects`.

- [ ] **Step 2: Write failing auth store test**

```typescript
// src/stores/auth.spec.ts
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import api from '../api/client'
import { useAuthStore } from './auth'

vi.mock('../api/client')

describe('auth store', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('loads the current user', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { id: 1, email: 'owner@example.com' } })
    const store = useAuthStore()
    await store.bootstrap()
    expect(store.user?.email).toBe('owner@example.com')
  })
})
```

- [ ] **Step 3: Verify the store test fails**

Run: `npm.cmd run test -- src/stores/auth.spec.ts`

Expected: module resolution failure for missing store or client.

- [ ] **Step 4: Implement Axios and auth store**

```typescript
// src/api/client.ts
import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '',
  withCredentials: true,
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
})

export default api
```

```typescript
// src/stores/auth.ts
import axios from 'axios'
import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

type User = { id: number; email: string; display_name?: string }

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const initialized = ref(false)

  async function bootstrap() {
    if (initialized.value) return
    try {
      user.value = (await api.get<User>('/api/v1/auth/me')).data
    } catch (error) {
      if (!axios.isAxiosError(error) || error.response?.status !== 403) throw error
      user.value = null
    } finally {
      initialized.value = true
    }
  }

  async function login(email: string, password: string) {
    await api.get('/api/v1/auth/csrf')
    user.value = (await api.post<User>('/api/v1/auth/login', { email, password })).data
  }

  async function logout() {
    await api.post('/api/v1/auth/logout')
    user.value = null
  }

  return { user, initialized, bootstrap, login, logout }
})
```

`LoginView.vue` uses Element Plus form controls, disables duplicate submission, and displays the backend message plus request_id with text interpolation only.

- [ ] **Step 5: Implement router protection**

Routes: `/login` public; `/` uses `AppLayout` and requires auth; `/organizations` and `/projects` are protected routes whose components are added in Task 10. A global guard calls `auth.bootstrap()` once and redirects anonymous users to `/login?redirect=<encoded path>`. Modify `App.vue` to contain only `<RouterView />`, and modify `main.ts` to install the exported router.

- [ ] **Step 6: Run frontend tests and build**

Run: `npm.cmd run test`

Expected: all frontend unit tests pass.

Run: `npm.cmd run build`

Expected: TypeScript and Vite build pass.

- [ ] **Step 7: Commit in frontend repository**

Run: `git add src package.json package-lock.json`

Run: `git commit -m "feat: add session authentication UI"`

---

### Task 10: 组织/项目前端与跨仓库 P0 验收

**Files:**
- Create: `D:\web_spider_frontend\src\stores\tenants.ts`
- Create: `D:\web_spider_frontend\src\modules\tenants\OrganizationListView.vue`
- Create: `D:\web_spider_frontend\src\modules\tenants\ProjectListView.vue`
- Create: `D:\web_spider_frontend\src\stores\tenants.spec.ts`
- Create: `D:\web_spider_frontend\e2e\auth.spec.ts`
- Create: `D:\web_spider_frontend\playwright.config.ts`
- Modify: `D:\web_spider_frontend\src\router\index.ts`
- Create: `D:\web_spider\docs\p0-local-development.md`

**Interfaces:**
- Consumes: backend organization/project list/create endpoints and generated OpenAPI types.
- Produces: authenticated organization and project selection flow.

- [ ] **Step 1: Write failing tenant store test**

```typescript
// src/stores/tenants.spec.ts
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import api from '../api/client'
import { useTenantStore } from './tenants'

vi.mock('../api/client')

describe('tenant store', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('loads organizations visible to the user', async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { results: [{ id: 1, name: 'Acme', slug: 'acme' }] } })
    const store = useTenantStore()
    await store.loadOrganizations()
    expect(store.organizations).toHaveLength(1)
  })
})
```

- [ ] **Step 2: Verify the test fails**

Run: `npm.cmd run test -- src/stores/tenants.spec.ts`

Expected: module resolution failure for missing tenant store.

- [ ] **Step 3: Implement tenant store and pages**

```typescript
// src/stores/tenants.ts
import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

type Organization = { id: number; name: string; slug: string }
type Project = { id: number; organization_id: number; name: string; slug: string }

export const useTenantStore = defineStore('tenants', () => {
  const organizations = ref<Organization[]>([])
  const projects = ref<Project[]>([])
  const selectedOrganizationId = ref<number | null>(null)

  async function loadOrganizations() {
    organizations.value = (await api.get<{ results: Organization[] }>('/api/v1/organizations')).data.results
  }

  async function createOrganization(input: Pick<Organization, 'name' | 'slug'>) {
    const item = (await api.post<Organization>('/api/v1/organizations', input)).data
    organizations.value.push(item)
    return item
  }

  async function loadProjects(organizationId: number) {
    selectedOrganizationId.value = organizationId
    projects.value = (await api.get<{ results: Project[] }>('/api/v1/projects', {
      params: { organization_id: organizationId },
    })).data.results
  }

  async function createProject(input: Omit<Project, 'id'>) {
    const item = (await api.post<Project>('/api/v1/projects', input)).data
    projects.value.push(item)
    return item
  }

  return {
    organizations,
    projects,
    selectedOrganizationId,
    loadOrganizations,
    createOrganization,
    loadProjects,
    createProject,
  }
})
```

`OrganizationListView.vue` and `ProjectListView.vue` call the store and show loading, empty, error and success states. They send IDs only as API inputs and rely on the backend to authorize every operation.

- [ ] **Step 4: Add browser-level authentication test**

```typescript
// e2e/auth.spec.ts
import { expect, test } from '@playwright/test'

test('anonymous user is redirected to login', async ({ page }) => {
  await page.goto('/projects')
  await expect(page).toHaveURL(/\/login\?redirect=/)
  await expect(page.getByRole('heading', { name: '登录' })).toBeVisible()
})
```

- [ ] **Step 5: Run independent repository verification**

Backend run: `.\.venv\Scripts\python.exe -m pytest --cov=apps --cov-fail-under=85`

Backend expected: all tests pass and coverage is at least 85%.

Backend run: `.\.venv\Scripts\python.exe -m ruff check .`

Frontend run: `npm.cmd run test`

Frontend run: `npm.cmd run build`

Expected: every command exits 0.

- [ ] **Step 6: Verify repository isolation**

Run in backend: `git status --short`

Expected: no `frontend/`, `package.json`, `node_modules` or Vue source appears.

Run in frontend: `git status --short`

Expected: no `manage.py`, Python virtual environment, Django app or backend secret appears.

- [ ] **Step 7: Document local startup**

`docs/p0-local-development.md` must list exact backend venv, migration, server, frontend install/dev, OpenAPI generation and test commands. It must state that Docker/MySQL integration verification remains pending until Docker is installed, while unit tests use `config.settings.test`.

- [ ] **Step 8: Commit final P0 changes in each repository**

Backend run: `git add docs/p0-local-development.md && git commit -m "docs: add P0 local workflow"`

Frontend run: `git add src e2e playwright.config.ts && git commit -m "feat: add tenant selection UI"`

Expected: both repositories are locally committed and neither has a remote configured by Codex.

---

## P0 Completion Gate

P0 is complete only when:

- Backend authentication, tenant isolation, RBAC, audit, error envelope and OpenAPI tests pass.
- Frontend authentication, route protection, tenant Store tests and production build pass.
- Backend OpenAPI generates frontend TypeScript types without hand-copying Python models.
- `D:\web_spider` contains no frontend source and `D:\web_spider_frontend` contains no backend source.
- No remote repository, push, cloud deployment or external upload has been performed.
- The missing Docker/MySQL runtime verification is reported explicitly rather than represented as passing.
