# -*- coding: utf-8 -*-
"""_tmp_m_fly.py —— 「字母 m/M 自行飞出画布」同源三条的**只读**机验（不修产品、不入册）。

覆盖：
  #14 `1791091449885` 「这个向心力公式的m飞出去了呀」（向心力 = mv²/r 预设）
  #23 `1791084206636` 「M乱飞」
  #37 `1791043778086` 「离家出走的m」

★为什么要 GRAV=0：第一次跑用「原地静置 + 重力」，结果 `mg` 落地后 `bodies` 归零
  —— 那是**落地分裂**（撞面炸成自由字母），把「字母自行飞出」与「撞击分裂」混在一起了。
  ⇒ 隔离台：GRAV=0、初速 0，**什么都没有的东西本来就该一动不动**；谁动了就是它自己动的。

逐字形记录「起点 / 末点 / 全程极值 / 是否出屏」。**只打印，不下结论。**
用法： python _tmp_m_fly.py
"""
import json
import sys

sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _rig import Rig  # noqa: E402

SETUP = r"""(spec)=>{
  function r2(x){ return (typeof x==='number'&&isFinite(x))?Math.round(x):null; }
  clearAll();
  GRAV=0;                                  // ★隔离台：无重力
  var B;
  if(spec.preset!=null){ B=spawnWhole(WHOLE_PRESETS[spec.preset], 700, 420); }
  else{
    var mg=GD(spec.mass);mg.pop=0;
    B=BODY(700,420);
    B.massG=mg;mg.body=B;mg.inBody=true;B.glyphs=[mg];B.mem=[];
    for(var i=0;i<spec.mem.length;i++){
      var d=GD(spec.mem[i]);d.pop=0;d.body=B;d.inBody=true;B.glyphs.push(d);B.mem.push(d);
    }
    refresh(B);
  }
  if(!B) return {err:'no body'};
  B.vx=0;B.vy=0;
  window.__B=B;window.__t0=0;
  window.__P0=B.glyphs.map(function(g){return {ch:(g.ch||g.type),wx:g.wx,wy:g.wy};});
  return {name:(spec.preset!=null)?WHOLE_PRESETS[spec.preset].name:('man:'+spec.mass+spec.mem.join('')),
          family:B.family, nGlyph:B.glyphs.length,
          glyphs:B.glyphs.map(function(g){
            return (g.ch||g.type)+'@'+r2(g.wx)+','+r2(g.wy);}).join(' ')};
}"""

TRACK = r"""()=>{
  var B=window.__B;
  if(!B) return {err:'no body'};
  function r2(x){ return (typeof x==='number'&&isFinite(x))?Math.round(x):null; }
  var P0=window.__P0||[];
  var out=(B.glyphs||[]).map(function(g,i){
    var p=P0[i]||{}; var w0=p.wx, h0=p.wy;
    var dx=(isFinite(w0)&&isFinite(g.wx))?Math.round(g.wx-w0):null;
    var dy=(isFinite(h0)&&isFinite(g.wy))?Math.round(g.wy-h0):null;
    return {ch:(g.ch||g.type), wx:r2(g.wx), wy:r2(g.wy), dx:dx, dy:dy,
            d:(dx!=null&&dy!=null)?Math.round(Math.hypot(dx,dy)):null,
            out:(isFinite(g.wx)&&isFinite(g.wy))&&(g.wx<-40||g.wx>W+40||g.wy<-40||g.wy>H+40),
            dead:!!g.dead};
  });
  var far=(B.glyphs||[]).filter(function(g){
    return isFinite(g.wx)&&isFinite(g.wy)&&Math.hypot(g.wx-B.x,g.wy-B.y)>260;}).length;
  return {nBody:bodies.length, nFree:freeL.length, nGlyph:(B.glyphs||[]).length,
          B:{x:r2(B.x), y:r2(B.y), vx:r2(B.vx), vy:r2(B.vy), dead:!!B.dead},
          outCount:out.filter(function(o){return o.out;}).length, far:far,
          g:out.map(function(o){
            return o.ch+'('+o.wx+','+o.wy+')d'+o.d+(o.out?'!OUT':'')+(o.dead?'!DEAD':'');})};
}"""


def run_case(r, label, spec, frames=(1, 60, 180, 600)):
    s = r.probe(SETUP, spec)
    if s.get("err"):
        print("[%s] SETUP FAIL: %s" % (label, s))
        return
    print("[%s] fam=%s n=%s init: %s" % (label, s.get("family"), s.get("nGlyph"), s.get("glyphs")))
    prev = 0
    for f in frames:
        if f > prev:
            r.tick(f - prev)
        prev = f
        t = r.probe(TRACK)
        if t.get("err"):
            print("    %4d: %s" % (f, t)); continue
        gs = " ".join(t["g"]) if isinstance(t.get("g"), list) else str(t.get("g"))
        print("    %4d: body=(%s,%s)v(%s,%s) nb=%s nf=%s nGlyph=%s 出屏=%s 远离=%s | %s"
              % (f, t["B"]["x"], t["B"]["y"], t["B"]["vx"], t["B"]["vy"],
                 t["nBody"], t["nFree"], t["nGlyph"], t["outCount"], t["far"], gs))


def main():
    cases = [("preset%d" % i, {"preset": i}) for i in range(10)]
    cases += [
        ("man:mG", {"mass": "m", "mem": ["G"]}),
        ("man:mGM", {"mass": "m", "mem": ["G", "M"]}),
        ("man:mGMv", {"mass": "m", "mem": ["G", "M", "v"]}),      # #18 「v 堆在 G、M 后」
        ("man:mga", {"mass": "m", "mem": ["g", "a"]}),
        ("man:mia", {"mass": "m", "mem": ["I", "a"]}),
        ("man:Mmv", {"mass": "M", "mem": ["m", "v"]}),
    ]
    with Rig(html="index.html", viewport=(1400, 900)) as r:
        r.page.evaluate("()=>{try{setUIMode('desktop');applyUIModeClasses();}catch(e){}}")
        r.page.wait_for_timeout(300)
        for label, spec in cases:
            print("-" * 88)
            run_case(r, label, spec)
        print()
        print("pageerrors =", [e for e in r.pageerrors if "ResizeObserver" not in e][:4])
    print("M_FLY_PROBE_DONE")


if __name__ == "__main__":
    main()
