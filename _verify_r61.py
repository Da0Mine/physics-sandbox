# -*- coding: utf-8 -*-
"""_verify_r61.py —— 【重建】hostClosestPoint 的语义守卫（原 R61 套件丢失后按日志重建）

## 为什么重建（依据）
`_reg_all.sh` 的 MISSING_HISTORICAL 台账（R120 起）把 r61 登记为**优先级最高**的重建项，理由原文：
    「hostClosestPoint 六宿主语义（在册套件只在**调用**它，没有一条断言它的语义；
      而锚点吸附/导轨钉参考全依赖它）」

原 `_verify_r61.py` 已不在磁盘上，但《2026-09-13 日志》里有它的完整设计记载（R61 轮新增，18 条）：
    1a 单元级 hostClosestPoint 6 种宿主（圆/矩形/三角/横线/竖线/折线）× 48 个采样点
       全部落在墨迹上（最大偏差 0.000px）
    1b/1c 真鼠标贴面 / 不锚定
    2a~2d 垃圾桶四条路径
    3a~3g 劲度默认值三处一致
★当年的教训：3a~3g 把默认劲度写死成「94」，R62 把默认改成 180 之后整组假红
  （日志 09-13 第 153 行：「都把旧默认值 94 写死，改成从页面常量派生后转绿」）。
  ⇒ 本文件的**一切期望值都从页面常量派生**，一个数值都不写死。

## 本文件本轮覆盖（36 条）
  A 组（单元级、纯几何 ⇒ 确定性、无时序、无鼠标）
    A1  六宿主 × 48 采样点：返回点①**落在墨迹上**（两把独立尺子交叉）、②是**最近点**
        （判据用解析式；段上 400 点密采样只用来自证解析尺子没写错）
    A2  null 语义：`host=null` / `host.dead` / 场源 kind（E/B/q/I）⇒ 必须**严格** `null`
    A3  T 杆：段内取垂足、段外**夹到端点**（不许落在延长线上）
    A4  S 弹簧：`e0—e1` 线段的垂足与端点夹取
    A5  字母刚体（无 kind，有 hw/hh）：框外→夹到框上；框内→**推到最近的边**（含旋转框）
  D 组（原 3a~3g 的**函数层**；★期望值全部从页面常量派生、一个数值都不写死）
    D1  `SPR_KS_DEF == PARAM_DEFS.sk.def`（不许另写一套默认值）
    D2  默认劲度落在量程内（当年 `max=200` 把 94 卡出量程过）
    D3  新建弹簧的 `B.ks` 取自默认值
    D4  面板初值就是专用字段（`paramV(sk)==B.ks`、`paramV(slen)==B.len`）
    D5/D6 ★把 `B.ks`/`B.len` 改成**偏离默认**的值后 `paramV` 必须跟随
        —— 光看默认值分不出「特判存在与否」（默认时两者恰好相等）⇒ 必须先造出 A≠B 的状态
    D7  弹簧出生长度落在滑块量程内
    D8~D11 【R124 新增，真实鼠标点击】参数面板「默认」按钮必须回到**被点那一行**的默认值
        —— 守 R124 修掉的**闭包共享**缺陷（`renderParamPanel` 的 handler 直接闭包引用
           `var spec`，而 `var` 是**函数作用域**的循环变量 ⇒ 每一行的「默认」都只改**最后一行**）。
        ★夹具必须先 `applyParam` 把三行**都 arm 成非默认值**（ks 200 / slen 220 / sdamp 5.8），
          否则「点默认前后本来就该一样」= 瞎判据（R123 刚写进纪律的那条，本轮又差点再犯）。
        · D8  点 **sk 行**的「默认」⇒ ks 回落到 `PARAM_DEFS.sk.def`
        · D9  点 **slen 行**的「默认」⇒ len 回落到 `PARAM_DEFS.slen.def`
        · D10 点 **W 体 wmass 行**的「默认」⇒ mMul 回落到 `PARAM_DEFS.wmass.def`（第二对照面板）
        · D11 点 sk/slen 行**不该**动到面板最后一行 sdamp（arm 值 5.8 必须保持 5.8）
        ★四条的期望值**全部从页面常量 `PARAM_DEFS.*.def` 派生**，一个数值都没写死。
        ★D11 与 D8/D9/D10 是**互补的两面**：前者量「别行被误改」，后者量「本行没回落」。
        ★★R133 补的**夹具坑（D10 专有，slen 侥幸躲过）**：产品每帧 `clampParamPanel()` 按面板
          **实际高度**把面板夹回视口；面板渲染后还会变高（接触区行数逐帧增减），R133 的
          「运动轨迹」区块又加了一块 ⇒ W 体面板 557→640px ⇒ **整体上移 83px**。
          D10 原先复用 ARM_W 那一刻量到的按钮矩形 ⇒ 点在了空白处（症状：`mMul 2→2`，
          看上去像「点默认没反应」，其实是**尺子在挪**）。修法 = 点击前**重取坐标**，
          且判据是「连续两次读数一致」的**有界稳定等待**（`stable_btn_rect`，sk/slen/wmass 三处统一）
          —— 不是等一个拍脑袋的固定毫秒（固定时长在机器忙时会偶发假红）。
          ★回滚二分自证：拿 `backups/index_20261006_R133_pre-trail.html` 当基线跑本尺子
            = `R61_ALL_OK: True`；在新坐标上点 = `mMul 2→1`（期望 1）⇒ **产品无回归**。
    D12~D13【R125 新增：用户「点默认没反应」的**第二条**通道，与 R124 的闭包共享并列】
        · D12 参数表里**写了**的 min/max/step/siK/def 在**运行时**必须是真的 number。
              病理：`def:某常量` 而该常量用 `var` 声明在参数表**之后** ⇒ `var` 只提升声明、
              不提升赋值 ⇒ 求值那一刻是 `undefined` ⇒ 该行「默认」把 undefined 喂进 applyParam
              （入口 `val=+val||0` ⇒ 0）⇒ 被 clamp 到**量程下限**，而不是默认值。
              ★R102 已在 `CONV_DEF` 上踩过**同一个坑**（只搬了那一个常量、没做全量扫描），
                R108 加地面参数时又踩一遍（`GROUND_SPAWN_LEN`）。D12 把这一类封死。
        · D13 地面「长度 length」行：arm 到非默认 → **真实鼠标**点「默认」→ 必须回到
              `GROUND_SPAWN_LEN`（改前：`def` 是 undefined ⇒ 掉到量程下限 60px 而不是 260px）。
        ★D12 的「**字段未写**」不算缺陷（如 siK 取 `spec.siK||1`，是合法缺省）；
          只把「**写了却求值成 undefined/NaN**」算缺陷 —— 这才是 var 提升那一类。
        ★D13 按**行序 = `paramDef()` 的 ids 顺序**取行的 key，**不按 `.plab` 文本反查**：
          `质量 mass` 被 mass/rodmass/wmass 三个参数共用（`弹性 bounce`、`摩擦系数 μ` 同样重复），
          按标签反查会命中错的那个 —— R125 的仪器第一版就在这上面栽过，出了**假红**。
        ★★R143-m 修 D13 的**间歇性红**（单跑 1 红 1 绿；R143-l 那次也是 FLAKY ⇒ **与本轮改动无关**）：
          现场（`_diag_r143m_d13.py`）显示 `pbox.style.left` 在 **857px / 842px 两档之间跳**
          （差 15px = 面板让位带），而原夹具量矩形是**另一次 evaluate 的快照** ⇒ 按下时可能已过期。
          修法 = **点之前当场重取矩形** + **有界重试（≤3，`tries` 原样打印）**；
          断言一字未改（值必须回到出生值 **且** `B.len` 同回）—— 只补偿"点空"，不放宽阈值。
    D14~D15【R126 新增：用户「你这个弹簧的默认长度和初始长度不一致啊，肯定以初始长度为准啊」】
        —— 一句话的**三条通道**（同一病理：默认值 ≠ 出生值）：
          ① `spring/slen` 出生 110px、`def` 写死 170 ⇒ 点默认把 0.423 m 跳到 0.654 m
          ② `rope/rlen`  同一病理的第二条通道（出生 110px、`def` 写死 170）
          ③ `W-circle/wbounc` —— **默认值不可能是个常数**：圆出厂弹性 = `BALL_REST`(0.52)、
             其它 W 体 = 0；修法是让读数与默认值共用同一个 `wBouncDef(B)`
        · D14 **结构性**（只读页面常量，不点鼠标）：
              `PARAM_DEFS.{slen,rlen,rodlen,gndlen}.def` 必须**逐位等于**对应 `*_SPAWN_LEN`。
              守的是「**同一个语义两处真源**」—— R97 改了出生长度 110、参数表留 170，就是这么漂移的。
              它最便宜、最先红：漂移在「行为可见」之前就被抓住（M-F/M-E 都死在它手上）。
        · D15 **黑盒**（真实鼠标；`spring/slen` + `rope/rlen` + `W-circle/wbounc` 各点一次）：
              出生读数 → arm 成偏离值 → 点「默认」→ 读数**必须逐位回到出生读数**。
              ★**一个内部字段都不读** —— 第一版拿静态 `PARAM_DEFS[k].def` 当期望值，对通道③
                必然假红（那行本来就不是常数）⇒ 改成纯黑盒「点进去多少、读出来多少」。
              ★**静场前置**：点之前把本体钉成静态（`Matter.Body.setStatic`）。实测否证过两条更省事的：
                `timing.timeScale=0` 对本产品无效（它是**直接**调 `Engine.update`，见 `index.html:10230`）；
                `MW.engine.enabled=false` 实测 400ms 仍位移 145px。不静场时「读矩形→点鼠标」会偶发
                点空（R126 实测 1 次：出生 0.52 → 点后 0.55 = arm 值，且**无任何页面异常**）。
              ★有界重试 3 次，**重试次数原样打印**（`试N次`）—— 只补偿「点击没落地」这种交互时序，
                判据本身一次都没放宽；实测钉住后 5/5 稳定且**全是「试1次」**（重试从未触发）。

## 明确**不**覆盖（同轮如实登记 —— 别当成这里漏了）
  · B 组（1b/1c 真鼠标贴面/不锚定）、C 组（2a~2d 垃圾桶四路径）
  · D 组 3a~3g 里**「在真实滑块上拖值」**那半条（本文件 D8~D11 只覆盖了**点「默认」复位**
    那半条；arm 走的是 `applyParam` —— 也就是滑块/输入框 `oninput` 最终调用的**同一个写入
    函数**，但**没经过真实鼠标拖滑块**这条 DOM 通道）
  · D14/D15 只覆盖**四个长度参数 + 圆的弹性**这三条通道；其余 22 行（W 体质量/μ/空气、
    杆、带子、铰链、地面角度…）的「默认 == 出生」由 `_diag_r126a.py` **逐行实测过全绿**，
    但**没有**进本守卫（避免每条都点一次鼠标把守卫拖慢）—— 需要时按同一模板加进 D15_TARGETS。
  · D15 的「**真实滑块上拖值**」那半条仍未覆盖（同 D8~D11 的说明）。
  · `hostMidSnapPoint` / `hostClosestPointToLine` 的语义不在本文件范围内
    （前者的守卫是 `_diag_r106c.py` / `_diag_r105w.py`，后者 R66b 已整段移除）。

## 变异体（证明判据还有牙 —— 四具的红集**互不重叠**）
  由 `_mk_mut_r61.py` 生成，四具都**不入册**（只作 A/B 证据）：
  · M-A `_mut_r61_A_nosnap.html`：W 分支改成原样返回 ⇒ **A1 六条全红**（偏离 170~434px），
        而 A2/A3/A4/A5/D 全绿 —— A5 走的是「无 kind」分支，本就不该被牵连
  · M-B `_mut_r61_B_noframe.html`：字母刚体「框内推边」短路 ⇒ **只有 A5-center/A5-rot 红**
        （到边界 40px 而非 0px），A1 六条全绿
  · M-C `_mut_r61_C_nokslots.html`：`paramV` 摘掉 k/L₀ 特判 ⇒ **实测红集 = {D5, D6}**（A 组全绿）。
        ★R126 复测变化：**D4 由红转绿**，原因如实记录 —— D4 是合取式
          「`paramV(sk)==B.ks` 且 `paramV(slen)==B.len`」，它当年靠 `slen` 那半边（110 vs 170）
          才有牙；R126 把 `slen.def` 与出生值对齐（都是 110）后，**新弹簧上两者恰好相等** ⇒
          「特判缺失」不再被 D4 看见。⇒ 这一支的判别力现在**全部落在 D5/D6**（它们先造 A≠B 状态）。
          ★这不是判据失效（M-C 仍然红），而是**判据的牙随产品常量变化而移动**的实证：
            被修好的不一致，会顺手拿走一条判据的判别力 —— 故每次产品常量变动后必须**重测变异体红集**。
  · M-D `_mut_r61_D_specclosure.html`：【R124 新增】还原「默认」按钮的闭包共享缺陷
        （★R126 更新锚点：该行已改用 `paramDefVal(...)`，变异体里**保留**它、只拆掉 IIFE
          ⇒ 精确复原「闭包共享 `var spec`」这一个缺陷，不混入 R126 的通道）
        ⇒ **实测红集 = {D8, D9, D10, D11, D13, D15}**（A 组 21 条 + D1~D7 + D14 全绿）。
        ★我预写文档时猜「D8/D9/D10 红、D11 绿」，**实测 D11 也红 —— 我猜错了，如实记录**。
          D11 问的是「点 A 行会不会牵连 B 行」，而本缺陷的病理**就是牵连** ⇒ D11 不是负对照，
          而是**最直接的探测器**，与 D8/D9/D10 互补（一个量「本行没回落」、一个量「别行被误改」）。
  · M-E `_mut_r61_E_gndlenlate.html`：【R125 新增，**两处**替换】把 `var GROUND_SPAWN_LEN=260;`
        的声明从参数表**之前**搬回文件后半（= 复原 R125 修之前的真实现状）
        ⇒ **实测红集 = {D12, D13, D14}**（R126 复测：D14 结构性判据也抓住它 ⇒ 由 2 条扩到 3 条）：
           · D12 报 `gndlen.def=undefined`
           · D13 报「⇒ 60 → 60」（arm 都 arm 不动：`def+30` = NaN ⇒ `+NaN||0` ⇒ 0 ⇒ clamp 到下限 60）
  · M-F `_mut_r61_F_slenlit.html`：【R126 新增】把 `slen.def` 从「引用 `SPR_SPAWN_LEN`」改回
        **写死 170**（= 复原 R97 的「同一语义两处真源」）
        ⇒ **实测红集 = {D14, D15}**
  · M-G `_mut_r61_G_bounclit.html`：【R126 新增】只回退**通道③**：「默认」按钮重新用静态 `spec.def`
        而读数仍走 `wBouncDef(B)` ⇒ 圆出厂 0.52、点默认写 0
        ⇒ **实测红集 = {D15}**，且明细里**只有 `W-circle/wbounc` 一条**
          —— 证明 D15 对通道③**独立**有牙，不是靠通道①②顺带抓的
  ★真实备份 A/B：`backups/index_20260923_R126_pre.html` ⇒ **{D14, D15}**，与合成变异体 M-F
    **逐条一致**（红集相同 = 修复指向正确）。
  红集汇总（36 条口径，★R126 全部**重测**过，不沿用旧记录）：
    {A1×6} / {A5-center, A5-rot} / **{D5, D6}** / **{D8,D9,D10,D11,D13,D15}** / **{D12,D13,D14}**
    / **{D14,D15}** / **{D15}**
  ★M-E 由 {D12,D13} 扩到 {D12,D13,D14}、M-D 由 4 条扩到 6 条 —— 都是 R126 新加的判据**多抓到的**，
    不是判据变松。反过来 M-C 由 3 条缩到 2 条（见上），是**常量变动把 D4 的牙移走了**。
  —— 五具两两不重叠。
  ★★A/B 双臂（比合成变异体更硬）：**真实的 `backups/index_20260923_R125_pre.html`**
     在同一把尺子下也给出 **{D12, D13} 红**（与 M-E 完全一致）⇒ 既证明判据有牙，
     也证明**修复本身就是那两条转绿的原因**。

末行 `R61_ALL_OK: <bool>`。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r124a as R124      # ★复用同一份面板 helper（HELPERS / ARM / ARM_W / SNAP_*）：
                                #   那边是「定位仪器」，这边是「守卫」，尺子只造一次
import _diag_r126a as R126      # ★R126：复用「出生值 vs 点默认」那套黑盒 plumbing
                                #   （HELPERS / PLACE —— 枚举行、arm、真鼠标点、再读）

HERE = os.path.dirname(os.path.abspath(__file__))
# ★argv[1] = 被测基线（缺省 index.html）。变异测试时指到 `_mut_r61_*.html`
#   —— 探针透传 argv 是本项目纪律（R105⑧ 起），否则变异体没法用同一把尺子量。
_BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
HTML = _BASE if os.path.isabs(_BASE) else os.path.join(HERE, _BASE)
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
EPS = 0.02          # px：亚像素级容差（浮点误差量级 1e-13，留 4 个数量级余量）

# 清场 + 造好 Matter 世界（`mkBoundary` 内部会调 `buildMatterBody` ⇒ 必须先 `ensureMatter`）
SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();     // ★MW 懒创建
  window.__L={ok:true,scn:arg&&arg.scn};
  return {n:bodies.length,uni:PHYS_MODE};
}"""

