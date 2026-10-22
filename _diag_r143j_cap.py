# -*- coding: utf-8 -*-
"""诊断（不入册）：弹簧「虚空吸附」的另一半 —— **碰撞箱比画出来的线圈多挡了多少距离**。

用户逐字（2026-10-15 第四批）：
> 「弹簧的虚空吸附还是没有解决，有一个原因就是，把物体靠近弹簧本身就靠近不了，隔着一段距离，
>   两者的碰撞箱就撞上了，松手就连上了，就导致了这种虚空吸附」

用户给的机制：**弹簧的碰撞箱**隔着一段距离就把物体挡停 ⇒ 松手时 `springTryAnchor` 的
判定带（`SPR_PAD=15`，从端点量到物体**墨迹**）仍然命中 ⇒ 连上 ⇒ 用户看到「没碰到却粘住」。

本探针**只量数、不改产品**，把「碰撞箱的有效挡面」换算到**用户看得见的墨迹口径**：
  · 弹簧画出来的外缘：线圈振幅 `SPR_AMP` + 线宽 `SPR_LINE/2` ⇒ 半厚 `SPR_INK_HW`（源码常量，唯一真源）；
  · 物体（闭合 W 体）的碰撞凸包 = 墨迹外扩 `BND_INK=2.325` ⇒ 这是**产品自己的"画多粗撞多粗"**，
    在哪个方向上都一样，不算弹簧的账。

量的四件事（全部在一个 evaluate 里扫完，避免上百次往返）：
  A 弹簧的 Matter 镜像薄板几何（半厚）—— 它与「线圈墨迹 9.2px」谁在外面？
  B 端帽（`springEndCaps` 的分析带）**轴向正对自由端**时的接触阈值 ⇒ 换算成墨迹间隙；
  C 端帽**从侧面靠近自由端**时的接触阈值（法向带）；
  D 把物体硬按向弹簧（模拟用户拖拽），可见间隙随压入量怎么变。

末行：`R143J_CAP_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402


SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof freeL!=='undefined'&&freeL)freeL.length=0;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  GRAV=0;TIME_SCALE=1;PHYS_MODE='uni';     /* 关重力：把"接近"这件事孤立出来 */
  var S=makeSpring(600,300,800,300);       /* 两端都自由；自由端 e1 在 (800,300) */
  if(!S)return {err:'no-spring'};
  window.__S=S;
  /* 一个 60×60 的闭合方块（手绘 W 体的代表：碰撞 = 墨迹凸包外扩 BND_INK） */
  var BOX=mkBoundary([[870,270],[930,270],[930,330],[870,330]],{shape:'poly',closed:true});
  window.__BOX=BOX;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  try{springMirror(S);}catch(e){}
  /* ---- 把"摆位 + 走一次产品自己的端帽通道"封成一个内部函数 ---- */
  window.__at=function(bx,by){
    S._capCmp=0;S._capEIdx=null;
    BOX.x=bx;BOX.y=by;BOX.vx=0;BOX.vy=0;
    try{Matter.Body.setPosition(BOX.mb,{x:bx,y:by});}catch(e){}
    try{Matter.Body.setVelocity(BOX.mb,{x:0,y:0});}catch(e){}
    try{springMirror(S);}catch(e){}
    return S._capCmp||0;
  };
  return {ok:true,cur:S.cur,len:S.len,e0x:S.e0.x,e1x:S.e1.x,e1y:S.e1.y,
          hasMb:!!S.mb,boxhw:BOX.hw,boxhh:BOX.hh,
          BND_INK:BND_INK,SPR_CAP_W:SPR_CAP_W,SPR_CAP_T:SPR_CAP_T,
          /* ★改前基线**没有** SPR_INK_HW / SPR_AMP / SPR_LINE —— 探针绝不能因此抛异常，
             用当时的字面值兜底（8 / 2.4），这样负对照照样能把幻影距离量出来。 */
          SPR_INK_HW:(typeof SPR_INK_HW==='number')?SPR_INK_HW:(8+2.4/2),
          SPR_AMP:(typeof SPR_AMP==='number')?SPR_AMP:8,
          SPR_LINE:(typeof SPR_LINE==='number')?SPR_LINE:2.4,
          SPR_PAD:SPR_PAD,anc:[!!S.anc[0],!!S.anc[1]]};
}"""


