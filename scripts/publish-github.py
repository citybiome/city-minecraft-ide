# -*- coding: utf-8 -*-
"""
把 repo/ 推到 GitHub（走 REST API，不需要网页/git）。

用法：
    $env:GH_TOKEN = "ghp_xxx"
    python scripts/publish-github.py            # 只看差异
    python scripts/publish-github.py --push     # 真推 + 建 release + 传安装包

环境变量：GH_TOKEN(必需) GH_OWNER GH_REPO RELEASE_TAG RELEASE_ASSET RELEASE_NOTES
"""
import base64, json, os, sys, urllib.request, urllib.error, mimetypes

OWNER = os.environ.get("GH_OWNER", "citybiome")
REPO = os.environ.get("GH_REPO", "city-minecraft-ide")
BRANCH = os.environ.get("GH_BRANCH", "main")
TOKEN = os.environ.get("GH_TOKEN", "").strip()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))       # repo/
DIST = os.path.join(os.path.dirname(ROOT), "dist")
TAG = os.environ.get("RELEASE_TAG", "v1.2.5")
ASSET = os.environ.get("RELEASE_ASSET", os.path.join(DIST, "CityMinecraft-IDE-1.2.5-Setup.exe"))
NOTES = os.environ.get("RELEASE_NOTES", os.path.join(ROOT, "RELEASE-1.2.5.md"))

API = "https://api.github.com"
SKIP_DIRS = {".git", "node_modules", "__pycache__"}


def call(method, path, data=None, raw=None, ctype="application/json", timeout=180, upload=False):
    url = path if path.startswith("http") else API + path
    headers = {"User-Agent": "city-ide-publish", "Accept": "application/vnd.github+json",
               "Authorization": "token " + TOKEN}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = ctype
    elif raw is not None:
        body = raw
        headers["Content-Type"] = ctype
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read()
            return json.loads(b) if b else None
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"{method} {url} -> HTTP {e.code}: {detail}")


def local_files():
    out = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            full = os.path.join(base, f)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            out.append((rel, full))
    return sorted(out)


def remote_shas():
    sha_map = {}
    data = call("GET", f"/repos/{OWNER}/{REPO}/git/trees/{BRANCH}?recursive=1")
    for item in data.get("tree") or []:
        if item["type"] == "blob":
            sha_map[item["path"]] = item["sha"]
    return sha_map


def blob_sha(raw):
    import hashlib
    header = b"blob %d\0" % len(raw)
    return hashlib.sha1(header + raw).hexdigest()


def main():
    push = "--push" in sys.argv
    if not TOKEN:
        print("缺少 GH_TOKEN"); return 1
    me = call("GET", "/user")
    print(f"账号：{me['login']}   仓库：{OWNER}/{REPO}   分支：{BRANCH}   {'推送' if push else '演练'}")
    rem = remote_shas()
    files = local_files()
    print(f"本地 {len(files)} 个文件，远端 {len(rem)} 个")

    changed = []
    for rel, full in files:
        raw = open(full, "rb").read()
        if rem.get(rel) != blob_sha(raw):
            changed.append((rel, full, raw))

    print(f"需要更新 {len(changed)} 个：")
    for rel, _, raw in changed:
        print(f"   {'更新' if rel in rem else '新增'}  {rel}  ({len(raw)} B)")

    if not push:
        print("\n演练结束（加 --push 才真推）")
        return 0

    for rel, full, raw in changed:
        payload = {"message": f"update {rel} ({TAG})", "content": base64.b64encode(raw).decode(), "branch": BRANCH}
        if rel in rem:
            payload["sha"] = rem[rel]
        call("PUT", f"/repos/{OWNER}/{REPO}/contents/{urllib.parse.quote(rel)}", payload)
        print("  ↑", rel)

    # release
    body = ""
    if os.path.exists(NOTES):
        body = open(NOTES, encoding="utf-8").read()
    print("\n处理 release", TAG)
    rel_name = TAG
    first_line = body.strip().splitlines()[0] if body.strip() else ""
    if first_line.startswith("## "):
        nm = first_line[3:].strip()
        if "Java IDE " in nm:
            nm = nm.split("Java IDE ", 1)[1]
        if nm.startswith("v"):
            rel_name = nm
    rels = call("GET", f"/repos/{OWNER}/{REPO}/releases?per_page=20")
    exist = next((r for r in rels if r["tag_name"] == TAG), None)
    if exist:
        rel_obj = call("PATCH", f"/repos/{OWNER}/{REPO}/releases/{exist['id']}",
                       {"tag_name": TAG, "name": rel_name, "body": body})
        print("  已存在，更新内容 id =", rel_obj["id"])
    else:
        rel_obj = call("POST", f"/repos/{OWNER}/{REPO}/releases",
                       {"tag_name": TAG, "target_commitish": BRANCH,
                        "name": rel_name, "body": body,
                        "draft": False, "prerelease": False})
        print("  已新建 id =", rel_obj["id"])

    # 附件：先删同名
    assets = call("GET", f"/repos/{OWNER}/{REPO}/releases/{rel_obj['id']}/assets")
    name = os.path.basename(ASSET)
    for a in assets:
        if a["name"] == name:
            call("DELETE", f"/repos/{OWNER}/{REPO}/releases/assets/{a['id']}")
            print("  删除旧附件", a["id"])
    raw = open(ASSET, "rb").read()
    ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
    up = call("POST", f"https://uploads.github.com/repos/{OWNER}/{REPO}/releases/{rel_obj['id']}/assets?name={urllib.parse.quote(name)}",
              raw=raw, ctype=ctype, timeout=600, upload=True)
    print("  上传完成", up["name"], up["size"], "bytes")
    print("  下载：", up["browser_download_url"])

    # Pages
    try:
        pg = call("GET", f"/repos/{OWNER}/{REPO}/pages")
        print("\nPages: 已开启", pg.get("source"), pg.get("status"))
        try:
            call("POST", f"/repos/{OWNER}/{REPO}/pages/builds")
            print("  已触发重新构建")
        except RuntimeError as e:
            print("  触发构建失败（可能刚推完正在自动构建）：", str(e)[:120])
    except RuntimeError as e:
        print("\nPages 未开启或读不到：", str(e)[:120])
    print("\n完成")
    return 0


if __name__ == "__main__":
    import urllib.parse
    sys.exit(main())
