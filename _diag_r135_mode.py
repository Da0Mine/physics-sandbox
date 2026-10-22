# -*- coding: utf-8 -*-
"""_diag_r135_mode.py —— 只读取证两件事：

① `1791208963679`「大学模式显示为高中」
   ★README 级已知失败模式（写在 MEMORY §三咽喉里）：`#smenu` 内的 click 委托一律按
     `data-mode` 读 ⇒ **没有 `data-mode` 属性的按钮**会把 `null` 写进 `PHYS_MODE`。
     一旦 `PHYS_MODE=null`：`syncModeUI()` 里 `data-mode===PHYS_MODE` 对「大学」「高中」
     双双为假 ⇒ **两个按钮都不高亮** = 用户看到的「模式显示不对」。
   量尺：
     M0  默认 `PHYS_MODE==='uni'` 且「大学」按钮带 `.act`
     M1  **逐个**点击 `#smenu` 内每一个可点控件（.sbtn/.rbtn/.ubtn/.qbtn），每点一次
         立刻读 `PHYS_MODE`、`.act` 归属
     M2  点完之后 `PHYS_MODE` 必须仍是 'uni' 或 'high'（**不是 null/undefined/''**）
     M3  点完之后**恰好一个**模式按钮带 `.act`，且它对应 `PHYS_MODE`
     M4  切到高中再切回大学，`PHYS_MODE` 与 `.act` 都跟着走

② `1791086731524` 的「小窗口」分支（该录屏 meta 是 640×574）
   用与 `_diag_r135_bh.py` 同一把像素尺子，只换视口与落点。

用法：`python _diag_r135_mode.py [index.html]`
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
M = {}


def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return {"__exc__": "%s: %s" % (type(e).__name__, e)}


STATE = """()=>{
  var sm=document.getElementById('smenu');
  var bs=sm?sm.querySelectorAll('.sbtn'):[];
  var act=[];
  for(var i=0;i<bs.length;i++){if(bs[i].classList.contains('act'))act.push(bs[i].getAttribute('data-mode'));}
  var all=[];
  var tag=sm?sm.querySelectorAll('button,.rbtn,.sbtn,.ubtn,.qbtn,.presets button'):[];
  for(var j=0;j<tag.length;j++){
    all.push({t:(tag[j].tagName||'').toLowerCase(),id:tag[j].id||'',cl:tag[j].className||'',
              dm:tag[j].getAttribute('data-mode'),du:tag[j].getAttribute('data-ui')});
  }
  return {PHYS_MODE:PHYS_MODE===undefined?'undef':(PHYS_MODE===null?'null':PHYS_MODE),
          act:act, open:sm?sm.classList.contains('on'):null, n:all.length, all:all};}"""

REGION = """(a)=>{
  try{
    var s=dpr||1;
    var x0=Math.max(0,Math.floor((a.cx-a.R)*s)), y0=Math.max(0,Math.floor((a.cy-a.R)*s));
    var x1=Math.min(cv.width,Math.ceil((a.cx+a.R)*s)), y1=Math.min(cv.height,Math.ceil((a.cy+a.R)*s));
    var w=x1-x0,h=y1-y0;
    if(w<=0||h<=0)return {err:'empty region'};
    var d=cvx.getImageData(x0,y0,w,h).data;
    var tot=w*h,dark=0,black=0;
    for(var i=0;i<d.length;i+=4){
      var al=d[i+3];
      var cl=al===0?255:(d[i]+d[i+1]+d[i+2])/3*al/255+255*(1-al/255);
      if(cl<64)dark++;
      if(al>200&&d[i]<25&&d[i+1]<25&&d[i+2]<25)black++;
    }
    return {w:w,h:h,dark:dark,black:black};
  }catch(e){return {err:String(e)};}
}"""


def ready(r):
    r.page.wait_for_function(
        "typeof spawnWhole==='function' && typeof PHYS_MODE!=='undefined'", timeout=30000)
    r.page.wait_for_timeout(250)


def arm_mode(r):
    pg = r.page
    r.reload()
    ready(r)
    # 打开设置面板
    r.probe("()=>{var sm=document.getElementById('smenu');"
            "if(sm)sm.classList.add('on');"
            "var mk=document.getElementById('smask');if(mk)mk.classList.add('on');"
            "if(typeof syncModeUI==='function')syncModeUI();return 1;}")
    pg.wait_for_timeout(100)
    st0 = safe(r.probe, STATE)
    M["M0"] = st0
    print("M0 初始: PHYS_MODE=%s act=%s n=%d" % (st0.get("PHYS_MODE"), st0.get("act"), st0.get("n", 0)))
    print("   控件表: %s" % json.dumps(st0.get("all"), ensure_ascii=False))

    # 逐个点击每一个控件（含隐藏的也点，模拟真实误触）
    clicks = []
    n = st0.get("n", 0)
    for i in range(n):
        got = safe(r.probe, """(i)=>{
          var sm=document.getElementById('smenu');
          var t=sm.querySelectorAll('button,.rbtn,.sbtn,.ubtn,.qbtn,.presets button');
          if(!t[i])return {err:'no el'};
          var e=t[i];var lab=(e.id||e.className||e.tagName);
          try{e.click();}catch(err){return {lab:lab,throwErr:String(err)};}
          return {lab:lab, PHYS_MODE:PHYS_MODE===undefined?'undef':(PHYS_MODE===null?'null':PHYS_MODE),
                  act:(function(){var a=[];var bs=sm.querySelectorAll('.sbtn');
                    for(var k=0;k<bs.length;k++)if(bs[k].classList.contains('act'))a.push(bs[k].getAttribute('data-mode'));return a;})()};
        }""", i)
        # 点完可能面板被关闭，重新打开
        safe(r.probe, "()=>{var sm=document.getElementById('smenu');if(sm)sm.classList.add('on');"
                      "var mk=document.getElementById('smask');if(mk)mk.classList.add('on');"
                      "if(typeof syncModeUI==='function')syncModeUI();return 1;}")
        clicks.append(got)
        print("   点 #%d %s -> PHYS_MODE=%s act=%s" % (i, got.get("lab"), got.get("PHYS_MODE"), got.get("act")))
    M["M1_clicks"] = clicks

    bad = [c for c in clicks if c.get("PHYS_MODE") in ("null", "undef", "", None)]
    M["M2_bad"] = bad
    print("M2 点完仍为 null/undef 的控件数 = %d" % len(bad))

    # 切高中 / 切大学
    seq = []
    for mode in ("high", "uni"):
        got = safe(r.probe, """(m)=>{var sm=document.getElementById('smenu');
          sm.classList.add('on');
          var bs=sm.querySelectorAll('.sbtn');
          for(var i=0;i<bs.length;i++)if(bs[i].getAttribute('data-mode')===m){bs[i].click();break;}
          if(typeof syncModeUI==='function')syncModeUI();
          var a=[];var b2=sm.querySelectorAll('.sbtn');
          for(var k=0;k<b2.length;k++)if(b2[k].classList.contains('act'))a.push(b2[k].getAttribute('data-mode'));
          return {want:m,PHYS_MODE:PHYS_MODE,act:a};}""", mode)
        seq.append(got)
        print("   切到 %s -> PHYS_MODE=%s act=%s" % (mode, got.get("PHYS_MODE"), got.get("act")))
    M["M4_seq"] = seq


def arm_small_hole(r):
    pg = r.page
    r.reload()
    ready(r)
    sp = safe(r.probe, "(a)=>{var ix=null;for(var i=0;i<WHOLE_PRESETS.length;i++)"
                       "if(WHOLE_PRESETS[i].name==='2GM/c²')ix=i;"
                       "var B=spawnWhole(WHOLE_PRESETS[ix], a.x, a.y);"
                       "return B?{x:Math.round(B.x),y:Math.round(B.y)}:null;}", {"x": 320, "y": 287})
    r.tick(150)
    st = safe(r.probe, "()=>{var o={live:0,r:null,x:null,y:null};for(var i=0;i<bodies.length;i++){"
                       "var b=bodies[i];if(b.bh&&!b.bh.dead){o.live++;o.r=Math.round(b.bh.r);"
                       "o.x=Math.round(b.x);o.y=Math.round(b.y);}}return o;}")
    M["S_hole"] = st
    print("S 小窗(640x574) 放洞 150 帧: %s" % json.dumps(st, ensure_ascii=False))
    if st.get("x") is not None:
        rg = safe(r.probe, REGION, {"cx": st["x"], "cy": st["y"], "R": max(8, int(st["r"] * 0.6))})
        M["S_core"] = rg
        print("S 黑核窗口: %s" % json.dumps(rg, ensure_ascii=False))
        try:
            pg.screenshot(path="_diag_r135_mode_small.png")
        except Exception:
            pass


def main():
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        arm_mode(r)
        print("pageerrors(mode) = %s" % json.dumps(r.pageerrors[:5], ensure_ascii=False))

    with Rig(html=HTML, viewport=(640, 574)) as r:
        arm_small_hole(r)
        print("pageerrors(small) = %s" % json.dumps(r.pageerrors[:5], ensure_ascii=False))

    print("MODE_DIAG_DONE")


main()
