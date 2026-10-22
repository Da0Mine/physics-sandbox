# -*- coding: utf-8 -*-
"""R143-b 推送闭环第 3 步：GitHub API 复核。

判据（三项，缺一不算上线）：
  ① 远端 `main` 的 sha == 本次本地 commit sha；
  ② 远端 `index.html` 的 **git blob sha** == 本地 `git hash-object` 算出的 blob sha
     （★这是**内容口径**的逐字节证明，与 GitHub 侧的换行处理无关 —— 比 md5 更权威）；
  ③ 远端 `size` == 本地字节数。
★ token 从本机 GCM 取，只在内存用，绝不打印、绝不写文件。
"""
import io, json, os, subprocess, sys, urllib.request

REPO = "Da0Mine/physics-sandbox"
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.join(HERE, "index.html")
CLONE = os.path.join(HERE, "_push_r413")
WANT_SHA = sys.argv[1] if len(sys.argv) > 1 else "1c055a3bc77e26a8cda9f645ab6e03300b532d2f"


def token():
    p = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                       capture_output=True, text=True)
    for ln in p.stdout.splitlines():
        if ln.startswith("password="):
            return ln.split("=", 1)[1].strip()
    raise SystemExit("取不到 token")


TK = token()


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + TK, "Accept": "application/vnd.github+json",
        "User-Agent": "r143b-verify"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))


c = api("/repos/%s/commits/main" % REPO)
sha = c["sha"]
print("① 远端 main sha      = %s" % sha)
print("   本次 commit 期望   = %s" % WANT_SHA)
print("   命中 = %s" % (sha == WANT_SHA))
print("   提交信息首行 = %s" % (c["commit"]["message"].splitlines()[0]))
print("   改动文件 = %s" % [f["filename"] for f in c.get("files", [])])

info = api("/repos/%s/contents/index.html?ref=%s" % (REPO, sha))
print("\n② 远端 index.html blob sha = %s" % info["sha"])
print("   远端 size = %d" % info["size"])
local_blob = subprocess.run(["git", "hash-object", LOCAL], cwd=CLONE,
                            capture_output=True, text=True).stdout.strip()
local_size = os.path.getsize(LOCAL)
print("   本地 blob sha = %s  （size %d）" % (local_blob, local_size))
print("   blob 逐字节相同 = %s" % (info["sha"] == local_blob))
print("   size 相同 = %s" % (info["size"] == local_size))

# ③ 再拿远端**全文**本地解码后做一次 md5 对照 —— 三重保险
#   ★★坑：`contents` API 对 **> 1 MB** 的文件**不返回内容**（`content` 是空串、
#     `encoding` 是 `"none"`）⇒ 直接 base64 解码会得到**空字符串**、md5 = `d41d8cd9…`
#     （= 空串的 md5）⇒ 会当成「内容不一致」**假红**。本产品 1.6 MB 必然踩到。
#     正解 = **git blobs API**（`/git/blobs/<sha>`，上限 100 MB，同样 base64）。
import base64, hashlib
blob = api("/repos/%s/git/blobs/%s" % (REPO, info["sha"]))
raw = base64.b64decode(blob["content"])
m_remote = hashlib.md5(raw).hexdigest()
m_local = hashlib.md5(io.open(LOCAL, "rb").read()).hexdigest()
print("   contents API encoding = %r（>1MB ⇒ 内容为空，勿据此判不一致）" % info.get("encoding"))
print("   git blobs 取回 %d B 解码后 md5 = %s" % (len(raw), m_remote))
print("   本地 md5                       = %s   相同 = %s" % (m_local, m_remote == m_local))

ok = (sha == WANT_SHA and info["sha"] == local_blob and info["size"] == local_size
      and m_remote == m_local)
print("\nPUSH_API_VERIFY_OK: %s" % ok)
