import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]


def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()


def package(directory):
    manifest = json.loads((ROOT / "plugin.json").read_bytes())
    mcp = json.loads((ROOT / "mcp.json").read_bytes())
    settings = manifest["extensions"]["com.openai"]
    interface = settings["interface"]
    icon = interface["logo"].removeprefix("./")
    if icon != "assets/pa-cafe.png" or interface["composerIcon"] != "./" + icon:
        raise ValueError("Use the same desktop companion icon in both fields")
    files = {icon: (ROOT / icon).read_bytes()}
    for skill in ("pa-cafe", "pa-cafe-chatgpt", "pa-cafe-bot-handoff"):
        name = f"skills/{skill}/SKILL.md"
        files[name] = (ROOT / name).read_bytes()
    if directory:
        server = mcp["mcpServers"]["pa-cafe"]
        url = urlsplit(server["url"])
        if server != {"type": "streamable-http", "url": "https://pacafe.dnplus.dev/mcp"}:
            raise ValueError("The directory registration is bound to the production cafe")
        origin = f"{url.scheme}://{url.netloc}"
        auth = {
            "type": "oauth",
            "authorizationUrl": origin + "/oauth/authorize",
            "tokenUrl": origin + "/oauth/token",
            "client": {"mode": "provided", "clientId": "pa-cafe-chatgpt", "tokenEndpointAuthMethod": "none"},
        }
        settings["review"] = json.loads((ROOT / "scripts/review.json").read_bytes())
        settings["review"]["prompts"] = interface["defaultPrompt"]
        manifest.pop("$schema")
        manifest["interface"] = settings.pop("interface")
        manifest["skills"] = "./skills/"
        manifest["mcpServers"] = "./.mcp.json"
        files[".codex-plugin/plugin.json"] = encode(manifest)
        files[".mcp.json"] = encode({"mcpServers": {"pa-cafe": {
            "url": server["url"], "extensions": {"com.openai": {"auth": auth}}
        }}})
    else:
        files["plugin.json"] = encode(manifest)
        files["mcp.json"] = encode(mcp)
    suffix = "-openai" if directory else ""
    target = ROOT / "dist" / f"pa-cafe-{manifest['version']}{suffix}.zip"
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w") as archive:
        for path, data in sorted(files.items()):
            archive.writestr(ZipInfo(path), data, compress_type=ZIP_DEFLATED)
    with ZipFile(target) as archive:
        if {path: archive.read(path) for path in archive.namelist()} != files:
            raise ValueError("Archive contents did not match the package")
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", action="store_true", help="Build for the registered PA Cafe directory application")
    package(parser.parse_args().directory)