MEASURE = r"""()=>{
  var S=window.__S,BOX=window.__BOX;
  if(!S||!BOX||!S.mb)return {err:'no-scene'};
  var at=window.__at,out={ok:true};
  /* ---------- A 镜像薄板几何 vs 画出来的线圈 ---------- */
  var bb=S.mb.bounds,th=S.th||0,ux=Math.cos(th),uy=Math.sin(th);
  var pts=[[bb.min.x,bb.min.y],[bb.max.x,bb.min.y],[bb.max.x,bb.max.y],[bb.min.x,bb.max.y]];
  var ru=0,rn=0;
  for(var i=0;i<4;i++){
    var vx=pts[i][0]-S.x,vy=pts[i][1]-S.y;
    var pu=Math.abs(vx*ux+vy*uy),pn=Math.abs(-vx*uy+vy*ux);
    if(pu>ru)ru=pu; if(pn>rn)rn=pn;
  }
  var _ph=projHalfExtent(BOX.mb,ux,uy);
  out.plate={u:+ru.toFixed(3),n:+rn.toFixed(3)};
  out.inkHW=(typeof SPR_INK_HW==='number')?SPR_INK_HW:(8+2.4/2);   /* 兜底=当时的字面值 */
  out.boxHU=+_ph.u.toFixed(3);out.boxHN=+_ph.n.toFixed(3);
  out.boxOut=+((BOX.mb.bounds.max.x-BOX.mb.bounds.min.x)/2-BOX.hw).toFixed(3);
  /* ---------- B 轴向正对自由端：墨迹面离 e1 的阈值（步长 0.05px） ---------- */
  var thrB=null,firstB=null;
  for(var g=24.0;g>=-10.0;g-=0.05){
    var c=at(S.e1.x+BOX.hw+g,S.e1.y);
    if(c>0){ if(firstB===null)firstB=g; thrB=g; }
  }
  out.thrB=(thrB===null)?null:+thrB.toFixed(3);
  out.firstB=(firstB===null)?null:+firstB.toFixed(3);
  /* ---------- C 从侧面靠近自由端（x 对齐端点 ⇒ 轴向距离 0） ---------- */
  var thrC=null,firstC=null;
  for(var d2=90.0;d2>=0;d2-=0.1){
    var c2=at(S.e1.x,S.e1.y-d2);
    if(c2>0){ if(firstC===null)firstC=d2; thrC=d2; }
  }
  out.thrC=(thrC===null)?null:+thrC.toFixed(2);
  out.firstC=(firstC===null)?null:+firstC.toFixed(2);
  /* ---------- D 硬按进去：可见间隙随压入量 ---------- */
  out.press=[];
  var pushes=[-8,-4,0,2,4,6,10,20,40];
  for(var pi=0;pi<pushes.length;pi++){
    var push=pushes[pi];
    var tx=S.e1.x+BOX.hw-push;                 /* push=0 ⇒ 物体墨迹面正好在 e1 */
    var cmp=at(tx,S.e1.y);
    var drawEndX=S.e1.x-cmp;                   /* drawSpring 把这一端沿轴向内缩 cmp */
    out.press.push({push:push,cmp:+cmp.toFixed(3),
                    visGap:+(((tx-BOX.hw)-drawEndX)).toFixed(3),
                    logicDist:+(((tx-BOX.hw)-S.e1.x)).toFixed(3)});
  }
  return out;
}"""