# ─────────────────────────────────────────────────────────────────────────────
# A 组：单元级语义。全部是纯函数调用 ⇒ 同一次 evaluate 内取完（原子取数纪律）
# ─────────────────────────────────────────────────────────────────────────────
A_PROBE = r"""(arg)=>{
  var out={hosts:[],nulls:{},rod:{},spr:{},let:{},ks:{},err:null};

  // ---- 探针自带的独立尺子（不复用被测实现）------------------------------------
  function segPtDist(ax,ay,bx,by,px,py){                 // 点到线段的距离
    var dx=bx-ax,dy=by-ay,L2=dx*dx+dy*dy;
    var t=L2>0?Math.max(0,Math.min(1,((px-ax)*dx+(py-ay)*dy)/L2)):0;
    return Math.hypot(px-(ax+t*dx),py-(ay+t*dy));
  }
  function hostSegs(h){                                   // 宿主的世界折线段
    var c=Math.cos(h.th||0),s=Math.sin(h.th||0),n=h.pts.length;
    var lim=h.closed?n:n-1,o=[];
    for(var i=0;i<lim;i++){
      var a=h.pts[i],b=h.pts[(i+1)%n];
      o.push([h.x+a[0]*c-a[1]*s, h.y+a[0]*s+a[1]*c,
              h.x+b[0]*c-b[1]*s, h.y+b[0]*s+b[1]*c]);
    }
    return o;
  }
  function segsMin(segs,px,py){
    var bd=1e9;
    for(var i=0;i<segs.length;i++){
      var d=segPtDist(segs[i][0],segs[i][1],segs[i][2],segs[i][3],px,py);
      if(d<bd)bd=d;
    }
    return bd;
  }
  function denseMin(segs,px,py){                          // 自证用：段上 400 点密采样（数值下界）
    var bd=1e9,NS=400;
    for(var i=0;i<segs.length;i++){
      var x0=segs[i][0],y0=segs[i][1],x1=segs[i][2],y1=segs[i][3];
      for(var k=0;k<=NS;k++){
        var t=k/NS,d=Math.hypot(px-(x0+(x1-x0)*t),py-(y0+(y1-y0)*t));
        if(d<bd)bd=d;
      }
    }
    return bd;
  }
  function sample48(cx,cy,R){                             // 8 方位 × 6 半径 = 48 点
    var ang=[0,45,90,135,180,225,270,315],rat=[0.0,0.35,0.7,1.0,1.5,2.4],o=[];
    for(var i=0;i<8;i++)for(var j=0;j<6;j++){
      var a=ang[i]*Math.PI/180,r=rat[j]*R;
      o.push([cx+Math.cos(a)*r,cy+Math.sin(a)*r]);
    }
    return o;
  }
  function runHost(host,tag){
    var bad=[];
    if(!host){bad.push('宿主构造失败(返回 null)');return {tag:tag,bad:bad,n:0};}
    var segs=hostSegs(host);
    var R=Math.max(host.hw||30,host.hh||24)*1.6;
    var pts=sample48(host.x,host.y,R);
    var m={onInk:0,prodInk:0,near:0,gap:0,neg:0},n=0,nnull=0;
    for(var i=0;i<pts.length;i++){
      var px=pts[i][0],py=pts[i][1];
      var q=hostClosestPoint(host,px,py);
      if(!q){nnull++;continue;}                            // null 不该出现在这里
      n++;
      var a=segsMin(segs,q.x,q.y);                          // 尺子①我的独立实现（解析）
      var b=(typeof inkPointDist==='function')?inkPointDist(host,q.x,q.y):0;  // 尺子②产品自带
      var an=segsMin(segs,px,py);                           // 点到墨迹的**解析**最短距离
      var dn=denseMin(segs,px,py);                          // 数值密采样：只用于自证解析式
      var dp=Math.hypot(px-q.x,py-q.y);
      if(a>m.onInk)m.onInk=a;
      if(b>m.prodInk)m.prodInk=b;
      if(Math.abs(dp-an)>m.near)m.near=Math.abs(dp-an);     // ★最近性：解析式，精确
      var g=dn-an;                                          // 密采样是下界的近似 ⇒ 必 ≥ 解析值
      if(g>m.gap)m.gap=g;
      if(g<-1e-9)m.neg++;
    }
    return {tag:tag,n:n,nnull:nnull,npts:pts.length,nseg:segs.length,
            wshape:host.wshape,closed:host.closed,hw:host.hw,hh:host.hh,
            onInk:m.onInk,prodInk:m.prodInk,near:m.near,gap:m.gap,neg:m.neg,bad:bad};
  }

  try{
    if(typeof mkBoundary!=='function'||typeof hostClosestPoint!=='function'){
      out.err='产品符号缺失：mkBoundary / hostClosestPoint 不是全局函数';return out;
    }
    // ---- A1 六宿主（全部走产品真实路径：shapeOutline → mkBoundary）----------
    var pins=[['circle',140,240,260,360],['rect',380,240,540,360],['tri',620,240,780,360]];
    for(var i=0;i<pins.length;i++){
      var o=shapeOutline(pins[i][0],pins[i][1],pins[i][2],pins[i][3],pins[i][4]);
      out.hosts.push(runHost(mkBoundary(o.pts,{shape:o.shape,rad:o.rad}),pins[i][0]));
    }
    out.hosts.push(runHost(mkBoundary([[900,300],[1120,300]],{closed:false}),'hline'));
    out.hosts.push(runHost(mkBoundary([[200,450],[200,660]],{closed:false}),'vline'));
    out.hosts.push(runHost(mkBoundary([[420,460],[540,540],[660,470]],{closed:false}),'polyline'));

    // ---- A2 null 语义 -------------------------------------------------------
    // ★严格 `=== null`（不是 falsy）：用来区分「显式返回 null」与「返回 undefined / 缺字段」
    function isNull(v){return v===null;}
    out.nulls.hostNull = isNull(hostClosestPoint(null,100,100));
    var deadH={x:100,y:100,th:0,pts:[[-50,-25],[50,-25],[50,25],[-50,25]],closed:true,
               hw:50,hh:25,kind:'W',dead:true};
    out.nulls.dead  = isNull(hostClosestPoint(deadH,100,100));
    out.nulls.srcE  = isNull(hostClosestPoint({kind:'E',x:100,y:100},100,100));
    out.nulls.srcB  = isNull(hostClosestPoint({kind:'B',x:100,y:100},100,100));
    out.nulls.srcq  = isNull(hostClosestPoint({kind:'q',x:100,y:100},100,100));
    out.nulls.srcI  = isNull(hostClosestPoint({kind:'I',x:100,y:100},100,100));

    // ---- A3 T 杆（水平：x 300..500 @ y=600）--------------------------------
    var R1={kind:'T',x:400,y:600,th:0,len:200};
    out.rod.inside = hostClosestPoint(R1,400,650);          // 正下方 50 ⇒ 期望垂足 (400,600)
    out.rod.beyond = hostClosestPoint(R1,700,600);          // 右端外 200 ⇒ 期望夹到端点 (500,600)

    // ---- A4 S 弹簧（e0(800,600) — e1(1000,600)）------------------------------
    var S1={kind:'S',e0:{x:800,y:600},e1:{x:1000,y:600}};
    out.spr.inside = hostClosestPoint(S1,900,640);          // 期望垂足 (900,600)
    out.spr.beyond = hostClosestPoint(S1,1200,600);         // 期望夹到端点 (1000,600)

    // ---- A5 字母刚体（无 kind ⇒ 走 hw/hh 分支）------------------------------
    var L1={x:400,y:700,th:0,hw:60,hh:40};
    out.let.outside = hostClosestPoint(L1,700,700);         // 框外右侧 ⇒ 期望 (460,700)
    out.let.edge    = hostClosestPoint(L1,460,700);         // 已在边上 ⇒ 期望原地 (460,700)
    out.let.inside  = hostClosestPoint(L1,400,660);         // 框内偏上 20 ⇒ 期望推到上边 (400,660)
    out.let.center  = hostClosestPoint(L1,400,700);         // 框内正中 ⇒ 推到最近边（|h|-|l| 大者）
    var L2={x:900,y:700,th:Math.PI/4,hw:60,hh:40};
    out.let.rot = hostClosestPoint(L2,900,700);             // 旋转框内正中
    out.let.rotMeta={x:L2.x,y:L2.y,th:L2.th,hw:L2.hw,hh:L2.hh};

    // ---- D 组：劲度三处一致（★全部从页面常量派生，一个数值都不写死）----------
    out.ks.def = (typeof SPR_KS_DEF!=='undefined')?SPR_KS_DEF:null;
    out.ks.pdef = (typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS.sk)?PARAM_DEFS.sk.def:null;
    out.ks.pmax = (typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS.sk)?PARAM_DEFS.sk.max:null;
    out.ks.pmin = (typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS.sk)?PARAM_DEFS.sk.min:null;
    out.ks.dampDef = (typeof SPR_DAMP!=='undefined')?SPR_DAMP:null;

    // ---- D 组（续）：造一个**真实弹簧**，验「专用字段 vs 通用参数槽」--------------
    // R61 的第三个 bug 就是：`paramV` 只读 `B.param` 与 `spec.def`，而弹簧的 k/L₀ 实际存在
    // `B.ks`/`B.len` ⇒ 面板永远显示 def，用户改了也被盖回去。★光看默认值分不出「特判存在与否」
    // （默认时 B.ks 恰好 == def）⇒ 必须**先把字段改成偏离默认的值**再读（先制造 A≠B×常数 的状态）。
    var SP=(typeof placeDevice==='function')?placeDevice('spring',700,400):null;
    out.sprMade=!!SP;
    if(SP){
      out.ks.newSpring={kind:SP.kind,ks:SP.ks,len:SP.len,
                        pSk:paramV(SP,'sk'),pSlen:paramV(SP,'slen'),
                        defSk:PARAM_DEFS.sk.def,
                        defSlen:(PARAM_DEFS.slen?PARAM_DEFS.slen.def:null)};
      var NEWK=SPR_KS_DEF+37;                       // ★刻意偏离默认
      SP.ks=NEWK;
      out.ks.followK={set:NEWK,got:paramV(SP,'sk'),def:PARAM_DEFS.sk.def};
      var NEWL=(PARAM_DEFS.slen&&PARAM_DEFS.slen.def?PARAM_DEFS.slen.def:110)+23;
      SP.len=NEWL;
      out.ks.followL={set:NEWL,got:paramV(SP,'slen'),
                      def:(PARAM_DEFS.slen?PARAM_DEFS.slen.def:null)};
    }
    // 顺带**如实呈现**（不判「哪个对」）：出生长度与滑块占位默认是**两个不同**的量。
    //   `SPR_SPAWN_LEN`（= makeSpring 的长度钳制下限）决定**画出来的**弹簧多长；
    //   `PARAM_DEFS.slen.def` 只在没有选中体时作滑块占位。两者数值不同（110 vs 170）本身
    //   不是缺陷 —— 但「选中弹簧后点『默认』会回到 def」这条往返没测，故只登记不判。
    out.ks.spawnLen = (typeof SPR_SPAWN_LEN!=='undefined')?SPR_SPAWN_LEN:null;
    out.ks.slenRange = (PARAM_DEFS.slen)?[PARAM_DEFS.slen.min,PARAM_DEFS.slen.max]:null;
  }catch(e){out.err=String(e)+' @ '+(e&&e.stack?String(e.stack).split('\n')[1]:'');}
  return out;
}"""

