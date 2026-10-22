function rodSyncAnchors(B,dt){
  if(!B||B.kind!=='T'||!B.anc)return false;
  if(!B.anc[0]&&!B.anc[1])return false;
  // ★R130c：杆**自身**被拖（左键抓杆身 grab.kind='body'/长度手柄 'rodlen'）⇒ 位姿归指针
  //   （R98-3 / R105-4 语义），本函数整步让路 —— 否则下面的姿态可视化会和拖杆处理器
  //   互相改写（实测：杆被拽回锚点、拖不动）。
  if(grab&&grab.obj===B&&(grab.kind==='body'||grab.kind==='rodlen'))return false;
  var w=[null,null],n=0,i;
  for(i=0;i<2;i++){
    var a=B.anc[i];if(!a)continue;
    if(!a.B||a.B.dead||bodies.indexOf(a.B)<0){B.anc[i]=null;continue;}   // 宿主没了 → 这一端自动自由
    w[i]=springAnchoredWorld(B,i);
    if(w[i])n++;
  }
  if(!n)return false;
  // ---- 双端拴住 = 两根宿主之间的一条**刚性连杆**（★R106：长度守恒，不再跟锚点走）----------
  // ★R106-1（用户：「我用它连接两个物体，一个物体在空中固定，另一个物体下落直接把杆子
  //   拖到地上去了」「轻质杆怎么还会伸长？」）：旧实现 `rodPlaceEnds(w0,w1)` 把 **B.len
  //   反算成两锚点距离**（`setRodEnds` 第 815 行 `B.len=d`）⇒ 杆退化成橡皮筋：重物一挂就
  //   开始「长」，实测 **len 200 → 427.69、重物从 y=460 一路落到 687.7（地面）**，而两端
  //   锚点残差恒为 0 —— 也就是「杆既没断也没脱钩，只是在悄悄变长」。
  //   ★单端那一路 R102 早已修成「绕锚点刚性转动 + 速度投影」（其注释自述「实测 0.8s 把
  //   len 从 177 抻到 504」）⇒ **同一 bug 只修了一半**，双端这一格没跟上。
  //   ★这条也落在上面「已知边界」里写着的「用杆去*撬*很重的物体不行」同一格 —— 但用户
  //   要的是**吊住**一个下落的重物，不是撬，所以这一格必须建模。
  // 新语义：**|e1−e0| ≡ B.len**。两锚点距离 ≠ len 时搬**可搬动的宿主**去满足它：
  //   · 纠正量按 **1/m 分配**（与 R63 的口径同一套），铁砧端不动；
  //   · 再把两端**沿轴的相对速度**投影掉 —— 否则重力每子步攒一点轴向速度、PBD 又把它
  //     吃掉 ⇒ 数值上无界增长，一解除锚定就弹飞（单端分支那次是同一病）；
  //   · `hostMovableByConstraint` 只对 W 体开（非 W 的位姿归 Matter，写了会被覆盖）；
  //   · 每子步纠正量封顶 ROD_PULL_MAX —— 免得一次巨大的瞬移把宿主撞穿墙（剩余误差下一
  //     子步继续收，240Hz 下收得极快）；
  //   · **两端都搬不动**（两个铁砧）时维持旧行为：几何服从锚点（配置本身过约束，此时
  //     宁可让杆被拉长，也不许把杆画成「和宿主脱钩」）。
  if(n===2){
    var h0=B.anc[0]?B.anc[0].B:null,h1=B.anc[1]?B.anc[1].B:null;
    /* ★★R107-1（用户：「我连接两个物体后，拖动其中一个物体，拉快一点就会导致杆变长，
     *   让另外一个物体垂到地上」）：目标长度必须取 **B._rodL**（有意设定的那个数），
     *   **绝不能取 B.len** —— 本分支的收尾 rodPlaceEnds→setRodEnds 会把 B.len 改写成
     *   「当前两锚点距离」，而纠正量被 ROD_PULL_MAX=12 封顶 ⇒ 一次大跳（pointermove
     *   事件间隔里的位移，快拖实测 ~80px/事件）只能还掉 ≤24px，收尾就把 len 写成
     *   「Lr+56」⇒ 下一子步 err=|ad−len|=0 ⇒ **纠正再也不跑**。棘轮：杆只长不缩。
     *   实测（_diag_r107a P1 快拖 / P5 提起自由方块）：len 120 → **195.04 / 204.33**；
     *   慢拖对照只有 120.02 ⇒ 判据有判别力。
     *   改取 _rodL 后 err 不再被自己改写 ⇒ 纠正跨子步持续生效，收敛后 len 自己回到 _rodL。
     *   _rodL 的写入点只有「有意改长度」四处：makeRod 初值 / setRodLen（面板）/
     *   rodDragEnds（长度手柄）/ rodTryAnchor（落点吸附）。这里（跟锚点走）绝不写它。 */
    if(B._rodL==null||!(B._rodL>0))B._rodL=B.len||170;
    var W0=w[0],W1=w[1],Lr=B._rodL;
    /* ★★R130c（用户：「两个物体一直在抖动，杆和物体也脱钩，感觉你现在的杆的计算有问题，
     *   你要不去网上找找合适的再做」）：记录文件 rec_2026-09-25 实测三大症状 ——
     *   ①拖拽期两锚点距离 177~315px（杆长 300，±40%，橡皮筋）；②松手弹射 1009px/s；
     *   ③落地帧速度 1183→506→−3 瞬跳（互斗振荡）。
     *   先试过「挂 Matter 原生 Constraint（stiffness=1）」⇒ 当场爆炸（残差 3100px、角速度
     *   累计 −38762rad）：**W 体的位姿归产品每帧摆放**（见 hostMovableByConstraint 注释），
     *   Matter 约束的修正被下一帧产品写入覆盖 ⇒ 正反馈发散。原生约束在「产品自管 W 体」
     *   的架构下不可用（这正是 R107-1b 回退过的同一条边界），收回。
     *   实际修两条（都在自研 PBD 内）：
     *   A【橡皮筋根因】旧代码末尾 `rodPlaceEnds(W0,W1)` 每子步把 **B.len 改写成当前锚距**
     *     ⇒ 杆跟着锚距伸缩。现在**统一走「纯姿态可视化」**：中心=锚点中点、方向=W1→W0
     *     （与 setRodEnds 同惯例）、**len 恒 = _rodL**。锚距≠Lr 时杆端与锚点有诚实缺口，
     *     由下面的纠正把锚距收回来 —— 杆永远画成刚体，不再替误差「化装」。
     *   B【收敛速度】旧纠正每子步只跑**一次**（封顶 ROD_PULL_MAX=12px）。指针快拖
     *     ~2000px/s=33px/帧 ⇒ 12px/帧的纠正永远追不上 ⇒ 记录里 123px 的持续压缩。
     *     现在改成**同子步内多次迭代**（ROD_PULL_ITERS=6 次，每次重取锚点、各自封顶
     *     12px）⇒ 72px/帧收敛力，Gauss-Seidel 式迭代正是 PBD 标准做法。 */
    function _im(h){                                   // 可搬动 ⇒ 1/m；搬不动 ⇒ 0
      /* ★★R111：**正被拖的那个宿主不参与 1/m 分配**（当成铁砧）。
       *   拖拽期它的位姿归指针，**下一帧就会被整份覆盖** ⇒ 分给它的那一半纠正白做，
       *   收敛速度直接减半（实测拖动期残差最坏 13px）。与 `conDragConstrain` 的分配规则逐字同款。 */
      if(grab&&grab.kind==='body'&&grab.obj===h)return 0;
      if(!hostMovableByConstraint(h)||!h.mb)return 0;
      var m=h.mb.mass;
      return (m>0&&isFinite(m))?(1/m):0;
    }
    /* ★★R130d（rec_2026-09-25-09-50-23：大学模式「杆卡死/抖动/脱钩」，复现实测落地瞬间
     *   err=27.6px、A 圆 1201px/s 滑走；高中「连接点在物体上偏移」同源）：旧实现只把**平动**
     *   交给约束（im=1/m、修正只写质心）。锚点随宿主**转**（大学 _noRot=false；高中杆按用户
     *   新规格也随转，见 springAnchorOffset），宿主一转（落地碰撞、拖拽甩动、地面滚转）锚点
     *   就绕质心甩 ⇒ 平动修正永远追不平（锚距残差=画出来的杆与体「脱钩」）、每子步泵进能量
     *   （「抖动」）。修法：位置相位升级为**平动+旋转**的刚体点距约束（b2DistanceJoint 同款
     *   雅可比）——
     *     C=|p1−p0|−L，p_i=x_i+R(th_i)·r_i，r_iw=p_i−center_i（世界系）
     *     ∂C/∂x_i=∓u；∂C/∂th_i=∓(u×r_iw)
     *     K=Σ im_i + Σ iI_i·j_i²（j_i=u×r_iw）；λ=err/K
     *     Δx0=+u·λ·im0、Δx1=−u·λ·im1、Δth0=−iI0·j0·λ、Δth1=+iI1·j1·λ
     *   ★速度相位**保持纯平动**投影（见下方三臂对照判决注释）——含 ω 冲量的版本在落地接触
     *   处正反馈（实测三臂矩阵：速度冲到 1.4e4px/s 飞出屏幕，平动-only 臂 err≤0.26 全程稳定）。 */
    function _iI(h){                                   // 转动自由度的广义逆质量；搬不动/被抓 ⇒ 0
      if(grab&&grab.kind==='body'&&grab.obj===h)return 0;
      if(!hostMovableByConstraint(h)||!h.mb)return 0;
      var I=h.mb.inertia;
      return (I>0&&isFinite(I))?(1/I):0;
    }
    var im0=_im(h0),im1=_im(h1),iI0=_iI(h0),iI1=_iI(h1);
    if(im0+im1+iI0+iI1>1e-9){
      /* ★R130d 补丁（爆炸复盘）：本函数在 Engine.update **之前**跑，h.x/h.y/h.th 是上一子步
       *   的旧值（Matter 已把 mb 积分到新位姿，产品字段要等帧末 10487 回写）。约束按旧位姿算、
       *   再用 setPosition/setAngle **绝对**回写，等于每子步把 Matter 刚转出的角度倒回旧值、
       *   ω 却在积分里继续涨 ⇒ 落地滚动时正反馈（实测 ω 1.5→120→1056 rad/s、速度 3e14 px/s）。
       *   解算前先从 mb 同步一次新位姿（被抓宿主除外：它的位姿归指针，本来就是新值）。 */
      if(h0&&h0.mb&&!(grab&&grab.kind==='body'&&grab.obj===h0)){
        h0.x=h0.mb.position.x;h0.y=h0.mb.position.y;h0.th=h0.mb.angle;}
      if(h1&&h1.mb&&!(grab&&grab.kind==='body'&&grab.obj===h1)){
        h1.x=h1.mb.position.x;h1.y=h1.mb.position.y;h1.th=h1.mb.angle;}
      /* ★★R131-10「越摆越低」（用户 2026-09-26：杆摆应该能量守恒）：
       *  _probe_r131_leak 实测漏能**全部**在杆约束（300 帧 rodSyncAnchors ΔE=−141 万，
       *  其它阶段全 0；V1/V2 变体证明两相单独禁掉都爆/坍，必须并存）：位置相位的
       *  setPosition/setAngle 纯瞬移不改速度 ⇒ 约束几何功不进速度账；速度相位清锚点
       *  径向速度时对「本子步重力刚注入的径向分量」做负功 ~½m·v_r² ⇒ 30° 释放 8s 衰减 99.9%。
       *  修法 = **全量 XPBD 速度重建**：子步起始在此快照，Engine.update 之后用
       *  「完整子步位移（修正+积分）/dt」反推速度（rodXPBDVel，见子步循环）——
       *  切向动能完整保留、与重力功自洽 ⇒ 不漏不注。
       *  （R131-9 M4 只补 ω 不补 v 是半套 ⇒ 长杆静置自爬，已撤销；R130e v+=Δx/dt
       *   又被速度相位正确清掉=无效；本版取完整位移、放积分后，绕开这两个坑。）
       *  快照只在 dt>0（正常子步）记；static/被抓宿主不记（位姿不归约束）。 */
      var _touching=function(mb){                          // 该 mb 是否处于任何活动接触对中
        if(!mb)return true;                                // 拿不准按有接触（保守 ⇒ 纯平动）
        var pl=(MW&&MW.engine)?MW.engine.pairs.list:null;
        if(!pl)return true;
        for(var i=0;i<pl.length;i++){var pp=pl[i];
          if(pp.isActive&&(pp.bodyA===mb||pp.bodyB===mb))return true;}
        return false;};
      var _free=!_touching(h0&&h0.mb)&&!_touching(h1&&h1.mb);   // 两端都悬空 ⇒ 允许 ω 模
      if(dt>0&&_free&&!(grab&&grab.kind==='body')){
        /* ★「无抓握」门：抓着任何 body 的帧里，conDragConstrain/rodDragPinHosts 会把
         *  装配另一端逐子步**重钉**到杆端（R105-4/R111）——重钉位移不是物理速度，
         *  被重建误读成速度会把摆锤甩飞（实测 _diag_r131b R(high) 臂 B 被甩到角落睡死）。
         *  抓握期整帧豁免，松手后恢复重建。 */
        /* ★只对**简单体（parts==1）**宿主记快照：复合体（墨迹链）上「Engine 角度积分 ×
         *  位置相位 setAngle」的口径差使重建系统性注能——实测平动重建也让真鼠标拖拽-
         *  松手路径爆到 v=17263px/s（c10）——复合体完全豁免、回基线两相位行为。 */
        B._xps=[];
        B._xpsFree=true;
        if(h0&&h0.mb&&!h0.mb.isStatic&&h0.mb.parts.length===1&&!(grab&&grab.kind==='body'&&grab.obj===h0))
          B._xps.push([h0,h0.mb.position.x,h0.mb.position.y,h0.mb.angle]);
        if(h1&&h1.mb&&!h1.mb.isStatic&&h1.mb.parts.length===1&&!(grab&&grab.kind==='body'&&grab.obj===h1))
          B._xps.push([h1,h1.mb.position.x,h1.mb.position.y,h1.mb.angle]);
      }
      for(var it=0;it<ROD_PULL_ITERS;it++){
        var p0=springAnchoredWorld(B,0),p1=springAnchoredWorld(B,1);
        var ax=p1.x-p0.x,ay=p1.y-p0.y,ad=Math.hypot(ax,ay)||1e-6;
        var ux=ax/ad,uy=ay/ad,err=ad-Lr;
        if(Math.abs(err)<=0.05)break;
        var j0=0,j1=0,r0l=1,r1l=1;
        /* ★R130d 旋转自由度门：高中模式圆=质点（circleRollStep ①强制 ω≡0），不许用 setAngle
         *   绕过它去转圆（实测慢拖 d12 漂 6px）⇒ 高中圆宿主 j=0；多边形/大学全形状照常参与
         *   （这正是「连接点在物体上偏移」的修复面）。 */
        var _hsC0=(PHYS_MODE==='high'&&h0&&h0.wshape==='circle'),
            _hsC1=(PHYS_MODE==='high'&&h1&&h1.wshape==='circle');
        if(h0&&h0.mb){var r0x=p0.x-h0.x,r0y=p0.y-h0.y;r0l=Math.max(1,Math.hypot(r0x,r0y));
          if(!_hsC0)j0=ux*r0y-uy*r0x;}
        if(h1&&h1.mb){var r1x=p1.x-h1.x,r1y=p1.y-h1.y;r1l=Math.max(1,Math.hypot(r1x,r1y));
          if(!_hsC1)j1=ux*r1y-uy*r1x;}
        var K=im0+im1+iI0*j0*j0+iI1*j1*j1;
        if(!(K>1e-9))break;
        var lam=err/K;
        var c0=lam*im0,c1=lam*im1;
        if(Math.abs(c0)>ROD_PULL_MAX)c0=(c0>0?1:-1)*ROD_PULL_MAX;
        if(Math.abs(c1)>ROD_PULL_MAX)c1=(c1>0?1:-1)*ROD_PULL_MAX;
        var w0=(iI0>0&&j0)?(-iI0*j0*lam):0,w1=(iI1>0&&j1)?(iI1*j1*lam):0;
        // 旋转分量封顶：|Δth| ≤ ROD_ROT_MAX（保险丝）且锚点位移 ≤ ROD_PULL_MAX（与平移同口径）
        if(w0){if(Math.abs(w0)>ROD_ROT_MAX)w0=(w0>0?1:-1)*ROD_ROT_MAX;
          if(Math.abs(w0)*r0l>ROD_PULL_MAX)w0=(w0>0?1:-1)*ROD_PULL_MAX/r0l;}
        if(w1){if(Math.abs(w1)>ROD_ROT_MAX)w1=(w1>0?1:-1)*ROD_ROT_MAX;
          if(Math.abs(w1)*r1l>ROD_PULL_MAX)w1=(w1>0?1:-1)*ROD_PULL_MAX/r1l;}
        if((c0||w0)&&h0){h0.x+=ux*c0;h0.y+=uy*c0;if(w0)h0.th=(h0.th||0)+w0;
          if(h0.mb&&MW){Matter.Body.setPosition(h0.mb,{x:h0.x,y:h0.y});
            if(w0)Matter.Body.setAngle(h0.mb,h0.th);
            Matter.Sleeping.set(h0.mb,false);}}
        if((c1||w1)&&h1){h1.x-=ux*c1;h1.y-=uy*c1;if(w1)h1.th=(h1.th||0)+w1;
          if(h1.mb&&MW){Matter.Body.setPosition(h1.mb,{x:h1.x,y:h1.y});
            if(w1)Matter.Body.setAngle(h1.mb,h1.th);
            Matter.Sleeping.set(h1.mb,false);}}
      }
      /* ★R130e（已撤销，2026-09-25）：曾在此加「速度继承 v+=Δx/dt」治吊起拖拽的阻尼蠕行。
       *   A/B 实测（_diag_r130p/q/r 三套夹具）与改前臂**完全等价**——无效。机制复盘：
       *   ①位置相位每子步 err≤0.05 早退 ⇒ acc≈0，继承量趋零；
       *   ②真有 acc 时（快拖大误差），沿杆方向的速度分量会在同一子步被下方「轴向相对速度
       *     投影」（Ċ=0，v_B·u:=v_A·u）**正确地砍掉**——径向速度本就不该保留，PBD 的
       *     v+=Δx/dt 收尾在有独立速度求解器时是重复/冲突项；
       *   ③快拖大误差时 acc 封顶 12px ⇒ ivx 最高 2880px/s，等于给 R130c 已修好的「松手
       *     弹射」场景新开一条能量注入路径（有害）。
       *   真正的钟摆动力学根因（两模式）见 _diag_r130r 自由摆夹具：
       *   大学=能量泵（30° 初位荡到 180° 翻圈：杆力矩驱动 B 自转，锚点钉材料点偏离质心
       *   45px，位置相位含 Δth 修正而速度相位无 ω 投影 ⇒ 旋转速度失控）；高中=过阻尼
       *   （frictionAir ~45%/s + 悬空睡眠把摆动冻死）。修复另轮处理。 */
      // 轴向相对速度投影（R130d 升级：锚点速度含 ω×r，冲量含角动量回写；PBD 标准收尾，跑一次）
      var p0=springAnchoredWorld(B,0),p1=springAnchoredWorld(B,1);
      var ax=p1.x-p0.x,ay=p1.y-p0.y,ad=Math.hypot(ax,ay)||1e-6;
      var ux=ax/ad,uy=ay/ad;
      // 轴向相对速度投影：(v1−v0)·u := 0，按 1/m 分配回两端（PBD 的标准收尾，跑一次）
      // ★R130d 三臂对照判决（诊断门矩阵，落地场景 6 采样点）：**接触场景速度相位不得带
      //   ω×r 耦合**——带它的两臂在落地接触处正反馈（速度冲到 1.4e4 px/s、飞出屏幕）。
      // ★★R130f（用户拍板「三毛病全修」，2026-09-25）：R130d 的纯平动版在**摆动场景**留下
      //   一个能量泵——杆力作用在偏离质心的锚点上给宿主力矩 ⇒ 宿主自转甩动锚点，位置相位
      //   含 Δth 修正而速度相位无 ω 投影 ⇒ 旋转自由度的**速度**完全失控。自由摆实测
      //   （_diag_r130r.py）：30° 初位一路越荡越高翻到 180°，被睡眠冻在不稳定平衡顶点
      //   ——这正是「吊起拖拽像有阻尼」主诉的大学模式根源。
      //   修法：**双模门控**——两端宿主均无活动接触对（自由摆动/悬空）时用**完整点距速度
      //   求解**（b2DistanceJoint 同款：Ċ=(v1+ω1×r1−v0−ω0×r0)·u=0，含 ω 冲量与角动量
      //   回写）；任一端有接触时维持 R130d 纯平动（落地互斗场景零改动）。高中圆宿主沿用
      //   _hsC 门（ω≡0 ⇒ j=0，数学上自动退化为纯平动，与 R130d 行为逐字一致）。
      var p0=springAnchoredWorld(B,0),p1=springAnchoredWorld(B,1);
      var ax=p1.x-p0.x,ay=p1.y-p0.y,ad=Math.hypot(ax,ay)||1e-6;
      var ux=ax/ad,uy=ay/ad;
      var v0x=h0?(h0.mb?h0.mb.velocity.x*60:(h0.vx||0)):0;
      var v0y=h0?(h0.mb?h0.mb.velocity.y*60:(h0.vy||0)):0;
      var v1x=h1?(h1.mb?h1.mb.velocity.x*60:(h1.vx||0)):0;
      var v1y=h1?(h1.mb?h1.mb.velocity.y*60:(h1.vy||0)):0;
      var vr=(v1x-v0x)*ux+(v1y-v0y)*uy;
      var _hsV0=(PHYS_MODE==='high'&&h0&&h0.wshape==='circle'), // 高中圆 ω≡0（R130d 质点门同款）
          _hsV1=(PHYS_MODE==='high'&&h1&&h1.wshape==='circle');
      /* （★R131-10：_touching/_free 的定义已上移到函数头的快照段，此处直接用。） */
      if(_free&&(iI0>0||iI1>0)){
        /* ★R130f 终版（臂矩阵实测定形）：Ċ 用**锚点真实速度**（含宿主自转贡献
         *   ω×r），冲量**只走平动**——
         *   Ċ=u·v1−u·v0−ω1·j1+ω0·j0（2D：u·(ω×r)=−ω·j，j=ux·ry−uy·rx）
         *   K=im0+im1+iI0·j0²+iI1·j1²；λ=−Ċ/K；v0 += −u·λ·im0、v1 += +u·λ·im1。
         *   ★**ω 不写回**（曾试过 setAngularVelocity 写回 b2DistanceJoint 全套）：
         *     臂矩阵（_diag_r130r 自由摆）——纯平动臂（R130d）泵（30°荡到180°）；
         *     全套含 ω 写回臂**泵得更猛**（vmB 271→504、0.5s 翻顶点；写回与位置相位
         *     每子步的 Δth 瞬移互相打架 ⇒ 正反馈）；**只把 ω 计入 Ċ/冲量只给平动**的
         *     臂泵消失、有界摆动 2 周期（−15↔+88px）。这与 R130d「旋转**几何**误差归
         *     位置相位」的分工哲学同构：旋转速度误差同样不直接冲量、留给位置相位收敛。
         *     j=0（高中圆/锚点共线）时退化为纯平动版，与接触臂逐字一致。 */
        var om0=h0&&h0.mb?h0.mb.angularVelocity*60:0,     // 属性×60 = rad/s（量纲口径同 R130d 笔记）
            om1=h1&&h1.mb?h1.mb.angularVelocity*60:0;
        var jv0=0,jv1=0;
        if(h0&&h0.mb&&!_hsV0){var r0vx=p0.x-h0.x,r0vy=p0.y-h0.y;jv0=ux*r0vy-uy*r0vx;}
        if(h1&&h1.mb&&!_hsV1){var r1vx=p1.x-h1.x,r1vy=p1.y-h1.y;jv1=ux*r1vy-uy*r1vx;}
        var cd=vr-om1*jv1+om0*jv0;                        // = Ċ（混合量纲，只作比值用）
        var Kv=im0+im1+iI0*jv0*jv0+iI1*jv1*jv1;
        if(Kv>1e-9){
          var lv=-cd/Kv;
          if(im0>0&&h0&&h0.mb)Matter.Body.setVelocity(h0.mb,{x:(v0x-ux*lv*im0)/60,y:(v0y-uy*lv*im0)/60});
          if(im1>0&&h1&&h1.mb)Matter.Body.setVelocity(h1.mb,{x:(v1x+ux*lv*im1)/60,y:(v1y+uy*lv*im1)/60});
        }
      }else if(vr){
        /* ★R130d 纯平动臂（接触场景保留原样，零改动） */
        var tt=im0+im1;
        if(tt>1e-9){
          if(im0>0&&h0&&h0.mb)Matter.Body.setVelocity(h0.mb,{x:(v0x+ux*vr*im0/tt)/60,y:(v0y+uy*vr*im0/tt)/60});
          if(im1>0&&h1&&h1.mb)Matter.Body.setVelocity(h1.mb,{x:(v1x-ux*vr*im1/tt)/60,y:(v1y-uy*vr*im1/tt)/60});
        }
      }
    }
    // 姿态可视化（统一路径，tt>0 / tt=0 都走这里）：只摆姿态、**绝不写 len**
    // （对照 R107-1c「诚实姿态」分支：轻质杆不可伸长，锚距≠Lr 的缺口是诚实的）
    var p0=springAnchoredWorld(B,0),p1=springAnchoredWorld(B,1);
    B.x=(p0.x+p1.x)/2;B.y=(p0.y+p1.y)/2;
    /* ★R130d：th **连续化**（禁 atan2 的 ±π 分支跳变）。跳变 ~2π 会让 stepMatter 那行
     *   setAngle(R4.mb,R4.th,true)（带速度意图）给**静态镜像板**注入 ~2π/子步的角速度，
     *   接触求解器把板当成疯狂自转把宿主撞飞（仪器实测：单次 setAngle delta=5.7rad、
     *   ω 8.5→391rad/s、err 41→爆）。 */
    B.th=(B.th||0)+shortAng(Math.atan2(p0.y-p1.y,p0.x-p1.x)-(B.th||0));
    B.len=Lr;B.hw=Lr/2+2;
    var mstale=(B._mlen==null)||(Math.abs(B._mlen-B.len)>ROD_MIRROR_TOL)||
               (B._manc!==((B.anc[0]?1:0)|(B.anc[1]?2:0)));
    if(mstale)rebuildRodMirror(B);
    else if(MW&&B.mb){Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});Matter.Body.setAngle(B.mb,B.th);}
    return true;
  }
  // ---- 单端拴住 = 绕该点的**铰链**（这就是用户清单⑤「光滑铰链」的最小可用形态）-----------
  // ★必须绕锚点**转**，不能只把锚端平移回去。平移版保持自由端不动 ⇒ 两端距离每子步被重力
  //   拉长一点、且从不回缩：实测 0.8s 把 len 从 177 抻到 **504**（「杆会自己变长」）。
  //   绕锚点转动是**刚性运动** ⇒ 两端距离恒等于 B.len，长度守恒是构造出来的、不是靠调参。
  var k=w[0]?0:1,t=1-k;
  // ★残差判据必须是「**锚定端**离锚点的偏移」，不是「自由端离半径 L 圆的径向误差」。
  //   后者是个错的量：沿**切向**的平移在一阶上不改变它（|e−w| 仍 ≈ L），却带着锚定端
  //   一起漂 —— 于是修正永不触发、误差可以偷偷累积（实测峰值 4.5px）。锚定端的偏移才是
  //   这个约束真正要满足的残差，也是唯一诚实的判据。
  var pk=rodEndWorld(B,k);
  if(Math.abs(pk.x-w[k].x)<0.05&&Math.abs(pk.y-w[k].y)<0.05)return false;   // 已满足 ⇒ 不折腾
  var L=B.len||170,e=rodEndWorld(B,t);
  var dx=e.x-w[k].x,dy=e.y-w[k].y,dd=Math.hypot(dx,dy);
  if(!dd||dd<1e-6){dx=Math.cos(B.th||0)*L;dy=Math.sin(B.th||0)*L;dd=L||1;}
  var nx=w[k].x+dx/dd*L,ny=w[k].y+dy/dd*L;      // 自由端投到「以锚点为心、半径 L」的圆上
  rodPlaceEnds(B, k?nx:w[k].x, k?ny:w[k].y, k?w[k].x:nx, k?w[k].y:ny, false);
  // ---- 铰链的速度投影（PBD 的味道）------------------------------------------------------
  // 只投影位置是不够的：重力每子步给 vy 加一点，而投影又把那份位移吃掉，两者不抵消
  // ⇒ vy 无界增长（数值上能到几万 px/s），一旦解除锚定整根杆就以累积速度弹射出去。
  // 绕定点转动的刚体，其形心速度必须**垂直于 (形心−锚点)**，角速度就是该转动速率：
  //   ω = (r×v)/|r|²，然后 v := ω ẑ×r。径向分量被丢掉，切向（= 摆动）分毫不动。
  if(dt>0&&isFinite(dt)){
    var rx=B.x-w[k].x,ry=B.y-w[k].y,rl2=rx*rx+ry*ry;
    if(rl2>1e-6){
      var om=(rx*(B.vy||0)-ry*(B.vx||0))/rl2;
      B.vx=-om*ry;B.vy=om*rx;B.om=om;
    }
  }
  return true;
}
/* ★★R131-10：杆宿主的全量 XPBD 速度重建（修「越摆越低」的第二半）。
 * 必须在每子步 Matter.Engine.update **之后**调用（子步循环内）——完整子步位移 =
 * rodSyncAnchors 起始快照 → 积分后位置（含约束修正 + 重力积分），快照若在积分前
 * 反推就只剩修正量、等于每子步把速度清零（mfull 第一版实测：摆动变成蠕动）。
 * v = Δx/dt_sub（Matter 口径 ×(1/60)/(1/240)=×4），ω 同理；切向动能完整保留、
 * 与重力功自洽 ⇒ 能量不漏不注。
 * 门控：_xpsFree（两端无活动接触）才重建 —— 接触场景维持 R130d/R111 原样零改动；
 * 睡眠宿主不唤醒（保住「静止冻结」语义）；被抓端不碰（位姿归指针）；
 * 高中圆 ω≡0（_hsV 门）不写 ω。 */