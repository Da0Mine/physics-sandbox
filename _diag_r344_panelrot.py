# -*- coding: utf-8 -*-
"""_diag_r344_panelrot.py —— R132-9m 四条修复的守卫（面板槽位 / 面板标题 / 高中旋转锁 / v 叠加）。

用户原话（2026-10-02 第二批）：
  ② 「双击垃圾桶清屏时，右上角的符号面板会出现一瞬间的错位，就好像刚清屏一瞬间又回到了之前
     符号和下拉按钮重叠的位置，然后又被强行拉回来」
  ④ 「在字符 t 的参数面板里为什么标题写的是物体1，而不是 t？还有没有其他字符也是这样的」
  ⑤ 「高中模式下，怎么器件杆还是只能旋转那几个角度？是不是没和弹簧分清楚？」
  ⑥ 「字符 v 赋予物体速度好像是直接赋予速度啊，但是我要的是相加（第二次再加 6，而不是改变为 6）」

判据
  B1 槽位真源唯一：`sortPanel()` 之后（= 清屏那一刻的中间态）**第 1 行第 4 格必须为空** ——
     那一格是 `#panelToggle` 下拉把手的位置，字符落进去就是用户看到的「重叠」。
     旧版 `dockSlotEl` 按「每行 4 个」摆 ⇒ 第 4 个字符（a）必落此格 ⇒ 必红。
  B2 参数面板标题：对**字符**（t / q / v / m）打开参数面板，标题应为 `<字符> · 参数`，
     不应是「物体N · 参数」。
  B3 高中模式旋转锁只作用于**真弹簧**：高中模式下把器件杆（kind T）与绳（kind S+rope）
     转到非 90° 整数倍角 ⇒ 必须成功（旧版全被量化成 4 个方向）。
  B4 v 赋予**叠加**：同一物体连续两次赋 v=6 ⇒ Matter 速度增量 = 2×6/60（旧版只有 1×6/60）。
"""
import math
import os
import sys

from _harness import Suite, ensure_panel_open

TARGET = os.environ.get("R344_HTML", "index.html")

# ---------------- B1：槽位真源 ----------------
JS_B1 = r"""()=>{
  // 把面板恢复成「全部字符都在 dock」的状态，再走一次产品自身的 sortPanel()
  var canon=[mO,M2O,gO,aO,vO,rO,halfO,muO,cO,GO,tO,BO,EO,qO,IO,kO,xO];
  for(var i=0;i<canon.length;i++){var d=canon[i];if(!d||d.dead)continue;d.state='dock';d.body=null;}
  sortPanel();
  var pan=document.getElementById('panel');
  var bad=[],list=[];
  var kids=pan.children;
  for(var k=0;k<kids.length;k++){
    var e=kids[k];
    var r=parseInt(e.style.gridRowStart||'0',10),c=parseInt(e.style.gridColumnStart||'0',10);
    list.push([e.textContent,r,c]);
    if(r===1&&c===4)bad.push(e.textContent);
  }
  return {bad:bad,list:list,
          fns:{dock:typeof dockSlotEl,fix:typeof fixPanelSlot}};
}"""

# ---------------- B2：面板标题（走产品真实右键→参数路径） ----------------
JS_B2_SETUP = r"""(ch)=>{
  window.__t=(function(){
    var canon={'m':mO,'M':M2O,'g':gO,'a':aO,'v':vO,'r':rO,'\u00bd':halfO,'\u03bc':muO,
               'c':cO,'G':GO,'t':tO,'B':BO,'E':EO,'q':qO,'I':IO,'k':kO,'x':xO};
    return canon[ch]||null;
  })();
  if(!window.__t)return null;
  var el=window.__t.el;
  var r=el.getBoundingClientRect();
  return {x:r.left+r.width/2,y:r.top+r.height/2,title:(document.querySelector('.params .ptitle')||{}).textContent||''};
}"""

JS_B2_READ = r"""()=>{
  var pb=document.getElementById('pbox');
  return {on:!!(pb&&pb.classList.contains('on')),
          title:(document.querySelector('.params .ptitle')||{}).textContent||'',
          rows:(document.querySelectorAll('#prows > .prow')||[]).length};
}"""

# ---------------- B3：高中模式旋转锁只作用于真弹簧 ----------------
JS_B3 = r"""(kind)=>{
  /* 造一个物体并把旋转手柄驱动到 37°（既不是 90° 整数倍、也远离吸附带 8°）。
     走的是产品真实路径：设置 grab={kind:'rot'} 后调用 pointermove 的同一条代码。 */
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  window.__oldMode=PHYS_MODE; PHYS_MODE='high';
  var B;
  if(kind==='rod'){
    B=BODY(560,420); B.kind='T'; B.len=170; B.e0={x:560,y:420}; B.e1={x:730,y:420};
    B.th=0;B.hw=85;B.hh=6;
  }else{
    B=makeRope(520,420,680,420);
  }
  window.__RB=B;
  /* ★★必须驱动**产品真实的 pointermove 处理链**（`DD.addEventListener('pointermove',…)`
   *   里那条 `grab.kind==='rot'` 分支）—— 绝不能在探针里重写门控公式，否则产品怎么改都绿
   *   （首版就是这样，对「修复前」也全绿 ⇒ 没牙，已修）。
   *   做法：建好物体 → 按产品契约摆一个 `grab={kind:'rot',…}` → 派发 PointerEvent
   *   （clientX/Y 落在与按下点夹角 37° 的位置）→ 读**端点/朝向**的真值。 */
  var s=tAnchor(B);
  var ax=s.x+200, ay=s.y;                       // 按下点（0°）
  grab={kind:'rot',obj:B,th0:0,a0:0,lx:ax,ly:ay,t:performance.now(),start:{x:ax,y:ay}};
  var a=37*Math.PI/180;
  var px=s.x+Math.cos(a)*200, py=s.y+Math.sin(a)*200;
  DD.dispatchEvent(new PointerEvent('pointermove',
    {clientX:px,clientY:py,bubbles:true,pointerId:1,pointerType:'mouse',buttons:1}));
  grab={kind:'none'};
  return 1;
}"""