# ---- D12（R125 新增）：参数表里**写了**的数值字段，在运行时必须真的是 number ----
#   病理（R125 用户报「点默认不回去」的第二条通道）：`def:某常量` 而该常量用 `var` 声明在
#   `PARAM_DEFS` **之后** ⇒ `var` 只提升声明、不提升赋值 ⇒ 求值那一刻是 `undefined`
#   ⇒ 该行「默认」把 undefined 喂进 applyParam（入口 `val=+val||0` ⇒ 0）⇒ 落到量程下限。
#   ★R102 已在 `CONV_DEF` 上踩过同一个坑、只搬了那一个常量；R108 又踩一遍（GROUND_SPAWN_LEN）。
#   ⇒ 本判据把「这一类」封死：**字段根本没写**是合法缺省（如 siK 取 `spec.siK||1`），
#     **写了却求值成 undefined/NaN** 才是缺陷。
D12_PROBE = r"""()=>{
  var F=['min','max','step','siK','def'],bad=[],n=0;
  for(var k in PARAM_DEFS){
    var s=PARAM_DEFS[k];if(!s||s.key===undefined)continue;
    n++;
    for(var f=0;f<F.length;f++){
      var fld=F[f];
      if(!Object.prototype.hasOwnProperty.call(s,fld))continue;   // 合法缺省，不算缺陷
      if(typeof s[fld]!=='number'||isNaN(s[fld]))bad.push(k+'.'+fld+'='+String(s[fld]));
    }
  }
  return {n:n,bad:bad};
}"""

