# -*- coding: utf-8 -*-
"""R143-h 验收：① 弹簧吸附不再改写长度 ② 存档「覆盖」按钮 + 同名拒收。

用户逐字（2026-10-15）：
  · 「还有就是为什么现在这个弹簧都无法挂在物体上了，往那边会把物体隔空推开，隔着一段距离就
     吸附上了，虚空吸附了」
  · 「还有你看这又是什么bug，一连上弹簧就突然猛冲出去，这点压缩量也没这么大的推力啊」
  · 「还有就是在存档页面每个存档后面加一个覆盖的按钮，就是将现在的覆盖这个存档记录，
     相当于延续这个的命名」
  · 「还有，不能同时命名两个相同的存档」

① 弹簧的根因（**实测**，不是推的）：吸附时把**端点瞬移到宿主表面** ⇒ 弹簧**长度被吸附改写**
   ⇒ 凭空冒出一段弹力 ⇒ ①把物体推开 ②猛冲。
   实测（`_tmp_probe_anchor_step.py`，场景照抄 `rec_2026-10-15-02-25-14.json` 的 frame 489）：
     · 吸附这一步的 e1 位移：改前 **14.68px** → 改后 **0.00px**
     · 吸附后 +60ms 的冲量：改前 vx **−64.4** → 改后 **−17.9**
   修法：端点**在宿主内部**时只记锚点、**不搬端点**；端点在外时仍吸到表面（保留 R61 的手感）。
   ★这是**老 bug**：改前基线 R143d / R143-e 同样复现（−1179 / 0→1159 px/s）。
   ★只对普通弹簧/轻绳（`kind==='S'` 且非铰链）生效 —— 铰链有 R105-1「锚点必须落在碰撞面上」。

② 存档：每行加「覆盖」（用当前场景原位替换、**名字沿用原来的**）；保存/重命名**拒收同名**，
   导入走**自动加后缀**（批量操作不能拒收，否则静默丢数据）。

末行：`R143H_ALL_OK: True/False`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ---------------------------------------------------------------- ① 弹簧夹具（照抄录屏 frame 489）
SPR_FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE='uni';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  function rect(cx,cy,hw,hh){return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                                               {shape:'poly',closed:true});}
  var W0=rect(cfg.w0x,cfg.w0y,130,9);
  if(!W0)return {err:'no-W0'};
  W0.th=Math.PI/2;
  try{if(W0.mb)Matter.Body.setAngle(W0.mb,Math.PI/2);}catch(e){}
  W0.fixed=true; try{if(W0.mb)Matter.Body.setStatic(W0.mb,true);}catch(e){}
  var W1=rect(cfg.w1x,cfg.w1y,39.75,25);
  if(!W1)return {err:'no-W1'};
  var S=makeSpring(cfg.e0x,cfg.e0y,cfg.e1x,cfg.e1y);
  if(!S)return {err:'no-spring'};
  S.len=cfg.len;
  S.anc[0]={B:W0};
  if(typeof springAnchorOffset==='function')springAnchorOffset(S,0);
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  window.__S=S;window.__W0=W0;window.__W1=W1;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  return {ok:true};
}"""

