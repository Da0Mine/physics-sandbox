# -*- coding: utf-8 -*-
"""_push_z45.py —— 把本地 index.html 增量推到 Da0Mine/physics-sandbox 的 main。

## 为什么不用 `git push`
本地这个工作目录的 git 历史是**独立新建**的（从某个时间点起我在产品目录里直接 commit），
与远端 main 的历史**完全不相干** ⇒ `git push` 必然 non-fast-forward；
而纪律是**永不 `--force`**。

## 做法（Git Data API 增量）
只替换 `index.html` 一个 blob，其余文件（README/LICENSE）沿用远端 tree：
  ① GET  ref/heads/main            → parent commit sha
  ② GET  commits/<parent>          → base tree sha
  ③ POST git/blobs                 → 新 index.html 的 blob sha（base64）
  ④ POST git/trees (base_tree=….)  → 新 tree（只覆盖 index.html 那一条）
  ⑤ POST git/commits (parent=…)    → 新 commit
  ⑥ PATCH ref/heads/main (force=false)

★token 从本机 GCM 取，只在内存用，绝不打印、绝不落盘。
★永不 force：PATCH 带 `"force": false`，若远端在这期间被推进会被拒（届时重跑即可）。
"""
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

REPO = "Da0Mine/physics-sandbox"
BRANCH = "main"
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.join(HERE, "index.html")
COMMIT_MSG = sys.argv[1] if len(sys.argv) > 1 else "sync index.html"

PROXY = os.environ.get("PUSH_PROXY", "http://127.0.0.1:7910")


def get_token():
    inp = "protocol=https\nhost=github.com\n"
    for cand in ("git credential-manager get", "git credential fill"):
        try:
            p = subprocess.run(cand.split(), input=inp.encode(), cwd=HERE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               timeout=60)
        except Exception:
            continue
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            if line.startswith("password=") and len(line) > 20:
                return line.split("=", 1)[1].strip()
    return None


TOKEN = get_token()
if not TOKEN:
    print("✗ 取不到 GitHub token（GCM 里没有 github.com 的凭据）")
    sys.exit(2)


def api(method, path, payload=None):
    url = path if path.startswith("http") else ("https://api.github.com" + path)
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "Da0Mine-push-api")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(body) if body.strip() else {})
    except urllib.error.HTTPError as e:
        return e.code, {"__error__": e.read().decode("utf-8", "replace")[:900]}
    except Exception as e:
        return 0, {"__error__": repr(e)}


def main():
    raw = open(LOCAL, "rb").read()
    print("本地 index.html: %d 字节" % len(raw))

    # ① 远端 main 的 head
    st, ref = api("GET", "/repos/%s/git/ref/heads/%s" % (REPO, BRANCH))
    if st != 200:
        print("✗ 取远端 ref 失败 %s: %s" % (st, ref)); return 1
    parent = ref["object"]["sha"]
    print("① 远端 %s = %s" % (BRANCH, parent[:10]))

    # ② 远端 commit 的 tree
    st, cm = api("GET", "/repos/%s/git/commits/%s" % (REPO, parent))
    if st != 200:
        print("✗ 取 commit 失败 %s: %s" % (st, cm)); return 1
    base_tree = cm["tree"]["sha"]
    print("② base tree = %s" % base_tree[:10])

    # ③ 上传 blob
    st, blob = api("POST", "/repos/%s/git/blobs" % REPO,
                   {"content": base64.b64encode(raw).decode("ascii"), "encoding": "base64"})
    if st != 201:
        print("✗ 建 blob 失败 %s: %s" % (st, blob)); return 1
    new_blob = blob["sha"]
    print("③ blob = %s" % new_blob[:10])

    # ④ 建新 tree（只覆盖 index.html）
    st, tree = api("POST", "/repos/%s/git/trees" % REPO, {
        "base_tree": base_tree,
        "tree": [{"path": "index.html", "mode": "100644", "type": "blob", "sha": new_blob}],
    })
    if st != 201:
        print("✗ 建 tree 失败 %s: %s" % (st, tree)); return 1
    new_tree = tree["sha"]
    print("④ tree = %s" % new_tree[:10])

    # ⑤ 建 commit
    st, commit = api("POST", "/repos/%s/git/commits" % REPO, {
        "message": COMMIT_MSG,
        "tree": new_tree,
        "parents": [parent],
        "author": {"name": "Da0Mine", "email": "Da0Mine@users.noreply.github.com"},
        "committer": {"name": "Da0Mine", "email": "Da0Mine@users.noreply.github.com"},
    })
    if st != 201:
        print("✗ 建 commit 失败 %s: %s" % (st, commit)); return 1
    new_commit = commit["sha"]
    print("⑤ commit = %s" % new_commit[:10])

    # ⑥ 移动 ref（永不 force）
    st, upd = api("PATCH", "/repos/%s/git/refs/heads/%s" % (REPO, BRANCH),
                  {"sha": new_commit, "force": False})
    if st != 200:
        print("✗ 更新 ref 失败 %s: %s" % (st, upd)); return 1
    print("⑥ ref 已更新 → %s" % new_commit[:10])
    print("PUSH_OK parent=%s new=%s" % (parent[:10], new_commit[:10]))
    return 0


if __name__ == "__main__":
    sys.exit(main())