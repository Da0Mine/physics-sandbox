# -*- coding: utf-8 -*-
"""实证：**owner 对自己的仓库到底会不会自动 watch**。

方法：把 `Da0Mine` 名下所有仓库逐个查 `GET /repos/{o}/{r}/subscription`
  · 200 + subscribed=true ⇒ 该仓库被 watch
  · 404                  ⇒ 未 watch
再对照 `GET /user/subscriptions`（显式订阅列表）与仓库的 created_at / fork 状态，
判断「physics-sandbox 未被 watch」是**默认行为**还是**被手动取消过**。
★只读。
"""
import json
import subprocess
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"


def token():
    p = subprocess.run(["git", "credential", "fill"],
                       input="protocol=https\nhost=github.com\n\n",
                       capture_output=True, text=True)
    for ln in p.stdout.splitlines():
        if ln.startswith("password="):
            return ln[9:].strip()
    return None


TK = token()


def req(path):
    r = urllib.request.Request(API + path)
    r.add_header("Authorization", "Bearer " + TK)
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("User-Agent", "wb-probe")
    try:
        with urllib.request.urlopen(r, timeout=45) as resp:
            return resp.status, json.loads(resp.read().decode() or "null")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            body = json.loads(body)
        except Exception:
            pass
        return e.code, body


st, subs = req("/user/subscriptions")
print("[A] GET /user/subscriptions -> %s" % st)
if isinstance(subs, list):
    print("    共 %d 个：" % len(subs))
    for s in subs:
        print("      - %s  (private=%s)" % (s.get("full_name"), s.get("private")))

st, repos = req("/users/Da0Mine/repos?per_page=100&sort=created&direction=desc")
print("\n[B] GET /users/Da0Mine/repos -> %s，共 %s 个" % (st, len(repos) if isinstance(repos, list) else "?"))
rows = []
if isinstance(repos, list):
    for r in repos:
        full = r["full_name"]
        s2, sub = req("/repos/%s/subscription" % full)
        watching = (s2 == 200 and isinstance(sub, dict) and sub.get("subscribed") is True)
        rows.append((full, r.get("fork"), r.get("created_at", "")[:10], s2,
                     (sub.get("reason") if isinstance(sub, dict) else str(sub)[:40]), watching))
    print("\n[仓库]  名称 | 是fork | 创建日 | subscription状态 | reason | 正在watch")
    for full, fk, ca, s2, rs, w in rows:
        print("   %-38s fork=%-5s %s  HTTP=%-3s reason=%-18s watch=%s" % (full, fk, ca, s2, rs, w))
    nw = sum(1 for x in rows if x[6])
    print("\n[结论] 名下 %d 个仓库，其中 **%d 个**处于 watch 状态" % (len(rows), nw))
    own = [x for x in rows if not x[1]]
    print("       非 fork 的自有仓库 %d 个，其中 watch 的 %d 个" % (len(own), sum(1 for x in own if x[6])))
    ps = [x for x in rows if x[0] == "Da0Mine/physics-sandbox"]
    if ps:
        print("       physics-sandbox: HTTP=%s reason=%s watch=%s" % (ps[0][3], ps[0][4], ps[0][6]))
