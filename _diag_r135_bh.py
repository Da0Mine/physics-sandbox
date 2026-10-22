# -*- coding: utf-8 -*-
"""_diag_r135_bh.py —— 只读取证：`1791086731524`「史瓦西黑洞无轮廓、只吸不显示」。

## 用户原话（bug 编号 1791086731524，判定 = 存在 / 当前状态 = 待修复）
> 「施瓦西半径黑洞既没有可见轮廓、也不显示黑洞本体，只是一味把东西吸进去」

## 为什么要量像素（而不是读码）
`drawBlackHole(B)`（index.html L13147~13192）读码**看不出缺东西**：5 圈透镜环 + 8 条 lens
streaks + 3 圈吸积盘弧 + `createRadialGradient` 纯黑核 + 光子环，一应俱全；`render()` 末尾
也确实 `for(...) if(HB.bh) drawBlackHole(HB);`。⇒ **不能凭读码定因**，必须真跑一次看像素。

## 量尺（每臂独立 reload；全部只读产品字段，不写）
  P0  前提：黑洞活着（stage 1）且 `bh.r` 是**有限数**
  P1  **黑核像素**：以洞心为中心、半径 R 的正方形窗口里，合成到白纸后的亮度
      < 64 的像素数（dark）/ 纯黑数（black）。空画布应当全 0（clearRect 后 alpha=0 ⇒
      合成亮度 255）⇒ 只要 dark 上千就说明 `drawBlackHole` 真产出了像素。
  P2  **局部性对照**：同一个窗口在「洞在 (W/2,H/2)」时 vs 空画布时对比（同页前后两帧）。
  P3  **时间轴**：stage 0→1 的过程里 `bh.r` 逐段采样，看它是不是真的长到 BH_MAXR。
  P4  **轮廓环带**：离洞心 r*1.15~r*1.6 的环带里 ink 像素（亮度<200）数 —— 用户说的
      「没有可见轮廓」如果为真，这一带应当和空画布一样近乎全 Empty。
  P5  全程无 pageerror / 无 rig 异常。

用法：`python _diag_r135_bh.py [index.html]`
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
    except Exception as e:                      # 探针绝不许抛异常打断流程
        return {"__exc__": "%s: %s" % (type(e).__name__, e)}


FIND_IX = ("()=>{ for (var i=0;i<WHOLE_PRESETS.length;i++){var p=WHOLE_PRESETS[i];"
           "if(/史瓦西/.test((p.name||'')+(p.note||'')+(p.tex||'')))return i;} return -1; }")

SPAWN = ("(a)=>{ var B=spawnWhole(WHOLE_PRESETS[a], W/2, H/2); "
         "return B?{bh:!!B.bh,x:Math.round(B.x),y:Math.round(B.y),"
         "gl:(B.glyphs||[]).length,infl:B.infl}:null; }")

HOLEST = """()=>{var o={live:0,stage:[],x:null,y:null,r:null,rraw:null,age:null,
  dead:[],fin:!!(typeof BH_FINALE!=='undefined'&&BH_FINALE),
  nbody:bodies.length,nfree:freeL.length,
  glyphs:(function(){var n=0;for(var i=0;i<bodies.length;i++){
     var b=bodies[i];if(b.bh)n+=(b.glyphs||[]).length;}return n;})()};
  for(var i=0;i<bodies.length;i++){var b=bodies[i];
    if(b.bh){o.dead.push(!!b.bh.dead);
      if(!b.bh.dead){o.live++;o.stage.push(b.bh.stage);o.age=Math.round(b.bh.age*100)/100;
        if(o.x==null){o.x=Math.round(b.x);o.y=Math.round(b.y);
          o.r=Math.round(b.bh.r);o.rraw=b.bh.r;}}}}
  return o;}"""

# 以 (cx,cy) 为中心、半径 R 的方形窗口，做像素取证。
# ★画布用 setTransform(dpr,...) ⇒ 绘图坐标是 CSS px，但 getImageData 是设备 px。
REGION = """(a)=>{
  try{
    var s=dpr||1;
    var x0=Math.max(0,Math.floor((a.cx-a.R)*s)), y0=Math.max(0,Math.floor((a.cy-a.R)*s));
    var x1=Math.min(cv.width,Math.ceil((a.cx+a.R)*s)), y1=Math.min(cv.height,Math.ceil((a.cy+a.R)*s));
    var w=x1-x0,h=y1-y0;
    if(w<=0||h<=0)return {err:'empty region',x0:x0,y0:y0,x1:x1,y1:y1};
    var d=cvx.getImageData(x0,y0,w,h).data;
    var tot=w*h,dark=0,black=0,ink=0,sum=0,mn=999,a0=0;
    for(var i=0;i<d.length;i+=4){
      var r=d[i],g=d[i+1],b=d[i+2],al=d[i+3];
      var cl;
      if(al===0){a0++;cl=255;}
      else{cl=(r+g+b)/3*al/255 + 255*(1-al/255);}
      sum+=cl; if(cl<mn)mn=cl;
      if(cl<64)dark++;
      if(al>200&&r<25&&g<25&&b<25)black++;
      if(cl<200)ink++;
    }
    return {w:w,h:h,tot:tot,a0:a0,dark:dark,black:black,ink:ink,
            mean:Math.round(sum/tot*100)/100,min:Math.round(mn*10)/10};
  }catch(e){return {err:String(e)};}
}"""

# 环带取证：只统计到洞心距离落在 [r0,r1) 的像素（用户说的「轮廓」就在这一带）
ANNULUS = """(a)=>{
  try{
    var s=dpr||1;
    var x0=Math.max(0,Math.floor((a.cx-a.r1)*s)), y0=Math.max(0,Math.floor((a.cy-a.r1)*s));
    var x1=Math.min(cv.width,Math.ceil((a.cx+a.r1)*s)), y1=Math.min(cv.height,Math.ceil((a.cy+a.r1)*s));
    var w=x1-x0,h=y1-y0;
    if(w<=0||h<=0)return {err:'empty region'};
    var d=cvx.getImageData(x0,y0,w,h).data;
    var tot=0,ink=0,dark=0;
    for(var yy=0;yy<h;yy++)for(var xx=0;xx<w;xx++){
      var dx=(x0+xx)/s-a.cx, dy=(y0+yy)/s-a.cy;
      var dd=Math.sqrt(dx*dx+dy*dy);
      if(dd<a.r0||dd>=a.r1)continue;
      var i=(yy*w+xx)*4, al=d[i+3];
      var cl=al===0?255:(d[i]+d[i+1]+d[i+2])/3*al/255+255*(1-al/255);
      tot++; if(cl<200)ink++; if(cl<64)dark++;
    }
    return {tot:tot,ink:ink,dark:dark};
  }catch(e){return {err:String(e)};}
}"""


def ready(r):
    r.page.wait_for_function(
        "typeof spawnWhole==='function' && typeof GD==='function' && typeof cvx!=='undefined'",
        timeout=30000)
    r.page.wait_for_timeout(250)


def main():
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        ix = safe(r.probe, FIND_IX)
        M["preset_ix"] = ix
        print("史瓦西预设下标 = %s" % ix)
        if ix is None or not isinstance(ix, int) or ix < 0:
            print("BH_DIAG_DONE: 找不到史瓦西预设")
            return

        dx = safe(r.probe, "()=>dpr")
        M["dpr"] = dx
        print("dpr = %s" % dx)

        # ---------------------------------------------------------- 臂 A：对照（空画布）
        r.reload()
        ready(r)
        wh = safe(r.probe, "()=>({W:W,H:H,cw:cv.width,ch:cv.height})")
        M["wh"] = wh
        print("canvas = %s" % json.dumps(wh, ensure_ascii=False))
        cx, cy = wh["W"] // 2, wh["H"] // 2
        R = 200
        A0 = safe(r.probe, REGION, {"cx": cx, "cy": cy, "R": R})
        M["A0_empty"] = A0
        print("A0 空画布 @(%d,%d) R=%d : %s" % (cx, cy, R, json.dumps(A0, ensure_ascii=False)))

        # ---------------------------------------------------------- 臂 B：放洞
        r.build(SPAWN, ix)
        r.tick(90)
        st = safe(r.probe, HOLEST)
        M["B_state"] = st
        print("B 放洞 90 帧后 : %s" % json.dumps(st, ensure_ascii=False))
        B0 = safe(r.probe, REGION, {"cx": cx, "cy": cy, "R": R})
        M["B1_hole"] = B0
        print("B1 有洞 @(%d,%d) R=%d : %s" % (cx, cy, R, json.dumps(B0, ensure_ascii=False)))
        try:
            pg.screenshot(path="_diag_r135_bh_armB.png")
            M["B_shot"] = "_diag_r135_bh_armB.png"
        except Exception as e:
            M["B_shot"] = "shot failed: %s" % e

        # 环带（用户说的「轮廓」）
        if st.get("r"):
            hr = st["r"]
            ann = safe(r.probe, ANNULUS, {"cx": st["x"], "cy": st["y"],
                                          "r0": hr * 1.15, "r1": hr * 1.6})
            M["B2_annulus"] = ann
            print("B2 轮廓环带 r*1.15~1.6 = %s" % json.dumps(ann, ensure_ascii=False))
            core = safe(r.probe, REGION, {"cx": st["x"], "cy": st["y"], "R": max(8, int(hr * 0.6))})
            M["B3_core"] = core
            print("B3 黑核窗口 R=%d = %s" % (max(8, int(hr * 0.6)), json.dumps(core, ensure_ascii=False)))

        # ---------------------------------------------------------- 臂 C：时间轴（r 怎么长）
        r.reload()
        ready(r)
        r.build(SPAWN, ix)
        tl = []
        for k in range(1, 19):                       # 每 10 帧采一次，共 180 帧 = 3s
            r.tick(10)
            s = safe(r.probe, "()=>{for(var i=0;i<bodies.length;i++){var b=bodies[i];"
                              "if(b.bh&&!b.bh.dead)return {f:%d,st:b.bh.stage,r:Math.round(b.bh.r*100)/100,"
                              "age:Math.round(b.bh.age*100)/100,x:Math.round(b.x),y:Math.round(b.y)};}"
                              "return null;}" % (k * 10))
            tl.append(s)
        M["C_timeline"] = tl
        for s in tl:
            print("C t=%s : %s" % (s.get("f") if isinstance(s, dict) else "?", json.dumps(s, ensure_ascii=False)))

        # ---------------------------------------------------------- 臂 D：用户场景（放洞→拖东西进去→看轮廓）
        r.reload()
        ready(r)
        r.build(SPAWN, ix)
        r.tick(150)
        st2 = safe(r.probe, HOLEST)
        M["D_state"] = st2
        if st2.get("r"):
            D = safe(r.probe, REGION, {"cx": st2["x"], "cy": st2["y"], "R": max(8, int(st2["r"] * 0.6))})
            M["D_core"] = D
            print("D 3s 后黑核窗口 = %s" % json.dumps(D, ensure_ascii=False))
            ann2 = safe(r.probe, ANNULUS, {"cx": st2["x"], "cy": st2["y"],
                                           "r0": st2["r"] * 1.15, "r1": st2["r"] * 1.6})
            M["D_annulus"] = ann2
            print("D 3s 后轮廓环带 = %s" % json.dumps(ann2, ensure_ascii=False))
        try:
            pg.screenshot(path="_diag_r135_bh_armD.png")
        except Exception:
            pass

        # ---------------------------------------------------------- pageerror
        M["pageerrors"] = r.pageerrors[:5]
        err = safe(r.errors)
        M["rig_err"] = err
        print("pageerrors = %s" % json.dumps(r.pageerrors[:5], ensure_ascii=False))
        print("rig errors = %s" % json.dumps(err, ensure_ascii=False))

    print("BH_DIAG_DONE")


main()
