"""仓库学习包：校验、快照、构建和本地预览（仅标准库，Python 3.9+）。"""
import argparse
import functools
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import threading
import uuid
import webbrowser
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

LAYERS = {"foundation": "基础知识", "modules": "业务与模块", "flows": "流程与协作", "design": "架构与设计"}
STATUSES = {"confirmed": "已确认", "inferred": "推断", "unverified": "待确认"}
EXCLUDED = {".git", ".repo-learner", "node_modules", ".venv", "venv", "__pycache__", ".cache", "dist", "build", "target", ".next", ".idea", ".pytest_cache"}
ASSETS = Path(__file__).resolve().parents[1] / "assets"


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise Invalid(result.stderr.decode("utf-8", errors="replace").strip())
    output = result.stdout.decode("utf-8", errors="strict")
    return output if "-z" in args else output.rstrip("\r\n")


def safe_file(repo, name):
    require(isinstance(name, str) and name and "\\" not in name, "路径须使用非空的仓库相对 POSIX 路径")
    p = PurePosixPath(name)
    require(not p.is_absolute() and ".." not in p.parts and ":" not in name, "路径越界：" + name)
    target = (repo / name).resolve()
    require(repo == target or repo in target.parents, "路径越界：" + name)
    require(target.is_file(), "文件不存在：" + name)
    return target


def sensitive(name):
    p = PurePosixPath(name)
    return (p.name.startswith(".env") and p.name not in {".env.example", ".env.sample"}) or p.suffix.lower() in {".pem", ".key", ".p12", ".pfx"} or p.name in {"id_rsa", "id_ed25519", "credentials.json"}


def excluded(name):
    return bool(set(PurePosixPath(name).parts) & EXCLUDED) or sensitive(name)


def snapshot(repo, includes=()):
    repo = Path(repo).resolve()
    require(repo.is_dir(), "仓库目录不存在")
    try:
        git(repo, "rev-parse", "--git-dir")
        is_git = True
    except (Invalid, FileNotFoundError):
        is_git = False
    if is_git:
        names = git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    else:
        names = []
        for parent, dirs, files in os.walk(repo, followlinks=False):
            dirs[:] = [d for d in dirs if d not in EXCLUDED and not (Path(parent) / d).is_symlink()]
            names.extend((Path(parent) / name).relative_to(repo).as_posix() for name in files)
    names = {name for name in names if name and not excluded(name)}
    for name in includes:
        require(not sensitive(name) and ".git" not in PurePosixPath(name).parts and ".repo-learner" not in PurePosixPath(name).parts, "不能补充敏感或内部文件")
        safe_file(repo, name)
        names.add(name)
    hashes = {}
    for name in sorted(names):
        path = repo / name
        if path.is_symlink() or not path.is_file():
            continue
        safe_file(repo, name)
        with path.open("rb") as stream:
            digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        hashes[name] = digest.hexdigest()
    commit = None
    branch = None
    dirty = ""
    if is_git:
        try:
            commit = git(repo, "rev-parse", "--verify", "HEAD")
        except Invalid:
            pass
        branch = git(repo, "branch", "--show-current") or "detached"
        dirty = git(repo, "-c", "core.quotepath=false", "status", "--short", "--untracked-files=all", "--", ".", ":(exclude).repo-learner")
    return {"captured_at": datetime.now(timezone.utc).isoformat(), "commit": commit, "branch": branch,
            "worktree": dirty, "files": hashes, "includes": list(includes)}


def changes(old, new):
    before, after = old["files"], new["files"]
    return {"revision_changed": old.get("commit") != new.get("commit"),
            "added": sorted(set(after) - set(before)), "removed": sorted(set(before) - set(after)),
            "modified": sorted(p for p in before.keys() & after.keys() if before[p] != after[p])}


def is_stale(delta):
    return any(delta.values())


