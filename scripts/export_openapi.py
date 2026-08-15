import json
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.test")

# 先完成项目路径和设置模块初始化，再导入 Django 及依赖应用注册表的组件。
import django  # noqa: E402

django.setup()

from drf_spectacular.generators import SchemaGenerator  # noqa: E402

schema = SchemaGenerator().get_schema(request=None, public=True)
target = ROOT_DIR / "artifacts" / "openapi-v1.json"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(
    json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
)
print(target)
