/* ============================================================================
 * 场景注入器：把录屏帧**用产品自己的构造函数**重建出来（复现台 / 视频渲染共用）。
 * ★R140：复现台 `bug_repro.html` 已退役 ⇒ 本文件的唯一去处是 `_mk_bug_video.py` 的
 *   **内存自建页**（`build_page()`：`index.html` 原字节 + 注入本文件，**不落盘**）。
 *   只有复现台 UI 层才用的接口（`loadData`/`index`/`hitProbe`/`panelTransparent`…）
 *   **留着没删** —— 它们不进视频渲染路径，删了只是徒增回归面。
 *
 * 原理：录屏 JSON 的每帧已经完整记录了世界状态（recSnap 是产品的状态快照函数）：
 *   bs[] 体：k=kind(W/T/S/B/E/q/I), s=形状标签, x,y,vx,vy,w,a,m,mu,e,hw,hh,ox,oy,
 *            pts(本地多边形，原点=体心), cl(闭合), q(电荷), fx(固定), len,cur,anc,ancI
 *   sp[] 弹簧/绳/铰链：ks,len,cur,th,dir,e0,e1,anc,ancI,ox,oy,hg(铰链标记)
 *   fl[] 自由字母：ch,st,x,y,vx,vy,bd,v,va,a,aa,q
 * 本注入器用**产品自己的构造函数**把这些重建出来，因此几何/质量/摩擦/惯量
 * 全部走产品唯一真源，不做任何手写物理。
 *
 * 已实测（1791127892592 的大矩形）：Bxy 与录屏完全一致、质量比 1.0001、mu 精确一致。
 * ==========================================================================*/
