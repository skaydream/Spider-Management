# 爬虫任务执行本地运行说明

本阶段使用 Celery 执行脚本，Redis 作为消息队列，MySQL 保存运行记录、进度和日志。

## 1. 启动 Redis

推荐安装 Docker Desktop 后运行。当前 Redis 容器密码为 `111111`：

```powershell
cd D:\web_spider
docker compose -f infra\compose.yml up -d redis
```

如果你后续也希望用 compose 管理 MySQL，可以一起启动：

```powershell
cd D:\web_spider
docker compose -f infra\compose.yml up -d mysql redis
```

## 2. 启动 Django

确认 `D:\web_spider\.env` 中包含：

```env
CELERY_BROKER_URL=redis://:111111@127.0.0.1:6379/0
CELERY_RESULT_BACKEND=redis://:111111@127.0.0.1:6379/1
```

```powershell
cd D:\web_spider
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --settings=config.settings.local --noreload
```

## 3. 启动 Celery Worker

Windows 本地建议先用 solo 池，避免 prefork 在 Windows 下的兼容问题。

```powershell
cd D:\web_spider
.\.venv\Scripts\celery.exe -A config worker -l info -P solo
```

## 4. 启动前端

```powershell
cd D:\web_spider_frontend
npm.cmd exec vite -- preview --host 127.0.0.1 --port 4173
```

## 5. 脚本进度格式

爬虫脚本可以通过标准输出上报进度：

```python
print("SPIDER_PROGRESS:10")
print("SPIDER_PROGRESS:50")
print("SPIDER_PROGRESS:100")
```

其它输出会作为普通日志保存；标准错误输出会作为错误日志保存。
