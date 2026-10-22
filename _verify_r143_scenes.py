# -*- coding: utf-8 -*-
"""_verify_r143_scenes.py —— R143「存档」的守卫（**全部走真鼠标/真键盘**，不合成事件喂监听器）。

被验收的是用户 2026-10-14 那段原话的每一条：
  「在左上角的设置按钮右边增加一个保存的按钮，点击后打开存档界面，里面分别可以保存当前界面，
    加载以前保存的界面，导出数据，导入数据，保存的界面可以命名，以前保存的也可以重命名，
    你看怎么排版美观简洁 / 在右上角有一个问号的解释，"保存后仅保存在当前浏览器，切换浏览器请
    导出数据" / 每次导出数据可以选择导出哪几个，也可以全选，导入数据会自动识别相同模板，避免
    重复，删除时也可以多选或者全选删除」

判据：
  S1  「保存」按钮**在「设置」右边**（同排相邻），点击后存档弹层真的打开
  S2  走真 UI 保存（填名 → 点「保存当前界面」）⇒ 列表出现且名字正确；`localStorage` 已落库
  S3  右上角 `?` 点开 ⇒ 说明文案**逐字等于**用户给的那句；再点收起
  S4  重命名（点「重命名」→ 改字 → Enter）⇒ 名字变了**且已落库**
  S5  加载：先用另一个场景覆盖画布，再点「加载」⇒ **逐项还原**（体数/类型/坐标/长度/锚点/字形类型+偏移）
  S6  多选：勾 2 条 ⇒ 计数「2 项已选」；点「全选」⇒ 全勾且计数 == 总数
  S7  导出：**只带勾选的**（`__scn.payload` 读，不触发下载）
  S8  导入去重：包里放「1 条已有 + 1 条重复 + 1 条新」⇒ **加 1 跳 2**（"自动识别相同模板"）
  S9  删除需**二次确认**：第一次点只上膛（按钮文案变「确认删除 N 个」，**条数不变**），再点才删
  S10 持久化：整页 reload 后存档仍在
  S11 全程无 pageerror

用法：/d/python3.12.1/python.exe -u _verify_r143_scenes.py [html]
末行：`R143SCENES_ALL_OK: True/False`
★负对照（L071）：拿改前备份 `backups/index_20261014_R143_pre_scenes.html` 跑 ⇒ S1 起全红
  （那时既没有按钮也没有 `__scn`），证明本尺子不是恒真。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
HELP_TEXT = "保存后仅保存在当前浏览器，切换浏览器请导出数据"

# 造一个"有内容"的场景：两个 W 体（其一带质量字母 + 公式字母，偏移是刻意非零的）、
# 弹簧（两端锚住）、轻绳、杆、场源 q、一个自由字母。
BUILD = r"""
(seed)=>{
  TIME_SCALE=0;                       /* 冻住物理：让"存/读"两次快照可比 */
  ensureMatter();clearAll();freeL.length=0;
  var B1=mkBoundary([[300,300],[380,300],[380,360],[300,360]],{closed:true,shape:'poly'});
  var B2=mkBoundary([[520,300],[580,300],[580,350],[520,350]],{closed:true,shape:'poly'});
  if(B1){
    B1.mem=B1.mem||[];B1.mem.length=0;
    var gm=GD('m');gm.pop=0;gm.body=B1;gm.inBody=true;gm.sx=0;gm.sy=0;B1.massG=gm;
    var gr=GD('r');gr.pop=0;gr.body=B1;gr.inBody=true;gr.sx=26;gr.sy=-6;B1.mem.push(gr);
    B1.glyphs=[gm,gr];
  }
  if(B1&&B2){var SP=makeSpring(380,320,520,320);
    if(SP){SP.anc[0]={B:B1,ox:0,oy:0};SP.anc[1]={B:B2,ox:0,oy:0};refreshSpringGeom(SP);}}
  makeRope(380,420,520,430);
  makeRod(300,520,0,0);
  var FQ=spawnField('q',700,300,0,0); if(FQ)FQ.charge=2;
  /* ★★R143-g（用户 bug：存档→读档后弹簧拉力变得很小）——夹具里原来**所有物体都是 th=0**
     ⇒ 「读档把姿态转了 2a」这一类错，53 条判据一条都看不见（`SNAP` 既不记 `th` 也不记世界顶点）。
     这里各补一个**转过角**的载体，位置挑在不打扰任何既有判据的空位（980/1000 一带原来空着）：
       · 手绘 poly 转过 90°（用户报的那块板就是这一类）；
       · E 场源转过 45°（它的朝向 `B.th` 就是场方向）。 */
  var BR=mkBoundary([[980-130,300-9],[980+130,300-9],[980+130,300+9],[980-130,300+9]],
                    {closed:true,shape:'poly'});
  if(BR){if(BR.mb)Matter.Body.setAngle(BR.mb,Math.PI/2);BR.th=Math.PI/2;}
  var FE=spawnField('E',1000,560,0,0);
  if(FE){FE.th=45*Math.PI/180;if(FE.mb)Matter.Body.setAngle(FE.mb,FE.th);}
  /* ★★用户 2026-10-14 报的三个缺陷，全部要**常驻判据**：地面器件（gnd）/ 传送带（belt）/
     固定体（fixed）—— 改前它们加载后分别变成"普通木板 / 光板方框 / 松掉的方块"。 */
  var G=makeGround(420,640,260);
  if(typeof makeBelt==='function')makeBelt(760,640);
  var BF=mkBoundary([[560,260],[620,260],[620,300],[560,300]],{closed:true,shape:'poly'});
  if(BF){BF.fixed=true;if(BF.mb)Matter.Body.setStatic(BF.mb,true);}
  /* 参数面板的滑块值 + 质量倍率（用户：「你再检查一下其他的，比如参数这些有没有同步保存」） */
  if(B1){
    B1.param=B1.param||{};B1.param.frict=0.42;B1.param.bounc=0.31;B1.param.mass=3.7;
    B1.wFrict=0.42;B1.wBounc=0.31;B1.mMul=1.8;
    B1._nm='测试块';
  }
  /* ★★用户 2026-10-14 报的「符号的组合体没有正确保存」—— 按产品**真实路径**造一个：
     `BODY()` + `massG` + `refresh()` + `attach()`（与拖拽合并完全同源）。 */
  var dm=GD('m');dm.cat=1;dm.pop=0;dm.state='free';dm.wx=840;dm.wy=480;dm.vx=0;dm.vy=0;
  if(freeL.indexOf(dm)<0)freeL.push(dm);placeLetter(dm);
  var CB=BODY(840,480);dm.pop=0;dm.body=CB;dm.inBody=true;CB.massG=dm;CB.glyphs=[dm];
  refresh(CB);
  var dv=GD('v');dv.cat=1;dv.pop=0;dv.state='free';dv.wx=874;dv.wy=480;dv.vx=0;dv.vy=0;
  if(freeL.indexOf(dv)<0)freeL.push(dv);placeLetter(dv);
  try{if(typeof attach==='function')attach(CB,dv);else giveFromLetter(CB,dv);}catch(e){}
  /* ★★过渡态（用户点名「黑洞召唤到一半 / mc² 爆炸到一半」）—— 照 `stepBlackHole` 用到的形状给 */
  if(seed&&B1){
    B1.bh={stage:0,r:52.5,R:210,t:0.4,age:1.2,spin:0.37,seed:917,dead:false};
    B1.infl=0.42;B1.mc2=1;B1.blastT=0.18;B1.explodeStage=1;
  }
  try{burstParticles(700,360,18,1);}catch(e){}
  /* ★★非零速度（用户：用 `t` 暂停后保存，速度必须留住）—— 含 static/fixed 体（它们只靠 B.vx/vy） */
  for(var vi=0;vi<bodies.length;vi++){
    var VB=bodies[vi];
    VB.vx=137.5;VB.vy=-64.25;VB.om=1.75;
    if(VB.mb&&!VB.mb.isStatic){
      try{Matter.Body.setVelocity(VB.mb,{x:137.5/60,y:-64.25/60});
        Matter.Body.setAngularVelocity(VB.mb,1.75/60);}catch(e){}
    }
  }
  if(seed){
    var da=GD('a');da.cat=1;da.pop=0;da.state='free';da.wx=760;da.wy=560;da.vx=88.5;da.vy=-33.25;
    if(freeL.indexOf(da)<0)freeL.push(da);placeLetter(da);
  }
  /* ★★全局重力（用户 2026-10-14 让"**全量**检查"，这是量出来的残留缺口）：
     `g` 控件的「重力」参数在**产品里改的就是全局 `GRAV`**（`applyParam` 的 key==='grav' 分支，
     R71⑬ 的注释写明：g 的参数不再写进本体，而是改**全局**），而面板显示读的是 `B.param.grav`
     （`paramV` 的兜底分支）⇒ 存档原来只还原后者 ⇒ 「面板 5200、世界 2600」自相矛盾。
     这里按产品**真实路径**造：给已有的 B1 再挂一个 `g` 字形（其参数面板就会出「重力」行），
     再用 `applyParam` 改重力 —— 与用户拉那个滑块同源。 */
  if(seed&&B1){
    var gg=GD('g');gg.pop=0;gg.body=B1;gg.inBody=true;gg.sx=-26;gg.sy=-6;
    B1.glyphs.push(gg);B1.mem.push(gg);
    try{applyParam(B1,PARAM_DEFS.grav,__GRAV_TEST__);}catch(e){}
  }
  return {n:bodies.length,f:freeL.length};
}
"""
# 夹具里改过的全局重力（非默认 2600 ⇒ 能区分"存了"与"没存"）；见 S19
GRAV_TEST = 5200
BUILD = BUILD.replace("__GRAV_TEST__", str(GRAV_TEST))

SNAP = r"""
()=>{
  var bs=[];
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];if(!B||B.dead)continue;
    var gl=[];
    if(B.glyphs)for(var j=0;j<B.glyphs.length;j++){
      var g=B.glyphs[j];if(!g||g.dead||typeof g.type!=='string')continue;
      gl.push([g.type,+(g.sx||0).toFixed(1),+(g.sy||0).toFixed(1),g===B.massG?1:0]);
    }
    bs.push({k:B.kind||null,x:+((B.x||0)).toFixed(1),y:+((B.y||0)).toFixed(1),
             len:(B.len!=null?+B.len.toFixed(1):null),
             anc:(B.anc?[(B.anc[0]?1:0),(B.anc[1]?1:0)]:null),
             gl:gl,mem:(B.mem?B.mem.length:0),fx:!!B.fixed,q:(B.charge==null?null:B.charge),
             /* ★速度（用户点名要保真）—— 含 static/fixed 体（它们只靠 B.vx/vy 驱动） */
             vx:Math.round((B.vx||0)*100)/100,vy:Math.round((B.vy||0)*100)/100,
             om:Math.round((B.om||0)*1000)/1000,
             /* ★组合体身份：没这些就只是"一堆散字母" */
             mg:(B.massG&&B.massG.type)?B.massG.type:null,
             frac:!!B.frac,hw:Math.round(B.hw||0),hh:Math.round(B.hh||0),
             /* ★过渡态：黑洞召唤中 / mc² 爆炸的各阶段 */
             bh:(B.bh?JSON.stringify(B.bh):null),
             infl:(B.infl==null?null:B.infl),mc2:(B.mc2==null?null:B.mc2),
             blastT:(B.blastT==null?null:B.blastT),
             exp:(B.explodeStage==null?null:B.explodeStage),
             /* ★用户报的三个缺陷全部落在这里：器件身份 / 静态性 / 参数与质量倍率 */
             gnd:!!B.gnd,belt:!!B.belt,conv:(B.conv==null?null:+B.conv),
             st:!!(B.mb&&B.mb.isStatic),
             mu:(B.wFrict==null?null:+B.wFrict),e:(B.wBounc==null?null:+B.wBounc),
             mmul:(B.mMul==null?null:+B.mMul),
             pr:(B.param?JSON.parse(JSON.stringify(B.param)):null)});
  }
  bs.sort(function(a,b){return (a.k+':'+a.x+':'+a.y).localeCompare(b.k+':'+b.x+':'+b.y);});
  var fl=[];
  for(var q=0;q<freeL.length;q++){var L=freeL[q];if(!L||L.dead)continue;
    fl.push([L.ch,+((L.wx||0)).toFixed(1),+((L.wy||0)).toFixed(1)]);}
  /* ★左上角孤儿计数：画布上（排除右上角 #panel 的 dock）停在 CSS 默认 (0,0) 的 `.char`。
     这就是用户说的「保存的字符在界面左上角也复制堆积了一份」。 */
  var zero=0,all=document.querySelectorAll('.char');
  for(var z=0;z<all.length;z++){
    var el=all[z];
    if(el.closest&&el.closest('#panel'))continue;
    var r=el.getBoundingClientRect();
    if(r.left<=2&&r.top<=2)zero++;
  }
  /* ★全局过渡态：粒子（爆炸/吸积到一半的那些点） */
  var parts=(typeof particles!=='undefined'&&particles)?particles.length:-1;
  /* ★★全局重力（唯一真源 `GRAV`）+ `g` 控件面板读到的值（两者必须一致，见 S19） */
  var gctl=null;
  for(var gi=0;gi<bodies.length;gi++){
    var GBB=bodies[gi];
    if(!GBB||GBB.dead)continue;
    if(GBB.param&&GBB.param.grav!=null){try{gctl=paramV(GBB,'grav');}catch(e){gctl='ERR';}break;}
  }
  return {n:bs.length,bs:bs,fl:fl,zero:zero,parts:parts,
          grav:(typeof GRAV!=='undefined'?+GRAV:null),gctl:gctl,
          /* ★Δt（世界时钟 `TIME_SCALE`）—— 用户：「有的时候就是要保存暂停的那一瞬间」 */
          ts:(typeof TIME_SCALE!=='undefined'?+TIME_SCALE:null)};
}
"""

# ★★S28~S30 用：**朝向**与**弹簧有效刚度**的快照（SNAP 那套是朝向无关的，看不见这两个缺陷）
#   · `rotWp` 世界顶点串 —— 朝向敏感；`rotHw/rotHh` 记包络（转 90° 会互换：130/9 ↔ 9/130）
#   · `eTh`   E 场源的场方向
#   · `kS1/kS2` 连跑 6 轮 `springKBook()` 前后同一宿主的 `_kS` —— 旧 bug 下它会每轮**只加不复位**
#     ⇒ kS1 ≠ kS2（实测 45 帧 250→11250）；`share`/`keff` 是同一件事的读数口径。
ROT_SNAP = r"""
()=>{
  function wp(B){
    var c=Math.cos(B.th||0),s=Math.sin(B.th||0),o=[],i;
    for(i=0;i<B.pts.length;i++){var p=B.pts[i];
      o.push([+(B.x+p[0]*c-p[1]*s).toFixed(2),+(B.y+p[0]*s+p[1]*c).toFixed(2)]);}
    return o;
  }
  function pick(pred,cx,cy){
    var best=null,bd=1e9;
    for(var i=0;i<bodies.length;i++){var B=bodies[i];
      if(!B||B.dead)continue;
      if(!pred(B))continue;
      var d=Math.hypot((B.x||0)-cx,(B.y||0)-cy);
      if(d<bd){bd=d;best=B;}}
    return best;
  }
  var R=pick(function(B){return B.kind==='W'&&B.wshape==='poly'&&Math.abs((B.x||0)-980)<70;},980,300);
  var E=pick(function(B){return B.kind==='E';},1000,560);
  var SP=pick(function(B){return B.kind==='S'&&B.anc&&B.anc[0]&&B.anc[0].B&&!B.hinge&&!B.rope;},450,320);
  var host=(SP&&SP.anc[0]&&SP.anc[0].B)?SP.anc[0].B:null;
  var k1=null,k2=null,share=null,keff=null,kPoison=null;
  if(host){
    for(var q=0;q<6;q++)springKBook();
    k1=host._kS;
    for(var q2=0;q2<6;q2++)springKBook();
    k2=host._kS;
    share=springKShare(host);
    keff=springKEff(SP.ks)*share;
    /* ★S30b：把宿主的 `_kS` **人为写脏**，再连跑两轮账本 —— 正确实现必须**自愈**（复位 + 重算）。
       ★★要害是「表里没有它 + `_kS` 是真值」这**两个条件同时成立**（这正是读档后的状态：
         `SPR_KHOST` 里还留着上一代的死宿主，新宿主带着存档写回的真值复活）
         ⇒ **必须先清空 `SPR_KHOST` 再写脏**。只写脏不表空的话，旧逻辑也能「自愈」
         （复位循环会把它清零）—— 第一版就是这么设计错的，变异体 C 照样全绿。
       这一条专门钉「`springKBook` 不许用 `_kS` 的真假当『这一轮见过没有』的标记」。 */
    SPR_KHOST.length=0;
    host._kS=99999;
    springKBook();springKBook();
    kPoison=host._kS;
  }
  /* ★S30a：存档**不含**任何下划线字段（白名单 `_nm`/`_pid` 除外）——
     直接查存盘那一刻的 `stt`，钉住「内部瞬态用规则拦掉」这件事本身。 */
  var badKeys=[];
  try{
    var fr=scnFrame();
    for(var bi=0;bi<(fr.bs||[]).length;bi++){
      var stt=fr.bs[bi].stt; if(!stt)continue;
      for(var kk in stt){
        if(!Object.prototype.hasOwnProperty.call(stt,kk))continue;
        if(kk.charAt(0)==='_'&&kk!=='_nm'&&kk!=='_pid')badKeys.push(kk);
      }
    }
  }catch(e){badKeys.push('scnFrame-threw');}
  return {have:[!!SP,!!host,!!R,!!E],
          badKeys:badKeys, kPoison:kPoison, spKe:SP?springKEff(SP.ks):null,
          rotTh:R?+(R.th||0).toFixed(4):null, rotHw:R?Math.round(R.hw):null,
          rotHh:R?Math.round(R.hh):null, rotWp:R?wp(R):null,
          eTh:E?+(E.th||0).toFixed(4):null,
          spKs:SP?SP.ks:null, spLen:SP?+(SP.len).toFixed(1):null,
          kS1:k1, kS2:k2, share:share, keff:keff};
}
"""


def rows(pg):
    return pg.evaluate("()=>[].map.call(document.querySelectorAll('#scnlist .scnit'),"
                       "function(r){return {id:r.getAttribute('data-id'),"
                       "name:(r.querySelector('.scnnm')||{}).textContent||'',"
                       "ck:!!(r.querySelector('input[data-role=\"ck\"]')||{}).checked};})")


def row_by_name(pg, name):
    for r in rows(pg):
        if r["name"] == name:
            return r
    return None


with Suite(viewport=(1280, 860), html=HTML) as s:
    pg = s.page
    pg.goto(s.url)
    try:
        pg.wait_for_function("typeof openScenes === 'function'", timeout=25000)
    except Exception:
        s.chk("前提：本版本有「存档」功能（`openScenes` 存在）", False,
              "改前备份里根本没这个功能 ⇒ 负对照臂预期从此处起全红")
        print("R143SCENES_ALL_OK: False")
        raise SystemExit(0)
    pg.evaluate("()=>{try{localStorage.removeItem('sandbox_scenes');}catch(e){}}")
    pg.reload()
    pg.wait_for_function("typeof openScenes === 'function'", timeout=30000)
    pg.wait_for_timeout(700)

    # ---------------- S1 按钮位置 + 打开 ----------------
    # ★★R143-b（用户 2026-10-14：「把左上角设置和保存按钮互换一下位置」）：
    #   保存按钮从「设置右边」挪到「设置**左边**」⇒ 本判据**翻面**（原来钉 `sv` 紧跟 `st` 且
    #   在它右侧，现在钉 `st` 紧跟 `sv` 且在它右侧）。翻转而不删除：落点仍是用户点名的
    #   「紧邻」关系，只是方向反了 —— 删掉这条等于「换位置」这件事**再无人守**（尺子空转）。
    pos = pg.evaluate("""()=>{
      var row=document.getElementById('trow');
      var sv=row.querySelector('[data-tool="save"]'),st=row.querySelector('[data-tool="settings"]');
      if(!sv||!st)return {has:false};
      var kids=[].slice.call(row.querySelectorAll('.tbtn'));
      var a=sv.getBoundingClientRect(),b=st.getBoundingClientRect();
      return {has:true,adjacent:kids.indexOf(st)===kids.indexOf(sv)+1,
              stRightOfSv:Math.round(b.left)>=Math.round(a.right)-1,
              title:sv.getAttribute('title')};
    }""")
    s.chk("S1a 「保存」按钮在工具行里、紧邻「设置」**左边**（★R143-b 互换后翻面）",
          pos.get("has") and pos.get("adjacent") and pos.get("stRightOfSv"), str(pos))
    pg.click("#ttoggle")
    pg.wait_for_timeout(250)
    pg.click('.tbtn[data-tool="save"]')
    pg.wait_for_timeout(350)
    opened = pg.evaluate("()=>({box:document.getElementById('scnbox').classList.contains('on'),"
                         "mask:document.getElementById('scnmask').classList.contains('on')})")
    s.chk("S1b 点击后存档弹层打开", opened.get("box") is True and opened.get("mask") is True, str(opened))

    # ---------------- S3 ? 说明（**与设置面板同一控件、同一触发**） ----------------
    qb = pg.evaluate("""()=>{
      var b=document.getElementById('scnhelpq');if(!b)return {has:false};
      var cs=getComputedStyle(b),r=b.getBoundingClientRect();
      return {has:true,cls:String(b.className),txt:b.textContent.trim(),
              radius:cs.borderRadius,w:Math.round(r.width),h:Math.round(r.height)};
    }""")
    s.chk("S3a 问号按钮用**设置面板那套** `.qbtn`（同 class + 正圆）",
          qb.get("has") and "qbtn" in (qb.get("cls") or "")
          and qb.get("w") == qb.get("h") and qb.get("w", 0) > 0,
          str(qb))
    pg.hover("#scnhelpq")
    pg.wait_for_timeout(300)
    h1 = pg.evaluate("""()=>{
      var p=document.getElementById('qpop'),b=document.getElementById('scnhelpq');
      var bx=document.getElementById('scnbox'),cl=document.querySelector('#scnbox .fmclose');
      var r=p.getBoundingClientRect(),br=bx.getBoundingClientRect();
      var cr=cl?cl.getBoundingClientRect():null;
      return {popOn:p.classList.contains('on'),txt:(p.textContent||'').trim(),
              vis:r.height>0&&r.left>=0&&r.top>=0&&r.right<=window.innerWidth+1,
              btnOn:b.classList.contains('on'),
              popLeft:Math.round(r.left),boxRight:Math.round(br.right),
              overlap:cr?!(cr.right<r.left||cr.left>r.right||cr.bottom<r.top||cr.top>r.bottom):null,
              closeRight:cr?Math.round(cr.right):null};
    }""")
    s.chk("S3 桌面**悬浮**即弹气泡（不是点击），文案 == 用户原话且气泡不出屏",
          h1["popOn"] and h1["btnOn"] and h1["vis"] and h1["txt"] == HELP_TEXT, repr(h1))
    # ---- S20：用户「这个界面好像排版不是很美观，你再截图检查一遍」点出来的第 ①条 ----
    #   实测：`?`=[846,350,26,26]、`✕`=[872,353,27,21]，气泡默认从按钮右侧展开、`z-index:21`
    #   又高于 `.bbox`(20) ⇒ **气泡正好压在 ✕ 上**，而 ✕ 是深墨色字 + 气泡深色底 ⇒ 关闭按钮当场看不见。
    #   ⇒ 存档面板的问号走 `bindQBtn('scnhelpq',true)`：气泡先贴**面板右外沿**再展开。
    s.chk("S20 问号气泡**不遮挡**右上角的关闭按钮（贴面板右外沿展开，设置面板那条路径不变）",
          h1["popOn"] and h1["overlap"] is False and h1["popLeft"] >= h1["boxRight"] - 1,
          "气泡左=%s 面板右=%s ✕重叠=%s" % (h1["popLeft"], h1["boxRight"], h1["overlap"]))
    pg.mouse.move(4, 4)
    pg.wait_for_timeout(300)
    h2 = pg.evaluate("""()=>({popOn:document.getElementById('qpop').classList.contains('on'),
                             btnOn:document.getElementById('scnhelpq').classList.contains('on')})""")
    s.chk("S3b 鼠标移开 ⇒ 气泡与按钮态一起收起", h2["popOn"] is False and h2["btnOn"] is False, str(h2))

    # ---- S21：同一轮点出来的第 ②条 ----
    #   实测：12 条存档时列表溢出，底部**正好切在半行上**（`场景 01` 只剩上半截），紧挨着回执条
    #   ⇒ 看起来像坏了。修法 = 溢出且**没滚到底**时挂 `.scnmore`（底部 22px 渐隐），
    #     滚到底自动摘掉（否则 `mask` 会无端把最后一行淡掉 —— 它是挂在容器盒子上、不随内容滚动）。
    #   ★这里直接验**机制**（`scnMask`）而不造 12 条存档：造了会把后面「列表共 3 条」那条前提打乱。
    mst = pg.evaluate("""()=>{
      var l=document.getElementById('scnlist');
      if(!l||typeof scnMask!=='function')return {has:false};
      var old=l.style.maxHeight;
      l.style.maxHeight='20px';            /* 临时内联样式，人为制造溢出 —— 用完还原 */
      scnMask(); var a=l.classList.contains('scnmore');
      l.scrollTop=l.scrollHeight; scnMask(); var b=l.classList.contains('scnmore');
      l.style.maxHeight=old; l.scrollTop=0; scnMask(); var c=l.classList.contains('scnmore');
      return {has:true,overflow:a,atEnd:b,reset:c};
    }""")
    s.chk("S21 列表**溢出且未滚到底**挂底部渐隐；**滚到底自动摘掉**（不误淡最后一行）",
          mst.get("has") and mst.get("overflow") and mst.get("atEnd") is False
          and mst.get("reset") is False,
          "溢出=%s 滚到底=%s 还原后=%s" % (mst.get("overflow"), mst.get("atEnd"), mst.get("reset")))

    # ---------------- 造场 + S2 保存 ----------------
    s.chk("前提：造出一个多物体场景", pg.evaluate(BUILD, True)["n"] >= 9,
          str(pg.evaluate("()=>bodies.length")))
    pg.wait_for_timeout(200)
    before = pg.evaluate(SNAP)
    rot_before = pg.evaluate(ROT_SNAP)
    pg.fill("#scnin", "斜面实验")
    pg.click("#scnsave")
    pg.wait_for_timeout(300)
    rs = rows(pg)
    s.chk("S2a 走真 UI 保存 ⇒ 列表出现 1 条且名字正确",
          len(rs) == 1 and rs[0]["name"] == "斜面实验", str(rs))
    ls1 = pg.evaluate("()=>{try{return JSON.parse(localStorage.getItem('sandbox_scenes')||'[]').length;}catch(e){return -1;}}")
    s.chk("S2b 已落 localStorage", ls1 == 1, "ls=%s" % ls1)
    s.chk("S19a 前置：存前全局重力 = 夹具改过的 %d（不是默认 2600）" % GRAV_TEST,
          before.get("grav") == GRAV_TEST and before.get("gctl") == GRAV_TEST,
          "存前 grav=%s  g控件面板=%s" % (before.get("grav"), before.get("gctl")))
    # ★★★**改脏臂**：存完立刻把世界重力改成另一个值。没有这一步，S19b 会「空转」——
    #   加载后重力恰好等于存档值可能只是因为"本来就没变过"。
    pg.evaluate("()=>{GRAV=1234;"
                "if(typeof MW!=='undefined'&&MW&&MW.engine&&MW.engine.gravity)MW.engine.gravity.y=1.234;}")
    pg.wait_for_timeout(80)

    # ---------------- S4 重命名 ----------------
    pg.click('#scnlist .scnit [data-role="ren"]')
    pg.wait_for_timeout(250)
    s.chk("S4a 点「重命名」后名字变成输入框",
          pg.evaluate("()=>!!document.querySelector('#scnlist .scnnin')") is True)
    pg.fill("#scnlist .scnnin", "我的斜面")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    rs = rows(pg)
    ls2 = pg.evaluate("()=>{try{return (JSON.parse(localStorage.getItem('sandbox_scenes')||'[]')[0]||{}).name||'';}catch(e){return '';}}")
    s.chk("S4b 重命名生效且已落库", len(rs) == 1 and rs[0]["name"] == "我的斜面" and ls2 == "我的斜面",
          "%s / ls=%r" % (rs, ls2))

    # ---------------- S5 加载还原 ----------------
    pg.evaluate(BUILD, False)          # 换成另一个场景（无自由字母、少一个 W 体上的字形）
    pg.wait_for_timeout(200)
    mid = pg.evaluate(SNAP)
    pg.click('#scnlist .scnit [data-role="load"]')
    pg.wait_for_timeout(400)
    after = pg.evaluate(SNAP)
    rot_after = pg.evaluate(ROT_SNAP)
    s.chk("S5a 加载前画布确实已被换掉（否则这条判据是空转的）",
          mid != before, "中=%d 体/存前=%d 体" % (mid["n"], before["n"]))
    s.chk("S5b 加载后又回到存下来的场景（体数+种类+坐标+长度+锚点+字形类型/偏移 逐项相等）",
          after == before,
          "存前=%s\n        读后=%s" % (json.dumps(before, ensure_ascii=False)[:260],
                                       json.dumps(after, ensure_ascii=False)[:260]))
    closed = pg.evaluate("()=>document.getElementById('scnbox').classList.contains('on')")
    s.chk("S5c 加载后面板自动收起（回到画布继续用）", closed is False, str(closed))

    # ---------------- S12/S13：用户 2026-10-14 报的三个缺陷（常驻回归判据） ----------------
    #   ★为什么单独再列一遍：S5 的"整份快照相等"已经覆盖它们，但那是一条**复合**判据 ——
    #     将来任何一处不等都会让它红，归因却要人去 diff。这两条把**用户亲口描述的现象**钉成
    #     独立红线，红的时候一眼就知道是哪一类又坏了。
    ident = [b for b in after["bs"] if b["gnd"] or b["belt"] or b["fx"]]
    s.chk("S12a 地面器件加载后**仍是地面**（gnd=1，不是普通木板）",
          any(b["gnd"] for b in after["bs"]) and any(b["gnd"] for b in before["bs"]),
          "gnd 体数 前=%d 后=%d" % (sum(1 for b in before["bs"] if b["gnd"]),
                                    sum(1 for b in after["bs"] if b["gnd"])))
    s.chk("S12b 传送带加载后**仍是传送带**（belt=1 + 带速 conv 一致）",
          [ (b["belt"], b["conv"]) for b in after["bs"] if b["belt"] ]
          == [ (b["belt"], b["conv"]) for b in before["bs"] if b["belt"] ],
          "前=%s 后=%s" % ([(b["belt"], b["conv"]) for b in before["bs"] if b["belt"]],
                           [(b["belt"], b["conv"]) for b in after["bs"] if b["belt"]]))
    s.chk("S12c 「固定」的体加载后**真的还是 static**（不只是 B.fixed 标志）",
          [ (b["fx"], b["st"]) for b in after["bs"] if b["fx"] or b["st"] ]
          == [ (b["fx"], b["st"]) for b in before["bs"] if b["fx"] or b["st"] ]
          and any(b["st"] for b in after["bs"]),
          "前=%s 后=%s" % ([(b["fx"], b["st"]) for b in before["bs"] if b["fx"] or b["st"]],
                           [(b["fx"], b["st"]) for b in after["bs"] if b["fx"] or b["st"]]))
    s.chk("S12d 参数面板的滑块值 + 质量倍率同步还原（mmul / param 逐项相等）",
          [ (b["mmul"], b["pr"]) for b in after["bs"] ]
          == [ (b["mmul"], b["pr"]) for b in before["bs"] ]
          and any(b["mmul"] for b in after["bs"]),
          "mmul 前=%s 后=%s" % ([b["mmul"] for b in before["bs"]], [b["mmul"] for b in after["bs"]]))
    s.chk("S12e 摩擦走**原始值**（没调过 μ 的体加载后仍是 null，不会被写成有效值 0.08）",
          [ b["mu"] for b in after["bs"] ] == [ b["mu"] for b in before["bs"] ]
          and any(b["mu"] is None for b in after["bs"]),
          "μ 前=%s 后=%s" % ([b["mu"] for b in before["bs"]], [b["mu"] for b in after["bs"]]))
    s.chk("S13 加载后画布上**没有**停在左上角 (0,0) 的孤儿字符（「堆积一份」回归）",
          after["zero"] == 0 and before["zero"] == 0,
          "左上角孤儿 前=%d 后=%d" % (before["zero"], after["zero"]))

    # ---- S14~S18：用户 2026-10-14 第二轮反馈（组合体 / 速度 / 过渡态 / 全量） ----
    comps_b = [b for b in before["bs"] if b["k"] is None]
    comps_a = [b for b in after["bs"] if b["k"] is None]
    s.chk("S14a 组合体（kind 为空）**一个都没丢**（第一版整类被静默跳过）",
          len(comps_a) == len(comps_b) and len(comps_b) >= 1,
          "前=%d 后=%d" % (len(comps_b), len(comps_a)))
    s.chk("S14b 组合体的字形/公式记忆/质量字母/尺寸逐项一致（不是「一堆散字母」）",
          [(b["gl"], b["mem"], b["mg"], b["hw"], b["hh"], b["frac"]) for b in comps_a]
          == [(b["gl"], b["mem"], b["mg"], b["hw"], b["hh"], b["frac"]) for b in comps_b],
          "前=%s\n        后=%s" % ([(b["gl"], b["mem"], b["mg"], b["hw"], b["hh"]) for b in comps_b],
                                     [(b["gl"], b["mem"], b["mg"], b["hw"], b["hh"]) for b in comps_a]))

    vel_b = [(b["k"], b["vx"], b["vy"], b["om"]) for b in before["bs"]]
    vel_a = [(b["k"], b["vx"], b["vy"], b["om"]) for b in after["bs"]]
    s.chk("S15 所有物体的速度/角速度忠实还原（含 static/fixed 体，它们只靠 B.vx/vy）",
          vel_a == vel_b and any(abs(x[1]) > 1 for x in vel_a),
          "前=%s\n        后=%s" % (vel_b[:4], vel_a[:4]))

    s.chk("S16a 黑洞「召唤到一半」的状态（`bh` 对象）逐字段还原",
          [b["bh"] for b in before["bs"] if b["bh"]] == [b["bh"] for b in after["bs"] if b["bh"]]
          and any(b["bh"] for b in after["bs"]),
          "前=%s 后=%s" % ([b["bh"] for b in before["bs"] if b["bh"]],
                           [b["bh"] for b in after["bs"] if b["bh"]]))
    s.chk("S16b mc²「爆炸到一半」的各阶段（infl / mc2 / blastT / explodeStage）还原",
          [(b["infl"], b["mc2"], b["blastT"], b["exp"]) for b in before["bs"]]
          == [(b["infl"], b["mc2"], b["blastT"], b["exp"]) for b in after["bs"]]
          and any(b["infl"] for b in after["bs"]),
          "前=%s 后=%s" % ([(b["infl"], b["mc2"], b["blastT"], b["exp"]) for b in before["bs"] if b["infl"]],
                           [(b["infl"], b["mc2"], b["blastT"], b["exp"]) for b in after["bs"] if b["infl"]]))
    s.chk("S17 全局粒子（过渡态特效）也还原（不是加载后凭空清空）",
          after["parts"] == before["parts"] and before["parts"] > 0,
          "粒子 前=%d 后=%d" % (before["parts"], after["parts"]))
    s.chk("S18 「一个都不能少」：体数与自由字母数与存前完全相同",
          before["n"] == after["n"] and len(before["fl"]) == len(after["fl"]),
          "体 %d->%d 字 %d->%d" % (before["n"], after["n"], len(before["fl"]), len(after["fl"])))

    # ---- S28~S30：**朝向**与**弹簧有效刚度**（R143-g 用户 bug：读档后弹簧拉力变得很小）----
    #   盲区复盘：`SNAP` 是**朝向无关**的（只记 x/y/hw/hh/len/anc…，不记 th、不记世界顶点），
    #   而夹具里所有物体 th=0 ⇒ 下面这两类错一条都抓不到。夹具已补「转过 90° 的 poly」与
    #   「转过 45° 的 E 场源」，判据补三条。
    #   负对照见同批变异体：`_tmp_mut_scn_wrot.html`（`scnMkW` 把 a 转回 pts）、
    #   `_tmp_mut_scn_kbook.html`（`springKBook` 用 `_kS` 真假当标记）、
    #   `_tmp_mut_scn_field.html`（`scnMkField` 不还原 a）；三条各打红对应判据。
    R0, R1 = rot_before, rot_after
    s.chk("S28 前提：夹具里确实有「转过 90° 的 poly」与「转过 45° 的 E 场源」",
          all(R0["have"]) and abs(R0["rotTh"] - 1.5708) < 1e-3 and abs(R0["eTh"] - 0.7854) < 1e-3,
          "have=%s rotTh=%s eTh=%s" % (R0["have"], R0["rotTh"], R0["eTh"]))
    dev28 = None
    if R0["rotWp"] and R1["rotWp"] and len(R0["rotWp"]) == len(R1["rotWp"]):
        dev28 = max(max(abs(p[0] - q[0]), abs(p[1] - q[1]))
                    for p, q in zip(R0["rotWp"], R1["rotWp"]))
    s.chk("S28 ★转过角的 W 体：存/读后**朝向与包络**不变（世界顶点逐点 ≤0.6px、hw/hh 不互换）",
          dev28 is not None and dev28 <= 0.6
          and R0["rotTh"] == R1["rotTh"]
          and (R0["rotHw"], R0["rotHh"]) == (R1["rotHw"], R1["rotHh"]),
          "th %s→%s ｜ hw/hh %sx%s→%sx%s ｜ 世界顶点最大差 %s"
          % (R0["rotTh"], R1["rotTh"], R0["rotHw"], R0["rotHh"],
             R1["rotHw"], R1["rotHh"], dev28))
    s.chk("S29 ★E 场源的**场方向**（B.th）还原（读档后不许回到 0 = 水平）",
          R0["eTh"] == R1["eTh"] and abs((R1["eTh"] or 0) - 0.7854) < 1e-3,
          "th %s → %s（期望 0.7854）" % (R0["eTh"], R1["eTh"]))
    s.chk("S30 ★弹簧**有效刚度**不变：连跑 6 轮 `springKBook()` 宿主 `_kS` 不增长 ∧ share=1",
          R1["kS1"] is not None and R1["kS1"] == R1["kS2"]
          and R1["share"] is not None and abs(R1["share"] - 1) < 1e-9
          and R0["kS1"] == R1["kS1"] and R0["keff"] == R1["keff"]
          and R1["keff"] == R1["spKs"],
          "kS 存前 %s / 读后 %s→%s（应相等）｜share 前 %s 后 %s｜keff 前 %s 后 %s（ks=%s）"
          % (R0["kS1"], R1["kS1"], R1["kS2"], R0["share"], R1["share"],
             R0["keff"], R1["keff"], R1["spKs"]))
    # ★★S30a/S30b 是把 S30 拆成**两层**独立钉（两道修复互为兜底，只留一道时另一条的牙就空了）：
    #   · 存档层：`stt` 里不许有任何下划线字段（`_nm`/`_pid` 除外）—— 负对照 `_tmp_mut_scn_usave.html`
    #   · 消费层：把宿主 `_kS` 人为写脏后必须**自愈** —— 负对照 `_tmp_mut_scn_kbook.html`
    s.chk("S30a ★存档里**不含**任何下划线字段（内部瞬态用规则拦掉；白名单只有 `_nm`/`_pid`）",
          R1["badKeys"] == [],
          "读档后 scnFrame 里出现的内部分字段=%s" % (R1["badKeys"],))
    s.chk("S30b ★宿主 `_kS` 被人为写脏后，跑两轮 `springKBook()` 必须**自愈**（不许用 `_kS` 真假当标记）",
          R1["kPoison"] is not None and R1["spKe"] is not None
          and abs(R1["kPoison"] - R1["spKe"]) < 1e-6,
          "脏值 99999 → 两轮后 %s（期望 %s = 该宿主上弹簧的 ke 之和）"
          % (R1["kPoison"], R1["spKe"]))

    # ---- S19：全局重力（"全量检查"量出来的残留缺口） ----
    #   产品事实：`g` 控件的「重力」参数改的是**全局 GRAV**（applyParam 的 key==='grav'），
    #   而面板读的是 `B.param.grav` ⇒ 只存后者会出现「面板 A、世界 B」的自相矛盾。
    s.chk("S19b 加载前世界重力确实被改成 1234（否则下一条在空转）",
          mid.get("grav") == 1234, "中=%s" % mid.get("grav"))
    s.chk("S19c 加载后全局重力回到存档值（世界参数也进了存档）",
          after.get("grav") == before.get("grav") == GRAV_TEST,
          "存前=%s 中=%s 读后=%s" % (before.get("grav"), mid.get("grav"), after.get("grav")))
    s.chk("S19d `g` 控件面板读到的重力 == 全局重力（不再是「面板 5200 / 世界 2600」）",
          after.get("gctl") == after.get("grav") == GRAV_TEST,
          "面板=%s 世界=%s" % (after.get("gctl"), after.get("grav")))

    # ---- S19e/f：Δt（`TIME_SCALE`）也进存档 ----
    #   用户 2026-10-14 追加：「**要啊，有的时候就是要保存暂停的那一瞬间啊**」
    #   ⇒ 「暂停态」本身就是场景状态。★为什么放这里做：这一步要让世界**真的跑起来**（Δt=1），
    #     必须在 S5/S15/S18 那些"位置要逐项相等"的判据**之后**，否则物体会漂、把那些判据带红。
    pg.evaluate("()=>{try{closeScenes();openScenes();}catch(e){}}")
    pg.wait_for_timeout(250)
    pg.evaluate("()=>{TIME_SCALE=1;}")
    pg.wait_for_timeout(80)
    ts_dirty = pg.evaluate("()=>+TIME_SCALE")
    pg.click('#scnlist .scnit [data-role="load"]')      # 存的时候 Δt=0（暂停的那一瞬间）
    pg.wait_for_timeout(400)
    ts_after = pg.evaluate("()=>+TIME_SCALE")
    s.chk("S19e 前置：加载前把 Δt 改成 1（否则下一条在空转）",
          ts_dirty == 1, "改脏后 Δt=%s" % ts_dirty)
    s.chk("S19f 「暂停的那一瞬间」也被保存：加载后 Δt 回到存时的 0（暂停态延续）",
          before.get("ts") == 0 and ts_after == 0,
          "存时=%s 改脏=%s 读后=%s" % (before.get("ts"), ts_dirty, ts_after))

    # ---------------- 再存两条，备 S6/S7/S8/S9 ----------------
    pg.evaluate("()=>{closeScenes();openScenes();}")
    pg.wait_for_timeout(200)
    for nm in ("弹簧振子", "抛体演示"):
        pg.evaluate(BUILD, True)
        pg.wait_for_timeout(120)
        pg.fill("#scnin", nm)
        pg.click("#scnsave")
        pg.wait_for_timeout(200)
    rs = rows(pg)
    s.chk("前提：列表共 3 条", len(rs) == 3, str([r["name"] for r in rs]))

    # ---------------- S6 多选 / 全选 ----------------
    cks = pg.locator('#scnlist .scnit input[data-role="ck"]')
    cks.nth(0).click()
    pg.wait_for_timeout(120)
    cks.nth(1).click()
    pg.wait_for_timeout(200)
    cnt = pg.evaluate("()=>document.getElementById('scncnt').textContent.trim()")
    s.chk("S6a 勾 2 条 ⇒ 计数条显示「2 项已选」", cnt == "2 项已选", repr(cnt))
    pg.click("#scnall")
    pg.wait_for_timeout(250)
    rs = rows(pg)
    cnt2 = pg.evaluate("()=>document.getElementById('scncnt').textContent.trim()")
    s.chk("S6b 点「全选」⇒ 全部勾上且计数 == 总数",
          all(r["ck"] for r in rs) and cnt2 == "%d 项已选" % len(rs), "%s / %r" % (cnt2, rs))

    # ---------------- S7 导出（只带勾选的） ----------------
    pg.evaluate("()=>{closeScenes();openScenes();}")   # 清空选择态
    pg.wait_for_timeout(200)
    cks = pg.locator('#scnlist .scnit input[data-role="ck"]')
    cks.nth(0).click()
    cks.nth(2).click()
    pg.wait_for_timeout(200)
    names_sel = sorted([r["name"] for r in rows(pg) if r["ck"]])
    pay = pg.evaluate("""()=>{
      var ids={};var rs=document.querySelectorAll('#scnlist .scnit');
      for(var i=0;i<rs.length;i++){var ck=rs[i].querySelector('input[data-role="ck"]');
        if(ck&&ck.checked)ids[rs[i].getAttribute('data-id')]=true;}
      var p=window.__scn.payload(ids);
      return {n:p.items.length,names:p.items.map(function(x){return x.name;}),
              kind:p.kind,app:p.app};
    }""")
    s.chk("S7 导出只带勾选的那几条（且是带 kind/app 的存档包）",
          pay["n"] == 2 and sorted(pay["names"]) == names_sel
          and pay["kind"] == "scene-archive" and pay["app"] == "physics-sandbox",
          "%s vs 勾选 %s" % (pay, names_sel))

    # ---------------- S8 导入去重 ----------------
    imp = pg.evaluate("""()=>{
      var all=JSON.parse(localStorage.getItem('sandbox_scenes')||'[]');
      var exist=all[0];                                  /* ① 已在库里的那条（内容签名一致） */
      var fresh=JSON.parse(JSON.stringify(all[1]));       /* ② 改个名字 ⇒ 内容仍与库里另一条相同？不，改 name 不改 frame */
      fresh.name='新导入的';fresh.id='x1';
      var dup=JSON.parse(JSON.stringify(fresh));          /* ③ 与 ② 内容完全相同（同批内重复） */
      dup.name='同批重复';dup.id='x2';
      var really={id:'x3',name:'真的新场景',t:Date.now(),
                  frame:(function(){var f=window.__scn.frame();f.fl=[];f.bs=(f.bs||[]).slice(0,1);
                          f.bs[0].x=(f.bs[0].x||0)+12345;return f;})()};
      var pack={app:'physics-sandbox',kind:'scene-archive',ver:1,
                items:[{name:exist.name,t:exist.t,sig:exist.sig,frame:exist.frame},
                       fresh,
                       {name:'异名同内容',t:Date.now(),frame:fresh.frame},
                       really]};
      var parsed=window.__scn.importParse(JSON.stringify(pack));
      if(parsed.err)return {err:parsed.err};
      var r=window.__scn.importApply(parsed.items);
      return {add:r.add,skip:r.skip,bad:r.bad,n:window.__scn.list().length,
              names:window.__scn.list().map(function(x){return x.name;})};
    }""")
    s.chk("S8 导入自动识别相同模板 ⇒ 只加 1 条、跳过 3 条重复（含同批内互相重复）",
          imp.get("add") == 1 and imp.get("skip") == 3 and imp.get("n") == 4,
          str(imp))

    # ---------------- S9 删除（二次确认 + 多选） ----------------
    pg.evaluate("()=>{closeScenes();openScenes();}")
    pg.wait_for_timeout(200)
    n0 = len(rows(pg))
    pg.click("#scnall")               # 全选
    pg.wait_for_timeout(200)
    pg.click("#scndel")               # 第一次 ⇒ 只上膛
    pg.wait_for_timeout(200)
    arm = pg.evaluate("()=>({t:document.getElementById('scndel').textContent.trim(),"
                      "n:document.querySelectorAll('#scnlist .scnit').length,"
                      "on:document.getElementById('scndel').classList.contains('on')})")
    s.chk("S9a 第一次点「删除选中」只是**上膛**（文案变化 + 条数不变）",
          arm["n"] == n0 and "确认删除" in arm["t"] and arm["on"] is True, str(arm))
    pg.click("#scndel")               # 第二次 ⇒ 真删
    pg.wait_for_timeout(300)
    left = len(rows(pg))
    lsN = pg.evaluate("()=>{try{return JSON.parse(localStorage.getItem('sandbox_scenes')||'[]').length;}catch(e){return -1;}}")
    s.chk("S9b 再点一次 ⇒ 全选的那些真的被删（列表与 localStorage 同时清空）",
          left == 0 and lsN == 0, "列表=%d ls=%s" % (left, lsN))

    # ---------------- S10 持久化 ----------------
    pg.evaluate(BUILD, True)
    pg.wait_for_timeout(150)
    pg.fill("#scnin", "重启前存的")
    pg.click("#scnsave")
    pg.wait_for_timeout(250)
    pg.reload()
    pg.wait_for_function("typeof openScenes === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    pg.click("#ttoggle")
    pg.wait_for_timeout(200)
    pg.click('.tbtn[data-tool="save"]')
    pg.wait_for_timeout(350)
    rs = rows(pg)
    s.chk("S10 整页 reload 后存档仍在（localStorage 持久化）",
          len(rs) == 1 and rs[0]["name"] == "重启前存的", str(rs))

    # ---- S22：残影池（`retiredTrails`）进存档 ---- 用户第六轮「还有什么没有保存的」
    #   ★为什么它会漏：它是个**模块级数组**、不在任何体身上 ⇒ 通用捕获（遍历 B 的字段）抓不到。
    #   ★★最要命的是**时间戳**：绘制逐点按 `trailTime` 淡出（`1-(trailTime-t)/life`），
    #     而 `trailTime` 是**实时钟**（实测 Δt=0 时照样走）。所以**同会话内**看不太出来；
    #     **跨会话**（重新打开页面、`trailTime` 归零）才是真崩：
    #       旧时间戳 > 新 `trailTime` ⇒ 年龄**为负** ⇒ `alphaAt > 1` ⇒ 残影以**满不透明永久钉住**、
    #       且 `trailTime - t > life` 恒假 ⇒ **永不过期**（正是 `trailCfgForDraw` 注释里警告的那种）。
    #     ⇒ 判据必须**先 reload 再加载**，比的是「年龄」：重基对 ⇒ 与存时年龄几乎相等；
    #       没重基 ⇒ 变成负数（约 −存时 trailTime）。
    #   ★残影用**产品自己的口**造：`trailPush` 采点 + 把体从 `bodies[]` 摘掉 + `trailRetire` 登记
    #     （= `shatter`/`explodeBody` 那两步的顺序：**先 splice 再 retire**）。
    RT_BUILD = """()=>{
      TIME_SCALE=0;
      ensureMatter();clearAll();freeL.length=0;
      mkBoundary([[300,300],[380,300],[380,360],[300,360]],{closed:true,shape:'poly'});
      makeGround(420,640,260);
      var B=null;
      for(var i=0;i<bodies.length;i++){var Q=bodies[i];
        if(Q&&!Q.dead&&Q.kind==='W'&&!Q.gnd){B=Q;break;}}
      if(!B)return {ok:false};
      B.trailOn=1;
      for(var k=0;k<6;k++){trailTime+=0.12;trailPush(B,B.x+k*7,B.y-k*5);}
      var ix=bodies.indexOf(B);if(ix>=0)bodies.splice(ix,1);   /* 真实路径的第一步：先摘出场上 */
      trailRetire(B);                                          /* 再登记进残影池（幂等） */
      window.__RTB=B;
      return {ok:true,n:retiredTrails.length,pts:B.trail.length,tt:+trailTime.toFixed(2)};
    }"""
    RT_SNAP = """()=>{
      var o=[];
      for(var i=0;i<retiredTrails.length;i++){
        var e=retiredTrails[i],L=e.trail||[];
        var last=L.length?L[L.length-1].t:null;
        o.push({n:L.length,on:(e.trailOn==null?0:e.trailOn),
                age:(last==null?null:+((typeof trailTime!=='undefined'?trailTime:0)-last).toFixed(3)),
                cf:(e.trailCfg?1:0)});
      }
      return {n:retiredTrails.length,ents:o,tt:+((typeof trailTime!=='undefined'?trailTime:0)).toFixed(2)};
    }"""
    rt_b = pg.evaluate(RT_BUILD)
    s.chk("S22a 前提：用产品自己的口造出一条残影（采点 → 从 bodies 摘出 → trailRetire 登记）",
          rt_b.get("ok") and rt_b.get("n") == 1 and rt_b.get("pts", 0) >= 6, str(rt_b))
    rt_snap1 = pg.evaluate(RT_SNAP)
    # 真 UI 保存 → 清场 → **整页 reload**（这一步是关键：trailTime 归零）→ 真 UI 加载
    pg.evaluate("()=>{try{closeScenes();}catch(e){}try{openScenes();}catch(e){}}")
    pg.wait_for_timeout(250)
    pg.fill("#scnin", "残影池")
    pg.click("#scnsave")
    pg.wait_for_timeout(350)
    pg.reload()
    pg.wait_for_function("typeof openScenes === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    rt_snap_mid = pg.evaluate(RT_SNAP)
    open_sc = pg.evaluate("()=>{try{openScenes();return true;}catch(e){return false;}}")
    pg.wait_for_timeout(250)
    pg.click('#scnlist .scnit [data-role="load"]')
    pg.wait_for_timeout(120)
    rt_snap2 = pg.evaluate(RT_SNAP)
    s.chk("S22b 前置：reload 后残影池确实是空的（否则这条判据在空转）",
          rt_snap1["n"] == 1 and rt_snap_mid["n"] == 0, "%s → %s" % (rt_snap1["n"], rt_snap_mid["n"]))
    a_age = rt_snap1["ents"][0]["age"] if rt_snap1["ents"] else None
    b_age = rt_snap2["ents"][0]["age"] if rt_snap2["ents"] else None
    s.chk("S22c 加载后残影池逐条还原（条数 / 点数 / 开关 / 外观全等）",
          rt_snap2["n"] == rt_snap1["n"]
          and [e["n"] for e in rt_snap2["ents"]] == [e["n"] for e in rt_snap1["ents"]]
          and [e["on"] for e in rt_snap2["ents"]] == [e["on"] for e in rt_snap1["ents"]]
          and [e["cf"] for e in rt_snap2["ents"]] == [e["cf"] for e in rt_snap1["ents"]],
          "存前=%s\n        读后=%s" % (rt_snap1, rt_snap2))
    s.chk("S22d ★时间戳被重基：跨会话读回后「年龄」仍约等于存时的年龄（没重基会变成负数 ⇒ 满不透明永不过期）",
          a_age is not None and b_age is not None and b_age > -0.05 and abs(b_age - a_age) <= 0.6,
          "存时年龄=%.3f 读后年龄=%.3f（存时 trailTime=%s 读后 trailTime=%s）"
          % (a_age if a_age is not None else -99, b_age if b_age is not None else -99,
             rt_snap1.get("tt"), rt_snap2.get("tt")))

    # ---- S23：轨迹的**点**与**设置项**（用户第七轮：「那个轨迹的设置项有没有保存」）----
    #   ★测出来的真缺口：通用捕获判「JSON 安全」的数组上限是 **64 项**，而轨迹能到 `TRAIL_MAX_PTS`=900
    #     ⇒ **超过 64 点整条被静默拒收**（实测 60 点 true / 70 点 false）。
    #     而采样阈值只有 2px ⇒ 物体走 **0.26 秒**就超 64 点 ⇒ 实际上"轨迹几乎永远存不下来"。
    #   ★第二处（同族）：**自由字符的 `trailOn`/`trailCfg` 一个都没记** —— 通用捕获只覆盖「体」和 `sp`，
    #     自由字符走 `recSnap` 的 `fl` 记录（只有 ch/坐标/速度/赋予参数）⇒ 读回后 `trailOn` 是 undefined
    #     ⇒ 回落全局默认 false ⇒ 开关白开、连刚落好的点也不画。
    #   ★第三处：点里的 `t` 是 `trailTime`（实时钟）⇒ 跨会话必须**重基**，否则满不透明且永不淡出。
    TR_BUILD = """()=>{
      TIME_SCALE=0;ensureMatter();clearAll();freeL.length=0;
      mkBoundary([[300,300],[380,300],[380,360],[300,360]],{closed:true,shape:'poly'});
      makeGround(420,660,260);
      var B=null;
      for(var i=0;i<bodies.length;i++){var Q=bodies[i];
        if(Q&&!Q.dead&&Q.kind==='W'&&!Q.gnd){B=Q;break;}}
      if(!B)return {ok:false,why:'nobody'};
      B.trailOn=1;B.trailCfg={color:'#ff0000',dash:true,life:30,fade:false,width:4};
      for(var k=0;k<120;k++){trailTime+=0.05;trailPush(B,B.x+k*6,B.y-k*4);}
      var d=GD('v');d.cat=1;d.pop=0;d.state='free';d.wx=900;d.wy=300;
      if(freeL.indexOf(d)<0)freeL.push(d);placeLetter(d);
      d.trailOn=1;d.trailCfg={color:'#00aa00',dash:false,life:9,fade:false,width:3};
      for(var j=0;j<90;j++){trailTime+=0.05;trailPush(d,d.wx+j*4,d.wy+j*3);}
      return {ok:true,bp:B.trail.length,lp:d.trail.length};
    }"""
    TR_SNAP = """()=>{
      function pickB(){for(var i=0;i<bodies.length;i++){var Q=bodies[i];
        if(Q&&!Q.dead&&Q.kind==='W'&&!Q.gnd&&Q.trailOn!=null&&Q.trail)return Q;}return null;}
      function pickL(){for(var i=0;i<freeL.length;i++){var q=freeL[i];
        if(q&&!q.dead&&q.trailOn!=null&&q.trail)return q;}return null;}
      function one(o){if(!o)return null;var L=o.trail||[];
        return {n:L.length,on:(o.trailOn==null?0:o.trailOn),
                cf:(o.trailCfg?JSON.stringify(o.trailCfg):null),
                /* ★首点坐标 + **首点的年龄**：这两个才是"同一条轨迹"的不变量。
                   为什么不用"点数相等"与"时间跨度"：加载后 `stepTrails` 会**再补一个采样点**
                   （body 回到原处、而轨迹末点还在几百像素外 ⇒ 过了 2px 去重门）⇒ 点数和跨度都会被尾部扰动。 */
                f0:(L.length?[+L[0].x.toFixed(1),+L[0].y.toFixed(1)]:null),
                age0:(L.length?+((typeof trailTime!=='undefined'?trailTime:0)-L[0].t).toFixed(2):null),
                age:(L.length?+((typeof trailTime!=='undefined'?trailTime:0)-L[L.length-1].t).toFixed(2):null)};}
      return {b:one(pickB()),l:one(pickL())};
    }"""
    tr_b = pg.evaluate(TR_BUILD)
    s.chk("S23a 前提：造出**超过 64 点**的轨迹（体 120 点 / 字母 90 点）—— 这正是原来会被整条丢掉的情形",
          tr_b.get("ok") and tr_b.get("bp", 0) > 64 and tr_b.get("lp", 0) > 64, str(tr_b))
    tr_s1 = pg.evaluate(TR_SNAP)
    pg.evaluate("()=>{try{closeScenes();}catch(e){}try{openScenes();}catch(e){}}")
    pg.wait_for_timeout(250)
    pg.fill("#scnin", "轨迹点")
    pg.click("#scnsave")
    pg.wait_for_timeout(400)
    pg.reload()                       # ★跨会话：`trailTime` 归零，时间戳必须重基
    pg.wait_for_function("typeof openScenes === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    tr_smid = pg.evaluate(TR_SNAP)
    pg.evaluate("()=>{try{openScenes();}catch(e){}}")
    pg.wait_for_timeout(250)
    pg.click('#scnlist .scnit [data-role="load"]')
    pg.wait_for_timeout(200)
    tr_s2 = pg.evaluate(TR_SNAP)
    s.chk("S23b 前置：reload 后确实没有轨迹了（否则本判据空转）",
          tr_s1["b"] is not None and tr_s1["l"] is not None
          and tr_smid["b"] is None and tr_smid["l"] is None,
          "%s → %s" % (json.dumps(tr_s1, ensure_ascii=False), json.dumps(tr_smid, ensure_ascii=False)))
    #   ★为什么用「点数不减 ∧ 增量很小 ∧ 首点/跨度一致」而不是「点数完全相等」：
    #     `trailTime` 是**实时钟**（Δt=0 也走），加载后到快照之间又会采 1~2 个点
    #     ⇒ 等号必然**偶发误红**（第一版就是等号，已经实测到一次 flaky）。
    #     真正要证明的是「读回的是同一条轨迹」—— 首点坐标与时间跨度才是那个不变量。
    s.chk("S23c 体的轨迹**点**还原（存时 %s 点，>64 —— 旧实现整条丢）"
          % (tr_s1["b"]["n"] if tr_s1.get("b") else "?"),
          tr_s2.get("b") is not None and tr_s1.get("b") is not None
          and tr_s1["b"]["n"] <= tr_s2["b"]["n"] <= tr_s1["b"]["n"] + 12
          and tr_s2["b"]["f0"] == tr_s1["b"]["f0"]
          and tr_s1["b"]["age0"] - 0.1 <= tr_s2["b"]["age0"] <= tr_s1["b"]["age0"] + 2.5
          and tr_s2["b"]["n"] > 64,
          "存前=%s\n        读后=%s" % (tr_s1.get("b"), tr_s2.get("b")))
    s.chk("S23d 体的轨迹**设置项**（开关 + 颜色/虚线/寿命/淡出/线宽）还原",
          tr_s2.get("b") is not None and tr_s1.get("b") is not None
          and tr_s2["b"]["on"] == tr_s1["b"]["on"] and tr_s2["b"]["cf"] == tr_s1["b"]["cf"],
          "存前 on=%s cf=%s\n        读后 on=%s cf=%s"
          % (tr_s1["b"]["on"] if tr_s1.get("b") else None, tr_s1["b"]["cf"] if tr_s1.get("b") else None,
             tr_s2["b"]["on"] if tr_s2.get("b") else None, tr_s2["b"]["cf"] if tr_s2.get("b") else None))
    s.chk("S23e 自由字符的轨迹**点 + 设置项**也还原（`fl` 记录原来一个字段都没记）",
          tr_s2.get("l") is not None and tr_s1.get("l") is not None
          and tr_s1["l"]["n"] <= tr_s2["l"]["n"] <= tr_s1["l"]["n"] + 12
          and tr_s2["l"]["f0"] == tr_s1["l"]["f0"]
          and tr_s1["l"]["age0"] - 0.1 <= tr_s2["l"]["age0"] <= tr_s1["l"]["age0"] + 2.5
          and tr_s2["l"]["n"] > 64
          and tr_s2["l"]["on"] == tr_s1["l"]["on"] and tr_s2["l"]["cf"] == tr_s1["l"]["cf"],
          "存前=%s\n        读后=%s" % (tr_s1.get("l"), tr_s2.get("l")))
    b_ok = (tr_s1.get("b") and tr_s2.get("b") and tr_s2["b"]["age"] is not None
            and tr_s2["b"]["age"] > -0.05)
    l_ok = (tr_s1.get("l") and tr_s2.get("l") and tr_s2["l"]["age"] is not None
            and tr_s2["l"]["age"] > -0.05)
    s.chk("S23f ★时间戳被重基：跨会话读回后年龄仍为**正的小数**（没重基会变成负数 ⇒ 满不透明永不淡出）",
          bool(b_ok and l_ok),
          "体 存时年龄=%s 读后年龄=%s ｜ 字母 存时年龄=%s 读后年龄=%s"
          % (tr_s1["b"]["age"] if tr_s1.get("b") else None, tr_s2["b"]["age"] if tr_s2.get("b") else None,
             tr_s1["l"]["age"] if tr_s1.get("l") else None, tr_s2["l"]["age"] if tr_s2.get("l") else None))

    # ---------------- S24 行内三颗动作钮的**可区分度**（R143-k，用户 ①） ----------------
    # 用户逐字：「还有这个界面好像这个**重命名**，**覆盖**和**加载**按钮不是很能区分出来啊，
    #           你看怎么调节一下样式」。
    # ★改前：三颗都是**无边无底的纯文字**（同一个 `.scnib`、只有 hover 有一点底色）
    #   ⇒ 三条 `(底, 框, 字)` 完全相同，用户读到的是"三个一模一样的灰字"。
    # ★判据必须量**计算样式**而不是 class 名（class 名是自证）——
    #   负对照（本判据的牙）= 把 `.scnib-ovr`/`.scnib-load` 两条规则删掉（= 退回旧观感）
    #   ⇒ 三条取值完全相同，本条当场红。
    print()
    pg.evaluate("""()=>{
      if(typeof SCN==='undefined'||!SCN.length){scnSave('样式检查A');scnSave('样式检查B');}
      openScenes();
    }""")
    pg.wait_for_timeout(350)
    bs = pg.evaluate("""()=>{
      function rgb(s){                     // 'rgb(a, b, c)' / 'rgba(a, b, c, .45)' -> [a,b,c,alpha]
        var m=String(s).match(/-?[\\d.]+/g);if(!m)return null;
        return [+m[0],+m[1],+m[2],m.length>3?+m[3]:1];
      }
      var row=document.querySelector('#scnlist .scnit');if(!row)return null;
      var es=row.querySelectorAll('.scnib'),out=[],i;
      for(i=0;i<es.length;i++){
        var cs=getComputedStyle(es[i]),r=es[i].getBoundingClientRect();
        out.push({t:es[i].textContent.trim(),role:es[i].getAttribute('data-role'),
                  title:es[i].getAttribute('title'),
                  bg:rgb(cs.backgroundColor),bd:rgb(cs.borderTopColor),col:rgb(cs.color),
                  bw:parseFloat(cs.borderTopWidth),
                  x:+r.x.toFixed(1),w:+r.width.toFixed(1)});
      }
      var nm=row.querySelector('.scnnm');
      return {btns:out,nmW:nm?+nm.getBoundingClientRect().width.toFixed(1):null,
              rowW:+row.getBoundingClientRect().width.toFixed(1)};
    }""")
    if not bs or len(bs["btns"]) != 3:
        s.chk("S24a 前提：列表第一行有 3 颗动作钮（重命名/覆盖/加载）", False, str(bs))
    else:
        keys = [(tuple(b["bg"]), tuple(b["bd"]), tuple(b["col"])) for b in bs["btns"]]
        print("     " + " ｜ ".join("%s 底%s 框%s 字%s 宽%.0f"
                                   % (b["t"], b["bg"], b["bd"], b["col"], b["w"]) for b in bs["btns"]))
        s.chk("S24a ★三颗钮的计算样式**两两不同**（不是三个一模一样的灰字）",
              len(set(keys)) == 3, "不同取值 %d/3" % len(set(keys)))
        s.chk("S24b ★`加载`（主操作）是**实心**填充，另两颗是描边（有主次）",
              bs["btns"][2]["bg"][3] > 0.9 and bs["btns"][0]["bg"][3] < 0.05
              and bs["btns"][1]["bg"][3] < 0.05
              and bs["btns"][0]["bw"] > 0 and bs["btns"][1]["bw"] > 0,
              "加载 alpha=%.2f ｜ 重命名 alpha=%.2f ｜ 覆盖 alpha=%.2f ｜ 描边宽=%s/%s"
              % (bs["btns"][2]["bg"][3], bs["btns"][0]["bg"][3], bs["btns"][1]["bg"][3],
                 bs["btns"][0]["bw"], bs["btns"][1]["bw"]))
        s.chk("S24c ★`覆盖`（不可撤销）走**红**、与 `重命名` 不同色（同 `.scndelr` 的红 178,58,46）",
              bs["btns"][1]["col"][:3] == [178, 58, 46]
              and bs["btns"][1]["col"] != bs["btns"][0]["col"],
              "覆盖 字=%s 框=%s ｜ 重命名 字=%s 框=%s"
              % (bs["btns"][1]["col"], bs["btns"][1]["bd"], bs["btns"][0]["col"], bs["btns"][0]["bd"]))
        s.chk("S24d ★加描边没把行撑破：三颗钮互不重叠 ∧ 名字格仍 > 60px",
              bs["btns"][0]["x"] + bs["btns"][0]["w"] <= bs["btns"][1]["x"] + 0.6
              and bs["btns"][1]["x"] + bs["btns"][1]["w"] <= bs["btns"][2]["x"] + 0.6
              and bs["nmW"] is not None and bs["nmW"] > 60,
              "钮 x/宽=%s ｜ 名字格=%.1fpx ｜ 行宽=%.1fpx"
              % ([(b["x"], b["w"]) for b in bs["btns"]], bs["nmW"] or -1, bs["rowW"]))
        s.chk("S24e 每颗钮都有 title 说清它做什么（旧版三颗都没有任何提示）",
              all(b["title"] for b in bs["btns"]),
              "titles=%s" % [b["title"] for b in bs["btns"]])

    s.chk("S11 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

print("R143SCENES_ALL_OK:", not s.failed)
