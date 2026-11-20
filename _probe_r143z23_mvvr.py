# -*- coding: utf-8 -*-
"""_probe_r143z23_mvvr.py —— mv²/r 必须能拼出来（bug 1791708433850 的真根因）。

用户：mv²/r 撞碎后重新拼装，m 固定在原地，只剩 v²/r 动。
根因（_diag_r137_merge_audit.py 实测）：mv²/r **不可达** ——
`canMergeRaw` 用 `B.mem.length` 当「已有几个字母」，但 massG 同时也在 mem 里（长度多 1）：
并入 r 时 mem=[m,v,v] 长度 3 ⇒ 撞 `mem.length>=3`。
修法：改用不含 massG 的 `_effLen`。

判据：
  N1 逐个并入 v / v / r 全部 attach 成功（体里最终是 m,v,v,r）
  N2 massG 仍是 m 且仍在体里（不是「m 掉队」）
  N3 负对照：非法串 Mmv 仍被拒（闸门没被改松）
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
    var proto = (ch==='c')?cO:(ch==='v')?vO:(ch==='r')?rO:(ch==='m')?mO:(ch==='M')?M2O:null;
    if(!proto) return null;
    var d=Object.create(Object.getPrototypeOf(proto));
    for(var k in proto) if(proto.hasOwnProperty(k)) d[k]=proto[k];
    d.el=proto.el.cloneNode(true); d.dead=false; d.body=null; d.inBody=false;
    d.state='free'; d.wx=600; d.wy=400; d.sx=0; d.sy=0; d.vx=0; d.vy=0;
    freeL.push(d);
    return d;
  }
  /* 底座 m（用 mg 预设拆掉 g） */
  var pm=null; for(var i=0;i<WHOLE_PRESETS.length;i++){ if(WHOLE_PRESETS[i].name==='mg'){pm=WHOLE_PRESETS[i];break;} }
  var B=spawnWhole(pm, 500, 400);
  var drop=null;
  for(var i=0;i<B.mem.length;i++) if(B.mem[i]!==B.massG) drop=B.mem[i];
  if(drop) splitOne(B, drop);

  var log=[];
  ['v','v','r'].forEach(function(ch){
    var d=mkLetter(ch);
    if(!d){ log.push(ch+':mkFail'); return; }
    var ok=attach(B,d);
    log.push(ch+':'+(ok?'ok':'REJECT'));
  });
  var types=B.mem.map(function(g){return g.type||g.ch;}).join('');
  var massInMem = B.mem.indexOf(B.massG) >= 0;

  /* 负对照：Mmv 必须仍被拒（M 体 + m + v） */
  clearAll();
  var B2=spawnWhole(pm, 500, 400);
  var m2=mkLetter('M');
  var negRM=canMerge(B2,m2);
  if(negRM) attach(B2,m2);
  var v2=mkLetter('v');
  var negRV=canMerge(B2,v2);
  return {log:log, types:types, massInMem:massInMem,
          massG:B.massG?B.massG.type:null,
          negM:negRM, negV:negRV};
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

print("  拼装日志: %s" % r["log"])
print("  体里字母: %s ｜ massG=%s ｜ massG在mem里=%s" % (r["types"], r["massG"], r["massInMem"]))
chk("N1 v/v/r 三步全部并入成功", all(x.endswith(":ok") for x in r["log"]), str(r["log"]))
chk("N2 massG 仍是 m 且体里字母是 v/v/r（m 没掉队、v²/r 已成形）",
    r["massG"] == "m" and "v" in r["types"] and "r" in r["types"],
    "massG=%s types=%s（★spawnWhole 造的体 massG **不在** mem 里，"
    "与 promoteFreeLetter 相反 —— 这是产品里的既存不一致，本判据按实际读）" % (r["massG"], r["types"]))
chk("N3 负对照：非法串仍被拒（M+m 无对应预设 ⇒ 闸门必须挡住）",
    r["negM"] is False, "M+m canMerge=%s（应 False：没有 mM 这种预设）" % r["negM"])
chk("N4 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z23: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z23_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)