def validate(data, repo=None):
    require(isinstance(data, dict) and data.get("schema_version") == 1, "schema_version 必须为 1")
    def text(obj, key, where):
        require(isinstance(obj.get(key), str) and obj[key].strip(), where + "." + key + " 须为非空文本")
    def strings(obj, key, where):
        require(isinstance(obj.get(key), list) and all(isinstance(x, str) and x.strip() for x in obj[key]), where + "." + key + " 须为文本数组")
    require(isinstance(data.get("repository"), dict), "缺少 repository")
    for key in ("name", "summary"):
        text(data["repository"], key, "repository")
    snap = data["repository"].get("snapshot")
    require(isinstance(snap, dict) and isinstance(snap.get("files"), dict), "缺少 repository.snapshot，请先执行 snapshot")
    require(all(isinstance(k, str) and isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) for k, v in snap["files"].items()), "snapshot.files 格式无效")
    strings(snap, "includes", "snapshot")
    text(snap, "captured_at", "snapshot")
    require(isinstance(data.get("coverage"), dict), "缺少 coverage")
    for key in ("included", "excluded"):
        strings(data["coverage"], key, "coverage")
    strings(data, "questions", "root")
    strings(data, "reading_order", "root")
    ids = {}
    groups = ("modules", "topics", "flows", "designs", "evidence")
    for group in groups:
        require(isinstance(data.get(group), list), group + " 须为数组")
        for obj in data[group]:
            require(isinstance(obj, dict), group + " 中须为对象")
            name = obj.get("id")
            require(isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9-]*", name), group + ".id 格式无效")
            require(name not in ids, "重复 ID：" + name)
            require(name not in {"home", "coverage", "main"} and not name.startswith("layer-"), "ID 与页面路由冲突：" + name)
            ids[name] = group
    require(data["modules"], "至少需要一个主要模块")
    def refs(obj, key, group, where):
        strings(obj, key, where)
        for name in obj[key]:
            require(name in ids and (group is None or ids[name] == group), where + "." + key + " 悬空或类型错误：" + name)
    def status(obj, where):
        require(obj.get("status") in STATUSES, where + ".status 无效")
    for obj in data["evidence"]:
        where = obj["id"]
        text(obj, "path", where)
        require(not sensitive(obj["path"]), where + " 不得引用凭证文件")
        status(obj, where)
        has_lines = "start_line" in obj
        require(has_lines or bool(obj.get("symbol")), where + " 需要行号或符号")
        if has_lines:
            start, end = obj["start_line"], obj.get("end_line", obj["start_line"])
            require(type(start) is int and type(end) is int and 0 < start <= end, where + " 行号范围无效")
        for key in ("symbol", "excerpt"):
            if key in obj:
                text(obj, key, where)
        if repo:
            path = safe_file(Path(repo).resolve(), obj["path"])
            require(obj["path"] in snap["files"], where + " 不在快照中，请显式纳入后重新分析")
            source = path.read_text(encoding="utf-8-sig")
            if has_lines:
                require(end <= len(source.splitlines()), where + " 行号超出文件")
            if obj.get("excerpt"):
                selected = "\n".join(source.splitlines()[start - 1:end]) if has_lines else source
                require(obj["excerpt"] in selected, where + " 摘录与指定源代码范围不一致")
    for obj in data["modules"]:
        text(obj, "title", obj["id"])
        text(obj, "summary", obj["id"])
        strings(obj, "entrypoints", obj["id"])
        if repo:
            for entry in obj["entrypoints"]:
                safe_file(Path(repo).resolve(), entry)
    for group in ("topics", "flows", "designs"):
        for obj in data[group]:
            where = obj["id"]
            text(obj, "title", where)
            status(obj, where)
            refs(obj, "module_ids", "modules", where)
            refs(obj, "evidence_ids", "evidence", where)
            require(obj["evidence_ids"] or obj["status"] == "unverified", where + " 的已确认/推断结论需要证据")
            if group == "topics":
                require(obj.get("layer") in LAYERS, where + ".layer 无效")
                text(obj, "body", where)
                if "convention" in obj:
                    require(obj["convention"] in {"documented", "enforced", "observed"}, where + ".convention 无效")
            elif group == "designs":
                for key in ("problem", "implementation", "idea", "benefits", "costs", "boundaries"):
                    text(obj, key, where)
                strings(obj, "learning", where)
    def edge_list(edges, nodes, where):
        require(isinstance(edges, list), where + " 须为数组")
        for edge in edges:
            require(isinstance(edge, dict), where + " 边须为对象")
            require(edge.get("from") in nodes and edge.get("to") in nodes, where + " 边引用不存在的节点")
            text(edge, "label", where)
            status(edge, where)
            refs(edge, "evidence_ids", "evidence", where)
            require(edge["evidence_ids"] or edge["status"] == "unverified", where + " 关系缺少证据")
    edge_list(data.get("relations"), {m["id"] for m in data["modules"]}, "relations")
    for obj in data["flows"]:
        text(obj, "summary", obj["id"])
        require(obj.get("kind") in {"flow", "sequence"}, obj["id"] + ".kind 须为 flow 或 sequence")
        require(isinstance(obj.get("nodes"), list) and obj["nodes"], obj["id"] + " 缺少节点")
        local = set()
        for node in obj["nodes"]:
            require(isinstance(node, dict), "节点须为对象")
            name = node.get("id")
            require(isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9-]*", name) and name not in local, "节点 ID 无效或重复")
            local.add(name)
            text(node, "label", obj["id"])
            if "module_id" in node:
                require(ids.get(node["module_id"]) == "modules", "节点模块引用无效")
        edge_list(obj.get("edges"), local, obj["id"] + ".edges")
    refs(data, "reading_order", None, "root")
    warnings = []
    for module in data["modules"]:
        for layer in LAYERS:
            found = any(module["id"] in x["module_ids"] and x["layer"] == layer for x in data["topics"])
            found |= layer == "flows" and any(module["id"] in x["module_ids"] for x in data["flows"])
            found |= layer == "design" and any(module["id"] in x["module_ids"] for x in data["designs"])
            if not found:
                warnings.append(module["title"] + " 未覆盖：" + LAYERS[layer])
    return warnings


