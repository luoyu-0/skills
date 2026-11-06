"""在临时目录生成完整样例，供浏览器检查；输出位置可手动回收。"""
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import learner

repository = Path(tempfile.mkdtemp(prefix="repo-learner-preview-"))
shutil.copytree(ROOT / "tests" / "fixtures" / "shop", repository, dirs_exist_ok=True)
data = learner.read_json(ROOT / "assets" / "example.json")
data["repository"]["snapshot"] = learner.snapshot(repository)
output, warnings = learner.build(data, repository)
print(json.dumps({"directory": str(output), "repository": str(repository), "warnings": warnings}))
