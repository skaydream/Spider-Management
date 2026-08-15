# P0 本地开发

## 后端

```powershell
cd D:\web_spider
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements\dev.txt
.\.venv\Scripts\python.exe manage.py migrate --settings=config.settings.test
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --settings=config.settings.test
```

测试与契约：

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=apps --cov-fail-under=85
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe scripts\export_openapi.py
```

`config.settings.test` 使用 SQLite，只用于自动化测试和无 Docker 时的本地界面联调。实际运行必须使用 `config.settings.local` 连接 MySQL。

## MySQL

安装 Docker 后运行：

```powershell
docker compose -f infra\compose.yml up -d mysql
.\.venv\Scripts\python.exe manage.py migrate --settings=config.settings.local
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --settings=config.settings.local
```

当前机器未检测到 Docker，因此 MySQL 容器启动、迁移和恢复验证尚未执行，不能视为已经通过。

## 前端

```powershell
cd D:\web_spider_frontend
npm.cmd install
npm.cmd run dev
```

前端开发服务器默认将 `/api` 与 `/schema` 代理到 `http://127.0.0.1:8000`。

测试、构建与类型生成：

```powershell
npm.cmd run test
npm.cmd run test:e2e
npm.cmd run build
npm.cmd run api:types
```

后端无法常驻时，也可以从已导出的本地契约生成类型：

```powershell
npm.cmd exec openapi-typescript -- D:\web_spider\artifacts\openapi-v1.json -o src\api\schema.d.ts
```

## 仓库边界

- `D:\web_spider` 只包含 Django 后端、测试、基础设施和文档。
- `D:\web_spider_frontend` 只包含 Vue/Vite 前端、测试和静态 Nginx 镜像。
- 当前没有执行 remote、push 或远程上传。