def markdown(data):
    lines = ["# " + data["repository"]["name"], "", data["repository"]["summary"], "",
             "分析时间：" + data["repository"]["snapshot"]["captured_at"],
             "commit：" + str(data["repository"]["snapshot"].get("commit") or "无提交"), "",
             "## 覆盖范围", "", "已分析：" + "；".join(data["coverage"]["included"]),
             "未覆盖/排除：" + "；".join(data["coverage"]["excluded"]), ""]
    index = {x["id"]: x for g in ("modules", "topics", "flows", "designs", "evidence") for x in data[g]}
    lines += ["## 阅读路线", ""] + [str(i + 1) + ". [" + index[x].get("title", x) + "](#" + x + ")" for i, x in enumerate(data["reading_order"])]
    def anchor(obj):
        return ['<a id="' + obj["id"] + '"></a>', "", "### " + obj.get("title", obj["id"]), ""]
    def evidence(obj):
        return ["依据：" + "、".join("[" + x + "](#" + x + ")" for x in obj.get("evidence_ids", [])), ""]
    def mermaid(nodes, edges, sequence=False):
        def label(value):
            return "".join(c if c.isalnum() or c in " _-" else "#" + str(ord(c)) + ";" for c in value)
        aliases = {n["id"]: "n" + str(i) for i, n in enumerate(nodes)}
        result = [chr(96) * 3 + "mermaid", "sequenceDiagram" if sequence else "flowchart TD"]
        for node in nodes:
            key, name = aliases[node["id"]], label(node["label"])
            result.append("    participant " + key + " as " + name if sequence else '    ' + key + '["' + name + '"]')
        for edge in edges:
            a, b = aliases[edge["from"]], aliases[edge["to"]]
            name = label(edge["label"] + "（" + STATUSES[edge["status"]] + "）")
            if sequence:
                result.append("    " + a + ("->>" if edge["status"] == "confirmed" else "-->>") + b + ": " + name)
            else:
                result.append("    " + a + (' -->|"' if edge["status"] == "confirmed" else ' -.->|"') + name + '"| ' + b)
        return result + [chr(96) * 3, ""]
    lines += ["", "## 模块地图", ""]
    lines += mermaid([{"id": m["id"], "label": m["title"]} for m in data["modules"]], data["relations"])
    for module in data["modules"]:
        lines += anchor(module) + [module["summary"], "", "入口：" + "、".join(module["entrypoints"]), ""]
        for layer, title in LAYERS.items():
            linked = [x for x in data["topics"] if x["layer"] == layer and module["id"] in x["module_ids"]]
            if layer in {"flows", "design"}:
                linked += [x for x in data["flows" if layer == "flows" else "designs"] if module["id"] in x["module_ids"]]
            lines += ["- " + title + "：" + ("、".join("[" + x["title"] + "](#" + x["id"] + ")" for x in linked) or "未覆盖")]
    for layer, title in LAYERS.items():
        lines += ["", "## " + title, ""]
        for obj in data["topics"]:
            if obj["layer"] == layer:
                lines += anchor(obj) + [STATUSES[obj["status"]], "", obj["body"], ""]
                if obj.get("convention"):
                    lines += ["规范依据：" + {"documented": "文档明确", "enforced": "工具落实", "observed": "观察惯例"}[obj["convention"]], ""]
                lines += evidence(obj)
    for obj in data["flows"]:
        lines += anchor(obj) + [STATUSES[obj["status"]], obj["summary"], ""]
        lines += mermaid(obj["nodes"], obj["edges"], obj["kind"] == "sequence")
        lines += [f'- {e["from"]} → {e["to"]}：{e["label"]}（{STATUSES[e["status"]]}）' for e in obj["edges"]]
        for edge in obj["edges"]:
            lines += evidence(edge)
        lines += evidence(obj)
    fields = {"problem": "问题与背景", "implementation": "实现与证据", "idea": "设计思想", "benefits": "收益", "costs": "代价", "boundaries": "适用边界"}
    for obj in data["designs"]:
        lines += anchor(obj) + [STATUSES[obj["status"]], ""]
        for key, title in fields.items():
            lines += ["#### " + title, "", obj[key], ""]
        lines += ["#### 学习路径", ""] + ["- " + x for x in obj["learning"]] + evidence(obj)
    lines += ["## 代码证据", ""]
    for obj in data["evidence"]:
        lines += anchor(obj) + [obj["path"] + (":" + str(obj["start_line"]) if "start_line" in obj else " · " + obj["symbol"]), STATUSES[obj["status"]], ""]
        if obj.get("excerpt"):
            fence = chr(96) * max(3, max((len(x) for x in re.findall(chr(96) + "+", obj["excerpt"])), default=0) + 1)
            lines += [fence + "text", obj["excerpt"], fence, ""]
    lines += ["## 模块关系依据", ""]
    for edge in data["relations"]:
        lines += [edge["from"] + " → " + edge["to"] + "：" + edge["label"] + "（" + STATUSES[edge["status"]] + "）"] + evidence(edge)
    lines += ["## 待确认问题", ""] + ["- " + x for x in data["questions"]]
    lines += ["", "## 工作区状态", "", chr(96) * 3 + "text", data["repository"]["snapshot"].get("worktree", ""), chr(96) * 3]
    return "\n".join(lines) + "\n"


