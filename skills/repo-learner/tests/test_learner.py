"""使用隔离的小型仓库测试真实构建与错误路径。"""
import copy
import contextlib
import functools
import importlib.util
import json
import io
import runpy
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("learner", ROOT / "scripts" / "learner.py")
learner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(learner)


class LearningPackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / "中文 仓库"
        shutil.copytree(ROOT / "tests" / "fixtures" / "shop", self.repo)
        self.data = learner.read_json(ROOT / "assets" / "example.json")
        self.data["repository"]["snapshot"] = learner.snapshot(self.repo)

    def test_build_complete_offline_package_and_matching_markdown(self):
        self.assertEqual(learner.validate(self.data, self.repo), [])
        output, warnings = learner.build(self.data, self.repo)
        self.assertFalse(warnings)
        self.assertEqual(learner.read_json(output / "status.json")["state"], "complete")
        page = (output / "index.html").read_text(encoding="utf-8")
        guide = (output / "guide.md").read_text(encoding="utf-8")
        embedded = page.split('<script id="data" type="application/json">')[1].split("</script>")[0]
        self.assertEqual(json.loads(embedded), self.data)
        for obj in self.data["topics"]:
            self.assertIn(obj["body"], guide)
        self.assertIn("sequenceDiagram", guide)
        self.assertNotIn("/*__APP__*/", page)
        self.assertFalse(learner.is_stale(learner.changes(self.data["repository"]["snapshot"], learner.snapshot(self.repo))))

    def test_code_change_rejected_and_previous_package_preserved(self):
        first, _ = learner.build(self.data, self.repo)
        (self.repo / "order.py").write_text("# 已修改\n", encoding="utf-8")
        # 使用无行号变化的基础数据，确认拒绝来自快照检查。
        changed = copy.deepcopy(self.data)
        changed["evidence"] = [dict(x, start_line=1, end_line=1) for x in changed["evidence"]]
        for obj in changed["evidence"]:
            obj.pop("excerpt", None)
        with self.assertRaisesRegex(learner.Invalid, "过时"):
            learner.build(changed, self.repo)
        self.assertTrue((first / "index.html").is_file())

    def test_references_duplicate_ids_and_routes_are_validated(self):
        for mutation in (
            lambda d: d["topics"][0]["module_ids"].append("missing"),
            lambda d: d["evidence"][0].update(id=d["modules"][0]["id"]),
            lambda d: d["modules"][0].update(id="home"),
            lambda d: d["flows"][0]["edges"][0].update(to="absent"),
        ):
            with self.subTest(mutation=mutation):
                data = copy.deepcopy(self.data)
                mutation(data)
                with self.assertRaises(learner.Invalid):
                    learner.validate(data, self.repo)

    def test_evidence_paths_lines_and_excerpt_are_checked(self):
        for fields in ({"path": "../outside.txt"}, {"end_line": 999}, {"excerpt": "未出现的内容"}, {"path": ".env"}):
            with self.subTest(fields=fields):
                data = copy.deepcopy(self.data)
                data["evidence"][0].update(fields)
                with self.assertRaises(learner.Invalid):
                    learner.validate(data, self.repo)

    def test_exclusions_and_included_paths(self):
        old = learner.snapshot(self.repo)
        for name in (".repo-learner/output.json", "node_modules/dependency.js", ".env", "secret.pem"):
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("测试内容", encoding="utf-8")
        self.assertFalse(learner.is_stale(learner.changes(old, learner.snapshot(self.repo))))
        included = learner.snapshot(self.repo, ["node_modules/dependency.js"])
        self.assertIn("node_modules/dependency.js", included["files"])
        with self.assertRaises(learner.Invalid):
            learner.snapshot(self.repo, [".env"])

    def test_failure_keeps_previous_complete_run(self):
        first, _ = learner.build(self.data, self.repo)
        with patch.object(learner, "ASSETS", self.repo / "missing"):
            with self.assertRaises(FileNotFoundError):
                learner.build(self.data, self.repo)
        self.assertEqual(learner.read_json(first / "status.json")["state"], "complete")
        failures = list(first.parent.glob("*.pending/status.json"))
        self.assertEqual(len(failures), 1)
        self.assertEqual(learner.read_json(failures[0])["state"], "failed")

    def test_payload_cannot_close_script_tag(self):
        data = copy.deepcopy(self.data)
        data["topics"][0]["body"] = '</script><img src=x onerror="alert(1)">'
        output, _ = learner.build(data, self.repo)
        page = (output / "index.html").read_text(encoding="utf-8")
        self.assertNotIn(data["topics"][0]["body"], page)
        self.assertIn("\\u003c/script>", page)

    def test_missing_layer_is_reported_not_invented(self):
        data = copy.deepcopy(self.data)
        data["designs"] = []
        data["reading_order"].remove("injection")
        warnings = learner.validate(data, self.repo)
        self.assertEqual(len(warnings), 2)

    def test_two_builds_do_not_overwrite(self):
        first, _ = learner.build(self.data, self.repo)
        second, _ = learner.build(self.data, self.repo)
        self.assertNotEqual(first, second)
        self.assertTrue((first / "guide.md").exists())

    def test_http_only_serves_package(self):
        output, _ = learner.build(self.data, self.repo)
        handler = functools.partial(learner.LocalHandler, directory=str(output))
        server = learner.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = "http://127.0.0.1:" + str(server.server_port)
            with urlopen(base + "/index.html") as response:
                self.assertEqual(response.status, 200)
            with self.assertRaises(HTTPError):
                urlopen(base + "/%2e%2e/%2e%2e/order.py")
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_git_untracked_files_and_ignore(self):
        if not shutil.which("git"):
            self.skipTest("未安装 Git")
        subprocess.run(["git", "init", str(self.repo)], check=True, capture_output=True)
        (self.repo / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
        (self.repo / "ignored.txt").write_text("不纳入", encoding="utf-8")
        current = learner.snapshot(self.repo)
        self.assertNotIn("ignored.txt", current["files"])
        self.assertIn("order.py", current["files"])
        self.assertIsNone(current["commit"])

    def test_cli_check_returns_stale_code(self):
        output, _ = learner.build(self.data, self.repo)
        args = [sys.executable, str(ROOT / "scripts" / "learner.py"), "check", str(output), "--repo", str(self.repo)]
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 0)
        (self.repo / "new.txt").write_text("新内容", encoding="utf-8")
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)

    def test_busy_port_uses_an_available_local_port(self):
        output, _ = learner.build(self.data, self.repo)
        ports = []
        class OneShotServer(learner.ThreadingHTTPServer):
            def serve_forever(self):
                ports.append(self.server_address)
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            with patch.object(learner, "ThreadingHTTPServer", OneShotServer), contextlib.redirect_stdout(io.StringIO()):
                learner.serve(output, port)
        self.assertEqual(ports[0][0], "127.0.0.1")
        self.assertNotEqual(ports[0][1], port)

    def test_document_only_repository_and_flow_graph(self):
        data = copy.deepcopy(self.data)
        data["modules"] = [{"id": "docs", "title": "项目说明", "summary": "教学资料", "entrypoints": ["README.md"]}]
        data["topics"] = [{"id": "intro", "title": "阅读方式", "layer": "foundation", "body": "从 README 阅读约定。", "module_ids": ["docs"], "evidence_ids": ["readme-proof"], "status": "confirmed"}]
        data["designs"] = []
        data["relations"] = []
        data["reading_order"] = ["intro"]
        flow = data["flows"][0]
        flow.update(module_ids=["docs"], kind="flow")
        for node in flow["nodes"]:
            node["module_id"] = "docs"
        output, warnings = learner.build(data, self.repo)
        self.assertIn("flowchart TD", (output / "guide.md").read_text(encoding="utf-8"))
        self.assertTrue(warnings)

    def test_deleted_source_is_reported(self):
        before = learner.snapshot(self.repo)
        (self.repo / "order.py").unlink()
        delta = learner.changes(before, learner.snapshot(self.repo))
        self.assertEqual(delta["removed"], ["order.py"])

    def test_example_business_flow_matches_claims(self):
        Inventory = runpy.run_path(str(self.repo / "inventory.py"))["Inventory"]
        create_order = runpy.run_path(str(self.repo / "order.py"))["create_order"]
        inventory = Inventory(5)
        self.assertEqual(create_order(inventory, 2), {"quantity": 2, "state": "reserved"})
        self.assertEqual(inventory.available, 3)
        with self.assertRaises(ValueError):
            create_order(inventory, 4)
        self.assertEqual(inventory.available, 3)


if __name__ == "__main__":
    unittest.main()
