"""Optional local pob4agents import check. No web sources or daemon calls."""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zlib

from defusedxml.ElementTree import fromstring


def _find(program):
    # PATH is configured by the operator, not the MCP request. Ignore relative entries.
    for entry in os.get_exec_path():
        if Path(entry).is_absolute():
            found = shutil.which(program, path=entry)
            if found and Path(found).is_absolute() and Path(found).parent == Path(entry):
                return Path(found)
    return None


def _command():
    win = os.name == "nt"
    configured = os.getenv("POB2_CLI", "").strip()
    path = Path(configured) if configured else _find("pob2.exe" if win else "pob2")
    if not path or not path.is_absolute() or not path.is_file():
        return None
    if path.suffix.lower() in (".js", ".mjs"):
        node = _find("node.exe" if win else "node")
        return [str(node), str(path)] if node else None
    if win and path.suffix.lower() != ".exe":
        return None
    return [str(path)]


def inspect_pob4agents(xml: str) -> dict:
    """Check an already decoded PathOfBuilding2 export with the local pob2 CLI."""
    try:
        if not isinstance(xml, str) or len(xml) > 1_500_000:
            raise ValueError
        data = xml.strip().lstrip("\ufeff").encode("utf-8")
        if len(data) > 1_500_000:
            raise ValueError
        root = fromstring(data, forbid_dtd=True)
        if root.tag != "PathOfBuilding2" or root.find("Build") is None:
            raise ValueError
    except (ValueError, SyntaxError, LookupError):
        return {"ok": False, "error": "需要有效的 PoB2 XML，最大 1,500,000 字节。"}

    try:
        cmd = _command()
        if not cmd:
            return {"ok": False, "error": "未找到可选 pob2 CLI，请参阅 POB2.md。"}
        # Always use a share code on stdin. The importer also accepts URLs and file
        # names, so never pass the original user input as a source argument.
        payload = base64.urlsafe_b64encode(zlib.compress(data)) + b"\n"
        with tempfile.TemporaryDirectory(prefix="pob-check-") as tmp:
            env = {k: v for k, v in os.environ.items()
                   if k.upper() in {"SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "LANG", "LC_ALL"}}
            env.update(POB2_HOME=tmp, POB2_RUNTIME_DIR=tmp, POB_OFFLINE="1",
                       TMPDIR=tmp, TEMP=tmp, TMP=tmp, HOME=tmp, USERPROFILE=tmp,
                       LOCALAPPDATA=tmp, APPDATA=tmp, NO_COLOR="1")

            def run(args, body=b""):
                return subprocess.run(cmd + args, shell=False, cwd=tmp, env=env,
                                      input=body, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, check=True,
                                      timeout=25).stdout.decode("utf-8-sig")

            version = re.search(r"\bpob2\s+v?(\d+\.\d+\.\d+)\b", run(["--version"]), re.I)
            if not version:
                raise ValueError
            reply = json.loads(run(["import", "-", "--offline", "--format", "summary", "--json"], payload))
            if (not isinstance(reply, dict) or reply.get("ok") is not True
                    or reply.get("game") != "poe2" or not isinstance(reply.get("summary"), dict)):
                raise ValueError
            source = reply["summary"]
            summary = {}
            for key in ("level", "mainSocketGroup", "allocatedNodesCount",
                        "equippedItemsCount", "skillGroupsCount"):
                if type(source.get(key)) is int:
                    summary[key] = source[key]
            for key, pattern in (("className", r"[A-Za-z ]{1,40}"),
                                 ("ascendClassName", r"[A-Za-z ]{1,40}"),
                                 ("treeVersion", r"[0-9._]{1,16}")):
                value = source.get(key)
                if isinstance(value, str) and re.fullmatch(pattern, value):
                    summary[key] = value
            if not summary:
                raise ValueError
            return {"ok": True, "tool": "pob4agents", "version": version[1],
                    "mode": "offline-import-only", "summary": summary}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "本机 pob2 命令超时。"}
    except (OSError, subprocess.SubprocessError, ValueError, RecursionError):
        return {"ok": False, "error": "本机 pob2 导入失败，请核对 CLI 版本及构筑格式。"}