# 把 W1 摆到吸附前的位置 → 直接调吸附入口 → 前后各读一次
SPR_ATTACH = r"""(cfg)=>{
  var S=window.__S,W1=window.__W1;
  function snap(){
    return {w1:[+W1.x.toFixed(2),+W1.y.toFixed(2)],
            e1:[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)],
            cur:+(S.cur||0).toFixed(2),len:S.len,
            anc:[!!S.anc[0],!!S.anc[1]],
            ox1:S.anc[1]?S.anc[1].ox:null,oy1:S.anc[1]?S.anc[1].oy:null};
  }
  try{Matter.Body.setPosition(W1.mb,{x:cfg.wx,y:cfg.wy});W1.x=cfg.wx;W1.y=cfg.wy;}catch(e){}
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  /* ★R143-i：**离宿主表面多远**（= 端点 ↔ hostClosestPoint），吸附前后各量一次。
     这条比「e1 有没有动」有牙：R143-h 的 A2 钉的是「不许动」，而 R143-i 的需求恰恰
     是「动到表面上去」—— 两轮规格变了，判据跟着换口径（见下方 A2 的说明）。 */
  function surf(){
    var q=null;try{q=hostClosestPoint(W1,S.e1.x,S.e1.y);}catch(e){}
    return q?Math.hypot(S.e1.x-q.x,S.e1.y-q.y):-1;
  }
  var before=snap(),surf0=surf();
  var dd=distToHost(W1,S.e1.x,S.e1.y);
  var inside=(typeof hostInsideInk==='function')?hostInsideInk(W1,S.e1.x,S.e1.y):null;
  if(typeof springTryAnchorByHost==='function')springTryAnchorByHost(W1);
  var after=snap(),surf1=surf();
  var de=Math.hypot(after.e1[0]-before.e1[0],after.e1[1]-before.e1[1]);
  var dw=Math.hypot(after.w1[0]-before.w1[0],after.w1[1]-before.w1[1]);
  return {before:before,after:after,de:+de.toFixed(3),dw:+dw.toFixed(3),
          dcur:+(after.cur-before.cur).toFixed(3),dist:+dd.toFixed(2),inside:inside,
          surf0:+surf0.toFixed(3),surf1:+surf1.toFixed(3)};
}"""

SPR_TAIL = r"""()=>{
  var S=window.__S,W1=window.__W1;
  return {w1:[+W1.x.toFixed(2),+W1.y.toFixed(2),+(W1.vx||0).toFixed(2),+(W1.vy||0).toFixed(2)],
          cur:+(S.cur||0).toFixed(2),len:S.len,
          e1:[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)]};
}"""

# ---------------------------------------------------------------- ② 存档
SCN_RESET = r"""(names)=>{
  try{localStorage.removeItem(window.__scn.key);}catch(e){}
  window.openScenes();
  var res=[];
  for(var i=0;i<names.length;i++)res.push(window.__scn.save(names[i]));
  window.openScenes();
  return {ok:res.map(function(r){return r.ok;}),errs:res.map(function(r){return r.err||null;}),
          n:window.__scn.list().length};
}"""

SCN_ROWS = r"""()=>{
  var rows=document.querySelectorAll('.scnit'),out=[];
  for(var i=0;i<rows.length;i++){
    var bs=rows[i].querySelectorAll('.scnib'),t=[];
    for(var j=0;j<bs.length;j++)t.push(bs[j].textContent);
    out.push({name:(rows[i].querySelector('.scnnm')||{}).textContent||'',btns:t,
              w:Math.round(rows[i].getBoundingClientRect().width)});
  }
  var lst=document.getElementById('scnlist');
  return {rows:out,overflow:lst.scrollWidth>lst.clientWidth+1,
          msg:(document.getElementById('scnimp')||{}).textContent||''};
}"""

SCN_DUP = r"""()=>{
  var a=window.__scn.save('重名测试');
  var b=window.__scn.save('重名测试');
  var L=window.__scn.list();
  var rn=window.__scn.rename(L[L.length-1].id,'重名测试');      // 改成已有名字 ⇒ dup
  var self=window.__scn.rename(L[0].id,L[0].name);              // 改成自己原名 ⇒ 允许
  return {ok1:a.ok,ok2:b.ok,err2:b.err||null,dupRename:rn.err||null,
          selfOk:self.ok,selfErr:self.err||null,n:L.length,
          names:L.map(function(x){return x.name;})};
}"""