JS_B3_READ = r"""()=>{
  var B=window.__RB;
  var deg;
  if(B.kind==='S'){                       /* 绳/弹簧：朝向从两端派生，必须量端点 */
    deg=Math.atan2(B.e1.y-B.e0.y,B.e1.x-B.e0.x)*180/Math.PI;
  }else{
    deg=(B.th||0)*180/Math.PI;
  }
  var q=Math.round(deg/90)*90;
  return {deg:deg,isMult90:Math.abs(deg-q)<1e-6};
}"""

# ---------------- B4：v 赋予叠加 ----------------
JS_B4 = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  var B=mkBoundary(shapeOutline('rect',500,300,580,360).pts,{shape:'rect',closed:true});
  if(!B)return null;
  window.__VB=B;
  Matter.Body.setStatic(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  var L={ch:'v',vGive:6,vAng:0};            // 6 px/s 水平向右
  giveFromLetter(B,L);
  var v1=Matter.Body.getVelocity(B.mb);
  giveFromLetter(B,L);
  var v2=Matter.Body.getVelocity(B.mb);
  return {v1x:v1.x,v2x:v2.x,
          v1pxs:v1.x*60,v2pxs:v2.x*60};
}"""


def main():
    with Suite(viewport=(1400, 900), html=TARGET) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(1000)
        print("=== R132-9m 四条修复守卫（%s）===" % TARGET)

        # ---- B1 ----
        r1 = pg.evaluate(JS_B1)
        print("  B1 槽位：第1行第4格被占用的字符 =", r1["bad"] or "无")
        print("     全部槽位 =", r1["list"])
        s.chk("B1 sortPanel() 后第 1 行第 4 格必须为空（那是 #panelToggle 的位置）",
              not r1["bad"], "被占: %s" % (r1["bad"] or "无"))

        # ---- B2 ----
        # ★★R136：面板**两版初始都收起**（用户拍板「电脑版也默认收起」）⇒ B2 用**真实鼠标
        #   右键**面板字符，必须先展开面板，否则字符 rect 在视口上方 ⇒ 右键打在窗口外 ⇒
        #   B2 假红。B1 量的是内联 grid 槽位（与几何无关），不受影响。
        ensure_panel_open(pg)
        for ch in ("t", "q", "v"):
            st = pg.evaluate(JS_B2_SETUP, ch)
            if st is None:
                s.chk("B2 字符 %s 面板标题" % ch, False, "取不到面板字符元素"); continue
            # 真右键 → 菜单 → 参数
            pg.mouse.move(st["x"], st["y"])
            pg.wait_for_timeout(60)
            pg.mouse.click(st["x"], st["y"], button="right")
            pg.wait_for_timeout(120)
            it = pg.query_selector('.menu-item[data-act="param"]')
            if it is None:
                s.chk("B2 字符 %s 面板标题" % ch, False, "右键菜单里没有『参数』项"); continue
            it.click()
            pg.wait_for_timeout(160)
            rd = pg.evaluate(JS_B2_READ)
            print("     字符 %s：面板 on=%s 标题=%r 行数=%s" % (ch, rd["on"], rd["title"], rd["rows"]))
            s.chk("B2 字符 %s 的参数面板标题应为「%s · 参数」" % (ch, ch),
                  rd["on"] and rd["title"].startswith(ch + " · "),
                  "实测 title=%r" % rd["title"])
            pg.keyboard.press("Escape")
            pg.evaluate("()=>{try{closeParams();}catch(e){};try{closeMenu();}catch(e){}}")
            pg.wait_for_timeout(60)

        # ---- B3 ----
        for kind in ("rod", "rope"):
            pg.evaluate(JS_B3, kind)
            pg.wait_for_timeout(60)
            r3 = pg.evaluate(JS_B3_READ)
            print("  B3 %-4s 目标角=%.3f°  是90°整数倍=%s" % (kind, r3["deg"], r3["isMult90"]))
            s.chk("B3 高中模式下 %s 可转到非 90° 整数倍（锁只作用于真弹簧）" % kind,
                  not r3["isMult90"], "实测 %.3f°" % r3["deg"])

        # ---- B4 ----
        r4 = pg.evaluate(JS_B4)
        if r4 is None:
            s.chk("B4 v 赋予叠加", False, "建体失败")
        else:
            print("  B4 第一次赋 v=6 ⇒ %.4f px/s；第二次 ⇒ %.4f px/s（期望 12）"
                  % (r4["v1pxs"], r4["v2pxs"]))
            s.chk("B4 两次赋 v=6 应叠加为 12 px/s（不是覆盖成 6）",
                  r4["v2pxs"] > 11.0 and abs(r4["v1pxs"] - 6.0) < 0.5,
                  "v1=%.4f v2=%.4f" % (r4["v1pxs"], r4["v2pxs"]))

        s.chk("B5 全程无 JS 异常", not s.pageerrors,
              str([x for x in s.pageerrors if 'ResizeObserver' not in x][:2]))
        print("\npageerrors:", [x for x in s.pageerrors if 'ResizeObserver' not in x][:3])
    print("R344_ALL_OK:", not s.failed)
    return 0


if __name__ == "__main__":
    sys.exit(main())