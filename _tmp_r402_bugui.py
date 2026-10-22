# -*- coding: utf-8 -*-
"""_tmp_r402_bugui.py —— R132-10n 守卫：Bug 提交弹框流程。

用户原话（2026-10-03）：「在设置里面的记录后，点击结束后，**不下载**那个文件，
而是弹出提交框，编辑文字说明，提交就可以将 json 文件和文字说明一起提交到后端」。

判据：
  A1 未配置 BUG_ENDPOINT 时点「停止记录」⇒ 弹框出现（bugmask/bugbox 均带 .on）
  A2 弹框显示本次记录概况（帧数/操作数/体积）且非空
  A3 说明为空时点提交 ⇒ 提示要求填写，不发起请求
  A4 填了说明但未配置端点 ⇒ 提示「服务器地址还没配置」，不发起请求
  A5 关闭按钮 / 点遮罩 ⇒ 弹框收起
  A6 recPayload() 产出的 JSON 里 v=1 / kind='sandbox-rec' / frames 非空
  A7 recDump() 仍可用（回退下载路径没被改坏），返回 name/frames/events/bytes
  A8 真实点击 #recbtn（停止态）⇒ 弹框出现（验证按钮接线，不只是函数直调）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


def main():
    print("=" * 92)
    print("_tmp_r402_bugui —— R132-10n：Bug 提交弹框（不下载，改上传）")
    print("=" * 92)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        pg.wait_for_timeout(600)
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();return 1;}")
        pg.wait_for_timeout(200)

        # ---- 造一段录屏 ----
        pg.evaluate("()=>{recStart();return 1;}")
        r.tick(40)
        pg.evaluate("()=>{recStop();return 1;}")
        pre = pg.evaluate("()=>({frames:REC.frames.length,events:REC.events.length})")
        print("[setup] 录制 %d 帧 / %d 事件" % (pre["frames"], pre["events"]))
        chk("S0 录制确实产生了帧（夹具前提）", pre["frames"] > 0, "frames=%d" % pre["frames"])

        # A1 停止后弹框
        pg.evaluate("()=>{openBugDlg();return 1;}")
        r.tick(2)
        st = pg.evaluate(
            "()=>({mask:document.getElementById('bugmask').classList.contains('on'),"
            "box:document.getElementById('bugbox').classList.contains('on'),"
            "info:(document.getElementById('buginfo')||{}).textContent||'',"
            "endpoint:(typeof BUG_ENDPOINT!=='undefined')?BUG_ENDPOINT:'__undef__'})"
        )
        chk("A1 点停止记录 ⇒ 弹框出现", st["mask"] and st["box"], "mask=%s box=%s" % (st["mask"], st["box"]))
        chk("A2 弹框显示本次记录概况", ("帧" in st["info"]) and ("KB" in st["info"] or "B" in st["info"]),
            repr(st["info"]))

        # A3 空说明
        pg.evaluate("()=>{document.getElementById('bugdesc').value='';bugSubmit();return 1;}")
        r.tick(2)
        s3 = pg.evaluate("()=>document.getElementById('bugstatus').textContent")
        chk("A3 说明为空 ⇒ 提示先填说明", "说明" in s3, repr(s3))

        # A4 有说明但未配置端点
        pg.evaluate("()=>{document.getElementById('bugdesc').value='点方块的摩擦不对劲';bugSubmit();return 1;}")
        r.tick(3)
        s4 = pg.evaluate("()=>document.getElementById('bugstatus').textContent")
        if st["endpoint"] == "":
            chk("A4 未配置端点 ⇒ 提示服务器地址没配（不假装成功）",
                "服务器" in s4 or "地址" in s4, repr(s4))
        else:
            chk("A4 SKIP（本环境已配置端点）", True, "endpoint=%s" % st["endpoint"])

        # A5 关闭
        pg.evaluate("()=>{closeBugDlg();return 1;}")
        r.tick(2)
        a5 = pg.evaluate("()=>({mask:document.getElementById('bugmask').classList.contains('on'),"
                         "box:document.getElementById('bugbox').classList.contains('on')})")
        chk("A5 关闭 ⇒ 弹框收起", (not a5["mask"]) and (not a5["box"]), "mask=%s box=%s" % (a5["mask"], a5["box"]))

        # A6 recPayload
        p6 = pg.evaluate(
            "()=>{try{var s=JSON.stringify(recPayload());var o=JSON.parse(s);"
            "return {ok:true,v:o.v,kind:o.kind,n:(o.frames||[]).length,bytes:s.length};}"
            "catch(e){return {ok:false,err:String(e&&e.message||e)};}}"
        )
        chk("A6 recPayload() 结构正确（v=1 / kind=sandbox-rec / frames 非空）",
            p6.get("ok") and p6.get("v") == 1 and p6.get("kind") == "sandbox-rec" and p6.get("n", 0) > 0,
            str(p6))

        # A7 recDump 回退路径仍可用
        p7 = pg.evaluate(
            "()=>{try{var r=recDump();return {ok:true,name:r.name,fr:r.frames,ev:r.events,by:r.bytes};}"
            "catch(e){return {ok:false,err:String(e&&e.message||e)};}}"
        )
        chk("A7 recDump() 回退下载路径仍可用",
            p7.get("ok") and p7.get("fr", 0) > 0 and str(p7.get("name", "")).startswith("rec_"),
            str(p7))

        # A8 真点击按钮（停止态 → 弹框）
        pg.evaluate("()=>{closeBugDlg();recStart();return 1;}")
        r.tick(20)
        btn = pg.evaluate("""()=>{var b=document.getElementById('recbtn');
            var r=b.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,txt:b.textContent};}""")
        pg.mouse.click(btn["x"], btn["y"])
        r.tick(3)
        a8 = pg.evaluate("()=>({on:REC.on,box:document.getElementById('bugbox').classList.contains('on'),"
                         "frames:REC.frames.length})")
        chk("A8 真实点击停止按钮 ⇒ 停止录制 + 弹框出现（接线正确）",
            (not a8["on"]) and a8["box"], str(a8))

    print("-" * 92)
    print("TOTAL pass=%d fail=%d" % (len(OK), len(F)))
    print("_BUGUI_ALL_OK: %s" % (len(F) == 0))


main()
