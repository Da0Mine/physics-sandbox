# -*- coding: utf-8 -*-
"""_probe_r143z27_promote_inbody.py —— 无刚体裸体不得接管字母渲染（bug 1791708433850 第六轮）。

录屏实测：m 在 `free` 状态下 `body` 非 null、位置极差 0.0、按住拖动 0px。
真因：`promoteFreeLetter` 开头设 `d.inBody=true; d.body=B`，
赋予型字符分支显式改回 `inBody=false`（注释「宿主只是参数载体，绝不接管渲染」），
但**质量字母分支漏了同一句**；而 `BODY()` 造的裸体没有 Matter 刚体（mb=false）⇒ 永不移动
⇒ `placeLetter` 按 `slot(B,g)` 摆位 ⇒ 元素钉死。

判据：
  S5 promoteFreeLetter(m) 后 m.inBody === false（不再接管渲染 ⇒ 可拖）
  S6 m.state 仍是 'free'（没被误标成 'mem'）
  S7 负对照：赋予型字符 v 走 promote 后同样 inBody===false（两支口径一致）
  S8 无 JS 异常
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
  function mk(ch, x, y){
    var proto=(ch==='m')?mO:(ch==='v')?vO:(ch==='M')?M2O:null;
    if(!proto)return null;
    var d=Object.create(Object.getPrototypeOf(proto));
    for(var k in proto) if(proto.hasOwnProperty(k)) d[k]=proto[k];
    d.el=proto.el.cloneNode(true); d.dead=false; d.body=null; d.inBody=false;
    d.state='free'; d.wx=x; d.wy=y; d.sx=0; d.sy=0; d.vx=0; d.vy=0;
    freeL.push(d); return d;
  }
  clearAll();
  var m=mk('m',500,400);
  var Bm=promoteFreeLetter(m);
  var outM={inBody:m.inBody, state:m.state, hasBody:!!m.body, massG:Bm?(Bm.massG===m):null,
            hasMb:!!(Bm&&Bm.mb)};
  clearAll();
  var v=mk('v',520,420);
  var Bv=promoteFreeLetter(v);
  var outV={inBody:v.inBody, state:v.state, hasBody:!!v.body, hasMb:!!(Bv&&Bv.mb)};
  return {m:outM, v:outV};
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

print("  m:", r["m"])
print("  v:", r["v"])
chk("S5 promoteFreeLetter(m) 后 m.inBody === false（可拖）",
    r["m"]["inBody"] is False, "inBody=%s（body=%s, mb=%s）" % (r["m"]["inBody"], r["m"]["hasBody"], r["m"]["hasMb"]))
chk("S6 m.state 仍是 'free'", r["m"]["state"] == "free", "state=%s" % r["m"]["state"])
chk("S7 负对照：赋予型字符 v 同样 inBody===false（两支口径一致）",
    r["v"]["inBody"] is False, "inBody=%s" % r["v"]["inBody"])
chk("S8 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z27: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z27_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)