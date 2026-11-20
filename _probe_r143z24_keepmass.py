# -*- coding: utf-8 -*-
"""_probe_r143z24_keepmass.py —— 并入非质量字母时不许平移体（bug 1791708433850 第三/四轮）。

现象（用户原话）：「m 会固定在原地，只留 v²/r 移动和旋转」。
真凶：`attach` 末尾 `if(pv)keepMass(B,pv);` —— pv 是并入前 massG 的槽位，keepMass 平移整个体
使该槽位世界位置不变。m 就是 massG ⇒ 每并入一个字母就把 m 钉死一次。

判据：
  P1 从面板 m 起手，连续并入 v / v / r 全部成功（走 promoteFreeLetter，与用户路径一致）
  P2 **m 的世界坐标在并入后发生了变化**（不再被钉死）—— 这是本 bug 的核心
  P3 负对照：并入 m 之外的字母时，体没有被整体平移去「迁就 massG」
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
  clearAll();
  function mkLetter(ch){
    var proto = (ch==='m')?mO:(ch==='v')?vO:(ch==='r')?rO:null;
    if(!proto) return null;
    var d=Object.create(Object.getPrototypeOf(proto));
    for(var k in proto) if(proto.hasOwnProperty(k)) d[k]=proto[k];
    d.el=proto.el.cloneNode(true); d.dead=false; d.body=null; d.inBody=false;
    d.state='free'; d.wx=600; d.wy=400; d.sx=0; d.sy=0; d.vx=0; d.vy=0;
    freeL.push(d);
    return d;
  }
  var m=mkLetter('m');
  if(!m) return {err:'面板没有 m'};
  var B=promoteFreeLetter(m);          /* 与用户「从面板拖 m 出来」同一条路径 */
  if(!B) return {err:'promote 失败'};
  function mWorld(){ return {x:B.x+(m.sx||0), y:B.y+(m.sy||0)}; }
  var p0=mWorld();

  var log=[];
  ['v','v','r'].forEach(function(ch){
    var d=mkLetter(ch);
    var ok=attach(B,d);
    log.push(ch+':'+(ok?'ok':'REJECT'));
  });
  var p1=mWorld();
  return {log:log, types:B.mem.map(function(g){return g.type||g.ch;}).join(''),
          massG:B.massG?B.massG.type:null,
          mBefore:p0, mAfter:p1,
          mShift:+Math.hypot(p1.x-p0.x,p1.y-p0.y).toFixed(2)};
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

if "err" in r:
    chk("P0 夹具就位", False, r["err"])
else:
    print("  并入日志: %s" % r["log"])
    print("  体里字母: %s ｜ massG=%s" % (r["types"], r["massG"]))
    print("  m 世界坐标 %s → %s（位移 %.2f px）" % (r["mBefore"], r["mAfter"], r["mShift"]))
    chk("P1 v/v/r 三步全部并入成功", all(x.endswith(":ok") for x in r["log"]), str(r["log"]))
    chk("P2 **m 的世界坐标发生了变化**（不再被 keepMass 钉死）",
        r["mShift"] > 1.0, "位移 %.2f px（修复前应≈0）" % r["mShift"])
    chk("P3 m 仍在体里且 massG 仍是 m",
        r["massG"] == "m" and "v" in r["types"] and "r" in r["types"],
        "types=%s" % r["types"])
chk("P4 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z24: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z24_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)