# ---- D13（R125 新增）：地面「长度 length」行点「默认」必须回到 GROUND_SPAWN_LEN ----
#   期望值**从页面常量 `GROUND_SPAWN_LEN` 派生**，不写死 260（R61 当年写死 94 假红的纪律）。
#   ★行的 key 按**行序 = `paramDef()` 的 ids 顺序**取 —— 不能按 `.plab` 文本反查：
#     `质量 mass` 被 mass/rodmass/wmass 三个参数共用（`弹性 bounce`、`摩擦系数 μ` 同样重复），
#     按标签反查会命中错的那个（R125 的仪器第一版就在这上面栽过一次，出了假红）。
GRD_ARM = r"""()=>{
  var out={err:null,cfg:{},rect:null};
  try{
    var G=placeDevice('ground',700,600);
    if(!G){out.err='placeDevice("ground") 没造出地面';return out;}
    window.__G=G;openParams(G);
    out.cfg={def:PARAM_DEFS.gndlen.def,
             spawn:(typeof GROUND_SPAWN_LEN!=='undefined')?GROUND_SPAWN_LEN:null,
             born:paramV(G,'gndlen')};
    // ★先 arm 成非默认值（不 arm 就是瞎判据）
    applyParam(G,PARAM_DEFS.gndlen,PARAM_DEFS.gndlen.def+30);
    renderParamPanel();
    out.armed=paramV(G,'gndlen');
    var ids=paramDef(G),rs=prows.children,pr=[];
    for(var i=0;i<rs.length;i++)if((' '+rs[i].className+' ').indexOf(' prow ')>-1)pr.push(rs[i]);
    for(var j=0;j<pr.length;j++){
      if(ids[j]!=='gndlen')continue;
      var bs=pr[j].getElementsByTagName('button');
      for(var b=0;b<bs.length;b++)if(bs[b].textContent==='默认'){
        var bb=bs[b].getBoundingClientRect();
        out.rect={x:bb.x+bb.width/2,y:bb.y+bb.height/2};}
    }
    if(!out.rect)out.err='没找到 gndlen 行的「默认」按钮';
  }catch(e){out.err=String(e)+' @ '+(e&&e.stack?String(e.stack).split('\n')[1]:'');}
  return out;
}"""
GRD_READ = r"""()=>({v:paramV(window.__G,'gndlen'),len:window.__G.len})"""

