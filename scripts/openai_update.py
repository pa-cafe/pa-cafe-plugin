import json
import re
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ".codex-plugin/plugin.json"
MCP = ".mcp.json"


def package(root):
    subprocess.run([sys.executable, "scripts/package.py", "--directory"], cwd=root, check=True)
    version = json.loads((root / "plugin.json").read_bytes())["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Check the package version")
    with ZipFile(root / "dist" / f"pa-cafe-{version}-openai.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
        if len(files) != len(archive.namelist()):
            raise ValueError("Repeated archive path")
    for path in (MANIFEST, MCP):
        files[path] = json.loads(files[path])
    return files


def changes(before, after):
    return sorted(k for k in set(before) | set(after) if k not in before or k not in after or before[k] != after[k])


def safe(text):
    return re.sub(r"[^a-zA-Z0-9/._-]", "_", text)[:150]


def auth(server):
    return server.get("extensions", {}).get("com.openai", {}).get("auth", {})


def classify(before, after):
    if not before or not after:
        return {"人工確認": ["缺少可比較的目錄 ZIP，請核對打包記錄、正式端點與 OAuth。"]}
    result = {}
    updated = changes(before, after)
    package_files = [p for p in updated if p != MCP]
    fields = changes(before[MANIFEST], after[MANIFEST])
    previous_version = tuple(map(int, before[MANIFEST]["version"].split(".")))
    next_version = tuple(map(int, after[MANIFEST]["version"].split(".")))
    if MCP in updated and package_files == [MANIFEST] and fields == ["version"] and next_version > previous_version:
        package_files = []
    if package_files:
        reasons = ["變動檔案 " + "、".join(map(safe, package_files))]
        if fields:
            reasons.append("套件欄位 " + "、".join(map(safe, fields)))
        if next_version <= previous_version:
            reasons.append("內容改動但版本未增加。")
        reasons.append("更新版本、重建完整 ZIP，從既有外掛上傳並核對技能、圖示、案例和影片，完成新版審查。")
        result["Plugin ZIP 新版送審"] = reasons
    if MCP in updated:
        old = before[MCP]["mcpServers"]
        new = after[MCP]["mcpServers"]
        reason = []
        if set(old) != set(new) or len(new) != 1:
            result["人工確認"] = ["伺服器識別或數量改變。請保留原 key，先確認平台支援的遷移方式。"]
        for key in changes(old, new):
            old_server, new_server = old.get(key, {}), new.get(key, {})
            fields = changes(old_server, new_server)
            auth_fields = changes(auth(old_server), auth(new_server))
            if auth(old_server).get("type") in ("oauth", "mixed") and auth(new_server).get("type") == "none":
                result.setdefault("人工確認", []).append("OpenAI 不支援將 OAuth 或 mixed 切至 none。停止這項遷移。")
                continue
            reason.append(safe(key) + " 修改 " + "、".join(map(safe, fields + ["auth." + f for f in auth_fields])))
        if reason:
            result["Stage Update 與重連"] = reason + [
                "若為既有連線，將完整設定裝入新版本 ZIP。比對 Currently live 與 Uploaded ZIP，另做 Stage Update，核對回呼網址，使用隔離帳號重連。",
                "確認 Ready to publish 再決定是否發布。發布暫存設定後，既有 OAuth 使用者須重新連線。",
            ]
            result["MCP 重掃"] = ["確認 Staged 的工具、資源、可用狀態及 Held 項目。"]
        elif not result.get("人工確認"):
            result["人工確認"] = ["MCP 檔案其他欄位改動，請與使用中的設定逐欄比對。"]
    return result


def summary(before, after, baseline):
    if not re.fullmatch(r"(?:openai-)?v\d+\.\d+\.\d+", baseline):
        raise ValueError("Check the release tag")
    lines = ["## PA Cafe 目錄套件更新建議", "", "比較基準 " + baseline + "。只讀取打包結果，不會發版、連線、重掃或送審。"]
    result = classify(before, after)
    if not result:
        lines += ["", "與基準的目錄 ZIP 內容相同。網站與遠端工具變動另看小屋 repo 的部署摘要。"]
    if not baseline.startswith("openai-"):
        result.setdefault("人工確認", []).append("目前以 GitHub 最新公開版本重建目錄包，無法確認 OpenAI 上架版本。請在後台核對已發布 ZIP 與 Live 連線。")
    for title, reasons in result.items():
        lines += ["", "### " + title, ""] + ["- " + r for r in reasons]
    lines += ["", "[OpenAI 更新規則](https://developers.openai.com/plugins/deploy/submission#update-your-published-plugin)"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    baseline, release_dir = sys.argv[1:3]
    previous = package(Path(release_dir).resolve())
    if baseline.removeprefix("openai-") != "v" + previous[MANIFEST]["version"]:
        raise ValueError("Release tag and package version disagree")
    output = summary(previous, package(ROOT), baseline)
    if len(sys.argv) == 3:
        print(output, end="")
    else:
        with open(sys.argv[3], "a", encoding="utf-8") as target:
            target.write(output)
