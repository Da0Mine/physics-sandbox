# -*- coding: utf-8 -*-
"""一次性：推送后走 api.github.com 复核远端正身（§C 第 4 步的读侧）。

★token 全程只在内存里用，**不打印、不写盘、不嵌 URL**（§C「安全」那条）。
查三件事：
  ① `GET /repos/Da0Mine/physics-sandbox/commits/main` 的 sha == 本地 HEAD；
  ② 该提交的父 == 推送前的远端 main（证明是 fast-forward，没有 force）；
  ③ 远端 `index.html` 的 **git blob sha** == 本地 `git hash-object index.html`
     （★`contents` API 对 >1MB 文件**不返回内容** ⇒ 必须走 git blobs API，见 §C）。
"""
import io
import json
import os
import subprocess
import sys
import urllib.request

OWNER, REPO = "Da0Mine", "physics-sandbox"
CLONE = r"D:/Workbuddy 工作文件/2026-09-03-15-20-58/_push_r413"
# ★2026-10-17 R143-t：体积**从本地文件现读**，不再写死 1821848 ——
#   那是一代一变的量，写死的话每次改代都要回来改这一行，漏改就是「线上明明对了却判 False」。
LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
EXPECT_SIZE = os.path.getsize(LOCAL)


def token():
    p = subprocess.run(["git", "credential", "fill"], input=b"protocol=https\nhost=github.com\n\n",
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith("password="):
            return line[len("password="):].strip()
    return None


def api(path, tok):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Authorization", "Bearer " + tok)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "physics-sandbox-push-check")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def git(*a):
    p = subprocess.run(["git", "-C", CLONE] + list(a), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT)
    return p.stdout.decode("utf-8", "replace").strip()


def main():
    tok = token()
    if not tok:
        print("!! 取不到 token"); print("PUSH_VERIFY_OK: False"); sys.exit(1)
    head = git("rev-parse", "HEAD")
    parent = git("rev-parse", "HEAD~1")
    blob_local = git("hash-object", "index.html")
    print("本地 HEAD        =", head)
    print("本地父提交        =", parent)
    print("本地 index.html blob =", blob_local)

    c = api("/repos/%s/%s/commits/main" % (OWNER, REPO), tok)
    remote_sha = c["sha"]
    remote_parent = (c.get("parents") or [{}])[0].get("sha")
    print("远端 main sha    =", remote_sha)
    print("远端该提交的父    =", remote_parent)
    print("远端提交信息首行  =", (c.get("commit", {}).get("message") or "").split("\n")[0])
    files = c.get("files") or []
    print("远端该提交改动的文件 =", [(f.get("filename"), f.get("changes")) for f in files])

    # 远端文件的 blob sha（>1MB 必须走 git blobs / contents 的 sha 字段）
    ent = api("/repos/%s/%s/contents/index.html?ref=%s" % (OWNER, REPO, remote_sha), tok)
    remote_blob = ent.get("sha")
    remote_size = ent.get("size")
    print("远端 index.html sha  =", remote_blob, " size =", remote_size)

    ok = (remote_sha == head and remote_parent == parent
          and remote_blob == blob_local and int(remote_size or 0) == EXPECT_SIZE
          and len(files) == 1 and files[0].get("filename") == "index.html")
    print("")
    print("1) 远端 sha == 本地 HEAD                 :", remote_sha == head)
    print("2) 远端父 == 推送前远端 main（fast-forward）:", remote_parent == parent)
    print("3) 远端 blob sha == 本地 blob sha        :", remote_blob == blob_local)
    print("4) 远端体积 == 本地 %d          :" % EXPECT_SIZE, int(remote_size or 0) == EXPECT_SIZE)
    print("5) 本笔只动 index.html                   :",
          len(files) == 1 and files[0].get("filename") == "index.html")
    print("PUSH_VERIFY_OK: %s" % ok)


if __name__ == "__main__":
    main()