def build(data, repo):
    repo = Path(repo).resolve()
    warnings = validate(data, repo)
    current = snapshot(repo, data["repository"]["snapshot"]["includes"])
    delta = changes(data["repository"]["snapshot"], current)
    require(not is_stale(delta), "分析已过时，请重新核实后更新快照：" + json.dumps(delta, ensure_ascii=False))
    runs = repo / ".repo-learner" / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8]
    pending = runs / ("." + name + ".pending")
    pending.mkdir()
    write_json(pending / "status.json", {"state": "building"})
    try:
        write_json(pending / "analysis.json", data)
        (pending / "guide.md").write_text(markdown(data), encoding="utf-8")
        payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace("&", "\\u0026")
        page = (ASSETS / "page.html").read_text(encoding="utf-8")
        page = page.replace("/*__STYLE__*/", (ASSETS / "style.css").read_text(encoding="utf-8"))
        page = page.replace("/*__APP__*/", (ASSETS / "app.js").read_text(encoding="utf-8"))
        page = page.replace("__DATA__", payload)
        (pending / "index.html").write_text(page, encoding="utf-8")
        write_json(pending / "status.json", {"state": "complete", "warnings": warnings})
        final = runs / name
        pending.rename(final)
        return final, warnings
    except Exception as error:
        write_json(pending / "status.json", {"state": "failed", "error": str(error)})
        raise


class LocalHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        candidate = Path(super().translate_path(path)).resolve()
        root = Path(self.directory).resolve()
        if candidate != root and root not in candidate.parents:
            return str(root / "__blocked__")
        return str(candidate)

    def list_directory(self, path):
        self.send_error(403, "目录列表不可用")
        return None

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve(directory, port=0, open_browser=False):
    directory = Path(directory).resolve()
    require((directory / "index.html").is_file() and (directory / "status.json").is_file(), "请选择已生成的快照目录")
    require(read_json(directory / "status.json").get("state") == "complete", "快照尚未完成")
    handler = functools.partial(LocalHandler, directory=str(directory))
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError:
        if port == 0:
            raise
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    url = "http://127.0.0.1:" + str(server.server_port) + "/index.html"
    print(url + "\n按 Ctrl+C 停止预览；学习包文件会保留。", flush=True)
    if open_browser:
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("snapshot")
    p.add_argument("--repo", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--include", action="append", default=[])
    for command in ("validate", "build", "check"):
        p = sub.add_parser(command)
        p.add_argument("input")
        p.add_argument("--repo", required=True)
    p = sub.add_parser("serve")
    p.add_argument("directory")
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--open", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "snapshot":
            out = Path(args.out)
            require(".repo-learner" in out.resolve().parts, "快照输出应放在 .repo-learner 中，避免指纹包含自身")
            out.parent.mkdir(parents=True, exist_ok=True)
            write_json(out, snapshot(args.repo, args.include))
            print(out.resolve())
        elif args.command == "serve":
            serve(args.directory, args.port, args.open)
        else:
            source = Path(args.input)
            data = read_json(source / "analysis.json" if source.is_dir() else source)
            if args.command == "check":
                old = data["repository"]["snapshot"]
                delta = changes(old, snapshot(args.repo, old["includes"]))
                print(json.dumps(delta, ensure_ascii=False, indent=2))
                return 2 if is_stale(delta) else 0
            if args.command == "validate":
                warnings = validate(data, Path(args.repo))
                print(json.dumps({"valid": True, "warnings": warnings}, ensure_ascii=False, indent=2))
            else:
                path, warnings = build(data, args.repo)
                print(json.dumps({"directory": str(path), "warnings": warnings}, ensure_ascii=False, indent=2))
        return 0
    except (Invalid, OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError) as error:
        print("错误：" + str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
