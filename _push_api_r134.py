# -*- coding: utf-8 -*-
"""GitHub Git Data API 推送通道（git-receive-pack 500 时的绕行方案）

用法：
  python _push_api_r134.py blobs   # 步骤 A~D：上传 blob -> 建 tree -> 建 commit，结果写 _tmp_api_tree.json
  python _push_api_r134.py ref     # 步骤 E：PATCH /git/refs/heads/main（force=false）

★ token 从本机 GCM 取，只在内存中使用，绝不打印、绝不写文件。
★ 永不 force。
"""
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

REPO = "Da0Mine/physics-sandbox"
OWNER_NAME = "Da0Mine"
OWNER_EMAIL = "Da0Mine@users.noreply.github.com"
AUTHOR_TS = 1791385724          # 与本地 88080d7 一致
AUTHOR_TZ = "+0800"
PARENT = "76cf6a653d50903232cc26d17148a46a6bbdb792"
BASE_TREE = "d83e78d12f2fe3ce669aae8cf2dbf2df4e4b265e"   # = 76cf6a6^{tree}
REPO_DIR = os.path.dirname(os.path.abspath(__file__))
PUSH_DIR = os.path.join(REPO_DIR, "_push_r413")
LOCAL_COMMIT = "88080d7"
FILES = ["index.html", "README.md", "LICENSE"]
COMMIT_MSG = (
    "add README + MIT LICENSE; sync bug-fix list (118 entries)\n"
    "\n"
    "- README.md: what the sandbox is, how to run it offline, the single total\n"
    "  bug list link, how to read the in-page \u300cBug \u4fee\u590d\u5217\u8868\u300d status, and an\n"
    "  invitation for contributors to pick entries and open a PR.\n"
    "- LICENSE: MIT.\n"
    "- index.html: bug-fix list synced to 118 entries; 4 entries of the 3rd\n"
    "  batch marked as fixed (panel-toggle family, R133f).\n"
)


def get_token():
    inp = "protocol=https\nhost=github.com\n"
    for cand in ("git credential-manager get", "git credential fill"):
        try:
            p = subprocess.run(cand.split(), input=inp.encode(), cwd=PUSH_DIR,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               timeout=60)
        except Exception:
            continue
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            if line.startswith("password=") and len(line) > 20:
                return line.split("=", 1)[1].strip()
    return None


TOKEN = get_token()


def api(method, path, payload=None):
    url = path if path.startswith("http") else ("https://api.github.com" + path)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "Da0Mine-push-api")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:800]
        return e.code, {"__error__": body}
    except Exception as e:
        return 0, {"__error__": repr(e)}


def git_blob_bytes(rel):
    """取本地 commit 里该路径的原始字节（保证与已提交内容逐字节一致）"""
    p = subprocess.run(["git", "cat-file", "blob", LOCAL_COMMIT + ":" + rel],
                       cwd=PUSH_DIR, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=120)
    if p.returncode != 0:
        raise SystemExit("git cat-file 失败: " + rel + " " + p.stderr.decode())
    return p.stdout


def step_blobs():
    if not TOKEN:
        raise SystemExit("PROBE_FAIL: 取不到 GitHub 凭据")
    print("token_ok=True len=%d" % len(TOKEN))

    st, r = api("GET", "/user")
    print("auth_probe status=%s login=%s" % (st, r.get("login")))
    if st != 200:
        raise SystemExit("AUTH_FAIL: " + str(r))

    # 远端 main 现状（防止并发）
    st, r = api("GET", "/repos/%s/git/ref/heads/main" % REPO)
    print("remote main = %s (expect %s)" % (r.get("object", {}).get("sha"), PARENT))
    if st != 200 or r.get("object", {}).get("sha") != PARENT:
        raise SystemExit("REF_MOVED: 远端 main 已不是 %s，人工确认后再推" % PARENT)

    blobs = {}
    for rel in FILES:
        raw = git_blob_bytes(rel)
        b64 = base64.b64encode(raw).decode()
        st, r = api("POST", "/repos/%s/git/blobs" % REPO,
                    {"content": b64, "encoding": "base64"})
        print("blob %-11s bytes=%-8d status=%s sha=%s" % (rel, len(raw), st, r.get("sha")))
        if st != 201:
            raise SystemExit("BLOB_FAIL %s: %s" % (rel, r))
        blobs[rel] = r["sha"]

    tree = [{"path": f, "mode": "100644", "type": "blob", "sha": blobs[f]} for f in FILES]
    st, r = api("POST", "/repos/%s/git/trees" % REPO,
                {"base_tree": BASE_TREE, "tree": tree})
    print("tree status=%s sha=%s" % (st, r.get("sha")))
    if st != 201:
        raise SystemExit("TREE_FAIL: %s" % r)
    tree_sha = r["sha"]

    import datetime
    dt = (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=AUTHOR_TS)
          + datetime.timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%S")
    who = {"name": OWNER_NAME, "email": OWNER_EMAIL, "date": dt + AUTHOR_TZ}
    print("author_date=%s" % (dt + AUTHOR_TZ))
    st, r = api("POST", "/repos/%s/git/commits" % REPO, {
        "message": COMMIT_MSG,
        "tree": tree_sha,
        "parents": [PARENT],
        "author": dict(who),
        "committer": dict(who),
    })
    print("commit status=%s sha=%s" % (st, r.get("sha")))
    if st != 201:
        raise SystemExit("COMMIT_FAIL: %s" % r)

    out = {"tree": tree_sha, "commit": r["sha"], "blobs": blobs,
           "parent": PARENT, "local": LOCAL_COMMIT}
    with open(os.path.join(REPO_DIR, "_tmp_api_tree.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    print("STAGE_BLOBS_OK: True")
    print("new_commit=%s  matches_local_88080d7=%s" % (r["sha"], r["sha"].startswith("88080d7")))


def step_ref():
    p = os.path.join(REPO_DIR, "_tmp_api_tree.json")
    if not os.path.exists(p):
        raise SystemExit("缺 _tmp_api_tree.json，先跑 blobs")
    with open(p) as fh:
        d = json.load(fh)

    st, r = api("GET", "/repos/%s/git/ref/heads/main" % REPO)
    cur = r.get("object", {}).get("sha")
    print("before: %s" % cur)
    if cur == d["commit"]:
        print("REF_ALREADY_OK: True")
        return
    if cur != PARENT:
        raise SystemExit("REF_MOVED: 远端 %s 非预期父提交 %s" % (cur, PARENT))

    st, r = api("PATCH", "/repos/%s/git/refs/heads/main" % REPO,
                {"sha": d["commit"], "force": False})
    print("patch status=%s new=%s" % (st, r.get("object", {}).get("sha")))
    if st != 200:
        raise SystemExit("REF_PATCH_FAIL: %s" % r)

    st, r = api("GET", "/repos/%s/commits/main" % REPO)
    print("verify main = %s msg=%r" % (r.get("sha"), (r.get("commit", {}).get("message") or "")[:60]))
    print("REF_PUSH_OK: True")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "blobs"
    if mode == "blobs":
        step_blobs()
    elif mode == "ref":
        step_ref()
    else:
        raise SystemExit("用法: blobs | ref")
