# -*- coding: utf-8 -*-
"""只读诊断：`_push_r413` 用的那个 GitHub 凭据，对 `Da0Mine/physics-sandbox` 到底是什么授权。

口径（全部走 api.github.com，本机 `github.com` 网页通道受限但 api 通）：
  1. `GET /user` + 响应头 `X-OAuth-Scopes` ⇒ token 类型与 scope（`gho_`=OAuth App 用户 token）
  2. `GET /repos/{o}/{r}` 的 `permissions` 字段 ⇒ **实测**对该仓库的权限（比 scope 头更硬）
  3. `GET /user/installations` ⇒ 是否 GitHub App 授权
  4. `GET /repos/{o}/{r}/hooks` ⇒ 现有 webhook（fork 通知只能走 webhook）
  5. `GET /repos/{o}/{r}/subscription` ⇒ 我的 watch 状态（issue 原生通知的前提）
  6. `GET /repos/{o}/{r}/keys` + `/installations` ⇒ deploy key / App 安装
  7. `GET /user/emails` ⇒ 可用于通知的邮箱（需 user:email scope）
★只读，不发任何写请求；token 只打印前 4 位前缀（`gho_` 是类型标识，非秘密）。
用法：D:/python3.12.1/python.exe _tmp_token_probe.py
"""
import json
import subprocess
import sys
import urllib.error
import urllib.request

OWNER, REPO = "Da0Mine", "physics-sandbox"
API = "https://api.github.com"


def get_token():
    p = subprocess.run(["git", "credential", "fill"],
                       input="protocol=https\nhost=github.com\n\n",
                       capture_output=True, text=True)
    for ln in p.stdout.splitlines():
        if ln.startswith("password="):
            return ln[9:].strip()
    return None


TOKEN = get_token()
if not TOKEN:
    print("NO_TOKEN")
    sys.exit(1)
print("TOKEN_PREFIX = %s  (len=%d)" % (TOKEN[:4], len(TOKEN)))


def req(path):
    r = urllib.request.Request(API + path)
    r.add_header("Authorization", "Bearer " + TOKEN)
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("User-Agent", "wb-probe")
    try:
        with urllib.request.urlopen(r, timeout=45) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, hdrs, json.loads(resp.read().decode() or "null")
    except urllib.error.HTTPError as e:
        hdrs = {k.lower(): v for k, v in dict(e.headers).items()}
        return e.code, hdrs, (e.read().decode()[:200] or "")
    except Exception as ex:
        return -1, {}, "ERR %s" % ex


# ---- 1. 身份 + scope
st, hd, me = req("/user")
print("\n[1] GET /user -> %s" % st)
if isinstance(me, dict):
    print("    login=%s  type=%s  created=%s" % (me.get("login"), me.get("type"), me.get("created_at")))
print("    X-OAuth-Scopes          = %s" % hd.get("x-oauth-scopes", "<无此头>"))
print("    X-Accepted-OAuth-Scopes = %s" % hd.get("x-accepted-oauth-scopes", "<无此头>"))
print("    X-RateLimit-Limit       = %s" % hd.get("x-ratelimit-limit", "?"))

# ---- 2. 对该仓库的实测权限（最硬的证据）
st, hd, rp = req("/repos/%s/%s" % (OWNER, REPO))
print("\n[2] GET /repos/%s/%s -> %s" % (OWNER, REPO, st))
if isinstance(rp, dict):
    print("    permissions = %s" % json.dumps(rp.get("permissions"), ensure_ascii=False))
    print("    private=%s  fork=%s  default_branch=%s  forks_count=%s  open_issues=%s"
          % (rp.get("private"), rp.get("fork"), rp.get("default_branch"),
             rp.get("forks_count"), rp.get("open_issues_count")))
    print("    owner.type=%s" % (rp.get("owner") or {}).get("type"))
    print("    has_issues=%s  allow_forking=%s" % (rp.get("has_issues"), rp.get("allow_forking")))

# ---- 3. App 安装
st, hd, ins = req("/user/installations")
print("\n[3] GET /user/installations -> %s" % st)
if isinstance(ins, dict):
    for it in (ins.get("installations") or []):
        print("    app=%s  id=%s  repo_selection=%s  permissions=%s"
              % (it.get("app_slug"), it.get("id"), it.get("repository_selection"),
                 json.dumps(it.get("permissions"), ensure_ascii=False)[:220]))
else:
    print("    %s" % str(ins)[:160])

# ---- 4. webhook
st, hd, hk = req("/repos/%s/%s/hooks" % (OWNER, REPO))
print("\n[4] GET /repos/%s/%s/hooks -> %s" % (OWNER, REPO, st))
if isinstance(hk, list):
    if not hk:
        print("    （无 webhook）")
    for h in hk:
        print("    id=%s events=%s active=%s url=%s" % (h.get("id"), h.get("events"), h.get("active"), h.get("config", {}).get("url")))
else:
    print("    %s" % str(hk)[:200])

# ---- 5. watch / subscription
st, hd, sub = req("/repos/%s/%s/subscription" % (OWNER, REPO))
print("\n[5] GET /repos/%s/%s/subscription -> %s" % (OWNER, REPO, st))
print("    %s" % json.dumps(sub, ensure_ascii=False)[:300] if isinstance(sub, dict) else "    %s" % str(sub)[:200])

# ---- 6. deploy keys / App installations on repo
st, hd, keys = req("/repos/%s/%s/keys" % (OWNER, REPO))
print("\n[6a] deploy keys -> %s : %s" % (st, json.dumps(keys, ensure_ascii=False)[:200]))
st, hd, rins = req("/repos/%s/%s/installations" % (OWNER, REPO))
print("[6b] repo App installations -> %s" % st)
if isinstance(rins, dict):
    for it in (rins.get("installations") or []):
        print("     app=%s permissions=%s" % (it.get("app_slug"), json.dumps(it.get("permissions"), ensure_ascii=False)[:200]))

# ---- 7. 邮箱
st, hd, em = req("/user/emails")
print("\n[7] GET /user/emails -> %s" % st)
if isinstance(em, list):
    for e in em[:6]:
        print("    %s primary=%s verified=%s visibility=%s" % (e.get("email"), e.get("primary"), e.get("verified"), e.get("visibility")))
else:
    print("    %s" % str(em)[:200])
