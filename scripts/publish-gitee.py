"""
把 City Minecraft Java IDE 发布到 Gitee（码云）——国内可用的 GitHub 替代。

用法：
    $env:GITEE_TOKEN = "你的私人令牌"      # gitee.com/profile/personal_access_tokens
    python scripts/publish-gitee.py           # 推源码 + 建 release + 传安装包
    python scripts/publish-gitee.py --dry      # 只看要推哪些文件

令牌权限勾选：projects（仓库读写）。不需要 issues/pulls。
"""
import base64, json, os, sys, mimetypes, uuid, urllib.request, urllib.error
from urllib.parse import quote

TOKEN = os.environ.get("GITEE_TOKEN", "").strip()
OWNER = os.environ.get("GITEE_OWNER", "citybiome-mcide")
REPO = os.environ.get("GITEE_REPO", "city-minecraft-ide")
API = "https://gitee.com/api/v5"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo/ 根目录
DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dist")
TAG = os.environ.get("RELEASE_TAG", "v1.2.2")
ASSET = os.environ.get("RELEASE_ASSET", os.path.join(DIST, "CityMinecraft-IDE-1.2.2-Setup.exe"))
NOTES = os.environ.get("RELEASE_NOTES", os.path.join(ROOT, "RELEASE-1.2.2.md"))

SKIP_DIRS = {".git", "node_modules", "__pycache__"}


def call(method, path, data=None, raw=None, ctype="application/json", timeout=120):
    url = path if path.startswith("http") else API + path
    sep = "&" if "?" in url else "?"
    if "access_token=" not in url:
        url = f"{url}{sep}access_token={TOKEN}"
    headers = {"User-Agent": "city-ide-publish"}
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = ctype
    elif raw is not None:
        body = raw
        headers["Content-Type"] = ctype
    else:
        body = None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read()
            return json.loads(b) if b else None
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path} -> {e.code}: {e.read().decode('utf-8','ignore')[:200]}")


def multipart(field, filename, content, ctype="application/octet-stream"):
    boundary = "----cityide" + uuid.uuid4().hex
    body = b""
    body += f"--{boundary}\r\n".encode()
    body += f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'.encode()
    body += f"Content-Type: {ctype}\r\n\r\n".encode()
    body += content
    body += f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def ensure_repo():
    try:
        r = call("GET", f"/repos/{OWNER}/{REPO}")
        print(f"仓库已存在：{r.get('html_url')}")
        return
    except RuntimeError as e:
        if "404" not in str(e):
            raise
    try:
        r = call("POST", "/user/repos", {
            "name": REPO, "private": False,
        "description": "Minecraft 模组开发 IDE + 启动器（国内镜像）",
            "has_issues": True, "has_wiki": False, "auto_init": False,
        })
        print("新建仓库：", r.get("html_url"))
    except RuntimeError as e:
        if "422" in str(e):
            print("仓库已存在，继续推文件")
        else:
            raise


def collect():
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn.endswith((".pyc", ".tmp")):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            files.append((rel, open(full, "rb").read()))
    return files


def push_files(files, dry):
    changed = 0
    for rel, raw in files:
        try:
            cur = call("GET", f"/repos/{OWNER}/{REPO}/contents/{quote(rel, safe='/')}")
            if isinstance(cur, list):
                cur = None
            remote = base64.b64decode(cur["content"].replace("\n", "")) if (cur and cur.get("content")) else b""
            sha = cur.get("sha") if cur else None
        except RuntimeError as e:
            if "404" not in str(e):
                print("  ? ", rel, str(e)[:80])
                continue
            remote, sha = b"", None
        if remote == raw:
            continue
        changed += 1
        print(("  [dry] " if dry else "  ↑ ") + rel)
        if dry:
            continue
        payload = {"content": base64.b64encode(raw).decode(), "message": f"chore: 同步 {rel}", "branch": "master"}
        try:
            if sha:
                # Gitee 更新已有文件必须用 PUT（POST 会报「文件名已存在」）
                payload["sha"] = sha
                call("PUT", f"/repos/{OWNER}/{REPO}/contents/{quote(rel, safe='/')}", payload)
            else:
                call("POST", f"/repos/{OWNER}/{REPO}/contents/{quote(rel, safe='/')}", payload)
        except RuntimeError as e:
            print("     失败：", str(e)[:120])
    print(f"更新 {changed} 个文件")


def make_release(dry):
    notes = open(NOTES, encoding="utf-8").read() if os.path.exists(NOTES) else ""
    existing = None
    try:
        for r in call("GET", f"/repos/{OWNER}/{REPO}/releases?per_page=50") or []:
            if r.get("tag_name") == TAG:
                existing = r
    except RuntimeError:
        pass
    if dry:
        print(f"  [dry] release {TAG} {'已存在' if existing else '将新建'}")
        return None
    if existing:
        rel = call("PATCH", f"/repos/{OWNER}/{REPO}/releases/{existing['id']}",
                   {"tag_name": TAG, "name": TAG, "body": notes, "prerelease": False})
        print("更新已有 release")
    else:
        rel = call("POST", f"/repos/{OWNER}/{REPO}/releases",
                   {"tag_name": TAG, "name": TAG, "body": notes,
                    "target_commitish": "master", "prerelease": False})
        print("新建 release：", rel.get("html_url"))
    return rel


def upload_asset(rel, dry):
    if not os.path.exists(ASSET):
        print("！找不到安装包：", ASSET)
        return
    name = os.path.basename(ASSET)
    old = [a for a in (rel.get("assets") or []) if a.get("name") == name]
    if old and not any(a.get("id") for a in old):
        # release JSON 里的附件没有 id，单独查一次
        try:
            full = call("GET", f"/repos/{OWNER}/{REPO}/releases/{rel['id']}/attach_files")
            for a in full or []:
                if a.get("name") == name and a.get("id"):
                    old.append(a)
        except RuntimeError as e:
            print("   列附件失败：", str(e)[:100])
    for a in old:
        if not a.get("id"):
            continue
        print("  旧附件已存在，先删", a["id"])
        try:
            call("DELETE", f"/repos/{OWNER}/{REPO}/releases/{rel['id']}/attach_files/{a['id']}")
        except RuntimeError as e:
            print("   删除失败：", str(e)[:100])
    if dry:
        print(f"  [dry] 将上传 {name}")
        return
    body, ctype = multipart("file", name, open(ASSET, "rb").read())
    r = call("POST", f"/repos/{OWNER}/{REPO}/releases/{rel['id']}/attach_files", raw=body, ctype=ctype, timeout=600)
    print("附件上传完成：", r, name)


def main():
    dry = "--dry" in sys.argv
    if not TOKEN:
        print("缺少 GITEE_TOKEN。到 https://gitee.com/profile/personal_access_tokens 生成一个（勾 projects），然后：")
        print('  $env:GITEE_TOKEN = "xxxx"')
        return 2
    print(f"目标：gitee.com/{OWNER}/{REPO}   标签 {TAG}   {'（演练）' if dry else ''}")
    if not dry:
        ensure_repo()
    files = collect()
    print(f"本地 {len(files)} 个文件")
    push_files(files, dry)
    rel = make_release(dry)
    if rel:
        upload_asset(rel, dry)
    print("完成" if not dry else "演练结束")
    return 0


if __name__ == "__main__":
    sys.exit(main())