(function () {
  'use strict';
  var G = window;
  var SB = G.__repro = G.__repro || {};

  var scenesCache = null;
  var CUR = null;                       // 当前场景

  /* ---------- 场景数据 ---------- */
  SB.fetchScenes = function (url) {
    if (scenesCache) return Promise.resolve(scenesCache);
    return fetch(url || '/_scenes.json', { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (j) { scenesCache = unpackEvents(j); return scenesCache; });
  };

  /* ---------- 全局常量：必须在建体之前设好 ---------- */
  function setConst(name, v) {
    if (v == null) return;
    try { G[name] = v; } catch (e) { }
  }
  function applyMeta(meta) {
    meta = meta || {};
    setConst('PHYS_MODE', meta.PHYS_MODE);
    setConst('GRAV', meta.GRAV);
    setConst('PX_PER_M', meta.PX_PER_M);
    setConst('BND_INK', meta.BND_INK);
    setConst('SPR_KS_DEF', meta.SPR_KS_DEF);
    setConst('SPR_K_MAX', meta.SPR_K_MAX);
    setConst('SPR_DAMP', meta.SPR_DAMP);
    setConst('SPR_SPAWN_LEN', meta.SPR_SPAWN_LEN);
    setConst('BALL_REST', meta.BALL_REST);
    setConst('CIRCLE_SIDES', meta.CIRCLE_SIDES);
  }

  /* ---------- 画布尺寸：强制成录屏当时的尺寸 ----------
   * 关键：产品的指针坐标直接取 e.clientX/clientY（画布固定在视口 0,0），
   * 所以把画布设成录屏尺寸不会破坏输入映射 —— 窗口不足时用浏览器缩放即可看全。 */
  function setCanvas(w, h, gy) {
    G.W = w; G.H = h;
    // ★录屏 meta 里有**真实的** groundY，优先用它（别用 h*0.8 重新推）
    G.groundY = (typeof gy === 'number' && gy > 0) ? gy : Math.round(h * 0.8);
    if (typeof G.BH_REACH === 'number') G.BH_REACH = Math.hypot(w, G.groundY) + 240;
    var cv = G.cv, dpr = G.dpr || 1, x2 = G.cvx;
    if (cv) {
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
      cv.style.width = w + 'px'; cv.style.height = h + 'px';
    }
    if (x2 && x2.setTransform) x2.setTransform(dpr, 0, 0, dpr, 0, 0);
    var M = G.Matter, MW = G.MW;
    if (M && MW) {
      try {
        if (MW.ground) M.Body.setPosition(MW.ground, { x: w / 2, y: G.groundY + 400 });
        if (MW.wl) M.Body.setPosition(MW.wl, { x: -300, y: G.groundY / 2 });
        if (MW.wr) M.Body.setPosition(MW.wr, { x: w + 300, y: G.groundY / 2 });
        if (MW.wt && typeof G.celCenterY === 'function')
          M.Body.setPosition(MW.wt, { x: w / 2, y: G.celCenterY() });
      } catch (e) { }
    }
  }

  /* 锁住 resize：产品 resize() 会把 W/H 改回窗口尺寸 ⇒ 必须摘掉它的监听，换成我们的 */
  function lockResize(w, h, gy) {
    if (!G.__resizeLocked) {
      G.__resizeLocked = true;
      try {
        if (typeof G.resize === 'function') G.removeEventListener('resize', G.resize);
      } catch (e) { }
      G.addEventListener('resize', function () {
        if (G.__reproW) setCanvas(G.__reproW, G.__reproH, G.__reproGY);
      });
    }
    G.__reproW = w; G.__reproH = h; G.__reproGY = gy;
  }

  /* ---------- 速度换算 ----------
   * recSnap 记的 vx = mb.velocity.x * 60（px/s）。
   * ★★实测标定（calibrateVel）：**VK = 1**。
   *   曾按 `timeScale=(1000/240)/(1000/60)=0.25 ⇒ 乘 4` 推导，得到 VK=4 —— **错的**：
   *   实测 setVel(B,6000) 后 `mb.velocity.x*60 = 24000`（4×）。改为 1 之后
   *   `setVelocity(mb,{x:vx/60})` 恰好使 `mb.velocity.x*60 === vx`，与 recSnap 口径一致。
   *   交叉验证：1791127892592 首帧 rec vx=6413.66，装载后 spd=6413.66（逐位吻合）。
   *   ⇒ **别再用 timeScale 推导这个因子**，它已经被实测钉死。 */
  var VK = 1;
  function setVel(mb, vx, vy) {
    try { G.Matter.Body.setVelocity(mb, { x: (vx || 0) / 60 * VK, y: (vy || 0) / 60 * VK }); } catch (e) { }
  }
  function setAngVel(mb, w) {
    try { G.Matter.Body.setAngularVelocity(mb, (w || 0) / 60 * VK); } catch (e) { }
  }
  SB.calibrateVel = function () {
    var M = G.Matter, B = G.mkBoundary([[100, 300], [300, 300], [300, 500], [100, 500]], { shape: 'rect' });
    if (!B) return null;
    setVel(B.mb, 6000, 0);
    var got = B.mb.velocity.x * 60;
    SB.reset();                                  // 标定体连同一切残留一起清掉
    var prev = VK;
    VK = VK * (6000 / (got || 1));
    return { got: got, VK: VK, prev: prev, err: Math.abs(got - 6000) / 6000 };
  };

  /* ---------- 清场（唯一真源 = 产品自己的 clearAll） ----------
   * ★★为什么必须清：`clearAll()` 是产品的「双击垃圾桶清屏」实现，它一次做全：
   *   · bodies[] 逐个体 killLetter + removeMatterBody + splice
   *   · `Matter.Composite.clear(MW.wLayer)`（W 体与杆镜像）
   *   · 世界里的**全部 Constraint**（R110：铰链的真 Constraint 只能这样清）
   *   · freeL 全部 killLetter、formulas、particles/rings/sparks、BH_MERGE/BH_FINALE
   *   · 面板单例归位 + 清掉克隆
   *   ★不清场的后果实测：上一轮的体留在 bodies[] 里，snapshot 下标全错；
   *   更狠的是残留体若 `glyphs=[null]`（index.html 5997 那个坑）⇒ 每帧
   *   `syncGlyphs` 读 `null.dead` 连环炸（实测一次跑出 3748 行报错）。
   *   ⇒ **自己拼清场一定会漏**，一律走 clearAll。 */
  SB.reset = function () {
    if (typeof G.clearAll === 'function') { G.clearAll(); return true; }
    return false;
  };
  SB._peekVK = function () { return VK; };

  /* ==========================================================================
   * ★★R132-10r：**UI 模式必须显式指定**（复现台默认「电脑版」）
   * --------------------------------------------------------------------------
   * 录屏 meta **没有**记 UI 模式；产品自己的默认是 `UI_MODE='auto'` ⇒ 走
   *   `isTouchDevice()` = `('ontouchstart' in window) || navigator.maxTouchPoints>0`。
   *   ★Chrome 桌面版**始终**定义 `window.ontouchstart` ⇒ 这个自动判定在桌面上恒为真
   *   ⇒ 复现台会悄悄跑成「触屏版」，而触屏版第一件事就是把右上角 dock 折叠到屏幕外
   *   （`applyUIModeClasses` → `body.touch-ui.touch-panel-folded` →
   *     `#panel{transform:translateY(-110%)}`）。
   *   实测后果：`#panel` 盒子跑到 y=−269，**面板里的字母全部在屏幕外**；而全库第 2 大的
   *   操作目标正是这些 `DIV.char`（用户先在右上角面板里按下字母，再拖到物体上）⇒ 整类回放不了。
   * 处置：默认强制 `desktop`，并在复现台 UI 给一个下拉框可切 `auto/touch`。
   *   （`uiTouch()` 其余分支都还要求 `e.pointerType==='touch'`，而回放合成的是
   *     `pointerType:'mouse'` ⇒ 换模式**不会**改变画布上的指针语义，只影响面板折叠与 hover 提示。）
   * ========================================================================*/
  SB.uiMode = 'desktop';
  /* ★★R136（2026-10-08）：电脑版**也**默认收起了 ⇒ 只设 `uiMode` 已经不够。
   *   产品 R136 把 `touch-panel-folded` 改成**两版出生都带**（用户 10-08 拍板），而
   *   复现台一直只做「设 `uiMode='desktop'`」这一件事 ⇒ dock 仍在 `translateY(-110%)`，
   *   实测 `#panel` 盒子 `y=−269`。而**录屏全是 R136 之前录的**，那时电脑版的 dock 是
   *   **展开**的（`y≈24`）⇒ 折叠态让「面板里的字母」这类操作点（全库第 2 大目标
   *   `DIV.char`）整体认领失败。
   *   ★这不是噪声：两版各自跑两遍、103/44 条读数**逐条完全一致**，是确定性差异 ——
   *   `1791105218810` 命中 23→0、`1791091207019` 805→622、`1791107000992` 126→78 …
   *   处置：设成电脑版之后，借**产品自己的把手**（`#panelToggle` 的 click 会
   *   `classList.toggle('touch-panel-folded')` 并同步 `.open`）把折叠态摘掉 ——
   *   不手改类名，免得漏掉产品在 click 里做的副作用。
   *   ★只在 `desktop` 下做：`auto`/`touch` 是用户主动要看触屏行为，保持产品原样（收起）。 */
  SB._unfoldDock = function () {
    try {
      var b = G.document && G.document.body;
      if (!b || !b.classList.contains('touch-panel-folded')) return true;
      var tg = G.document.getElementById('panelToggle');
      if (!tg) return false;
      tg.click();
      return !b.classList.contains('touch-panel-folded');
    } catch (e) { return false; }
  };
  SB.setUIMode = function (m) {
    SB.uiMode = m || 'desktop';
    try {
      G.UI_MODE = SB.uiMode;
      if (typeof G.setUIMode === 'function') G.setUIMode(SB.uiMode);
    } catch (e) { }
    if (SB.uiMode === 'desktop') SB._unfoldDock();
    return SB.uiMode;
  };

  /* ---------- 建体 ---------- */
  function mkBoundaryFromRec(n) {
    var a = n.a || 0, c = Math.cos(a), s = Math.sin(a), wp = [];
    var pts = n.pts || [];
    for (var i = 0; i < pts.length; i++) {
      var px = pts[i][0], py = pts[i][1];
      wp.push([n.x + px * c - py * s, n.y + px * s + py * c]);
    }
    var opt = { closed: !!n.cl, shape: n.s || 'poly' };
    if (n.s === 'circle' || n.s === 'ring') opt.rad = n.hw;
    var B = G.mkBoundary(wp, opt);
    if (!B) return null;
  /* ★★★2026-11-26（用户：「传送带在录屏中渲染出来的就只有一个长方体」）：
     **真因**：传送带是复用 `kind:'W'` + `B.belt=true` 实现的，渲染分派是
     `if(B.belt)drawBeltBody(...)`；这里重建 W 体时**只还原了 kind/wshape**，
     没还原 `belt` ⇒ 回放拿到普通多边形 ⇒ 画出来就是一个长方体（滚轮/带面/箭头全丢）。
     修：快照已补 `bt`（belt 标记）与 `cv`（带速），这里按它还原。
     ★只在 `n.bt` 时设 —— 老录屏没有这个字段，行为不变。 */
  if (n.bt) { B.belt = true; B.conv = (n.cv != null) ? n.cv : ((typeof G.CONV_DEF === 'number') ? G.CONV_DEF : 120); }
  /* ★★2026-11-26：地面/墙面器件同样要还原标志，否则回放里被画成普通多边形 */
  if (n.gd) { B.gnd = 1; if (n.len != null) B.len = n.len; }
    /* 录屏的 x,y 是 mb.position；mkBoundary 的落点可能与它有微小差（复合体 hullCentroid
     * ≠ inkCentroid）以及「出生不许埋地」的自动上抬 ⇒ 一律钉回记录值。 */
    alignTo(B, n);
    return B;
  }

  function alignTo(B, n) {
    B.x = n.x; B.y = n.y;
    B.vx = n.vx || 0; B.vy = n.vy || 0;
    if (B.mb) {
      try {
        G.Matter.Body.setPosition(B.mb, { x: n.x, y: n.y });
        /* ★★R143-z6（本夹具的**双旋转** bug，2026-10-19 实测）：
         *   `mkBoundaryFromRec` 已经把 `n.a` **烘进世界点**（wp = R(a)·pts + (x,y)），`
         *   `B.pts` 是**世界坐标**、`B.th` 留 0；这里原来又 `setAngle(mb, n.a)` ⇒
         *   Matter 的碰撞箱被转了 **2a**。实测（`_diag_z_loaderrot.py`，rec 11-10-00 t=2394）：
         *     bar0 a=57.67° ⇒ 碰撞箱 bbox half **66.9×124.4**（= 115.34° 的矩形），
         *     bar2 a=-45°  ⇒ **11.3×132.3**（= −90°，整根杆立起来了），
         *     而 `B.pts` 的 bbox 分别是 77.1×114.7 / 98.3×98.3（正确）。
         *   ⇒ 回放里所有**转过角**的地面器件，看到的图形和撞到的碰撞箱是两回事 ——
         *     这正是「球停在 13px 深处 / 复现不出实拍的甩飞」的根。
         *   ★口径：W 体一律 `angle=0`（几何已在 pts 里）；`B.th` 保持 0 与 pts 同源。 */
        G.Matter.Body.setAngle(B.mb, 0);
        B.mb.angle = 0;
        setVel(B.mb, n.vx, n.vy); setAngVel(B.mb, n.w);
        B.mb.isSleeping = false;
        if (typeof G.Sleeping !== 'undefined' && G.Sleeping.set) G.Sleeping.set(B.mb, false);
      } catch (e) { }
    } else if (B.kind === 'T') {
      B.vx = n.vx || 0; B.vy = n.vy || 0; B.om = n.w || 0;
    }
    if (n.mu != null) B.wFrict = n.mu;
    if (n.e != null) B.wBounc = n.e;
    if (n.q != null) B.charge = n.q;
    /* ★R143-u（夹具修复）：`fixed` 必须**两件一起做** —— 只写 `B.fixed` 标记的话，
     *   Matter 那边还是动态体，重跑物理时「固定的天花板」会被整条弹簧拽走。
     *   实测（_diag_r143u_recload）：录屏 rec_2026-10-17-15-48-47 的天花板 fixed=True，
     *   跑 1s 从 (869.7, 10.1) 飞到 (796.4, 387.7)（450.9px），三条链当场散架 ——
     *   之前记的「从录屏 init 重跑物理不可信」其实是**这条 loader 缺陷**，不是录屏的锅。
     *   产品自己的还原路径就是这么写的（index.html:11157 `if(src.fixed){B.fixed=true;…
     *   Matter.Body.setStatic(B.mb,true);…}`），这里与之对齐。 */
    if (n.fx) {
      B.fixed = true;
      if (B.mb && G.Matter && G.Matter.Body && G.Matter.Body.setStatic) {
        try {
          G.Matter.Body.setStatic(B.mb, true);
          if (G.Sleeping && G.Sleeping.set) G.Sleeping.set(B.mb, false);
        } catch (e) { }
      }
    }
  }

  function mkRodFromRec(n) {
    var B = G.makeRod(n.x, n.y, 0, 0);
    if (!B) return null;
    if (n.len != null && typeof G.setRodLen === 'function') G.setRodLen(B, n.len, true);
    B.th = n.a || 0; B.om = n.w || 0;
    B.vx = n.vx || 0; B.vy = n.vy || 0;
    if (n.mu != null) B.wFrict = n.mu;
    if (n.e != null) B.wBounc = n.e;
    if (n.fx) B.fixed = true;
    return B;
  }

  /* 弹簧 / 轻绳 / 铰链 —— 三者的区分只看录屏里的字段：
   *   · hg=1            ⇒ 铰链（len 恒 0）
   *   · ks === undefined ⇒ 轻绳（makeRope 不设 ks，JSON 里就没有这个键）
   *   · 其余            ⇒ 弹簧 */
  function mkLinkFromRec(sp) {
    var B = null, x0 = sp.e0[0], y0 = sp.e0[1], x1 = sp.e1[0], y1 = sp.e1[1];
    if (sp.hg) B = G.makeHinge(x0, y0);
    else if (sp.ks === undefined) B = G.makeRope(x0, y0, x1, y1);
    else B = G.makeSpring(x0, y0, x1, y1);
    if (!B) return null;
    B.e0.x = x0; B.e0.y = y0; B.e1.x = x1; B.e1.y = y1;
    if (sp.len != null) B.len = sp.len;
    if (sp.ks != null) B.ks = sp.ks;
    // 高中模式：弹簧的自动方向锁按**记录下来的几何**重建（不能用临时构造时那条）
    if (G.PHYS_MODE === 'high' && !B.hinge && !B.rope && B.kind === 'S') {
      var ux = x1 - x0, uy = y1 - y0, d = Math.hypot(ux, uy) || 1;
      B.dirLock = { mx: (x0 + x1) / 2, my: (y0 + y1) / 2, ux: ux / d, uy: uy / d, auto: true };
      if (sp.dir) B.dirLock.axis = sp.dir;
    } else if (sp.dir) {
      var ux2 = x1 - x0, uy2 = y1 - y0, d2 = Math.hypot(ux2, uy2) || 1;
      B.dirLock = { mx: (x0 + x1) / 2, my: (y0 + y1) / 2, ux: ux2 / d2, uy: uy2 / d2 };
      B.dirLock.axis = sp.dir;
    }
    G.refreshSpringGeom(B);
    return B;
  }

  /* 锚点：第二遍（此时全部宿主都已存在） */
  function bindAnchors(B, rec) {
    if (!B || !B.anc) return;
    var anc = rec.anc || [], ancI = rec.ancI || [], ox = rec.ox || [], oy = rec.oy || [];
    for (var i = 0; i < 2; i++) {
      var host = (anc[i] && ancI[i] >= 0) ? CUR.map[ancI[i]] : null;
      if (host && host !== B && !host.dead) {
        /* ★★R143-u：**录屏里的 ox/oy 是宿主本地系**（`springAnchoredWorld` = h + R(h.th)·(ox,oy)），
           而本注入器建边界体时把世界点直接烘进了 `B.pts`、把 `B.th` 留在 **0**（见 mkBoundaryFromRec）。
           ⇒ 直接用这份 ox/oy，锚点会落在**旋转前**的方向上。实测（rec_2026-10-17-15-48-47）：
           天花板 `a = 3.1402`（用户是从右往左画的那条线）、`ox = +327.5`，
           于是 `springSyncEnds` 把端点算到 x = 869.7+327.5 = **1197.2**，
           而录屏记的是 **542.2** ⇒ 一开跑弹簧端点瞬移 655px、整场炸开
           （表现：连「1 个圆」那个本来就是稳态的组合也在 2s 内掉到地上）。
           修法：把偏移**预旋转**到 th=0 的坐标系里（R(a)·(ox,oy)），
           这样 `springAnchoredWorld` 用 h.th=0 算出来的就是录屏那个世界点。
           ★这是**回放侧的坐标口径转换**，不改任何物理；视频路径（TIME_SCALE=0、端点每帧由录屏覆盖）
             本来就看不出差别，但**真跑仿真**（诊断/探针/以后可能的"从录屏继续玩"）必须修。 */
        var _a = 0;
        try {
          var _hrec = null, _bl = rec && rec.__hostA;
          _a = (host.th || 0);
          if (!_a && host.mb) _a = host.mb.angle || 0;
        } catch (e) { }
        var _c = Math.cos(_a), _s = Math.sin(_a);
        var _ox = ox[i] || 0, _oy = oy[i] || 0;
        B.anc[i] = {
          B: host,
          ox: _ox * _c - _oy * _s,
          oy: _ox * _s + _oy * _c,
          // R77：高中模式的弹簧锚点冻结在质心系（不随宿主自转）；杆例外（R130d）
          _noRot: (G.PHYS_MODE === 'high')
        };
      } else B.anc[i] = null;
    }
    if (B.kind === 'S' && typeof G.refreshSpringGeom === 'function') G.refreshSpringGeom(B);
  }

  /* ---------- 建场源（B/E/q/I） ---------- */
/* ★★★2026-11-25（用户：「现在的 bug 记录能否录到用户拖动字符和合成的状态之类的…
   我看以前的这些都不是很看得到字符的相关运动和合成等效果」）：
   **公式体（有 mem、没有 kind）以前在这里直接失败** —— `spawnField(undefined)` 会走
   `GD(undefined)` ⇒ 返回 null ⇒ `g.pop=0` 抛异常 ⇒ 被外层 catch 记成「未能重建」。
   所以历史 bug 视频里，凡是合成出来的式子（mv²/r、mc²、GMm/r²…）只剩空壳甚至没有，
   用户看到的「看不到合成效果」就是这么来的。
   ⇒ 先按 mem 的多重集在 WHOLE_PRESETS 里找完全一致的预设，用产品自己的 spawnWhole 重建。 */
function mkWholeFromRec(n) {
  var ps = G.WHOLE_PRESETS || [];
  if (!ps.length || typeof G.spawnWhole !== 'function') return null;
  var want = {}, arr = String(n.mem || '').split(''), i, k;
  for (i = 0; i < arr.length; i++) want[arr[i]] = (want[arr[i]] || 0) + 1;
  if (!arr.length) return null;
  for (var p = 0; p < ps.length; p++) {
    var pre = ps[p];
    if (!pre || !pre.mass) continue;
    var got = {};
    got[pre.mass] = 1;
    var mm = pre.mem || [];
    for (i = 0; i < mm.length; i++) got[mm[i]] = (got[mm[i]] || 0) + 1;
    var keys = {}, same = true;
    for (k in want) keys[k] = 1;
    for (k in got) keys[k] = 1;
    for (k in keys) { if ((want[k] || 0) !== (got[k] || 0)) { same = false; break; } }
    if (!same) continue;
    try {
      var B = G.spawnWhole(pre, n.x, n.y);
      if (!B) return null;
      B.x = n.x; B.y = n.y;
      if (B.mb) { try { G.Matter.Body.setPosition(B.mb, { x: n.x, y: n.y }); } catch (e) { } }
      return B;
    } catch (e) { return null; }
  }
  /* ★★★2026-11-25：**没有对应预设的中间态**（m / mv / mvv…拼装途中）也要能重建 ——
     用户要看的是「合成效果」，而合成过程恰恰全在这些中间态上。
     做法：按 `gs`（每个字母的本地槽位）手工造体，**不调 refresh/layoutBody**（那会覆盖槽位）。
     绘制时 `syncGlyphs` 用 `slot(B,g) = B.xy + R(th)·(sx,sy)`，正好吃这套槽位。 */
  return null;
  return null;
}

/* ★★2026-11-25：**只带 massG、mem 为空**的体（如 gs=[['m',0,-4.5]]）以前会走去
   `spawnField(undefined)` ⇒ GD(undefined) 返回 null ⇒ 抛异常被吞 ⇒ 视频里只剩一个空壳。
   这里按 gs 手工重建：用 GD 造字形（它自己就会挂进 DOM），按槽位摆好，不调 refresh。 */
function mkFromGs(n) {
  if (!n.gs || !n.gs.length || typeof G.GD !== 'function' || typeof G.BODY !== 'function') return null;
  try {
    var MB = G.BODY(n.x, n.y);
    if (!MB) return null;
    MB.glyphs = []; MB.mem = [];
    var maxX = 1, maxY = 1;
    for (var gi = 0; gi < n.gs.length; gi++) {
      var row = n.gs[gi], ch = row[0], sx = row[1] || 0, sy = row[2] || 0;
      var d = G.GD(ch);
      if (!d) continue;
      d.sx = sx; d.sy = sy; d.pop = 0;
      d.body = MB; d.inBody = true;
      MB.glyphs.push(d);
      if (typeof G.isMass === 'function' && G.isMass(ch)) MB.massG = d;
      else MB.mem.push(d);
      maxX = Math.max(maxX, Math.abs(sx) + 20);
      maxY = Math.max(maxY, Math.abs(sy) + 20);
    }
    if (!MB.glyphs.length) return null;
    MB.x = n.x; MB.y = n.y; MB.hw = maxX; MB.hh = maxY;
    if (MB.mb) { try { G.Matter.Body.setPosition(MB.mb, { x: n.x, y: n.y }); } catch (e) { } }
    return MB;
  } catch (e) { return null; }
}

function mkFieldFromRec(n) {
  /* ★2026-11-25：先试「按 mem 重建公式体」，成功就用它。 */
  if (n.mem) { var WB = mkWholeFromRec(n); if (WB) return WB; }
  /* ★2026-11-25：mem 为空的体（只有 massG）走 gs 重建。 */
  if (n.gs && n.gs.length) { var GB = mkFromGs(n); if (GB) return GB; }
  var B = G.spawnField(n.k, n.x, n.y, 0, 0);
  if (!B) return null;
  B.x = n.x; B.y = n.y;
  if (B.mb) { try { G.Matter.Body.setPosition(B.mb, { x: n.x, y: n.y }); } catch (e) { } }
  if (n.q != null) B.charge = n.q;
  return B;
}

  /* ---------- 建自由字母 ---------- */
  function mkLetterFromRec(l) {
    var d = G.GD(l.ch);
    if (!d) return null;
    G.freeLetter(d, l.x, l.y, l.vx || 0, l.vy || 0, 1);
    if (l.q != null) d.qCharge = l.q;
    if (l.v != null) d.vGive = l.v;
    if (l.va != null) d.vAng = l.va;
    if (l.a != null) d.aGive = l.a;
    if (l.aa != null) d.aAng = l.aa;
    return d;
  }

  /* ---------- 建帧（frame = 录屏里某一帧的原始对象） ---------- */
  SB.buildFrame = function (sc, frame) {
    var meta = sc.meta || {}, bs = frame.bs || [], sps = frame.sp || [], fls = frame.fl || [];

    /* 1. 清场 → 常量 → 画布 → Matter
     *   ★顺序：clearAll 要在 ensureMatter 之后（它要按 MW.wLayer 清），
     *     但要在 applyMeta 之后也无妨（clearAll 不动常量）。 */
    if (typeof G.ensureMatter === 'function') G.ensureMatter();
    SB.reset();
    applyMeta(meta);
    if (typeof G.ensureMatter === 'function') G.ensureMatter();
    setCanvas(meta.W || G.innerWidth, meta.H || G.innerHeight, meta.groundY);
    lockResize(meta.W, meta.H, meta.groundY);
    /* ★R132-10r：UI 模式在**建场之后立刻**显式设定（默认电脑版，否则 dock 会被折叠到屏幕外） */
    SB.setUIMode(SB.uiMode);

    /* 2. 建体（按录屏的 i 建索引表；bs[] 的 i 与 bodies[] 同序） */
    CUR = { sc: sc, frame: frame, map: {}, byRec: { b: {}, s: {}, l: {} },
            bodies: [], links: [], letters: [], warn: [] };
    var byI = {};
    for (var i = 0; i < bs.length; i++) byI[bs[i].i] = bs[i];
    var sprByI = {};
    for (var j = 0; j < sps.length; j++) sprByI[sps[j].i] = sps[j];

    var idxs = Object.keys(byI).map(Number).sort(function (a, b) { return a - b; });
    for (var k = 0; k < idxs.length; k++) {
      var n = byI[idxs[k]], B = null;
      try {
        if (n.k === 'W') B = mkBoundaryFromRec(n);
        else if (n.k === 'T') B = mkRodFromRec(n);
        else if (n.k === 'S') { var sp = sprByI[idxs[k]]; B = sp ? mkLinkFromRec(sp) : null; }
        else B = mkFieldFromRec(n);
      } catch (e) { CUR.warn.push('体#' + n.i + '(' + n.k + ') 建失败: ' + e.message); }
      if (B) {
        CUR.map[n.i] = B; CUR.bodies.push(B);
        if (n.k === 'S') CUR.byRec.s[n.i] = B; else CUR.byRec.b[n.i] = B;
      }
      else CUR.warn.push('体#' + n.i + '(' + n.k + '/' + (n.s || '') + ') 未能重建');
    }

    /* 3. 锚点（第二遍） */
    for (var m = 0; m < idxs.length; m++) {
      var nn = byI[idxs[m]], BB = CUR.map[idxs[m]];
      if (!BB) continue;
      var rec = (nn.k === 'S') ? sprByI[idxs[m]] : nn;
      if (rec && rec.anc) { try { bindAnchors(BB, rec); } catch (e) { CUR.warn.push('锚点#' + idxs[m] + ' 失败'); } }
    }

    /* 4. 自由字母 */
    for (var q = 0; q < fls.length; q++) {
      try {
        var d = mkLetterFromRec(fls[q]);
        if (d) { CUR.letters.push(d); CUR.byRec.l[fls[q].i] = d; }
      } catch (e) { }
    }

    /* 6. ★★**绝不要对 W 体调 refresh()**（本轮实测踩中两次）：
     *   `refresh(B)` 第一句就是 `if(B.kind){layoutField(B);return;}`（index.html 5961），
     *   而 `layoutField` 只为 S / T 两个分支做了处理，**else 分支是
     *   `B.glyphs=[B.fg]; B.fg.body=B;`**（5501~5502）。
     *   W 体的 `B.fg` 恒为 null ⇒ `glyphs` 被写成 `[null]`，紧接着 `B.fg.body` 抛
     *   `Cannot set properties of null`。
     *   ★后果是**双重**的、而且会持续污染：`glyphs=[null]` 之后每帧
     *   `syncGlyphs` 读 `null.dead` 连环报错（实测一次跑出 3748 行），
     *   而且**产品的 `clearAll()` 自己也会在同一处崩**（10411 `g.body`）
     *   ⇒ 清场失效、场景串味。
     *   ★产品自己在 index.html 9596 行就写着「**不能** refresh(B)」——这条不是推论是原文。
     *   ⇒ 只对**需要重排的** T（杆）与场源体走 refresh；W 体一律不碰。 */
    if (typeof G.refresh === 'function') {
      for (var r = 0; r < CUR.bodies.length; r++) {
        var Br = CUR.bodies[r];
        if (!Br || Br.kind === 'W') continue;              // ← W 体绝对不能 refresh
        try { G.refresh(Br); } catch (e) { }
      }
    }
    return SB.snapshot();
  };

  /* ---------- 便捷入口 ---------- */
  SB.build = function (sc) { return SB.buildFrame(sc, sc.build || sc.t0 || { bs: [], sp: [], fl: [] }); };
  /* ★★R143-t：按**录屏编号**取「这一帧刚重建出来的那个体」。
     为什么需要它（视频里回放参数面板时踩到的真坑）：`buildFrame` 每帧把 `bodies` 整批重建，
     所以「上一帧拿到的 B」在下一帧就是**死对象**；而**靠命中测试去重新找**同样不可靠 ——
     实测 `1792159017422` 第 11.5 秒：用户把杆长改到 1px，杆细成一条线，右键命中链
     再也点不中它 ⇒ `menuBody` 为空 ⇒ 面板停在上一帧的旧值（显示 0.654 m，可杆已经是个点了）。
     ⇒ 面板要跟的是**编号**，不是「指针下面那个体」。编号在整段录屏里稳定。 */
  SB.bodyByRec = function (i) {
    if (!CUR || !CUR.map) return null;
    return CUR.map[i] || null;
  };
  SB.recIndexOf = function (B) {
    if (!CUR || !CUR.map || !B) return -1;
    for (var k in CUR.map) { if (CUR.map[k] === B) return +k; }
    return -1;
  };
  /* ★★R143-t：在「录屏记下的那个点」重演一次右键，拿回**产品自己认定的**目标体。
     为什么必须走产品的链：`cv` 的 contextmenu 里那段「墨线优先 → 实心内部兜底 → 弹簧 → 杆」
     是四层取舍的唯一真源，照抄必然走样；字母还有「右键时现场 promote 成临时宿主」这条支路。
     ★派发给 `elementFromPoint` 拿到的**最上层元素**（不是写死 `#cv`）——
       两条录屏是在字母 `.char` 上右键的，写死 `#cv` 时字母链根本不跑。
     ★返回 {B, L, idx, why}：`why` 是给诊断用的（写清楚是哪一层找到的）。 */
  SB.ctxAt = function (U) {
    var out = { B: null, L: null, idx: -1, why: '' };
    try { G.pointer.x = U.x; G.pointer.y = U.y; } catch (e) { }
    var cv = document.getElementById('cv');
    var tgt = document.elementFromPoint(U.x, U.y) || cv;
    out.hitTag = tgt && tgt.tagName; out.hitCls = tgt && tgt.className;
    try {
      tgt.dispatchEvent(new MouseEvent('contextmenu',
        { clientX: U.x, clientY: U.y, bubbles: true, cancelable: true }));
    } catch (e) { }
    out.B = G.menuBody || null;
    out.L = G.menuLetter || null;
    try { if (typeof G.closeMenu === 'function') G.closeMenu(); } catch (e) { }
    out.why = out.B ? 'menu' : 'no-menu-body';
    /* 字母支路：`#cv` 的命中链只找体，字母不在里面 ⇒ 自己取最近的活字母，
       再调产品自己的 `promoteFreeLetter` 现场提升成临时参数宿主（与右键时完全同一动作）。
       ★★★**要扫 `ALL` 不是 `freeL`**：实测 `1792157366474` 那一刻 `freeL` 是 **0 个** ——
         用户右键的那个 `g` 是**某个物体的字形**（`body.glyphs` 里），已经不在"自由字母"表里了。
         第一版只扫 `freeL` ⇒ `no-letter-near`、面板一帧都没出来。`ALL` 是产品自己维护的
         全量字符表（`GD()` 里 `ALL.push`），带 `wx/wy` 与 `body`（宿主）。 */
    if (!out.B) {
      var pool = (G.ALL && G.ALL.length) ? G.ALL : (G.freeL || []);
      var best = null, bd = 1e9;
      for (var i = 0; i < pool.length; i++) {
        var d = pool[i];
        if (!d || d.dead) continue;
        var dd = Math.sqrt(Math.pow((d.wx || 0) - U.x, 2) + Math.pow((d.wy || 0) - U.y, 2));
        if (dd < bd) { bd = dd; best = d; }
      }
      out.letterN = pool.length; out.letterDist = Math.round(bd);
      if (best && bd <= 48) {
        out.L = best;
        /* ① 它本来就挂在某个体上（用户的 g 属于 mg 那个体）⇒ 直接就是这个体； */
        if (best.body) out.B = best.body;
        /* ② 否则按产品右键链的做法：现场 promote 成临时宿主 */
        else {
          try { if (typeof G.promoteFreeLetter === 'function') out.B = G.promoteFreeLetter(best); } catch (e) { }
        }
        out.why = out.B ? 'letter' : 'promote-failed';
      } else { out.why = 'no-letter-near'; }
    }
    out.idx = SB.recIndexOf(out.B);
    return out;
  };
  SB.buildAt = function (sc, which) {
    var f = (which === 't0') ? sc.t0 : sc.build;
    if (!f) f = sc.build || sc.t0 || { bs: [], sp: [], fl: [] };
    return SB.buildFrame(sc, f);
  };
  SB.loadById = function (id, which) {
    return SB.loadData().then(function (j) {
      var sc = (j.scenes || {})[id];
      if (!sc) throw new Error('场景不存在: ' + id);
      return SB.buildAt(sc, which);
    });
  };

  /* ---------- 数据源：优先用内联数据，其次 fetch ---------- */
  /* 事件表在打包时压成了 [t, 类型序号, x, y, 按键, 目标元素下标] 六元组
   * （`_mk_repro_data.pack_events`），这里解回对象。
   * ★解包必须懒做一次且幂等：`replayEvents` 是按对象字段读的。 */
  function unpackEvents(j) {
    var T = j.evT || ["down", "up", "move", "menu", "wheel"];
    var sc = j.scenes || {};
    for (var id in sc) {
      var arr = sc[id].events;
      if (!arr || !arr.length) continue;
      // ★★坑：`typeof [] === 'object'` —— 不能拿 typeof 判「是不是已经解包过」，
      //   否则压缩数组会被当成已解包对象直接跳过，`ev.t` 恒 undefined ⇒
      //   回放器里 `(evs[i].t - tBase) <= el` 永远 NaN<=x = false ⇒ 卡在 i=0
      //   无限 requestAnimationFrame，界面显示「正在回放」但一个事件都没发。
      //   只有「元素是数组」才需要解包。
      if (!Array.isArray(arr[0])) continue;
      var dict = sc[id].els || [];
      sc[id].events = arr.map(function (a) {
        return { t: a[0], ty: T[a[1]] || 'move', x: a[2], y: a[3],
                 btn: a[4] || 0, el: dict[a[5]] || '' };
      });
    }
    j.__evUnpacked = true;
    return j;
  }

  SB.loadData = function () {
    if (scenesCache) return Promise.resolve(scenesCache);
    if (G.__REPRO_DATA) { scenesCache = unpackEvents(G.__REPRO_DATA); return Promise.resolve(scenesCache); }
    return SB.fetchScenes();
  };
  SB.index = function () {
    return SB.loadData().then(function (j) {
      return (j.order || []).map(function (id) {
        var s = j.scenes[id];
        return { id: id, short: s.short, desc: s.desc, judge: s.judge,
                 nf: s.nf, dur: s.dur, meta: s.meta, empty: s.empty,
                 nb: s.nb, nl: s.nl, maxnb: s.maxnb, maxnl: s.maxnl,
                 buildN: frameSize_(s.build), t0N: frameSize_(s.t0),
                 hasT0: !!s.t0, nPose: (s.pose ? s.pose.frames.length : 0),
                 nev: (s.events ? s.events.length : 0),
                 // ★外框事件数：哪些操作点在工具条/参数面板/垃圾桶上（回放打不中）
                 chrome: (s.chrome || 0) };
      });
    });
  };
  function frameSize_(f) {
    if (!f) return 0;
    return (f.bs || []).length + (f.sp || []).length + (f.fl || []).length;
  }

  /* ==========================================================================
   * 位姿回放
   *   录屏帧率 60Hz，抽稀后 ≤130 个采样点 ⇒ 直接逐步跳会一顿一顿的，
   *   所以**在相邻两个采样点之间线性插值**（位置 + 角度 + 弹簧端点）。
   *   ★回放期间必须 `TIME_SCALE=0` 把物理停掉，否则 Matter 会和我们抢位姿
   *     （产品的 frame() 里 `var dt=dtReal*TIME_SCALE; if(TIME_SCALE>0){…物理…}`）。
   *   ★「放开物理」= 把 TIME_SCALE 还原成 1，让场景从当前位姿自然演化
   *     —— 这才是「复现 bug」那一下：先摆到现场，再让它动起来。
   * ========================================================================*/
  SB._play = null;

  SB.seek = function (sc, tms) {
    var pose = sc.pose;
    if (!pose || !pose.frames.length || !CUR) return false;
    var F = pose.frames, i = 0;
    for (i = 0; i < F.length - 1; i++) if (tms >= F[i].t && tms <= F[i + 1].t) break;
    if (i > F.length - 2) i = Math.max(0, F.length - 2);
    var A = F[i], Bx = F[Math.min(i + 1, F.length - 1)];
    var span = (Bx.t - A.t) || 1, u = Math.max(0, Math.min(1, (tms - A.t) / span));

    /* 记录本采样点出现的对象，未出现的推到画面外（"还没出生"） */
    var seenB = {}, seenS = {}, seenL = {};
    for (var p = 0; p < (A.b || []).length; p++) seenB[A.b[p][0]] = 1;
    for (var p2 = 0; p2 < (Bx.b || []).length; p2++) seenB[Bx.b[p2][0]] = 1;
    for (var p3 = 0; p3 < (A.s || []).length; p3++) seenS[A.s[p3][0]] = 1;
    for (var p4 = 0; p4 < (Bx.s || []).length; p4++) seenS[Bx.s[p4][0]] = 1;
    for (var p5 = 0; p5 < (A.l || []).length; p5++) seenL[A.l[p5][0]] = 1;
    for (var p6 = 0; p6 < (Bx.l || []).length; p6++) seenL[Bx.l[p6][0]] = 1;

    function lerpArr(listA, listB, id, n) {
      var a = null, b = null, k;
      for (k = 0; k < listA.length; k++) if (listA[k][0] === id) { a = listA[k]; break; }
      for (k = 0; k < listB.length; k++) if (listB[k][0] === id) { b = listB[k]; break; }
      if (!a && !b) return null;
      a = a || b; b = b || a;
      var o = [id];
      for (k = 1; k <= n; k++) o.push(a[k] + (b[k] - a[k]) * u);
      return o;
    }

    var offY = (G.groundY || 800) + 4000;

    // --- 体 ---
    for (var key in CUR.byRec.b) {
      var B = CUR.byRec.b[key];
      if (!B || B.dead) continue;
      var rec = lerpArr(A.b || [], Bx.b || [], +key, 3);
      if (!rec || !seenB[key]) {
        if (B.mb) { try { G.Matter.Body.setPosition(B.mb, { x: -100000, y: offY }); } catch (e) { } }
        continue;
      }
      teleport(B, rec[1], rec[2], rec[3]);
    }
    // --- 弹簧 / 绳 / 铰链 ---
    for (var key2 in CUR.byRec.s) {
      var S = CUR.byRec.s[key2];
      if (!S || S.dead) continue;
      var rs = lerpArr(A.s || [], Bx.s || [], +key2, 5);
      var hasAnc = (S.anc && (S.anc[0] || S.anc[1]));
      if (!rs || !seenS[key2]) { S.e0.x = -100000; S.e0.y = offY; S.e1.x = -100000; S.e1.y = offY; }
      else { S.e0.x = rs[1]; S.e0.y = rs[2]; S.e1.x = rs[3]; S.e1.y = rs[4]; if (rs[5] != null) S.cur = rs[5]; }
      // 锚定端由宿主位置推出（宿主已先一步 teleport 过）⇒ 交给产品自己算，别硬写
      if (!hasAnc) { try { G.refreshSpringGeom(S); } catch (e) { } }
      else { try { G.refreshSpringGeom(S); } catch (e) { } }
    }
    // --- 自由字母 ---
    for (var key3 in CUR.byRec.l) {
      var L = CUR.byRec.l[key3];
      if (!L || L.dead) continue;
      var rl = lerpArr(A.l || [], Bx.l || [], +key3, 2);
      if (!rl || !seenL[key3]) continue;
      L.wx = rl[1]; L.wy = rl[2];
      try { G.placeLetter(L); } catch (e) { }
    }
    return true;
  };

  function teleport(B, x, y, a) {
    B.x = x; B.y = y; B.th = a || 0;
    var s = B.mb ? B.mb : (B.rr ? B.rr.mb : null);
    if (s) {
      try {
        G.Matter.Body.setPosition(s, { x: x, y: y });
        if (a != null) { G.Matter.Body.setAngle(s, a); s.angle = a; }
        if (G.Matter.Body.setVelocity) G.Matter.Body.setVelocity(s, { x: 0, y: 0 });
        if (G.Matter.Body.setAngularVelocity) G.Matter.Body.setAngularVelocity(s, 0);
        s.isSleeping = false;
        if (G.Sleeping && G.Sleeping.set) G.Sleeping.set(s, false);
      } catch (e) { }
    } else if (B.kind === 'T') { B.vx = 0; B.vy = 0; B.om = 0; }
  }

  SB.pause = function () { G.TIME_SCALE = 0; };
  SB.release = function () { G.TIME_SCALE = 1; };

  /* 按录屏原始时间轴回放；onTick(k, tms, total) 供 UI 刷进度条 */
  SB.play = function (sc, onTick) {
    SB.stop();
    SB.pause();
    var pose = sc.pose;
    if (!pose || !pose.frames.length) return null;
    var F = pose.frames, total = F[F.length - 1].t || 1;
    var st = { t0: performance.now(), total: total, stop: false, playing: true };
    SB._play = st;
    function tick() {
      if (st.stop) return;
      var el = performance.now() - st.t0;
      if (el >= total) { SB.seek(sc, total); st.playing = false; if (onTick) onTick(F.length - 1, total, total); return; }
      SB.seek(sc, el);
      // 找到当前采样下标（进度条用）
      var k = 0; while (k < F.length - 1 && F[k + 1].t <= el) k++;
      if (onTick) onTick(k, el, total);
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
    return st;
  };
  SB.stop = function () { if (SB._play) { SB._play.stop = true; SB._play.playing = false; } SB._play = null; };

  /* 从当前位姿放开物理 —— 「复现」这一下 */

  /* ---------- 现状快照（用于验收量测，口径与 _an_bugs.py 一致） ---------- */
  SB.snapshot = function () {
    var out = { n_bodies: G.bodies.length, n_letters: G.freeL.length, bodies: [], letters: [], warn: (CUR && CUR.warn) || [] };
    for (var i = 0; i < G.bodies.length; i++) {
      var B = G.bodies[i], o = { i: i, k: B.kind, s: B.wshape || '' };
      if (B.mb) {
        o.x = +B.mb.position.x.toFixed(1); o.y = +B.mb.position.y.toFixed(1);
        o.spd = +Math.hypot(B.mb.velocity.x, B.mb.velocity.y) * 60;
        o.a = +B.mb.angle.toFixed(3);
      } else {
        o.x = +(B.x || 0).toFixed(1); o.y = +(B.y || 0).toFixed(1);
        o.spd = +Math.hypot(B.vx || 0, B.vy || 0);
        if (B.cur != null) o.cur = B.cur;
      }
      out.bodies.push(o);
    }
    for (var j = 0; j < G.freeL.length; j++) {
      var L = G.freeL[j];
      out.letters.push({ ch: L.ch, x: +(L.wx || 0).toFixed(1), y: +(L.wy || 0).toFixed(1), st: L.state });
    }
    return out;
  };

  /* 采样：run(秒) 后返回最值与轨迹（用于判「速率是否单调增长/是否飞出」） */
  SB.sample = function (secs, hz) {
    hz = hz || 12;
    var n = Math.max(2, Math.round(secs * hz)), arr = [];
    return new Promise(function (res) {
      var c = 0;
      var iv = setInterval(function () {
        var s = SB.snapshot();
        arr.push({ t: +(c / hz).toFixed(2), spdMax: s.bodies.reduce(function (a, b) { return Math.max(a, b.spd || 0); }, 0), s: s });
        if (++c >= n) { clearInterval(iv); res(arr); }
      }, 1000 / hz);
    });
  };
  /* ==========================================================================
   * 操作回放：把录屏里的输入事件按原时间轴重新派发一遍
   * --------------------------------------------------------------------------
   * ★这是唯一能复现「交互类」缺陷的手段 —— 20 条场景在**任何一帧**都没有实体
   *   （或只剩字母），说明 bug 发生在"用户做了某个动作"的过程中，而不是某个静态状态。
   *
   * 事件类型映射（产品监听的事件已核对：document 上的 pointerdown/move/up/cancel/
   * dblclick/keydown，以及 canvas 自己的 pointerdown/contextmenu）：
   *   down → pointerdown(button 0, buttons 1)
   *   move → pointermove
   *   up   → pointerup(button 0, buttons 0)
   *   menu → contextmenu
   *   wheel→ wheel(deltaY=-120)
   *
   * ★派发目标 = 那一刻 (x,y) 下真实的元素（`elementFromPoint`），让事件**冒泡**到
   *   document ⇒ 元素级监听器（如 .char 自己的 pointerdown）与 document 级监听器
   *   都会收到，顺序与真实操作一致。
   * ★已知局限（必须在 UI 里说明）：合成 PointerEvent **绕过浏览器的触摸手势识别器**，
   *   所以「触摸/双指/长按」这一类缺陷用回放**量不到**（需要真实触摸注入）。
   * ========================================================================*/
  /* ==========================================================================
   * ★★R132-10q：事件落点解析 —— **按元素名找回那个元素优先**，录屏坐标兜底
   * --------------------------------------------------------------------------
   * 起因（用户 2026-10-06：「那个 bug 回放文件里面没有一个 bug 的画面正确回放演示了」）：
   *   实测三条场景，旧的 `elementFromPoint(录屏坐标)` 命中率是 **0/6、0/220、0/30 = 0%**
   *   ⇒ 「回放操作」一个点都没打中，画面当然一动不动。
   * 真因：事件的 (x,y) 是**录屏那一刻**的窗口坐标，而 `meta.W/H` 就是当时的
   *   `window.innerWidth/innerHeight`（产品 `W=window.innerWidth`，index.html:11715）。
   *   复现台是在**另一个窗口尺寸**里打开的：画布铺满窗口（所以画布系的点还行），
   *   但 `position:fixed` 的工具条 `#tools`/参数面板 `#panel`/垃圾桶 `#trash`/
   *   设置面板 `#smenu`/录制按钮 `#recbtn` 全按**本机窗口**摆 ⇒ 同一对坐标落到别人身上。
   * 修法：录屏数据里**每个事件都记了目标元素名**（`els` 字典，如 `DIV#smenu.smenu`）
   *   ⇒ 先按名字在当前页面里把那个元素找回来，派发到**它此刻的盒子中心**；
   *   只有「纯画布系」（`CANVAS#cv`、`DIV.char`、`svg`/`path` 这些跟着画布走的覆盖层，
   *   以及名字里没有 id/class 的裸标签）才继续用录屏坐标。**与窗口尺寸解耦。**
   * ★录制器开关（`#recbtn`）**刻意不点**（`SKIP_SEL`）：点了会在复现台里真的开始/停止
   *   录制并导出文件 —— 纯粹的工具副作用，与「用户当时在做什么物理操作」无关。
   * ========================================================================*/
  var SKIP_SEL = ['#recbtn'];
  /* ==========================================================================
   * ★★R132-10r：**按窗口定位的外框**清单 —— 取点前必须先关掉它们
   * --------------------------------------------------------------------------
   * 事实（`_tmp_rp_sweep.json` 全库 44 条实测）：2962 次 miss 里 **2829 次的
   *   `elementFromPoint(录屏坐标)` 返回 `CANVAS#cv`**，即「这个点上什么都没有」
   *   —— 但录屏记的目标却是别的东西。两类真因：
   *   ① 外框挪位：`#tools`/`#panel`/`#trash`/`#smenu`/`#recbtn` 全是 `position:fixed`
   *      按**本机窗口**摆，录屏那一刻它们按**录屏窗口**摆 ⇒ 同一对坐标落到别人身上；
   *   ② 画布层元素自己挪了位：`.char`（字母层）跟着刚体走，录屏点当时压着某个字母，
   *      复现台里场景在位姿回放之前停在别处 ⇒ 那个点上只剩画布。
   * 处置：① 取点前把外框 `pointer-events:none`（**只影响命中测试，dispatchEvent 照旧能
   *   打到被关掉的元素**，所以 byName 那条路完全不受影响）；② 交给下面的「同类最近元素认领」。
   * ========================================================================*/
  var CHROME_SEL = ['#tools', '#trash', '#panel', '#smenu', '#smask', '#recbtn',
                    '#menu', '#qpop', '#recbadge', '#trow', '#fmenu', '#fmask', '#pbox', '#panelToggle'];
  function withChromeOff(fn) {
    var saved = [], i, j, n;
    for (i = 0; i < CHROME_SEL.length; i++) {
      try { n = document.querySelectorAll(CHROME_SEL[i]); } catch (e) { n = null; }
      if (!n || !n.length) continue;
      for (j = 0; j < n.length; j++) {
        if (n[j].style.pointerEvents !== 'none') {
          saved.push([n[j], n[j].style.pointerEvents]);
          n[j].style.pointerEvents = 'none';
        }
      }
    }
    try { return fn(); } finally {
      for (i = 0; i < saved.length; i++) saved[i][0].style.pointerEvents = saved[i][1];
    }
  }
  function hitTest(x, y) {
    var t = null;
    withChromeOff(function () { try { t = document.elementFromPoint(x, y); } catch (e) { t = null; } });
    return t;
  }

  /* ---- 画布层「同类最近元素」认领 ----------------------------------------
   * `FAMILY_TOL`：只给**确实值得认领**的名字设容差；表里没有的一律老实算 miss。
   *   · `DIV.char`（字母层，全库 2224 个操作点，第 2 大目标）—— 字母是有面积的大元素，
   *     且 `.char` 的位置完全由刚体位置决定 ⇒ 场景停在别处时它必然偏掉，给 48px 容差。
   *   · 裸 `svg`/`path`/`INPUT` **刻意不认领**：它们全都在外框里（录屏点当时压着的是
   *     某个面板图标），按坐标找最近同名元素会**打到别的图标上**，那是更坏的行为。
   * ---- */
  var FAMILY_TOL = { 'DIV.char': 48 };
  var FAMILY_SEL = { 'DIV.char': 'div.char', 'svg': 'svg', 'path': 'path', 'INPUT': 'input' };
  function nearestFamily(want, x, y) {
    var sel = FAMILY_SEL[want];
    if (!sel) return null;
    var list = null;
    try { list = document.querySelectorAll(sel); } catch (e) { return null; }
    var best = null, bd = Infinity, i;
    for (i = 0; i < list.length; i++) {
      var it = list[i];
      /* 只在**画布层**里找：`.panel .char` 是 `position:static`（面板格子里的字母），
       * 它们按窗口定位 ⇒ 拿坐标比会认错人。 */
      var pos = '';
      try { pos = getComputedStyle(it).position; } catch (e) { pos = ''; }
      if (pos !== 'fixed') continue;
      var r = null;
      try { r = it.getBoundingClientRect(); } catch (e) { r = null; }
      if (!r || !(r.width > 0 && r.height > 0)) continue;
      var dx = (x < r.left) ? (r.left - x) : ((x > r.right) ? (x - r.right) : 0);
      var dy = (y < r.top) ? (r.top - y) : ((y > r.bottom) ? (y - r.bottom) : 0);
      var d = Math.sqrt(dx * dx + dy * dy);
      if (d < bd) { bd = d; best = it; }
    }
    return best ? { el: best, d: bd } : null;
  }

  /* ==========================================================================
   * ★★R132-10r：**录屏时刻的盒子** —— 用 `meta.W/H` 把「按窗口边缘定位」的外框
   *   还原回录屏那一刻的位置，从而把「面板字符 / 面板图标 / 面板输入框」认回来。
   * --------------------------------------------------------------------------
   * 事实（全库扫描）：`DIV.char` 的 miss 里「最近画布层字母距离 = −1」——
   *   即**一个画布层字母都没有**。说明那些 `DIV.char` 是**面板（dock）里的字符**：
   *   用户是先在右上角面板里按下某个字母，再拖到物体上（产品 `#panel` 的字符是单例）。
   *   面板 CSS = `.panel{position:fixed;top:24px;right:24px}`、`.trash{…right:24px;bottom:24px}`
   *   ⇒ 右/下锚定的元素，窗口宽了 ΔW 就整体右移 ΔW。所以：
   *     录屏盒 = 当前盒 ⊕ (W_rec − W_cur, H_rec − H_cur)；反过来「录屏坐标 → 当前坐标」
   *     就是减去同一个平移量。**这一步与窗口尺寸解耦，且不需要元素当前可见。**
   * `MAP_SEL`：值得按此法认领的名字。裸 `svg`/`path`/`rect`/`circle`（工具条/面板图标，
   *   录屏只有裸标签名）与 `INPUT`（参数面板输入框）都在这里 —— 它们**只有靠盒子**才能找回来。
   * 取「包含该点的**面积最小**者」= 最深最具体的那个，避免被大容器（整块面板/整条工具条）抢走。
   * ========================================================================*/
  var MAP_SEL = { 'DIV.char': 'div.char', 'svg': 'svg', 'path': 'path',
                  'rect': 'rect', 'circle': 'circle', 'INPUT': 'input' };
  /* ★★锚定必须读**样式表里的声明**，不能读 `getComputedStyle().right/bottom`：
   *   对一个 `position:fixed` 元素，计算样式把 `top/bottom` 解析成 **used 值** ——
   *   实测 `#panel`（CSS 写的是 `top:24px;right:24px`）的 `bottom` 返回 **`710px`**，
   *   于是「bottom 非 auto」被误判成下锚定，平移量算错 ⇒ 面板字符一个都认不回来
   *   （实测：`1791091207019` 的 1237 个 `DIV.char` 认领全灭）。
   *   所以自己去样式表里取 `left/right/top/bottom` 的**声明值**。 */
  var ANCHOR_CACHE = (typeof WeakMap === 'function') ? new WeakMap() : null;
  function walkRules(rules, el, out) {
    if (!rules) return;
    for (var i = 0; i < rules.length; i++) {
      var r = rules[i];
      try {
        if (r.media) { if (!r.media.matches) continue; if (r.cssRules) { walkRules(r.cssRules, el, out); continue; } }
      } catch (e) { }
      if (!r.selectorText) { try { if (r.cssRules) walkRules(r.cssRules, el, out); } catch (e2) { } continue; }
      if (!r.style) continue;
      var hit = false;
      try { hit = el.matches(r.selectorText); } catch (e3) { hit = false; }
      if (!hit) continue;
      var keys = ['left', 'right', 'top', 'bottom'], k;
      for (k = 0; k < keys.length; k++) {
        var v = r.style.getPropertyValue(keys[k]);
        if (v) out[keys[k]] = v;
      }
    }
  }
  function anchorOf(el) {
    if (ANCHOR_CACHE && ANCHOR_CACHE.has(el)) return ANCHOR_CACHE.get(el);
    var out = { left: null, right: null, top: null, bottom: null };
    var sheets = document.styleSheets || [];
    for (var s = 0; s < sheets.length; s++) {
      var rules = null;
      try { rules = sheets[s].cssRules; } catch (e) { continue; }   // 跨域表读不到就算了
      walkRules(rules, el, out);
    }
    if (ANCHOR_CACHE) ANCHOR_CACHE.set(el, out);
    return out;
  }
  function anchored(el, side) {
    var a = anchorOf(el);
    var v = a[side];
    if (!v || v === 'auto') return false;
    var opp = { left: 'right', right: 'left', top: 'bottom', bottom: 'top' }[side];
    var o = a[opp];
    return !o || o === 'auto';                 // 两侧都写死 ⇒ 语义不明确，不认领
  }
  function shiftOf(el, meta) {
    var dx = 0, dy = 0, node = el, pos = '';
    var Wc = G.innerWidth || document.documentElement.clientWidth || 0;
    var Hc = G.innerHeight || document.documentElement.clientHeight || 0;
    while (node && node.nodeType === 1) {
      try { pos = getComputedStyle(node).position; } catch (e) { pos = ''; }
      if (pos === 'fixed') {
        /* 只算**最近的那一层** fixed 祖先（它就是定位基准） */
        if (meta && meta.W && anchored(node, 'right')) dx += (meta.W - Wc);
        if (meta && meta.H && anchored(node, 'bottom')) dy += (meta.H - Hc);
        break;
      }
      node = node.parentElement;
    }
    return { dx: dx, dy: dy };
  }
  function claimByRecBox(want, x, y, meta) {
    var sel = MAP_SEL[want];
    if (!sel || !meta) return null;
    var list = null;
    try { list = document.querySelectorAll(sel); } catch (e) { return null; }
    var best = null, ba = Infinity, sh = null, r = null;
    for (var i = 0; i < list.length; i++) {
      var it = list[i];
      try { r = it.getBoundingClientRect(); } catch (e) { continue; }
      if (!r || !(r.width > 0 && r.height > 0)) continue;
      sh = shiftOf(it, meta);
      var l = r.left + sh.dx, tp = r.top + sh.dy, rr = r.right + sh.dx, bt = r.bottom + sh.dy;
      if (x < l || x > rr || y < tp || y > bt) continue;
      var area = (rr - l) * (bt - tp);
      if (area < ba) { ba = area; best = it; }
    }
    if (!best) return null;
    var s2 = shiftOf(best, meta);
    return { el: best, x: x - s2.dx, y: y - s2.dy, dx: s2.dx, dy: s2.dy, area: ba };
  }
  function isVisEl(el) {
    if (!el) return false;
    var e = el, op = 1;
    while (e) {
      var st = null;
      try { st = getComputedStyle(e); } catch (err) { st = null; }
      if (st) {
        if (st.display === 'none') return false;
        if (st.visibility === 'hidden') return false;
        op *= parseFloat(st.opacity || '1');
      }
      e = e.parentElement;
    }
    if (!(op > 0.05)) return false;
    var r = null;
    try { r = el.getBoundingClientRect(); } catch (err) { r = null; }
    return !!(r && r.width > 0 && r.height > 0);
  }
  /* 录屏记的元素名 → 当前页面上的真实元素。
   * 返回 `{el, vis}`：`vis=false` = 元素还在 DOM 里但此刻不可见（面板关着）⇒ 上层记 `hidden`；
   * 返回 `null` = 解析不到（或本来就该走坐标的画布系）⇒ 退回录屏坐标。
   * ★★**只解析「按窗口定位」的外框**；跟着画布走的那些一律走坐标（它们本来就对）。
   *   全库 44 条录屏的操作点目标元素分布（`_diag_rp_data.py` 实测）：
   *     CANVAS#cv.cv 4636｜DIV.char 2224｜svg 319｜BUTTON.tbtn 299｜DIV#trash.trash 288｜
   *     BUTTON#recbtn.rbtn 240｜DIV.srow 156｜DIV#smenu.smenu 92｜SPAN.fmname 79｜
   *     DIV#smask.fmask 69｜path 63｜BUTTON#sclose.fmclose 52｜INPUT 46｜…
   *   ⇒ 前六名里的 `CANVAS#cv` / `DIV.char` / `svg` / `path` / `BODY.touch-ui` 都是
   *     **画布系**（`.cv` 与 `.char` 都是 `position:fixed;left:0;top:0`，位置 = 画布坐标），
   *     它们的录屏坐标本来就能命中 ⇒ **必须排除**，否则会被解析到当前窗口中心/别的字母上。
   * ★class 选择器可能命中多个（`.srow` / `.tbtn` 这种）⇒ 取**离录屏点最近**的那个。
   * ★名字里没有 id/class（裸 `INPUT` / `path` / `svg`）⇒ 直接走坐标。 */
  function resolveTarget(e) {
    var name = ((e && e.el) || '').replace(/\s+/g, '');
    if (!name) return null;
    var m = /^([A-Za-z]+)(#[A-Za-z0-9_-]+)?(\.[A-Za-z0-9_-]+)?$/.exec(name);
    if (!m) return null;
    var tag = m[1].toUpperCase();
    var id = m[2] ? m[2].slice(1) : '';
    var cls = m[3] ? m[3].slice(1) : '';
    if (!id && !cls) return null;                    // 裸标签（INPUT / path / svg）→ 画布系
    if (tag === 'CANVAS' || tag === 'SVG' || tag === 'PATH'
        || tag === 'BODY' || tag === 'HTML') return null;   // 画布系
    if (cls === 'char' || id === 'cv') return null;         // 字母层 / 画布本体 → 画布系
    var list = null;
    try { list = document.querySelectorAll(id ? '#' + id : tag.toLowerCase() + '.' + cls); } catch (err) { list = null; }
    if ((!list || !list.length) && cls) {
      try { list = document.querySelectorAll(tag.toLowerCase() + '.' + cls); } catch (err) { list = null; }
    }
    if (!list || !list.length) return null;
    var x = e.x || 0, y = e.y || 0;
    var bestVis = null, bdVis = Infinity, bestAny = null, bdAny = Infinity;
    for (var i = 0; i < list.length; i++) {
      var it = list[i];
      var r = it.getBoundingClientRect();
      var dx = (x < r.left) ? (r.left - x) : ((x > r.right) ? (x - r.right) : 0);
      var dy = (y < r.top) ? (r.top - y) : ((y > r.bottom) ? (y - r.bottom) : 0);
      var d2 = dx * dx + dy * dy;
      if (d2 < bdAny) { bdAny = d2; bestAny = it; }
      if (isVisEl(it) && d2 < bdVis) { bdVis = d2; bestVis = it; }
    }
    /* 优先返回**此刻可见**的那个（回放要真点到它）。一个可见的都没有时，退回
     * 「存在但当前不可见」的那个 —— 交给上层归为 `hidden`（前提不成立、不可判定），
     * **既不算命中、也不算失败**。典型：设置面板 `#smenu`（用户录屏时是开着的，复现台里关着）。 */
    if (bestVis) return { el: bestVis, vis: true };
    if (bestAny) return { el: bestAny, vis: false };
    return null;
  }
  function isSkipEl(el) {
    if (!el) return false;
    for (var i = 0; i < SKIP_SEL.length; i++) {
      try { if (el.matches(SKIP_SEL[i])) return true; } catch (err) { }
    }
    return false;
  }
  /* 一个录屏事件 → 实际要派发的 {x, y, tgt, byName, kind, fam, famD, skip, hidden}
   * （探针与回放共用同一条路径 —— 这是「体检读数 == 回放行为」的唯一保证）
   *   kind: 'name'   按元素名找回外框元素（最可靠，与窗口尺寸解耦）
   *         'family' 画布层同名最近元素认领（`DIV.char`，见 FAMILY_TOL）
   *         'coord'  录屏坐标兜底（裸标签 / 画布本体 / 认领失败） */
  SB.evPoint = function (e) {
    var x = e.x || 0, y = e.y || 0;
    var want = ((e && e.el) || '').replace(/\s+/g, '');
    /* ★★R132-10r③：**画布本体**（`CANVAS#cv.cv`，全库第 1 大目标 4636 个操作点）的目标
     *   直取画布 —— **不走 `elementFromPoint`**。为什么必须这样（实测坐实，`_tmp_rp_canvas.py`）：
     *   `setCanvas` 把 `#cv` 压成 `meta.W/H`（= 录屏那一刻的 innerWidth/Height），复现台
     *   窗口尺寸是另一回事 ⇒
     *     · 录屏里指针被拖到窗口边缘外（坐标 > `meta.H`）⇒ 该点在画布矩形外 ⇒ 返回 `BODY`
     *       （实测 `1791077092470` 6/11、`1791087524346` 21/239 个画布点的落点就是 `BODY`）；
     *     · `meta` 比窗口大时坐标落在**视口外** ⇒ 返回 `null` ⇒ 旧口径回落到 `G.cv`（假命中）。
     *   而产品读的是 `clientX − cv.getBoundingClientRect().left`，画布 rect 就是 `meta` 尺寸
     *   ⇒ **录屏坐标原值才是那一刻真实的画布坐标**，既不该钳制、也不该映射。
     *   画布是唯一元素 ⇒ 派发给它永远正确，且 `dispatchEvent` 与点是否落在矩形内无关。 */
    if (want === 'CANVAS#cv.cv') {
      var cvE = (G.cv && (G.cv.tagName || '').toUpperCase() === 'CANVAS') ? G.cv : document.getElementById('cv');
      if (cvE) return { x: x, y: y, tgt: cvE, byName: false, kind: 'self', self: true, fam: false,
                        famD: -1, map: false, want: want, skip: false, hidden: false };
    }
    var rt = resolveTarget(e);
    if (rt && rt.el) {
      if (isSkipEl(rt.el)) return { x: x, y: y, tgt: null, byName: true, kind: 'name', fam: false, famD: -1, want: want, skip: true, hidden: false };
      if (!rt.vis) return { x: x, y: y, tgt: rt.el, byName: false, kind: 'name', fam: false, famD: -1, want: want, skip: false, hidden: true };
      var r = rt.el.getBoundingClientRect();
      return { x: r.left + r.width / 2, y: r.top + r.height / 2, tgt: rt.el,
               byName: true, kind: 'name', fam: false, famD: -1, want: want, skip: false, hidden: false };
    }
    /* ★★外框先关掉再取点（R132-10r）——否则挪了位的外框会吃掉「本该落在画布层上」的点 */
    var t = hitTest(x, y);
    var out = { x: x, y: y, tgt: t || G.cv || document, byName: false, kind: 'coord',
                fam: false, famD: -1, map: false, want: want, skip: false, hidden: false };
    /* ★①「画布层同类最近元素」认领：录屏点当时压着某个画布上的字母，而现在场景停在
     *   别处 ⇒ 那个点上只剩画布。用最近的同名画布层元素把它认回来；坐标仍用录屏原坐标
     *   （产品的抓取偏移读的是 e.clientX/clientY，换坐标反而会错）。 */
    if (want && FAMILY_TOL[want] != null && (!t || t === G.cv || t === document.body)) {
      var nf = nearestFamily(want, x, y);
      if (nf) {
        out.famD = nf.d;
        if (nf.d <= FAMILY_TOL[want]) { out.tgt = nf.el; out.kind = 'family'; out.fam = true; }
      }
    }
    /* ★②「录屏时刻的盒子」认领：面板（dock）里的字符 / 工具条图标 / 参数面板输入框，
     *   录屏只记了裸标签或 `DIV.char`，只能靠**用 meta.W/H 反推的录屏盒**找回来。
     *   ★这里必须换成**映射后的坐标**（减掉平移量）——那才是它在当前窗口里的位置。 */
    if (!out.fam && want && MAP_SEL[want]) {
      var c = claimByRecBox(want, x, y, (CUR && CUR.sc && CUR.sc.meta) || null);
      if (c) {
        out.x = c.x; out.y = c.y; out.tgt = c.el;
        out.kind = 'map'; out.map = true; out.mapD = c.dx + ',' + c.dy;
      }
    }
    return out;
  };

  /* ==========================================================================
   * 命中体检 —— 「这条回放靠不靠谱」唯一诚实的答案
   * --------------------------------------------------------------------------
   * 量的是**与回放完全同一条解析路径**（`SB.evPoint`）的落点，与录屏记的目标比 tag+id：
   *   · 按元素名解析成功且**此刻可见** ⇒ 命中（回放会真打在那个元素上，与窗口尺寸无关）
   *   · 元素存在但**此刻不可见**（设置面板/参数面板默认是关的）⇒ 单独计入 `hid`，
   *     **不进分母**：录屏没记面板开关状态 ⇒ 前提不成立，属诚实退出，不是失败
   *   · 否则退回录屏坐标，`elementFromPoint` 到的元素与录屏目标比 tag + id
   *   · 录制器开关单独计入 `skip`，**不进命中率分母**（回放刻意不点，见上）
   * ★体检期间把复现台自己的面板设成 `pointer-events:none`：`elementFromPoint` 会跳过
   *   它 —— 否则我们自己的面板会吃掉画布上的点，把体检算歪。
   * ========================================================================*/
  SB.hitProbe = function (sc) {
    var evs = (sc && sc.events) || [];
    var panel = document.getElementById('rpPanel');
    var oldPE = panel ? panel.style.pointerEvents : null;
    if (panel) panel.style.pointerEvents = 'none';
    var n = 0, hit = 0, hitName = 0, hitFam = 0, hitMap = 0, hitSelf = 0, skip = 0, hid = 0, miss = {}, byWant = {}, samples = [];
    var famFar = 0, famDistMax = -1, famDistSum = 0, famDistN = 0;
    for (var i = 0; i < evs.length; i++) {
      var e = evs[i], g = null;
      var pt = SB.evPoint(e);
      n++;
      if (pt.skip) { skip++; continue; }
      if (pt.hidden) { hid++; continue; }
      if (pt.self) { hit++; hitSelf++; continue; }
      if (pt.byName || pt.fam || pt.map) {
        hit++;
        if (pt.byName) hitName++; else if (pt.fam) hitFam++; else hitMap++;
        continue;
      }
      /* 诊断：认领失败时记下「最近的同名画布层元素到底多远」——用来定容差，别拍脑袋。 */
      if (pt.famD >= 0) { famFar++; famDistSum += pt.famD; famDistN++; if (pt.famD > famDistMax) famDistMax = pt.famD; }
      g = pt.tgt || null;
      var want = (e.el || '').replace(/\s+/g, '');
      var wantKey = want || '(空)';
      if (!g || g === document) {
        miss['(空)'] = (miss['(空)'] || 0) + 1;
        byWant[wantKey] = (byWant[wantKey] || 0) + 1;
        continue;
      }
      var wi = want.indexOf('#') >= 0 ? want.split('#')[1].split('.')[0] : '';
      var wt = want.split('#')[0].split('.')[0].toUpperCase();
      /* ★SVG 元素（`svg` / `path` / `g` …）的 `tagName` 是**小写**，`HTML` 元素是大写
       *   ⇒ 必须两边都 `toUpperCase()` 再比，否则「明明打中了」也会被记成 miss
       *   （旧口径下 382 个 `svg`/`path` 操作点就是这么假红的）。 */
      var gt = (g.tagName || '').toUpperCase();
      var ok = !!want && gt === wt && (!wi || g.id === wi);
      if (ok) hit++;
      else {
        var key = gt + (g.id ? '#' + g.id : '');
        miss[key] = (miss[key] || 0) + 1;
        byWant[wantKey] = (byWant[wantKey] || 0) + 1;
        if (samples.length < 5) samples.push({ at: Math.round(e.x) + ',' + Math.round(e.y), want: want, got: key });
      }
    }
    if (panel) panel.style.pointerEvents = oldPE || '';
    var top = [];
    for (var k in miss) top.push([k, miss[k]]);
    top.sort(function (a, b) { return b[1] - a[1]; });
    var topW = [];
    for (var k2 in byWant) topW.push([k2, byWant[k2]]);
    topW.sort(function (a, b) { return b[1] - a[1]; });
    var den = n - skip - hid;
    return { n: n, hit: hit, hitName: hitName, hitFam: hitFam, hitMap: hitMap, hitSelf: hitSelf, skip: skip, hid: hid,
             miss: den - hit, rate: den > 0 ? hit / den : 0,
             byMiss: top.slice(0, 4), byWant: topW.slice(0, 6),
             famFar: famFar, famDistAvg: famDistN ? famDistSum / famDistN : -1, famDistMax: famDistMax,
             samples: samples };
  };

  /* 回放期间让面板不参与命中（否则它会挡掉画布上的点） */
  SB.panelTransparent = function (on) {
    var panel = document.getElementById('rpPanel');
    if (panel) panel.style.pointerEvents = on ? 'none' : '';
  };

  /* 复现台窗口尺寸 vs 录屏窗口尺寸（`meta.W/H`）—— 不一致时必须**如实告诉用户**：
   * `setCanvas` 把画布压成录屏尺寸，两处不一致会让「画面上那一块」与「录屏时看到的」不同
   * （meta 更大 ⇒ 画布溢出视口，右边/下边看不到；meta 更小 ⇒ 右侧/底部留白，
   *   而录屏里指针曾被拖到窗口边缘外，那些点会落到留白上）。
   * ★回放的**正确性**不受影响：产品读的是 `clientX − cv.rect.left`，画布 rect 就是 meta 尺寸。 */
  SB.sizeCheck = function (sc) {
    var m = (sc && sc.meta) || {};
    var w = window.innerWidth, h = window.innerHeight;
    return { rw: m.W || 0, rh: m.H || 0, w: w, h: h,
             mismatch: !!(m.W && m.H && (m.W !== w || m.H !== h)) };
  };

  SB._ev = null;

  function mkEv(type, ty, e, X, Y) {
    /* ★R132-10q：坐标由调用方按 `SB.evPoint` 解析好后传进来（默认仍是录屏原坐标） */
    var x = (X == null) ? (e.x || 0) : X, y = (Y == null) ? (e.y || 0) : Y;
    // ★按原始录屏的按键重放。硬编码 button:0 会把「右键 → 参数菜单」整类流程
    //   变成左键点击，菜单根本不开（踩过：一条 787 事件的录屏因此什么都建不出来）。
    var btn = (typeof e.btn === 'number' && e.btn) ? e.btn : 0;
    var common = {
      bubbles: true, cancelable: true, composed: true, view: G,
      clientX: x, clientY: y, screenX: x, screenY: y, button: btn, detail: 1
    };
    if (ty === 'up') { common.button = btn; common.buttons = 0; }
    else if (ty === 'down') common.buttons = btn === 2 ? 2 : (btn === 1 ? 4 : 1);
    else if (ty === 'move') common.buttons = e._btn || 0;
    try {
      if (type === 'pointer') {
        return new PointerEvent(ty === 'down' ? 'pointerdown' : ty === 'up' ? 'pointerup' : ty === 'move' ? 'pointermove' : ty,
          Object.assign({ pointerId: 1, pointerType: 'mouse', isPrimary: true, width: 1, height: 1, pressure: ty === 'up' ? 0 : 0.5 }, common));
      }
      if (type === 'mouse') {
        var mt = ty === 'down' ? 'mousedown' : ty === 'up' ? 'mouseup' : 'mousemove';
        return new MouseEvent(mt, common);
      }
      if (type === 'ctx') return new MouseEvent('contextmenu', common);
      if (type === 'wheel') {
        common.deltaY = -120; common.deltaMode = 0;
        return new WheelEvent('wheel', common);
      }
    } catch (err) { }
    return null;
  }

  function fire(ev, tgt) {
    if (!ev) return false;
    if (!tgt) {
      var x = ev.x || 0, y = ev.y || 0;
      try { tgt = document.elementFromPoint(x, y) || G.cv || document; } catch (e) { tgt = G.cv || document; }
    }
    try { tgt.dispatchEvent(ev); return true; } catch (e) { return false; }
  }

  /* 回放；speed=1 表示按真实时间轴。onTick(k, done, total) 供进度显示 */
  SB.replayEvents = function (sc, speed, onTick) {
    SB.stop(); SB.stopEvents();
    speed = speed || 1;
    // ★防呆：时间戳必须是数字。只要有 undefined/NaN 混进来，下面
    //   `(evs[i].t - tBase) <= el` 就恒为 false ⇒ 永久 requestAnimationFrame 空转，
    //   界面显示「正在回放」却一个事件都不发（踩过一次）。这里直接过滤掉。
    var evs = (sc.events || []).filter(function (e) { return e && isFinite(e.t); });
    var st = { t0: performance.now(), stop: false, i: 0, n: evs.length, paused: false };
    SB._ev = st;
    if (!evs.length) return st;
    var tBase = evs[0].t;
    var down = false;
    function step() {
      if (st.stop) return;
      var el = (performance.now() - st.t0) * speed;
      var guard = 0;
      while (st.i < evs.length && (evs[st.i].t - tBase) <= el && guard++ < 60) {
        var e = evs[st.i++];
        var ty = e.ty;
        if (ty === 'down') down = true; else if (ty === 'up') down = false;
        /* ★★R132-10q：每个事件先解析落点（按元素名找回真实元素优先，录屏坐标兜底），
         *   命中率实测 0% → 见 hitProbe。
         *   `skip`（录制器开关）与 `hidden`（目标元素此刻是关着的面板）**照常推进时间轴但不派发**：
         *   前者点了会有工具副作用；后者录屏没记面板开关状态 ⇒ 前提不成立，诚实退出。 */
        var pt = SB.evPoint(e);
        if (SB._evHook) { try { SB._evHook(e, pt); } catch (e2) { } }
        if (!pt.skip && !pt.hidden) {
          var px = pt.x, py = pt.y, tg = pt.tgt;
          if (ty === 'down') { fire(mkEv('pointer', 'down', e, px, py), tg) || fire(mkEv('mouse', 'down', e, px, py), tg); }
          else if (ty === 'up') { fire(mkEv('pointer', 'up', e, px, py), tg) || fire(mkEv('mouse', 'up', e, px, py), tg); }
          else if (ty === 'move') { e._btn = down ? 1 : 0; fire(mkEv('pointer', 'move', e, px, py), tg); fire(mkEv('mouse', 'move', e, px, py), tg); }
          else if (ty === 'menu') { fire(mkEv('ctx', 'menu', e, px, py), tg); }
          else if (ty === 'wheel') { fire(mkEv('wheel', 'wheel', e, px, py), tg); }
        }
        if (onTick) onTick(st.i, el, (evs[evs.length - 1].t - tBase) || 1);
      }
      if (st.i >= evs.length) { if (onTick) onTick(st.i, el, (evs[evs.length - 1].t - tBase) || 1); return; }
      requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
    return st;
  };
  SB.stopEvents = function () { if (SB._ev) { SB._ev.stop = true; } SB._ev = null; };

  /* ==========================================================================
   * ★★R132-10r：**「真回放」体检** —— 边放边记落点，才是「能不能正确回放」的答案
   * --------------------------------------------------------------------------
   * 为什么静态体检（`hitProbe`）不够：它把 220~2101 个事件**都拿到同一个冻结状态**上判，
   * 天然低估三类情形（全部实测）：
   *   ① 拖拽串：用户「从右上角面板按下字母 → 一路拖到物体上」，这一串里每个 `pointermove`
   *      录屏记的目标都是**被拖着的那个字母**（`.char`）。静态那一刻它还在面板格子里，
   *      第 2 个点当然落空（实测这些 miss 的「最近画布层字母」平均在 130px 外）。
   *      真回放时有前面那个 `pointerdown` 打底，字母已经跟手 ⇒ 应当命中。
   *   ② 右键菜单：`SPAN.fmname` / `BUTTON.fmitem` 之类**静态时压根不在 DOM**（菜单没开），
   *      真回放里前一条 `menu` 事件会把菜单打开。
   *   ③ 面板开关状态：`hid` 那一类同理。
   * ⇒ 静态读数只能当**下界**；要回答用户那句「没有一个能正确回放」，必须量真回放。
   * 本函数**照原速真跑一遍**（`speed=1` 表示真实时间轴），每个事件在**派发那一刻**
   * 记一次落点分类，返回 Promise。
   * ========================================================================*/
  SB._evHook = null;
  SB.replayProbe = function (sc, speed) {
    return new Promise(function (res) {
      var evs = (sc.events || []).filter(function (e) { return e && isFinite(e.t); });
      var st = { n: evs.length, name: 0, fam: 0, map: 0, self: 0, skip: 0, hid: 0, coord: 0, coordHit: 0,
                 byWant: {}, samples: [], ms: 0 };
      if (!evs.length) { res(st); return; }
      var t0 = performance.now(), done = false;
      function finish() {
        if (done) return; done = true;
        SB._evHook = null;
        st.ms = Math.round(performance.now() - t0);
        res(st);
      }
      SB._evHook = function (e, pt) {
        if (pt.skip) { st.skip++; return; }
        if (pt.hidden) { st.hid++; return; }
        if (pt.self) { st.self++; return; }
        if (pt.byName) { st.name++; return; }
        if (pt.fam) { st.fam++; return; }
        if (pt.map) { st.map++; return; }
        /* ★坐标兜底也要**跟录屏目标比 tag+id**：像 `CANVAS#cv.cv`（唯一画布本体）这类
         *   「本来就走画布坐标」的事件，落到画布上就是**正确命中**，不能算未中。
         *   （SVG 元素的 tagName 是小写 ⇒ 两边都 toUpperCase。） */
        var g = pt.tgt || null;
        var want = (e.el || '').replace(/\s+/g, '');
        var wi = want.indexOf('#') >= 0 ? want.split('#')[1].split('.')[0] : '';
        var wt = want.split('#')[0].split('.')[0].toUpperCase();
        var gt = (g && g.tagName) ? g.tagName.toUpperCase() : '';
        if (want && gt === wt && (!wi || (g && g.id === wi))) { st.coordHit++; return; }
        st.coord++;
        var w = (e.el || '(空)');
        st.byWant[w] = (st.byWant[w] || 0) + 1;
        if (st.samples.length < 5) st.samples.push(w + '@' + Math.round(e.x) + ',' + Math.round(e.y));
      };
      SB.replayEvents(sc, speed || 1, function (k) {
        if (k >= evs.length) finish();
      });
      /* 兜底：万一某条录屏的时间轴没走完（页面被切到后台 rAF 被节流等），别把 Promise 挂死 */
      setTimeout(finish, Math.max(4000, (evs[evs.length - 1].t || 0) / (speed || 1) + 4000));
    });
  };
})();
