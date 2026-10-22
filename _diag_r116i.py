# -*- coding: utf-8 -*-
"""_diag_r116i.py —— R116 问题②按用户给的步骤**完整复现**

## 用户原话（本轮）
「先在大学模式下在180度的地面器件挂一个弹簧，弹簧上挂一个方形，然后稍微给一点角度的摇晃，
然后模式再切换为高中模式，他就开始转了，连接点变化」

## 与上一轮结论（§44.2「设计如此」）的关系
上一轮的真手势（_diag_r116f）**没复现**「方形可以随意旋转」（高中拖方形 Δθ=0.00°），
当时结论 = `_noRot` 设计如此、不是回归。但用户坚持，并给出了关键缺失要素：
**触发点是「模式切换」**（大学搭好 → 摇晃 → 切高中）。上一轮两个分支都**在高中模式内**做，
没有走「大学 → 摇晃 → 切高中」这条路径。

## 本探针的步骤（逐字对应用户）
1. 大学模式（PHYS_MODE='uni'，出厂默认）
2. 地面器件（placeDevice('ground')，水平放置；用户说「180度」——水平矩形转 180° 几何不变，
   按水平放并如实记录这个假设）
3. 弹簧挂在地面器件**下沿**（挂 = 弹簧从器件垂下来），springTryAnchor 吸附
4. 方形挂在弹簧下端，springTryAnchor 吸附
5. 「稍微给一点角度的摇晃」= 给方形一个小角度初速度 (1.5, -0.8) prop（≈90,-48 px/s）
6. 2.5s 后用**真 DOM 点击**（#smenu .sbtn[data-mode="high"].click()）切高中——与用户点
   设置面板同一代码路径
7. 继续采样 3.5s：方形 θ / ω / 锚点世界坐标 / 锚点局部坐标 / dEdge / μ

## 量什么
- 大学段（切前）：θ 是否自己停、dEdge 是否恒 0（锚点贴边）
- 切换帧：锚点是否瞬移（E4 重算理应零跳变）、μ 0.08→0 的写入
- 高中段（切后）：θ 是否「开始转」（ω 从衰减/归零变成持续非零）、dEdge 是否持续变化（连接点变化）

末行 `R116I_ALL_OK: True`（诊断用，不下 PASS/FAIL）。
"""
import math
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
LABEL = sys.argv[2] if len(sys.argv) > 2 else "cur"
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

