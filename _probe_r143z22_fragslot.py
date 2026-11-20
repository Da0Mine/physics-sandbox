# -*- coding: utf-8 -*-
"""_probe_r143z22_fragslot.py —— 撞碎出来的字母必须清掉体本地槽位偏移（bug 1791708433850）。

用户 2026-11-20：「mv²/r，用球碰撞撞碎后，再拼装成 mv²/r，m 会固定在原地，
只留 v²/r 移动和旋转。这个撞碎的 m 和其他碎裂的字符是不是就不是普通的字符了？
还是绑定事件没有清楚干净？」

实测（本判据同款夹具）：shatter 后碎片 body=null / inBody=false / state='free' 都干净，
但 **m 的 sx/sy 保留旧体槽位（-23.6 / -22.25）**。而 `promoteFreeLetter` 对质量字母
走的是「不重设 sx/sy」的分支 ⇒ 拼装后 m 被摆到旧槽位 = 用户说的「固定在原地」。

判据：
  M1 撞碎后**所有**碎片的 sx/sy 都是 0（修复生效）
  M2 负对照：碎片仍是可用字母（body=null、state='free'、元素还在）—— 证明没把字母搞坏
  M3 负对照：撞碎前宿主 m 的 sx/sy 确实是非零旧值（证明 M1 不是「本来就 0」的空转尺）
"""
import pathlib, sys
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

S = r"""()=>{
  clearAll(); TIME_SCALE=1; GRAV=420;
  var p=null; for(var i=0;i<WHOLE_PRESETS.length;i++){ if(WHOLE_PRESETS[i].name==='mv²/r'){p=WHOLE_PRESETS[i];break;} }
  if(!p)return {err:'找不到 mv²/r'};
  var B=spawnWhole(p, 500, 400);
  if(!B)return {err:'spawn 失败'};
  var mG=B.massG;
  var pre={sx:mG.sx, sy:mG.sy, type:mG.type};
  shatter(B,'split');
  var frags=freeL.map(function(d){
    return {ch:d.type||d.ch, sx:d.sx, sy:d.sy,
            bodyNull:d.body===null, state:d.state, hasEl:!!d.el};
  });
  return {pre:pre, n:frags.length, frags:frags};
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

if "err" in r:
    chk("M0 夹具就位", False, r["err"])
else:
    print("  撞碎前 m: %s" % r["pre"])
    print("  碎片 %d 个: %s" % (r["n"], [(f["ch"], f["sx"], f["sy"]) for f in r["frags"]]))
    chk("M1 撞碎后所有碎片 sx/sy 均为 0",
        all(f["sx"] == 0 and f["sy"] == 0 for f in r["frags"]),
        "非零项=%s" % [(f["ch"], f["sx"], f["sy"]) for f in r["frags"] if f["sx"] or f["sy"]])
    chk("M2 碎片仍是可用字母（body=null / state=free / 元素在）",
        all(f["bodyNull"] and f["state"] == "free" and f["hasEl"] for f in r["frags"]),
        "n=%d" % r["n"])
    chk("M3 负对照：撞碎前 m 的 sx/sy 是非零旧值（证明 M1 不是在空转）",
        r["pre"]["sx"] != 0 or r["pre"]["sy"] != 0,
        "pre.sx=%.2f pre.sy=%.2f" % (r["pre"]["sx"], r["pre"]["sy"]))
chk("M4 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z22: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z22_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)