# 覆盖：先造「有内容」的当前场景，再覆盖，检查「条数不变 / 名字不变 / 内容变成当前场景」
SCN_OVR = r"""()=>{
  var L0=window.__scn.list();
  var it=L0[0],id=it.id,nm0=it.name,t0=it.t,sig0=it.sig,n0=L0.length;
  // 造一个有内容的当前场景（空场景覆盖空场景看不出差别）
  mkBoundary([[700-30,300-20],[700+30,300-20],[700+30,300+20],[700-30,300+20]],
             {shape:'rect',closed:true});
  var want=window.__scn.sig(window.__scn.frame());
  var r=window.__scn.overwrite(id);
  var L1=window.__scn.list();
  var it2=null;for(var i=0;i<L1.length;i++)if(L1[i].id===id)it2=L1[i];
  return {ok:r.ok,retName:r.name,
          nSame:L1.length===n0,nameSame:it2&&it2.name===nm0,idSame:!!(it2&&it2.id===id),
          tChanged:!!(it2&&it2.t!==t0),sigChanged:!!(it2&&it2.sig!==sig0),
          sigIsNow:!!(it2&&it2.sig===want),
          orderSame:L1[0].id===id};
}"""

SCN_IMP = r"""()=>{
  /* 导入一条与已有**同名**、但**内容不同**的记录 ⇒ 必须自动加后缀，
     不能拒收（拒收 = 静默丢数据），库里也不许出现两条同名。 */
  // ① 先造一个有内容的当前场景（空帧会被 importApply 记 bad 丢掉，那样测不到东西）
  mkBoundary([[700-30,300-20],[700+30,300-20],[700+30,300+20],[700-30,300+20]],
             {shape:'rect',closed:true});
  var cur=window.__scn.frame();
  var L=window.__scn.list();
  var one=L[0];
  // ② 组一个「本产品导出包」格式（scnImportParse 只认 scene-archive / 裸数组 / 单帧）
  var payload={kind:'scene-archive',
               items:[{name:one.name,sig:'R143H_NEVER_SAME_'+one.id,t:Date.now(),frame:cur}]};
  var parsed=window.__scn.importParse(JSON.stringify(payload));
  if(!parsed||parsed.err)return {err:'parse:'+(parsed?parsed.err:'null')};
  var r=window.__scn.importApply(parsed.items);
  var names=window.__scn.list().map(function(x){return x.name;});
  var dup=names.filter(function(x){return x===one.name;}).length;
  var suffixed=names.indexOf(one.name+' (2)')>=0;
  return {add:r.add,dupCount:dup,suffixed:suffixed,names:names};
}"""