# 布局：地面器件(平台) (700,380) 厚 18 ⇒ 下沿 389；弹簧 e0=(700,395) 吸到 389，e1=(700,480)；
# 方形 [[640,480],[760,480],[760,600],[640,600]] 上边中点恰在 e1 ⇒ 吸附。方形悬空（够不到画布地面 720）。
SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  GRAV=2600; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=2.6;
  var g=placeDevice('ground',700,380);
  var S=makeSpring(700,395,700,480);
  springTryAnchor(S);                       // e0 应吸到地面器件下沿
  // ★e0 锚定后 e1 会被弹簧自然长（最小 110）弹到 389+110=499 附近 —— 方形必须造在
  //   **e1 实际位置**的正下方（d=0 必然吸附），否则 d=25>SPR_PAD=15 吸不上（首跑实测）。
  var e1=springEnd(S,1);
  var sq=mkBoundary([[e1.x-60,e1.y],[e1.x+60,e1.y],[e1.x+60,e1.y+120],[e1.x-60,e1.y+120]],
                    {shape:'rect',closed:true});
  springTryAnchor(S);                       // e1 应吸到方形上边中点
  window.__i={g:g,S:S,sq:sq,tr:[],done:false,phase:0,swIdx:-1,
              swAnchor:null,preAnchor:null};
  var st=window.__i;
  function anchorW(){
    // 两端都锚了；方形端 = index 1
    return (typeof springAnchoredWorld==='function')?springAnchoredWorld(S,1):null;
  }
  function sample(){
    var m=st.sq.mb, aw=anchorW();
    if(!aw)return null;
    var c=Math.cos(m.angle||0), s=Math.sin(m.angle||0);
    var dx=aw.x-m.position.x, dy=aw.y-m.position.y;
    var lx= dx*c+dy*s, ly=-dx*s+dy*c;      // 世界偏移 → 方形局部
    var dEdge=Math.max(Math.abs(lx)-60, Math.abs(ly)-hhLocal());  // >0 = 离边多远
    return [m.angle||0, m.angularVelocity||0, aw.x, aw.y,
            m.position.x, m.position.y, lx, ly, dEdge,
            m.friction, m.isSleeping?1:0];
  }
  function hhLocal(){return 60;}           // 方形 120×120
  var s0=sample();
  st.tr.push([0,0].concat(s0));
  // 摇晃：小角度初速度（在锚定之后给，模拟用户「稍微摇晃」）
  Matter.Body.setVelocity(st.sq.mb,{x:1.5,y:-0.8});
  Matter.Sleeping.set(st.sq.mb,false);
  var t0=performance.now(), switched=false;
  function loop(){
    var t=+(performance.now()-t0).toFixed(1);
    if(t>=2500&&!switched){
      switched=true; st.phase=1; st.swIdx=st.tr.length;
      var pre=sample(); st.preAnchor=pre;
      // 用户真手势路径：点设置面板里的「高中」按钮（与手点同一 DOM 事件流）
      var btn=document.querySelector('#smenu .sbtn[data-mode="high"]');
      if(btn)btn.click();
      st.preMu=pre?pre[9]:null;
    }
    var r=sample();
    if(switched&&st.swIdx>=0&&st.tr.length===st.swIdx+1){st.swAnchor=r;}
    st.tr.push([t,st.phase].concat(r));
    if(t<6000)requestAnimationFrame(loop); else st.done=true;
  }
  requestAnimationFrame(loop);
  return {mode:PHYS_MODE, gnd:!!(g&&g.gnd), gFixed:!!(g&&g.fixed),
          anc0:!!(S.anc[0]&&S.anc[0].B), anc1:!!(S.anc[1]&&S.anc[1].B),
          noRot0:!!(S.anc[0]&&S.anc[0]._noRot), noRot1:!!(S.anc[1]&&S.anc[1]._noRot),
          sqMu:sq.mb.friction, anchored:st.anc0, swAnchor:st.swAnchor};
}"""

READ = r"""()=>{var st=window.__i;return {done:!!st.done,n:st.tr.length,
  phase:st.phase,swIdx:st.swIdx,tr:st.tr,
  postMu:(st.tr&&st.tr.length>st.swIdx+2)?st.tr[st.swIdx+2][11]:null,
  postNoRot1:(st.S&&st.S.anc[1])?(st.S.anc[1]._noRot===true):null,
  dirLock:st.S&&st.S.dirLock?{auto:!!st.S.dirLock.auto}:null};}"""


def seg_report(tr, i0, i1, title):
    seg = tr[i0:i1]
    if len(seg) < 3:
        print("    %s：样本不足(%d)" % (title, len(seg)))
        return
    a, b = seg[0], seg[-1]
    ths = [r[2] for r in seg]
    oms = [r[3] for r in seg]
    des = [r[10] for r in seg]
    dth = b[2] - a[2]
    print("    %s（%.1fs，%d 帧）" % (title, b[1] - a[1], len(seg)))
    print("      Δθ = %+.4f rad（%+.2f°）   θ末 = %.4f rad（%.2f°）"
          % (dth, math.degrees(dth), b[2], math.degrees(b[2])))
    print("      ω 范围 [%.5f, %.5f] prop（×60 → [%.2f, %.2f] rad/s）"
          % (min(oms), max(oms), min(oms) * 60, max(oms) * 60))
    print("      |ω| 末值 %.5f prop（%.2f rad/s）" % (abs(b[3]), abs(b[3]) * 60))
    print("      dEdge 范围 [%.3f, %.3f]  末值 %.3f   锚点世界 (%.2f,%.2f)→(%.2f,%.2f)"
          % (min(des), max(des), b[10], a[4], a[5], b[4], b[5]))


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1200)
        info = pg.evaluate(SETUP)
        pg.wait_for_timeout(6800)
        rd = pg.evaluate(READ)
        br.close()

    print("== 夹具自证 ==")
    for k in ("mode", "gnd", "gFixed", "anc0", "anc1", "noRot0", "noRot1", "sqMu", "dirLock"):
        print("   %s = %s" % (k, info.get(k)))
    if errs:
        print("   !! 页面异常:", errs[:3])
    if not (info.get("anc0") and info.get("anc1")):
        print("   !! 弹簧没锚上（anc0/anc1 必须都 True）—— 夹具失败")
        print("R116I_ALL_OK: False")
        return 1

    tr = rd["tr"]
    sw = rd["swIdx"]
    print("\n== 采集 %d 帧，切换帧 idx=%d ==" % (rd["n"], sw))

    print("\n-- 大学段（摇晃后 → 切换前）--")
    seg_report(tr, 2, sw, "uni")
    u = tr[2]
    print("      （起始 θ=%.4f rad（%.2f°）μ=%.4f）"
          % (u[2], math.degrees(u[2]), u[11] if u[11] is not None else -1))

    print("\n-- 切换帧 --")
    if 0 <= sw < len(tr) and tr[sw - 1] and tr[sw]:
        pre, post = tr[sw - 1], tr[sw]
        if pre[4] is not None and post[4] is not None:
            jump = math.hypot(post[4] - pre[4], post[5] - pre[5])
            print("      锚点跳变 = %.4f px   θ = %.4f → %.4f   μ = %.4f → %s"
                  % (jump, pre[2], post[2], pre[11],
                     ("%.4f" % post[11]) if post[11] is not None else "—"))
            print("      dEdge = %.3f → %.3f" % (pre[10], post[10]))
    print("      postMu（切换后第 2 帧）= %s   postNoRot1 = %s"
          % (rd.get("postMu"), rd.get("postNoRot1")))

    print("\n-- 高中段（切换后 3.5s）--")
    seg_report(tr, sw, len(tr), "high")

    # 「开始转」判定（诊断口径，非 PASS/FAIL）：高中段 |ω| 是否持续非零 / 是否比大学段末尾更大
    hi = tr[sw:]
    if len(hi) > 10:
        oms = [abs(r[3]) for r in hi]
        tail = oms[-10:]
        print("\n== 诊断结论 ==")
        print("      高中段 |ω| 均值 %.5f、末 10 帧均值 %.5f（>0.001 prop = 0.06 rad/s 即肉眼可见地转）"
              % (sum(oms) / len(oms), sum(tail) / len(tail)))
        des = [r[10] for r in hi]
        print("      高中段 dEdge 漂移幅度 %.3f px（>1 px 即「连接点变化」肉眼可辨）"
              % (max(des) - min(des)))

    with open(os.path.join(HERE, "_diag_r116i.log"), "w", encoding="utf-8") as f:
        f.write("info=%r\n" % (info,))
        f.write("read=%r\n" % (rd,))
    print("\nR116I_ALL_OK: %s" % (rd.get("done") is True and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