# ★★R143-m 修 FLAKY 用：**当场重取**「默认」按钮矩形 + 把 click 落点的现场一并取回
#   （项目纪律：修 flaky 要先有现场，不许「重试到绿」就完事）。
#   实测（`_diag_r143m_d13.py`，同会话连做 6 次）：面板会在**两个位置之间跳**
#   （`pbox.style.left` = 857px / 842px，差 **15px** = 面板让位带 `W_PANEL_HANDLE_BAND`），
#   而 `GRD_ARM` 是在**它自己那次 evaluate 里**量的矩形 ⇒ 到 Python 按下时可能已经过期。
GRD_BTN = r"""()=>{
  var ids=paramDef(window.__G),rs=prows.children,pr=[];
  for(var i=0;i<rs.length;i++)if((' '+rs[i].className+' ').indexOf(' prow ')>-1)pr.push(rs[i]);
  for(var j=0;j<pr.length;j++){
    if(ids[j]!=='gndlen')continue;
    var bs=pr[j].getElementsByTagName('button');
    for(var b=0;b<bs.length;b++)if(bs[b].textContent==='默认'){
      var q=bs[b].getBoundingClientRect(),cx=q.x+q.width/2,cy=q.y+q.height/2;
      var e=document.elementFromPoint(cx,cy);
      return {x:cx,y:cy,
              rect:[+q.x.toFixed(1),+q.y.toFixed(1),+q.width.toFixed(1),+q.height.toFixed(1)],
              panel:[pbox.style.left,pbox.style.top],
              on:pbox.classList.contains('on'),
              at:e?{tag:e.tagName,cls:String(e.className||''),
                    txt:(e.textContent||'').slice(0,8),isBtn:(e===bs[b])}:null};
    }
  }
  return null;}"""

# ---- D14（R126 新增，**结构性**）：长度类参数的默认值必须与「出生尺寸常量」**同源** ----
#   用户原话：「你这个弹簧的默认长度和初始长度不一致啊，肯定以初始长度为准啊」。
#   病理 = **同一个语义两处真源**：`PARAM_DEFS.slen.def` 与 `SPR_SPAWN_LEN` 各写一个数
#   ⇒ 改了一处，另一处悄悄漂移（R97 改了出生值 110、参数表留在 170，用户实测报出）。
#   ★这条判据**只读页面常量**、不点鼠标 ⇒ 最便宜、最先红，漂移在「行为可见」之前就被抓住。
#   判据：`PARAM_DEFS[k].def` 必须**逐位等于**对应出生常量（不是「差不太多」）。
D14_PROBE = r"""()=>{
  var m=[['slen','SPR_SPAWN_LEN'],['rlen','ROPE_SPAWN_LEN'],
         ['rodlen','ROD_SPAWN_LEN'],['gndlen','GROUND_SPAWN_LEN']];
  var out=[];
  for(var i=0;i<m.length;i++){
    var k=m[i][0],cn=m[i][1];
    var cv=(typeof window[cn]!=='undefined')?window[cn]:undefined;
    var s=PARAM_DEFS[k];
    out.push({key:k,cname:cn,cval:(typeof cv==='number')?cv:null,
              def:(s&&typeof s.def==='number')?s.def:null,
              defType:s?typeof s.def:'nospec'});
  }
  return out;
}"""

# ---- D15（R126 新增，**黑盒**）：点「默认」之后，值必须回到**它出生时的那个值** ----
#   覆盖 R126 修掉的**三条通道**（同一句话的三个面）：
#     ① `spring/slen` —— 出生 110px、默认曾写死 170 ⇒ 点默认把弹簧从 0.423 m 跳到 0.654 m
#     ② `rope/rlen`   —— 同一病理的第二条通道（出生 110px、默认写死 170）
#     ③ `W-circle/wbounc` —— **默认值不可能是个常数**：圆出厂弹性 = BALL_REST(0.52)、其它 W 体 = 0
#        ⇒ 修法 = 读数与默认值共用同一个 `wBouncDef(B)`（R126 之前两者各写一套表达式）
#   ★量法（与 `_diag_r126a.py` 同一把尺子，**纯黑盒**）：出生读数 → arm 成偏离值 →
#     **真实鼠标**点该行「默认」→ 读数**必须 == 出生读数**。
#     v1 曾拿静态 `PARAM_DEFS[k].def` 当期望值 ⇒ 对通道③必然假红（那行本来就不是常数），
#     故本判据**一个内部字段都不读**，只看「点进去多少、读出来多少」。
D15_TARGETS = [("spring", "slen"), ("rope", "rlen"), ("W-circle", "wbounc")]


def _d15_ok(d):
    """D15 单条判据：无错、出生读数与点击后读数都取到、且**逐位相等**。
    ★用严格数值比较而不是「差不太多」—— 这行量的就是「一模一样地回到原值」。"""
    if d.get("err"):
        return False
    b, a = d.get("born"), d.get("after")
    if b is None or a is None:
        return False
    return abs(a - b) < 1e-9


def stable_btn_rect(pg, key, tries=14, gap=90, eps=0.5):
    """★R133 新增：**等参数面板稳定后**再取「默认」按钮坐标（有界、不做固定时长赌注）。

    病理（本轮实测）：产品每帧跑 `clampParamPanel()`（L9946，由 `updateParamContacts()` 调用），
    按面板**实际高度**把它夹回视口（`pbox.style.top = clamp(t, 4, innerHeight-prr.height-6)`）。
    面板高度在渲染后**还会变**（接触区行数逐帧增减），R133 的「运动轨迹」区块又给每个物体的
    面板加了一块 ⇒ W 体面板 557px → 640px ⇒ 超出可视高度 ⇒ 面板**整体上移 83px**。
    于是「读矩形 → 点鼠标」这个两步动作会点空（`_tmp_r61_d10_diag.py` 实测；症状看上去
    像「点默认没反应（mMul 2→2）」，其实是**尺子在挪**，产品在新坐标上是对的）。

    ★判据 = **连续两次读数一致**（<eps px）才认为面板不再动 —— 而不是 `wait_for_timeout(固定值)`：
      固定值在忙的机器上会偶发假红，而一次假红 = 整轮 core（~28min）×3（L0xx「修假红就是压缩耗时」）。
    ★有界：最多 tries 次；到顶就返回最后一次读数（比抛异常好 —— 探针绝不许抛异常）。
    """
    prev = cur = None
    for _ in range(tries):
        cur = pg.evaluate("()=>window.__H.btnRect('%s')" % key)
        if (cur and prev
                and abs(cur["y"] - prev["y"]) < eps and abs(cur["x"] - prev["x"]) < eps):
            return cur
        prev = cur
        pg.wait_for_timeout(gap)
    return cur


