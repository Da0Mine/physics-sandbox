# -*- coding: utf-8 -*-
"""_diag_r345_qcharge.py —— 只量不改：q 电荷的两条取值路径到底哪条坏。

背景：用户 2026-10-02「已复现 q 无法正常赋予物体电荷数值问题」，录屏
`rec_2026-10-02-08-45-29.json` 的动作序列是：
    拖出 q → 右键某个 `DIV.char q` → 菜单「参数」→ 改数值 → 关闭 → 再赋予。
而 `_diag_r322_vparam.py` 的 **W1 判据**已经把「面板(dock)单例的数值**不**写回」锁成契约
（用户上一轮：「改一个字符 v 的值，怎么后面拖出来所有的 v 里面数值都变了？」）。
⇒ 两条路径的语义**不同**，必须分别量：

  Q1 **世界实例路径**（把 q 拖到画布 → 右键**它** → 参数 → 改值 → 再把它赋予物体）
     ⇒ 期望 `B.charge` 拿到改后的值。（若这条坏，就是真 bug）
  Q2 **面板模板路径**（右键**面板里那个 q** → 改值 → 之后从面板新拖一个 q 去赋予）
     ⇒ 按 W1 契约，新拖出的克隆**不带**面板上改的值（拿默认 1）。
        这条正是用户看到「无法赋予电荷数值」的最可能来源。

用法：`python _diag_r345_qcharge.py [html]`
"""
import os
import sys

from _harness import Suite

TARGET = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") \
    else os.environ.get("R345_HTML", "index.html")

# ---- Q1：世界实例路径（复刻「右键那个字符 → 参数 → 写数值」的产品调用） ----
JS_Q1 = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  var B=mkBoundary(shapeOutline('rect',480,320,620,420).pts,{shape:'rect',closed:true});
  if(!B)return null;
  B.wFrict=null;
  /* 造一个「拖到画布上的 q」——正是 gdDown 克隆分支做的事（拷贝 dock 模板的字段） */
  var q=GD('q');
  q.state='free';q.cat=1;q.wx=560;q.wy=460;q.vx=0;q.vy=0;
  if(freeL.indexOf(q)<0)freeL.push(q);
  placeLetter(q);
  /* 右键它 ⇒ 产品的 promoteFreeLetter + openParams(B,d) */
  var hb=promoteFreeLetter(q);
  if(!hb)return {err:'promoteFreeLetter 返回空'};
  paramBody=hb; paramLetter=q;                 // = openParams 里那两行
  var dn=document.createElement('div');
  /* 模拟面板输入框提交：走产品同一条 applyParam */
  applyParam(hb,PARAM_DEFS['qcharge'],5);
  var onLetter=q.qCharge, onHost=hb.qCharge;
  /* 再把它赋予物体（产品同一条 giveFromLetter） */
  giveFromLetter(B,q);
  return {letterQ:onLetter,hostQ:onHost,bodyCharge:B.charge,
          chargeBefore:(B.charge||0)};
}"""

# ---- Q2：面板模板路径（★走产品真实的 gdDown 克隆分支，不在探针里手工拷字段） ----
JS_Q2 = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var k=freeL.length-1;k>=0;k--){if(freeL[k]!==qO){killLetter(freeL[k]);freeL.splice(k,1);}}
  /* 面板 q 右键：dock 分支造临时宿主 → openMenu(B2,qO) → 参数 → 写数值 */
  var B2=promoteFreeLetter(qO);
  var bi=bodies.indexOf(B2); if(bi>=0)bodies.splice(bi,1);
  paramBody=B2; paramLetter=qO;
  var before=(qO.qCharge===undefined)?null:qO.qCharge;
  applyParam(B2,PARAM_DEFS['qcharge'],7);
  var afterDock=(qO.qCharge===undefined)?null:qO.qCharge;
  /* ★从面板拖出：调**产品自己的** gdDown(qO)，它内部走 GD() 造克隆 + 拷贝 + charDefFill */
  var rp=qO.el.getBoundingClientRect();
  var cx=rp.left+rp.width/2, cy=rp.top+rp.height/2;
  var nL0=freeL.length;
  gdDown({button:0,clientX:cx,clientY:cy,pointerType:'mouse',
          preventDefault:function(){},stopPropagation:function(){}},qO);
  /* ★克隆**不进 freeL**（gdDown 只把它设成 grab.obj，落点时才入 freeL）⇒ 从 grab 取 */
  var clone=(grab&&grab.kind==="letter")?grab.obj:null;
  var cloneQ=(clone&&clone.qCharge!==undefined)?clone.qCharge:null;
  var B=mkBoundary(shapeOutline('rect',480,320,620,420).pts,{shape:'rect',closed:true});
  if(B&&clone){B.wFrict=null;giveFromLetter(B,clone);}
  grab={kind:'none'};
  return {dockBefore:before,dockAfter:afterDock,cloneQ:cloneQ,
          cloneCh:clone?clone.ch:null,newLetters:freeL.length-nL0,
          bodyCharge:B?B.charge:null};
}"""


def main():
    with Suite(viewport=(1400, 900), html=TARGET) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(1000)
        print("=== q 电荷两条取值路径（%s）===" % TARGET)
        r1 = pg.evaluate(JS_Q1)
        print("  Q1 世界实例路径:", r1)
        if r1 and r1.get("err"):
            print("     ✗ %s" % r1["err"])
        else:
            print("     → 字符 qCharge=%s  宿主 qCharge=%s  ⇒ 物体 B.charge=%s"
                  % (r1.get("letterQ"), r1.get("hostQ"), r1.get("bodyCharge")))
        r2 = pg.evaluate(JS_Q2)
        print("  Q2 面板模板路径:", r2)
        if r2:
            print("     → 面板单例写回后 qCharge=%s；新拖出的克隆 qCharge=%s ⇒ 物体 B.charge=%s"
                  % (r2.get("dockAfter"), r2.get("cloneQ"), r2.get("bodyCharge")))
        F=[]
        def chk(name,cond,info=""):
            print(("  OK   " if cond else "  FAIL ")+name+(("  "+info) if info else ""))
            if not cond:F.append(name)
        chk("Q1 世界实例路径：在**那个字符**上改 q 电荷 ⇒ 落到物体上的值就是它",
            bool(r1) and abs((r1.get("bodyCharge") or 0)-5)<1e-9,
            "B.charge=%s（应 5）"%(r1.get("bodyCharge") if r1 else None))
        chk("Q2 面板模板路径：在**面板 q** 上改电荷 ⇒ 之后拖出的克隆带着它",
            bool(r2) and abs((r2.get("cloneQ") or 0)-7)<1e-9,
            "cloneQ=%s（应 7）"%(r2.get("cloneQ") if r2 else None))
        chk("Q3 落到物体上的电荷 = 面板上设的值",
            bool(r2) and abs((r2.get("bodyCharge") or 0)-7)<1e-9,
            "B.charge=%s（应 7）"%(r2.get("bodyCharge") if r2 else None))
        chk("Q4 ★W1 契约保持：面板单例 qO.qCharge 仍**不被**写回",
            bool(r2) and r2.get("dockAfter") is None and r2.get("dockBefore") is None,
            "dockBefore=%s dockAfter=%s"%(r2.get("dockBefore"),r2.get("dockAfter")))
        en=[x for x in s.pageerrors if 'ResizeObserver' not in x]
        chk("Q5 全程无 JS 异常", not en, str(en[:2]))
        print("pageerrors:", en[:3])
    print("R345_ALL_OK:", not F)
    return 0


if __name__ == "__main__":
    sys.exit(main())