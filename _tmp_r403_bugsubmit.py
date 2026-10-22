# -*- coding: utf-8 -*-
"""_tmp_r403_bugsubmit.py —— R132-10n 端到端：浏览器里真实走一遍「停止→弹框→提交」。

与 _tmp_r402_bugui.py 的区别：402 只验 UI 状态机（未配端点时的提示），
本探针验**真网络**——把录制真的 POST 到已部署的 Pages Functions，并回读确认落库。

判据：
  E1 填说明后点提交 ⇒ 状态行出现「已提交（编号 …）」
  E2 返回的编号格式 = `<13位时间戳>_<uuid>`
  E3 用该编号 GET /item/:id ⇒ 取回的 desc 与提交时一致（落库成功）
  E4 列表页能查到这条
"""
import os
import sys
import urllib.request
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
BASE = "https://sandbox-bug-api.pages.dev"
TOKEN = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "bug_backend", ".admin_token.txt"), encoding="utf-8").read().strip()

OK, F = [], []
DESC = "在线端到端自测：浏览器真实提交（R132-10n）"


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "probe"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace")


def main():
    print("=" * 92)
    print("_tmp_r403_bugsubmit —— 浏览器真实提交 → 后端落库回读")
    print("=" * 92)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        pg.wait_for_timeout(600)
        ep = pg.evaluate("()=>(typeof BUG_ENDPOINT!=='undefined')?BUG_ENDPOINT:'__undef__'")
        print("[setup] BUG_ENDPOINT = %s" % ep)
        chk("S0 端点已配置（否则没法测真网络）", ep == BASE + "/submit", ep)

        pg.evaluate("()=>{openSettings();recStart();return 1;}")
        r.tick(35)
        pg.evaluate("()=>{recStop();openBugDlg();return 1;}")
        r.tick(3)
        pg.evaluate("()=>{document.getElementById('bugdesc').value=%s;return 1;}" % repr(DESC))
        pg.evaluate("()=>{bugSubmit();return 1;}")

        # 等 fetch 完成（最多 ~25s）
        status = ""
        for _ in range(50):
            pg.wait_for_timeout(500)
            status = pg.evaluate("()=>document.getElementById('bugstatus').textContent")
            if ("已提交" in status) or ("失败" in status):
                break
        print("[status] %s" % status)

        chk("E1 点提交 ⇒ 状态行报「已提交」", "已提交" in status, repr(status))

        # 从状态行抠出编号
        new_id = ""
        if "编号" in status:
            try:
                new_id = status.split("编号", 1)[1].split("）", 1)[0].strip()
            except Exception:
                new_id = ""
        import re as _re
        chk("E2 返回编号格式 = 时间戳_uuid", bool(_re.match(r"^\d{13}_[0-9a-f-]{36}$", new_id)), new_id)

        if new_id:
            # E3 回读原文
            try:
                st, txt = http_get("%s/item/%s?k=%s" % (BASE, urllib.parse.quote(new_id), TOKEN))
                ok3 = (st == 200) and (DESC in txt) and ('"kind":"sandbox-rec"' in txt.replace(" ", ""))
                chk("E3 GET /item/:id 取回原文，说明一致 + 含录制体", ok3,
                    "HTTP %s len=%d" % (st, len(txt)))
            except Exception as e:
                chk("E3 GET /item/:id 取回原文", False, "ERR %s" % e)

            # E4 列表页能查到
            try:
                st, html = http_get("%s/?k=%s" % (BASE, TOKEN))
                chk("E4 列表页能查到这条", (st == 200) and (new_id[:13] in html),
                    "HTTP %s" % st)
            except Exception as e:
                chk("E4 列表页能查到这条", False, "ERR %s" % e)
        else:
            chk("E3 回读原文（因无编号跳过）", False, "no id")
            chk("E4 列表页（因无编号跳过）", False, "no id")

    print("-" * 92)
    print("TOTAL pass=%d fail=%d" % (len(OK), len(F)))
    print("_BUGSUBMIT_ALL_OK: %s" % (len(F) == 0))


main()