def main():
    """★可传参：`python _diag_r143j_cap.py backups/xxx.html` —— 用来跑**改前基线负对照**
    （必须照样报出幻影 5.00 / 13.13 px，否则说明这把尺子是瞎的）。"""
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("target = %s" % tgt)
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        st = pg.evaluate(SETUP)
        print("场景: %s" % st)
        if not st.get("ok"):
            print("R143J_CAP_MEASURED:", False)
            return
        m = pg.evaluate(MEASURE)
        if not m.get("ok"):
            print("量测失败: %s" % m)
            print("R143J_CAP_MEASURED:", False)
            return

        print("-" * 100)
        print("A 弹簧的 Matter 镜像薄板 vs 画出来的线圈")
        print("   薄板：轴向半长 %.2fpx、法向半厚 %.2fpx ；画出来：线圈半厚 %.2fpx"
              "（SPR_AMP %s + SPR_LINE/2 %s）"
              % (m["plate"]["u"], m["plate"]["n"], m["inkHW"], st["SPR_AMP"], st["SPR_LINE"] / 2))
        print("   ⇒ 薄板在墨迹**里面**？ %s（在里面 = 它不会「隔空挡人」）"
              % (m["plate"]["n"] < m["inkHW"]))
        print("   物体那侧：碰撞半宽 %.2f / 墨迹半宽 %s ⇒ 外扩 %.2fpx"
              "（「画多粗撞多粗」的全局约定，各方向一致，不算弹簧的账）"
              % (m["boxHU"], st["boxhw"], m["boxOut"]))
        print("   常量：BND_INK=%s SPR_CAP_W=%s SPR_CAP_T=%s SPR_INK_HW=%.2f SPR_PAD=%s anc=%s"
              % (st["BND_INK"], st["SPR_CAP_W"], st["SPR_CAP_T"], st["SPR_INK_HW"],
                 st["SPR_PAD"], st["anc"]))

        print("-" * 100)
        print("B 端帽【轴向正对自由端】：物体墨迹面离端点 e1 多少 px 时端帽开始吃到")
        print("   阈值 = **%s px**（= 扫描中**最远**还能吃到的间隙）" % m["firstB"])
        print("   ⇒ 看不见的幻影距离 = 阈值 − 物体自身外扩 %.2f = **%.3f px**"
              % (m["boxOut"], (m["firstB"] - m["boxOut"]) if m["firstB"] is not None else -1))
        print("   （改前实测：阈值 7.325 ⇒ 幻影 5.000 = 旧 SPR_CAP_T/2）")

        print("-" * 100)
        print("C 端帽【从侧面靠近自由端】（物体中心与端点同一 x ⇒ 轴向距离 0）")
        print("   阈值 = 物体**中心**离端点 **%s px** 时端帽就吃到" % m["firstC"])
        _lat = (m["firstC"] - st["boxhw"]) if m["firstC"] is not None else None
        print("   ⇒ 物体**墨迹**面离端点 %s px ⇒ 离弹簧**轴线** %s px；"
              "画出来的线圈外缘在 **%.2f px** 处" % (_lat, _lat, m["inkHW"]))
        if _lat is not None:
            print("   ⇒ 墨迹到墨迹的幻影 = %.2f − 线圈半厚 %.2f = **%.3f px**"
                  % (_lat, m["inkHW"], _lat - m["inkHW"]))
        print("   （改前实测：阈值 52.33 ⇒ 幻影 13.13 = 旧 SPR_CAP_W/2 20 + 外扩 2.325 − 9.2）")

        print("-" * 100)
        print("D 硬把物体按向弹簧（模拟用户拖拽；每步重置 `_capCmp` ⇒ 读到的是纯几何）")
        print("   %-8s %-10s %-14s %s" % ("压入px", "cmp", "可见间隙px", "端点→墨迹px"))
        for r in m["press"]:
            print("   %-8.1f %-10.3f %-14.3f %s"
                  % (r["push"], r["cmp"], r["visGap"], r["logicDist"]))

        print("-" * 100)
        print("结论（只报数）：")
        print("  · 薄板（Matter 通道）法向半厚 %.2f vs 线圈墨迹半厚 %.2f ⇒ %s"
              % (m["plate"]["n"], m["inkHW"],
                 "它不背「隔空挡人」的锅" if m["plate"]["n"] < m["inkHW"] else "它比墨迹大！"))
        print("  · 端帽（分析通道）：轴向阈值 %s px、侧面阈值 %s px ⇒ 幻影 %.3f / %s px。"
              % (m["thrB"], m["thrC"],
                 (m["firstB"] - m["boxOut"]) if m["firstB"] is not None else -1,
                 ("%.3f" % (_lat - m["inkHW"])) if _lat is not None else None))
        print("R143J_CAP_MEASURED:", True)


if __name__ == "__main__":
    main()