def main():
    print("=" * 108)
    print("R143-h 验收：弹簧吸附不改写长度 ｜ 存档「覆盖」+ 同名拒收    目标=%s" % HTML)
    print("=" * 108)
    with Suite(html=HTML, viewport=(1432, 751)) as s:
        pg = s.page

        # ============================================== ① 弹簧
        print("-" * 108)
        print("① 弹簧吸附（照抄 rec_2026-10-15-02-25-14.json 的 frame 489 场景）")
        print("-" * 108)
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        fx = pg.evaluate(SPR_FIX, {"w0x": 494.0, "w0y": 552.0, "w1x": 778.47, "w1y": 573.68,
                                   "e0x": 503.0, "e0y": 580.4, "e1x": 616.4, "e1y": 580.4, "len": 110})
        s.chk("A0 前提：夹具建好（竖墙 + 被拖的 rect + 一端连墙的弹簧）", not fx.get("err"),
              "err=%s" % fx.get("err"))
        pg.wait_for_timeout(120)
        a = pg.evaluate(SPR_ATTACH, {"wx": 641.47, "wy": 577.19})
        b, af = a["before"], a["after"]
        print("   吸附前 anc=%s e1=%s cur=%s ｜ 吸附后 anc=%s e1=%s cur=%s ox1=%s"
              % (b["anc"], b["e1"], b["cur"], af["anc"], af["e1"], af["cur"], af["ox1"]))
        print("   distToHost=%.2f（SPR_PAD=15）  端点在宿主内部=%s" % (a["dist"], a["inside"]))
        s.chk("A1 前提：端点确实落在宿主内部、且在 SPR_PAD 内（否则这组是空转）",
              a["inside"] is True and a["dist"] < 15.0,
              "inside=%s dist=%.2f" % (a["inside"], a["dist"]))
        # ★★★R143-i **规格变更**（用户第三轮：「这个也没有被修复」——锚点圆点停在离物体
        #   表面几个 px 的地方 = 「没固定到物体上，有一定距离，虚空吸附」）：
        #   A2 原来钉的是「吸附这一步**不许动端点**」（de<0.05）。那条是 R143-h 当时的
        #   副作用口径 —— 它把「深塞 75px 不许搬」和「浅到 14.68px 也不许搬」混成一件事，
        #   结果锚点被允许停在离表面 14.68px 处（实测 `_diag_r143i_shortdrag.py` 里
        #   短于最小自然长度 110 的场景，锚点停在离表面 **7.13px**，与用户截图量出的
        #   **7.5px** 同量级）。
        #   现在的口径：**吸附的落点必须落在宿主表面上**（= R61 的本义），
        #   而「不许改写长度」由「位移不超过吸附半径 SPR_PAD」来保证 ——
        #   只有**深过 SPR_PAD**（>15px）的塞入才豁免搬动（那段仍在 A4 上验冲量）。
        s.chk("A2 ★★浅层（≤SPR_PAD）吸附后**端点落在宿主表面上**（R143-i 收窄 `_keepIn`）",
              a["surf1"] <= 0.05 and a["de"] <= 15.0,
              "距表面 吸附前=%.2f → 吸附后=%.2f ｜ 位移=%.2fpx（≤SPR_PAD=15）"
              % (a["surf0"], a["surf1"], a["de"]))
        s.chk("A3 吸附真的建立（anc 从单端变双端）", af["anc"] == [True, True], "anc=%s" % af["anc"])
        # 让它自由跑一段：不能被弹飞
        pg.wait_for_timeout(300)
        t = pg.evaluate(SPR_TAIL)
        spd = math.hypot(t["w1"][2], t["w1"][3])
        print("   +300ms W1=%s cur=%s" % (t["w1"], t["cur"]))
        s.chk("A4 ★吸附后自由跑 300ms —— 冲量温和（改前 +60ms 就有 vx −64.4）",
              spd < 40.0, "|v|=%.2f px/s" % spd)

        # 端点**在外部**时仍吸到表面（R61 语义不许被回退）
        # ★★R143-i：这一条原来是**假绿**——旧位形把宿主搬到让端点落在外 **30.85px**（远超
        #   SPR_PAD=15），产品本来就不该吸（`dd<bd` 不成立）；而判据末尾那个
        #   `or ao["dist"] >= 15.0` 又给这种「本来就不吸」的情况开了绿灯 ⇒ 改前也通过。
        #   有牙的位形：端点在宿主**外部但仍在 SPR_PAD 之内**（8.0px），必须吸到表面上。
        #   （宿主左边缘 = wx − 39.75，要让 e1 落在 616.4+8.0 处的边缘 ⇒ wx = 664.15）
        pg.evaluate(SPR_FIX, {"w0x": 494.0, "w0y": 552.0, "w1x": 778.47, "w1y": 573.68,
                              "e0x": 503.0, "e0y": 580.4, "e1x": 616.4, "e1y": 580.4, "len": 110})
        pg.wait_for_timeout(100)
        ao = pg.evaluate(SPR_ATTACH, {"wx": 664.15, "wy": 577.19})
        print("   （外部位形）distToHost=%.2f  e1位移=%.3fpx  inside=%s  距表面 %.2f→%.2f"
              % (ao["dist"], ao["de"], ao["inside"], ao["surf0"], ao["surf1"]))
        s.chk("A5 ★端点**在宿主外部但在 SPR_PAD 内**时**吸到表面**（R61 的手感不许被回退）",
              ao["inside"] is False and ao["dist"] < 15.0 and ao["de"] > 0.5
              and ao["surf1"] <= 0.05,
              "inside=%s dist=%.2f de=%.2f 距表面→%.2f"
              % (ao["inside"], ao["dist"], ao["de"], ao["surf1"]))

        # ============================================== ② 存档
        print("-" * 108)
        print("② 存档「覆盖」按钮 + 同名拒收")
        print("-" * 108)
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        r0 = pg.evaluate(SCN_RESET, ["弹簧实验", "斜面小车", "电学基座"])
        print("   造档 → %s" % r0)
        s.chk("H0 前提：造出 3 条不同名的存档", r0["n"] == 3 and all(r0["ok"]),
              "n=%s ok=%s" % (r0["n"], r0["ok"]))

        rows = pg.evaluate(SCN_ROWS)
        for r in rows["rows"]:
            print("   「%s」 按钮=%s 行宽=%d" % (r["name"], r["btns"], r["w"]))
        s.chk("H1 ★每行有「重命名 / 覆盖 / 加载」三个按钮",
              len(rows["rows"]) == 3 and all(r["btns"] == ["重命名", "覆盖", "加载"] for r in rows["rows"]),
              "rows=%d" % len(rows["rows"]))
        s.chk("H2 行不溢出列表（多一个按钮不会把行撑破）", rows["overflow"] is False,
              "overflow=%s" % rows["overflow"])

        d = pg.evaluate(SCN_DUP)
        print("   同名 → 首次=%s 第二次 ok=%s err=%s ｜ 重命名撞名 err=%s ｜ 改成自己原名 ok=%s"
              % (d["ok1"], d["ok2"], d["err2"], d["dupRename"], d["selfOk"]))
        s.chk("H3 ★保存同名 ⇒ 拒绝（err='dup'）且**不新增**条目",
              d["ok1"] is True and d["ok2"] is False and d["err2"] == "dup" and d["n"] == 4,
              "n=%s err2=%s" % (d["n"], d["err2"]))
        s.chk("H4 ★重命名撞别人名字 ⇒ 拒绝（err='dup'）", d["dupRename"] == "dup", "err=%s" % d["dupRename"])
        s.chk("H5 重命名成**自己原来的名字** ⇒ 允许（不算冲突）",
              d["selfOk"] is True and d["selfErr"] is None, "ok=%s err=%s" % (d["selfOk"], d["selfErr"]))

        pg.evaluate(SCN_RESET, ["甲档", "乙档"])          # 干净的 2 条
        o = pg.evaluate(SCN_OVR)
        print("   覆盖 → ok=%s retName=%s 条数不变=%s 名字不变=%s 时间更新=%s sig更新=%s sig=当前场景=%s 仍在首位=%s"
              % (o["ok"], o["retName"], o["nSame"], o["nameSame"], o["tChanged"],
                 o["sigChanged"], o["sigIsNow"], o["orderSame"]))
        s.chk("H6 ★点「覆盖」⇒ 条数不变、**名字沿用原来的**（用户要的「延续命名」）",
              o["ok"] and o["nSame"] and o["nameSame"] and o["idSame"],
              "nSame=%s nameSame=%s idSame=%s" % (o["nSame"], o["nameSame"], o["idSame"]))
        s.chk("H7 ★覆盖后**内容换成当前场景**（sig 更新且等于当前帧签名）、顺序不变、时间刷新",
              o["sigChanged"] and o["sigIsNow"] and o["orderSame"] and o["tChanged"],
              "sigChanged=%s sigIsNow=%s tChanged=%s" % (o["sigChanged"], o["sigIsNow"], o["tChanged"]))

        imp = pg.evaluate(SCN_IMP)
        print("   导入同名 → %s" % imp)
        s.chk("H8 ★导入同名**自动加后缀**（不拒收、不丢数据、库里不出现重名）",
              (not imp.get("err")) and imp.get("add") == 1
              and imp.get("dupCount") == 1 and imp.get("suffixed") is True,
              "err=%s add=%s dup=%s suffixed=%s" % (imp.get("err"), imp.get("add"),
                                                    imp.get("dupCount"), imp.get("suffixed")))

        s.chk("H9 全程无 JS 异常", not s.pageerrors, "pageerrors=%s" % s.pageerrors[:2])
        print("R143H_ALL_OK:", not s.failed)
        if s.failed:
            print("FAILED:", s.failed)


if __name__ == "__main__":
    main()