def main():
    print("被测基线: %s" % os.path.basename(HTML))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1000)
        st = pg.evaluate(SETUP, {"scn": "R61"})
        pg.wait_for_timeout(200)
        print("SETUP: 场上余留 %s 个体, PHYS_MODE=%s" % (st["n"], st["uni"]))

        res = pg.evaluate(A_PROBE)
        res12 = pg.evaluate(D12_PROBE)      # ★R125：参数表数值字段的运行时审计（只读，无副作用）
        res14 = pg.evaluate(D14_PROBE)      # ★R126：长度默认值 vs 出生常量（只读，无副作用）

        # ---- D8~D11：参数面板「默认」按钮必须回到**被点那一行**的默认值（真实鼠标）----
        #   守的是 R124 修掉的**闭包共享**缺陷：原来 handler 直接引用循环变量 `spec`，
        #   而 `var spec` 是**函数作用域** ⇒ 每一行的「默认」都只改**最后一行**的参数
        #   （弹簧面板只有 sdamp 会动、W 体面板只有 wair 会动），被点那一行纹丝不动。
        #   ★必须先 arm 成非默认值 —— 否则「点默认前后本来就该一样」，判据是瞎的。
        pg.evaluate(R124.HELPERS)
        pnl = {}
        arm = pg.evaluate(R124.ARM)
        pnl["arm_err"] = arm.get("err")
        pnl["arm"] = arm.get("armed")
        pnl["cfg"] = arm.get("cfg")
        r = stable_btn_rect(pg, "sk")
        if r:
            pg.mouse.click(r["x"], r["y"])
            pg.wait_for_timeout(220)
        pnl["afterSk"] = pg.evaluate(R124.SNAP_SP)
        r2 = stable_btn_rect(pg, "slen")      # ★R133：同「等稳定再取坐标」口径
        if r2:
            pg.mouse.click(r2["x"], r2["y"])
            pg.wait_for_timeout(220)
        pnl["afterSlen"] = pg.evaluate(R124.SNAP_SP)
        armw = pg.evaluate(R124.ARM_W)
        pnl["armw_err"] = armw.get("err")
        pnl["armw"] = armw.get("armed")
        pnl["cfgw"] = armw.get("cfg")
        # ★★R133：这里原来直接复用 `armw["rects"]["wmass"]` —— 那是 **ARM_W 那一刻**量到的矩形。
        #   产品每帧跑 `clampParamPanel()`（L9946，由 `updateParamContacts()` 调用），按面板
        #   **实际高度**把它夹回视口。面板高度在渲染后还会变（接触区行数逐帧增减），
        #   R133 的「运动轨迹」区块又给每个物体的面板加了一块 ⇒ W 体面板 557px → 640px
        #   ⇒ 超出可视高度 ⇒ 面板整体**上移 83px**（`_tmp_r61_d10_diag.py` 实测）
        #   ⇒ 上面那份矩形**按下时已经过期**，鼠标点在了空白处（按钮行本身没变）。
        #   ★修法 = **等它稳定 → 重取坐标 → 再点**（`stable_btn_rect`，判据是「连续两次读数一致」，
        #     不是等一个拍脑袋的固定毫秒 —— 固定时长在忙机器上会偶发假红）。
        #     **不改产品、不放宽阈值**（回滚二分：拿 `backups/index_20261006_R133_pre-trail.html`
        #     当基线跑本尺子 = `R61_ALL_OK: True`；在新坐标上点 = `mMul 2→1` ✅）。
        r3 = stable_btn_rect(pg, "wmass")     # ★重取（不是回放 ARM_W 那一刻的旧坐标）
        pnl["wmass_rect_stale"] = (armw.get("rects") or {}).get("wmass")
        pnl["wmass_rect_fresh"] = r3
        if r3:
            pg.mouse.click(r3["x"], r3["y"])
            pg.wait_for_timeout(220)
        pnl["afterW"] = pg.evaluate(R124.SNAP_W)

        # ---- D13：地面「长度 length」行（R125 修的 var 提升坑，真实鼠标）----
        #   ★★R143-m 修 FLAKY（单跑 1 红 1 绿；R143-l 那次也是 FLAKY ⇒ **与本轮改动无关**）：
        #     现场（`_diag_r143m_d13.py`）：`pbox.style.left` 在 **857px / 842px 两档间跳**
        #     （15px = 面板让位带），而 `GRD_ARM` 量的矩形是**它那次 evaluate 的快照**
        #     ⇒ 到 Python 按下时可能已经过期、按进缝里（实测 6 次里 0 次红、进程里却 1/2 红）。
        #     修法（与同文件 D15 同款，**不是放宽**）：① 点之前**当场重取**矩形；
        #       ② 有界重试 ≤3 并把 `tries` **原样打出来**；③ 断言一字不改（含 B.len）。
        g = pg.evaluate(GRD_ARM)
        grd = {"err": g.get("err"), "cfg": g.get("cfg") or {},
               "armed": g.get("armed"), "rect": g.get("rect")}
        grd["tries"] = 0
        grd["site"] = None
        if not grd["err"] and grd["rect"]:
            for _try in range(1, 4):
                _b = pg.evaluate(GRD_BTN)
                if not _b:
                    break
                grd["site"] = _b
                pg.mouse.click(_b["x"], _b["y"])
                pg.wait_for_timeout(220)
                grd["after"] = pg.evaluate(GRD_READ)
                grd["tries"] = _try
                if (grd["after"].get("v") == grd["cfg"].get("spawn")
                        and grd["after"].get("len") == grd["cfg"].get("spawn")):
                    break

        # ---- D15（R126）：黑盒采集 —— 点「默认」必须回到**出生值** ----
        #   ★分工与 D8~D13 相同：**真实鼠标 + pg.evaluate 在 with 块内采集**（`br.close()` 之后
        #     playwright 就停了，那时候再调 pg 会抛 "Event loop is closed"），断言放到块外面。
        #   ★纯黑盒：一个内部字段都不读（`PARAM_DEFS[*].def` 对「默认值随本体而定」的那行
        #     本来就不是期望值 —— 第一版拿它当尺子，对圆的弹性必然假红）。
        pg.evaluate(R126.HELPERS)
        d15 = []
        for _dev, _key in D15_TARGETS:
            _tag = "%s/%s" % (_dev, _key)
            _info = pg.evaluate(R126.PLACE, {"dev": _dev})
            if _info.get("err"):
                d15.append({"dev": _dev, "key": _key, "err": _info["err"]})
                continue
            _row = None
            for _r in (_info.get("rows") or []):
                if _r.get("id") == _key:
                    _row = _r
                    break
            if _row is None:
                d15.append({"dev": _dev, "key": _key, "err": "该器件面板里没有这一行"})
                continue
            if not _row.get("hasBtn"):
                d15.append({"dev": _dev, "key": _key, "err": "该行没有「默认」按钮"})
                continue
            # ★静场：把本体钉成静态（`Body.setStatic`）—— DOM 交互类量测的可靠前置。
            #   实测否证过两条更省事的做法：`timing.timeScale=0` 对**直接调 Engine.update**
            #   的产品无效（`index.html:10230`）；`MW.engine.enabled=false` 实测 400ms 仍动 145px。
            #   不静止的场景里，面板可能在两帧之间重排 ⇒ 「读矩形 → 点鼠标」会偶发点空
            #   （R126 实测到 1 次：出生 0.52 → 点后 0.55 = arm 值，且无任何页面异常）。
            pg.evaluate("()=>window.__R126.settle()")
            _ar = pg.evaluate("(i)=>window.__R126.arm(i)", _row["idx"])
            if _ar.get("err"):
                d15.append({"dev": _dev, "key": _key, "err": "arm 失败：" + _ar["err"]})
                continue
            # ★有界重试：**只**补偿「点击没落地」这种交互时序问题，
            #   重试次数**原样打印**（`tries`）—— 不许偷偷兜底，判据本身一次都没放宽。
            _rd, _tries = {}, 0
            for _try in range(1, 4):
                _rect = pg.evaluate("(i)=>window.__R126.btn(i)", _row["idx"])
                if not _rect:
                    break
                pg.mouse.click(_rect["x"], _rect["y"])
                pg.wait_for_timeout(180)
                _rd = pg.evaluate("(i)=>window.__R126.read(i)", _row["idx"]) or {}
                _tries = _try
                if _rd.get("v") is not None and abs(_rd["v"] - _row["born"]) <= 1e-9:
                    break
            _rec = {"dev": _dev, "key": _key, "born": _row.get("born"),
                    "armed": _ar.get("afterArm"), "after": _rd.get("v"),
                    "disp": _rd.get("disp"), "tries": _tries, "rect": _rect}
            # ★点击**没生效**时现场取证（R126 实测到 D15 时红时绿：一次 0.52→0.55 即点击没落地）
            #   —— 不猜原因，把「点到了谁 / 面板还在不在 / 本体是不是它」原样打出来。
            if _rd.get("v") is None or abs(_rd["v"] - _row["born"]) > 1e-9:
                _r2 = pg.evaluate("(i)=>window.__R126.btn(i)", _row["idx"])
                _rec["diag"] = {
                    "rect_read": _rect, "rect_now": _r2,
                    "crime": pg.evaluate("(a)=>window.__R126.crime(a)", _rect or _r2),
                    "row_now": pg.evaluate("(i)=>window.__R126.read(i)", _row["idx"]),
                    "errs_so_far": list(errs),
                }
            d15.append(_rec)
        br.close()

    if res.get("err"):
        print("!! 探针内部异常：%s" % res["err"])
        print("\nR61_ALL_OK: False")
        return 1

    ok = True
    lines = []

    def chk(tag, cond, msg):
        nonlocal ok
        ok = ok and bool(cond)
        lines.append("  [%s] %-10s %s" % ("OK" if cond else "FAIL", tag, msg))

    # ---- A1 ----
    print("\n== A1 六宿主 × 48 采样点（单元级）==")
    print("   %-9s %-6s %5s %5s  %-9s %-9s %-9s %-8s"
          % ("宿主", "closed", "n/48", "null", "落墨迹①", "落墨迹②", "最近性", "密采样自证"))
    for h in res["hosts"]:
        if h["bad"]:
            print("   %-9s !! %s" % (h["tag"], h["bad"][0]))
            chk("A1-" + h["tag"], False, "宿主构造失败：%s" % h["bad"][0])
            continue
        print("   %-9s %-6s %5d %5d  %-9.5f %-9.5f %-9.5f %-8.5f"
              % (h["tag"], h["closed"], h["n"], h["nnull"], h["onInk"], h["prodInk"], h["near"], h["gap"]))
        chk("A1-" + h["tag"],
            h["n"] == h["npts"] and h["nnull"] == 0 and h["neg"] == 0
            and h["onInk"] <= EPS and h["prodInk"] <= EPS and h["near"] <= EPS,
            "%s：%d/48 点非空、全部落在墨迹上（尺子① %.5f / 尺子② %.5f px）、且是最近点"
            "（解析偏差 %.5f px；密采样自证 %.5f px、负偏差 %d 次）"
            % (h["tag"], h["n"], h["onInk"], h["prodInk"], h["near"], h["gap"], h["neg"]))

    # ---- A2 ----
    print("\n== A2 null 语义（不可锚定 ⇒ 必须严格 === null）==")
    for k, v in res["nulls"].items():
        print("   %-9s → %s" % (k, "null" if v else "**非 null**"))
        chk("A2-" + k, v is True, "%s 严格返回 null（实测 %s）" % (k, "null" if v else "非 null"))

    # ---- A3 / A4 ----
    def near(a, b):
        return abs(a["x"] - b[0]) <= EPS and abs(a["y"] - b[1]) <= EPS

    print("\n== A3 T 杆（水平 300..500 @600）==")
    for k, exp in (("inside", (400.0, 600.0)), ("beyond", (500.0, 600.0))):
        q = res["rod"].get(k)
        got = (q["x"], q["y"]) if q else None
        print("   %-7s → %s（期望 %s）" % (k, got, exp))
        chk("A3-" + k, q is not None and near(q, exp),
            "T.%s = %s（期望 %s：段内取垂足 / 段外夹到端点，不许落在延长线上）" % (k, got, exp))

    print("\n== A4 S 弹簧（e0 800,600 — e1 1000,600）==")
    for k, exp in (("inside", (900.0, 600.0)), ("beyond", (1000.0, 600.0))):
        q = res["spr"].get(k)
        got = (q["x"], q["y"]) if q else None
        print("   %-7s → %s（期望 %s）" % (k, got, exp))
        chk("A4-" + k, q is not None and near(q, exp),
            "S.%s = %s（期望 %s）" % (k, got, exp))

    # ---- A5 字母刚体 ----
    print("\n== A5 字母刚体（hw=60, hh=40）==")
    L = res["let"]
    for k, exp in (("outside", (460.0, 700.0)), ("edge", (460.0, 700.0)), ("inside", (400.0, 660.0))):
        q = L.get(k)
        got = (q["x"], q["y"]) if q else None
        print("   %-8s → %s（期望 %s）" % (k, got, exp))
        chk("A5-" + k, q is not None and near(q, exp), "字母刚体 %s = %s（期望 %s）" % (k, got, exp))

    # 框内正中：必须从框内**推到边界**（不许停在原地）；旋转框同理，用「到边界距离 ≈0」判
    for tag, key in (("center", "center"), ("rot", "rot")):
        q = L.get(key)
        if not q:
            chk("A5-" + key, False, "字母刚体 %s 返回 None" % key)
            continue
        m = L["rotMeta"]
        # 用旋转框的本地坐标判「落在边界上」：max(|lx|/hw, |ly|/hh) ≈ 1
        if tag == "center":
            cx, cy, th, hw, hh = 400.0, 700.0, 0.0, 60.0, 40.0
        else:
            cx, cy, th, hw, hh = m["x"], m["y"], m["th"], m["hw"], m["hh"]
        dx, dy = q["x"] - cx, q["y"] - cy
        c, s = __import__("math").cos(th), __import__("math").sin(th)
        lx, ly = dx * c + dy * s, -dx * s + dy * c
        edge_d = min(abs(hw - abs(lx)), abs(hh - abs(ly)))
        inb = (abs(lx) <= hw + 1e-6) and (abs(ly) <= hh + 1e-6)
        print("   %-8s → (%.3f, %.3f)  本地(%.3f, %.3f) 到边界 %.5f px 在框内=%s"
              % (tag, q["x"], q["y"], lx, ly, edge_d, inb))
        chk("A5-" + tag, inb and edge_d <= EPS,
            "字母刚体 %s：框内点被**推到最近的边**（到边界 %.5f px、仍在框内）" % (tag, edge_d))

    # ---- D 组：劲度三处一致（期望值全部派生自页面常量）----
    ks = res["ks"]
    print("\n== D 劲度默认值三处一致（★派生自页面常量，不写死）==")
    print("   SPR_KS_DEF=%s  PARAM_DEFS.sk.def=%s  max=%s  min=%s  SPR_DAMP=%s"
          % (ks["def"], ks["pdef"], ks["pmax"], ks["pmin"], ks["dampDef"]))
    chk("D1", ks["def"] is not None and ks["def"] == ks["pdef"],
        "SPR_KS_DEF(%s) == PARAM_DEFS.sk.def(%s)（面板默认值不许另写一套）" % (ks["def"], ks["pdef"]))
    chk("D2", ks["def"] is not None and ks["pmax"] is not None and ks["pmin"] is not None
        and ks["pmin"] < ks["def"] < ks["pmax"],
        "默认劲度落在量程内：%s < %s < %s（当年 max=200 把 94 卡出量程过）" % (ks["pmin"], ks["def"], ks["pmax"]))

    ns = ks.get("newSpring")
    if not res.get("sprMade") or not ns:
        chk("D3", False, "`placeDevice('spring',…)` 没造出弹簧 ⇒ D3~D6 全部作废（不猜、不补参数）")
    else:
        print("   新弹簧：kind=%s ks=%s len=%s  面板读 sk=%s slen=%s  默认 def(sk)=%s def(slen)=%s"
              % (ns["kind"], ns["ks"], ns["len"], ns["pSk"], ns["pSlen"], ns["defSk"], ns["defSlen"]))
        chk("D3", ns["kind"] == "S" and ns["ks"] == ks["def"],
            "新建弹簧的 k 取自默认值：B.ks=%s == SPR_KS_DEF=%s" % (ns["ks"], ks["def"]))
        chk("D4", ns["pSk"] == ns["ks"] and ns["pSlen"] == ns["len"],
            "面板初值就是专用字段：paramV(sk)=%s==B.ks，paramV(slen)=%s==B.len" % (ns["pSk"], ns["pSlen"]))
        fk, fl = ks.get("followK"), ks.get("followL")
        if not fk or not fl:
            chk("D5", False, "followK/followL 缺失")
        else:
            print("   ★偏离默认后：B.ks=%s → paramV(sk)=%s（def=%s）；B.len=%s → paramV(slen)=%s（def=%s）"
                  % (fk["set"], fk["got"], fk["def"], fl["set"], fl["got"], fl["def"]))
            chk("D5", fk["got"] == fk["set"] and fk["set"] != fk["def"],
                "★paramV(sk) 读的是 B.ks 而**不是** spec.def：设 %s 后读到 %s（def 仍是 %s）"
                % (fk["set"], fk["got"], fk["def"]))
            chk("D6", fl["got"] == fl["set"] and fl["set"] != fl["def"],
                "★paramV(slen) 读的是 B.len：设 %s 后读到 %s（def 仍是 %s）"
                % (fl["set"], fl["got"], fl["def"]))
        sl, rg = ks.get("spawnLen"), ks.get("slenRange")
        print("   如实呈现：SPR_SPAWN_LEN（出生长度）=%s，PARAM_DEFS.slen.def（滑块占位默认）=%s，"
              "slen 量程=%s —— 两者数值不同**不是缺陷**（不同的量），但「点默认会回到 def」的往返未测"
              % (sl, ns["defSlen"], rg))
        chk("D7", sl is not None and bool(rg) and rg[0] <= sl <= rg[1],
            "弹簧出生长度落在滑块量程内：%s ∈ %s" % (sl, rg))

    # ---- D8~D11：面板「默认」按钮回到**被点那一行**的默认值（R124 修的闭包共享缺陷）----
    print("\n== D8~D11 面板「默认」按钮（真实鼠标；先 arm 成非默认值）==")
    if pnl.get("arm_err"):
        chk("D8", False, "弹簧面板夹具异常：%s" % pnl["arm_err"])
    elif not pnl.get("arm") or not pnl.get("cfg"):
        chk("D8", False, "弹簧面板夹具没拿到读数 ⇒ D8/D9/D11 作废（不猜、不补参数）")
    else:
        a, c = pnl["arm"], pnl["cfg"]
        ask, asl = pnl["afterSk"], pnl["afterSlen"]
        print("   arm 后：ks=%s slen=%s sdamp=%s（默认 %s / %s / %s）"
              % (a["ks"], a["len"], a["pvSdamp"], c["skDef"], c["slenDef"], c["sdampDef"]))
        print("   点 sk 行「默认」后：ks=%s、sdamp=%s；点 slen 行后：slen=%s"
              % (ask["ks"], ask["pvSdamp"], asl["len"]))
        chk("D8", a["ks"] != c["skDef"] and ask["ks"] == c["skDef"],
            "点 **sk 行**的「默认」⇒ ks %s → %s（本行默认 %s）" % (a["ks"], ask["ks"], c["skDef"]))
        chk("D9", a["len"] != c["slenDef"] and asl["len"] == c["slenDef"],
            "点 **slen 行**的「默认」⇒ len %s → %s（本行默认 %s）"
            % (a["len"], asl["len"], c["slenDef"]))
        chk("D11", a["pvSdamp"] == ask["pvSdamp"] and a["pvSdamp"] != c["sdampDef"],
            "★点 sk/slen 行**不该**动到面板最后一行 sdamp：%s（arm 值）保持 %s"
            % (a["pvSdamp"], ask["pvSdamp"]))
    if pnl.get("armw_err"):
        print("  [SKIP] D10 W 体面板夹具异常：%s" % pnl["armw_err"])
    elif not pnl.get("armw") or not pnl.get("cfgw"):
        print("  [SKIP] D10 W 体面板没拿到读数")
    else:
        aw, cw, am = pnl["armw"], pnl["cfgw"], pnl["afterW"]
        print("   W 体 arm 后 mMul=%s（默认 %s）；点 wmass 行「默认」后 mMul=%s"
              % (aw["mMul"], cw["wmassDef"], am["mMul"]))
        _rs, _rf = pnl.get("wmass_rect_stale"), pnl.get("wmass_rect_fresh")
        if _rs and _rf:
            print("   ★R133 面板夹紧位移自证：arm 时矩形 y=%.1f → 点击前重取 y=%.1f（Δ=%.1f px）"
                  % (_rs["y"], _rf["y"], _rf["y"] - _rs["y"]))
        chk("D10", aw["mMul"] != cw["wmassDef"] and am["mMul"] == cw["wmassDef"],
            "点 **wmass 行**的「默认」⇒ mMul %s → %s（本行默认 %s）"
            % (aw["mMul"], am["mMul"], cw["wmassDef"]))

    # ---- D12~D13：R125 补 —— 参数表数值字段的运行时可用性 + 地面「长度」行的默认 ----
    print("\n== D12~D13 参数表 def 可用性 / 地面「长度」行（R125 修的 var 提升坑）==")
    if not res12:
        chk("D12", False, "D12 审计探针无返回")
    else:
        print("   审计 %d 个条目的 min/max/step/siK/def"
              "（只把「写了却求值成 undefined/NaN」算缺陷；字段未写 = 合法缺省）" % res12["n"])
        bad = res12.get("bad") or []
        chk("D12", len(bad) == 0,
            "参数表每个 key **写了**的数值字段都必须是 number：异常 %s" % (bad if bad else "无"))
    if grd.get("err"):
        chk("D13", False, "地面夹具异常：%s" % grd["err"])
    else:
        c, a, af = grd["cfg"], grd["armed"], (grd.get("after") or {})
        print("   地面「长度 length」：出生=%s、PARAM_DEFS.def=%s、GROUND_SPAWN_LEN=%s；"
              "arm→%s；点「默认」→%s（B.len=%s） tries=%s"
              % (c.get("born"), c.get("def"), c.get("spawn"), a, af.get("v"), af.get("len"),
                 grd.get("tries")))
        print("   ★R143-m 现场：按钮矩形=%s 面板=%s 面板开=%s 落点=%s"
              % ((grd.get("site") or {}).get("rect"), (grd.get("site") or {}).get("panel"),
                 (grd.get("site") or {}).get("on"), (grd.get("site") or {}).get("at")))
        #   ★`tries > 1` **大声**打出来（有界重试只补偿"矩形过期导致的点空"，
        #     判据本身一次都没有放宽 —— 值必须回到出生值、`B.len` 也必须同回）。
        if grd.get("tries", 0) > 1:
            print("   ！D13 用了 %d 次点击才落地（矩形过期补偿；判据未放宽）" % grd["tries"])
        chk("D13",
            a is not None and c.get("def") is not None and a != c["def"]
            and af.get("v") == c.get("spawn") and af.get("len") == c.get("spawn"),
            "点地面「长度 length」行的「默认」⇒ %s → %s（必须回到 GROUND_SPAWN_LEN=%s，"
            "而不是落到量程下限）" % (a, af.get("v"), c.get("spawn")))

    # ---- D14：长度默认值与出生尺寸常量**同源**（结构性；只读页面常量，不点鼠标）----
    if not res14:
        chk("D14", False, "D14 探针无返回")
    else:
        print("\n== D14 长度类参数的「默认」 == 出生尺寸常量（结构性；只读页面常量）==")
        for r in res14:
            ok1 = (r.get("cval") is not None and r.get("def") == r.get("cval"))
            print("   PARAM_DEFS.%-6s def=%-6s  %-17s=%-6s  %s"
                  % (r["key"], r.get("def"), r.get("cname"), r.get("cval"),
                     "一致 ✅" if ok1 else "★不一致（两处真源）"))
        bad14 = [r for r in res14
                 if r.get("cval") is None or r.get("def") is None or r["def"] != r["cval"]]
        chk("D14", len(bad14) == 0,
            "长度类参数的默认值必须与出生常量**同源**（同一个语义不许两处真源）：异常 %s"
            % (["%s.def=%s vs %s=%s" % (r["key"], r.get("def"), r.get("cname"), r.get("cval"))
                for r in bad14] if bad14 else "无"))

    # ---- D15（R126）：点「默认」必须回到**出生值**（数据已在 with 块内采集）----
    print("\n== D15 点「默认」必须回到出生值（黑盒；真实鼠标；R126 三条通道）==")
    for d in d15:
        tag = "%s/%s" % (d["dev"], d["key"])
        if d.get("err"):
            print("   %-20s ERR：%s" % (tag, d["err"]))
        else:
            print("   %-20s 出生=%-9s arm→%-9s 点默认→%-9s 显示 %-10s 试%d次 %s"
                  % (tag, d.get("born"), d.get("armed"), d.get("after"), d.get("disp"),
                     d.get("tries", 0), "✅" if _d15_ok(d) else "★没回到出生值"))
            if not _d15_ok(d) and d.get("diag"):
                g = d["diag"]
                print("        ↳ 现场：读到的矩形=%s  再读=%s" % (g.get("rect_read"), g.get("rect_now")))
                print("        ↳ 该点上是=%s" % (g.get("crime", {}).get("elm")))
                print("        ↳ 面板 on=%s 高=%s style.top=%s；paramBody===目标=%s（null=%s）"
                      % (g.get("crime", {}).get("panelOn"),
                         (g.get("crime", {}).get("pboxRect") or {}).get("h"),
                         g.get("crime", {}).get("pboxTop"),
                         g.get("crime", {}).get("bodyIsTarget"),
                         g.get("crime", {}).get("bodyNull")))
                print("        ↳ 该行现在=%s；至今页面异常=%s"
                      % (g.get("row_now"), g.get("errs_so_far")))
    bad15 = [d for d in d15 if not _d15_ok(d)]
    chk("D15", len(bad15) == 0,
        "点「默认」必须回到**出生值**（弹簧长度 / 绳长 / 圆的弹性 —— R126 三条通道）：异常 %s"
        % (["%s/%s: %s" % (d["dev"], d["key"],
                            d.get("err") or "出生 %s → 点后 %s" % (d.get("born"), d.get("after")))
            for d in bad15] if bad15 else "无"))

    print("\n== 判据 ==")
    for ln in lines:
        print(ln)
    nfail = sum(1 for ln in lines if "[FAIL]" in ln)
    print("\n总计 %d 条，FAIL %d 条" % (len(lines), nfail))
    print("\n== 未覆盖（同轮如实登记 —— 别当成这里漏了）==")
    print("  · B 组 1b/1c：真鼠标把弹簧端拖到宿主表面 8px 内松手 ⇒ 锚定且端点离墨迹 0px；25px ⇒ 不锚定")
    print("  · C 组 2a~2d：垃圾桶四条路径（拖垃圾桶→弹簧 / 拖弹簧→垃圾桶 / →装配体 / →杆）")
    print("  · D 组 3a~3g 的**「在真实滑块上拖值」**那半条（arm 走 applyParam —— 与滑块 oninput 同一个")
    print("    写入函数，但没经过真实鼠标拖滑块这条 DOM 通道）；★「点默认复位」那半条已由 D8~D11 覆盖")
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR61_ALL_OK: %s" % (ok and not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
