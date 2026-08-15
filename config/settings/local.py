import os

UNSAFE_LOCAL_ONLY_DJANGO_SECRET_KEY = "unsafe-local-only-secret-key"
os.environ.setdefault("DJANGO_SECRET_KEY", UNSAFE_LOCAL_ONLY_DJANGO_SECRET_KEY)

# 必须先设置本地开发密钥，再导入会立即读取该密钥的基础配置。
from .base import *  # noqa: E402, F403
from .base import env, parse_allowed_hosts  # noqa: E402

DEBUG = True

# 仅信任本机 Vite 开发与预览服务，允许前后端分离时提交受 CSRF 保护的请求。
CSRF_TRUSTED_ORIGINS = parse_allowed_hosts(
    env(
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        default="http://127.0.0.1:4173,http://localhost:4173,"
        "http://127.0.0.1:5173,http://localhost:5173",
    )
)

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": env("MYSQL_DATABASE", default="spider_platform"),
        "USER": env("MYSQL_USER", default="spider_app"),
        "PASSWORD": env("MYSQL_PASSWORD", default=""),
        "HOST": env("MYSQL_HOST", default="127.0.0.1"),
        "PORT": env("MYSQL_PORT", default="3306"),
        "OPTIONS": {"charset": env("MYSQL_CHARSET", default="utf8mb4")},
    }
}
