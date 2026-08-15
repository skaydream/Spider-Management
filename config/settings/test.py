import os

TEST_ONLY_DJANGO_SECRET_KEY = "test-only-secret-key-not-for-production"
os.environ["DJANGO_SECRET_KEY"] = TEST_ONLY_DJANGO_SECRET_KEY

# 测试密钥必须在导入基础配置之前注入，避免测试依赖本地环境文件。
from .base import *  # noqa: E402, F403

ALLOWED_HOSTS = ["testserver"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
