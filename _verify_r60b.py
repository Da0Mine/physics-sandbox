# -*- coding: utf-8 -*-
"""R60b 回归重建 —— 弹力的**力矩通道** τ = r × F（20 条断言；R143-m 补 A6b）。

重建背景：本套件在磁盘上永久丢失（`_reg_all.sh` 的 MISSING_HISTORICAL 台账，13 套之一）。
重建的动机是**实测出来的零覆盖**，不是「名单上缺个名字」：
  · `grep -l SPR_TAU_G *.py` ⇒ **0 个文件**。整套现存回归（34 套）没有任何一套碰过这条通道。
  · 而 `index.html:1092-1102` 那段注释明写「R63b 的 τ 通道」被 R63b/R88⑤ 的论证引用
    （「『笔画/图形接上自由旋转会被甩到 −205°』是 9.2g 时代的数字」正是拿本通道当时的状态
    推出来的）⇒ 删掉 `SPR_TAU_G` 那三行，R63b 的注释全部变成假的，而**没有任何套件会红**。
  · `_verify_r63.py` 是同一族的邻居，但它在文件头第 45-46 行**刻意把 τ 置 0**
    （锚点取侧面中点 ⇒ 水平拉时 r 与 F 共线）⇒ 两条通道必须分开量，r63 管力偶掀翻、
    本套件管「直接拧」。这正是不许重复造第二套夹具的那条纪律的用法。

原始需求（用户 R60b）：「弹簧效果也不真实」——把弹簧勾在圆的边缘上挂着，球会一直以
「左耳挂着」的姿态僵在半空（实测自由悬挂 3.6s 后转角 ≡0，锚点本地偏移恒为 (−70,−1)）。
根因：`springForceOn` 只改质心速度 ⇒ 力全部作用在质心上 ⇒ **对宿主零力矩**。
R63b 追加（用户）：「它翻转过去那个方向后，我无论如何提另外一个物体，哪怕转一圈，那个
翻转过方向的物体的方向就再也不会变了」——必须给**多边形**也接上 τ，并加力矩上限
`SPR_TAU_G`（否则方块被弹力拧成陀螺）。

━━ 产品契约（本套件守的就是这 6 条，全部在 index.html:2431-2465） ━━━━━━━━━━━━━━━
 ① τ = rx·fy − ry·fx（r = 作用点 − 质心），力照旧推质心，**同时**折成角速度增量。
 ② 单位转动惯量（与线速度那一路的 m=1 同口径）。★★R143-m **规格变更**：由「包围盒近似」
    ——圆 `Iu = rad²/2`、多边形 `Iu = (hw²+hh²)/3`——改成**引擎自己按实际几何积出来的**
    `Iu = mb.inertia / mb.mass`（用户逐字「画笔在绳子和杆吊起来的时候是否也是按照质量分布
    严格计算的？如果不是，请同步修改」）。两者在"方"的形状上差不多（方块/细长杆 0.1%~6%），
    在**环 / 凹槽 / L 形**上差 20%~50% ⇒ 本套件的**期望值改读产品那个数**，并把
    "它确实是质量分布的"这条交给 A6b 的**解析 oracle** 去守（不读 `mb.inertia`）。
 ③ 写入 `setAngularVelocity(ω + tq/Iu*dt/60)` —— τ/I 是 rad/s²，×dt 得 rad/s，再 /60 折成
    Matter 的「每 1/60s」量纲（**MU-01 同款换算**，见 §15；这就是 A5 要抓的东西）。
 ④ 多边形 + `GRAV>0`：`|tq| ≤ tlim = SPR_TAU_G·GRAV·m·min(hw,hh)`；**圆不夹**；`GRAV=0` 不夹。
    ⚠ 注意 `tlim` **不含** `springAccGain(ks)` —— R88⑤ 只缩放了 limX/limY（R63b 比 R88⑤ 晚、
    且注释明写「和上面 limX 各管一半」）。B6 把这条现状钉住：将来若有人决定让 τ 也随 ks 缩放，
    必须**显式**改这条断言并说明代价，不许静默改。
 ⑤ `px==null` ⇒ 整段 τ 跳过（旧语义：不传作用点 = 力只作用在质心）。R65 的方向锁宿主
    （`h._lockRot`）与**高中模式**（R74-D①「弹簧不算力矩」）都是**用置 null 实现的**。
 ⑥ 所以 τ 通道**只在大学模式存在**。高中那条（`px=null`）由 `_probe_r74.py` D2/D3 在
    **场景级**守着（wH=0 / wU≠0）⇒ 本套件**不重复造第二套夹具**（同 r62 重建的纪律）。

━━ 分组（20 条断言；A6b 是 R143-m 补的） ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
组 A（恒等式，确定性，7 条）：直调产品自己的 `springForceOn`，**GRAV=0**（把 ④ 的两个夹子
     和 fx/fy 限幅一起隔离掉，量到的纯粹是 ①②③）。期望值由**页面自己的常量**复算，不抄实测。
      A1 τ→Δω 恒等式（用**多边形** ⇒ 守 R63b 的「把 τ 接到多边形」）/ A2 镜像反号 /
      A3 锚点在质心⇒0 / A4 px=null⇒0 / A5 dt 翻倍⇒Δω 翻倍（量纲）/
      A6 圆·方块的惯量口径比（⇒ 守 R60b 的圆）/ A7 R65 方向锁 `_lockRot`⇒0
      ★A7 填的是 R65 的洞：`_verify_r65.py` 在 MISSING 台账里 ⇒「方向锁宿主不许被弹力
        拧动」此前**零覆盖**（`springSyncLocks` 只对**手动**方向锁打 `_lockRot`，自动锁不打）。
组 B（R63b 的力矩上限，GRAV>0，8 条）：**细长板 400×40** 的右缘中点被猛地一拉。
      ★为什么挑细长板：夹前/夹后的分离度 = |tq_raw|/tlim = rx·limY/tlim = 1.35·rx/(0.30·min(hw,hh))
        —— 用 70×70 的方块（rx=70、min=70）只有 **4.5 倍**，分离度太薄；200×20 的板可达 **45 倍**。
        判据要求「夹住了」的余量必须厚（见 B0），否则 B1 会在噪声上判。
      B0 夹具自证（落在夹子区间，分离度 ≥ 3×）/ B1 **夹住了**（Δω < 未夹预测的 1/10）/
      B2 逐位 == tlim/Iu·dt/60 / B3 **圆不夹** / B4 min(hw,hh) 口径（min 与 max 差 5 倍）/
      B4b min 口径对称 / B5 叉积符号敏感 / B6 tlim 与 ks 无关
      ★B1 是**负对照的牙齿**：`SPR_TAU_G` 不存在的旧基线（R63b 之前）算不出 B2 的期望值，
        但 B1 照样能红 —— 见下面「判据力」那张表。这条写法是刻意的：不许让「缺符号」把
        判据变成 SKIP，那等于「套件在旧基线上全绿」（R80 那个老坑的变体）。
组 C（涌现式，真悬挂，3 条）：静态锚 + 圆，弹簧挂在**圆的环线上**，让它自由摆 2.5s。
      C0 自证（挂点确实落在环线上）/ C1 **球真的绕挂点转正了**（|Δθ| > 30°；旧基线恒 0）/
      C2 挂点转到**上方**（世界纵向偏移为负 ⇒ 姿态不再是「左耳挂着」）
      ⚠ 判据取「转过没有 + 转到哪边」，**不取**精确角度：这条是**会振荡**的自由悬挂
        （R60b 当年实测 3.6s 收敛到 89.4°，而 R118 把 damp 从 7.1 降到 0.8 ⇒ ζ 小了 10 倍、
        收敛变慢）⇒ 精确角度的判据会变成「看相位」（套件头部 ③ 那一族坑）。

━━ ★判据力（全部实跑；基线由 argv[1] 透传，产品文件一个字没动） ━━━━━━━━━━━━━━━
  | 基线                             | 红掉的断言                                  |
  | index.html（**R143-m 之前**的产品） | 无 ⇒ **19/19**                              |
  | backups/…_R63b_post.html         | A7                                          |
  | backups/…_R62_post.html          | A1 A2 A5 A6 B0 B1 B3 B4 B4b B5 B6           |
  | backups/…_R59c_post.html         | 上面全部 **+ C1 C2**                        |
  · R63b_post 的 Δω 与现产品**逐位相同**（0.000321782 / 0.000625000 / 0.027857）⇒ 证明本套件守的
    就是它引入的那条通道；那里唯一红的 A7 是 **R65 还没到**，红得正确。
  · R62_post：多边形 τ 与上限都不存在 ⇒ A1/A2/A5/B* 全红，而 **C 组照旧绿**（圆的 τ 从 R60b 就有）
    ⇒ **两条通道确实是分开量的**（这是「同一症状、两种性质」的正面用法）。
  · R59c_post：整条 τ 通道不存在 ⇒ **C1 实测 Δθ=0.00°**，正是当年用户报的「转角恒 0°」原样复现。
  ⇒ 三种坏法（圆 τ 缺失 / 多边形 τ 缺失 / τ 上限缺失）**各有各自的判据**红，不是一条判据包打。
  ⇒ 而「缺符号」（R63b 之前没有 SPR_TAU_G）在 B2 上**大声 SKIP**、由 B1 接下红的责任，
    **绝不**变成「旧基线上全绿」。

━━ ★★R143-m 规格变更后的判定表（`A6b` 是新增的那条，**实测**） ━━━━━━━━━━━━━━━━━
  | 基线                                        | 红掉的断言（实测） |
  | index.html（现产品，R143-m 之后）            | 无 ⇒ **20/20** |
  | backups/…_R143l_df4de43b_final.html（改前）  | **A1 A6 B2 B3** —— 全是"期望值用的是产品那个数、
  |                                             | 而产品用的是旧口径"⇒ 逐位不符（ring/方块差 6.3%）|
  | backups/…_R63b_post.html                    | A7 + 上列四条 |
  | backups/…_R62_post.html                     | A1 A2 A5 A6 B0 B1 B3 B4 B4b B5 B6 |
  | backups/…_R59c_post.html                    | 上面全部 **+ C1 C2** |
  ⇒ **"通道够不够"由 A1/A5/B* 管，"惯量取哪个数"由 A6b 独家管** —— 两件事分开量。
  ⇒ ⚠ A6b 只读 `mb.inertia/mb.mass`（不读 Δω），所以它在**改前版本上也绿**（那时的**体**本来就是
    物理惯量，坏的只是**通道**取的那个数）⇒ A6b 的牙长在"**体**被改回包围盒口径"这条路上，
    不在本表的负对照里。**不许把 A6b 当成"改前版本会红"的判据引用。**
  ⇒ 「通道取哪个数」在**改前版本上**真正红的是 A1/A6/B2/B3（见上表第一行）。
  ⇒ `_verify_r143m_iu.py`（本轮新增）从**另一个方向**钉同一件事：那边量**七种形状**，
    含环 50.1% / 凹槽 38.1% / 三角 35.6% 这种一望即知的档，oracle 直接用 `bndI/bndM`。

━━ ★变异矩阵（8 个变异体，`_mut_r60b/*.html`，每个只注入 1 处；用完即删） ━━━━━━━━━━
  | 变异体 | 注入点（现产品原文 → 变异） | 红掉的断言 | 结论 |
  |---|---|---|---|
  | M1_notau    | `var tlim=…Math.min(rw2,rh2)` → `1e12` | B1 B2 B3 B4 B6 | 上限整条关掉 |
  | M2_nodiv60  | `tq/Iu*dt/60` → `tq/Iu*dt`（漏 /60）   | A1 A6 B1 B2 B3 B4 | 量纲错 → A1 抓 |
  | M3_maxarm   | `Math.min` → `Math.max`（力臂口径）    | B1 B2 B3 B4 | 口径错 → B4 抓 |
  | M4_clampeirc| `if(!h.rad&&GRAV>0)` → `if(GRAV>0)` | **只 B3** | 圆也被夹 ⇒ 判据极准 |
  | M5_nolock   | 删掉 `if(h._lockRot)px=null;`          | **只 A7** | 方向锁洞 ⇒ 判据极准 |
  | M6_abs      | `var tq=rx*fy-ry*fx;` → `Math.abs(…)`  | A2 B5 **C2** | 符号被吃掉 ⇒ 涌现臂也红 |
  | M7_dt2      | `tq/Iu*dt/60` → `tq/Iu*dt*dt/60`（dt²）| A1 **A5** A6 B2 B3 | A5 专抓 dt 幂次（比值 4 而非 2） |
  | M8_hwonly   | `Math.min(rw2,rh2)` → `rw2`（只认一条边）| B1 B2 B3 B4 **B4b** | B4b 专抓「力臂取错轴」 |
  ⇒ **A1/A2/A5/A6/A7/B1/B2/B3/B4/B4b/B5/B6 每条判据都至少被一个变异体打红**
    （C1 的牙在 R59c_post 基线，C2 的牙在 M6），即「不许有橡皮图章断言」。
  ⇒ 例外如实登记：**A3（锚点在质心⇒0）与 A4（px=null⇒0）是「语义文档型」断言**——
    它们目前是数学上的近恒等式（r=0 时叉积本来就是 0），**没有专属变异体能打红它们**；
    留着是为了把 ⑤ 那条门当契约写下来。不许把它们当成「有判别力的守卫」引用。

━━ ★仪器坑（本轮踩到并修掉的，两处都在**信息串**里） ━━━━━━━━━━━━━━━━━━━━━
  ① **旧基线上信息串除零 ⇒ Traceback**。R59c/R62 的 Δω 恒 0，于是 `实测/未夹` 这类
     比值在 `%` 格式化里 0/0 直接抛异常 —— 而「缺符号」的正确表现是**大声报红 + 打印实测值**。
     修法：`div(a,b)` 显式返回 None，`fmt()` 统一渲染成 `—`。**先跑负对照才发现的**：
     只跑现产品（全绿）永远不会暴露它。⇒ 通则：**新套件的第一件事是往旧基线上跑一遍**。
  ② **`springAccGain` 缺失被误判成红**。R63b_post 的 Δω 与现产品**逐位相同**（τ 通道就是它
     引入的），但它的期望值算不出来（`springAccGain` 是 R88⑤ 才有的）⇒ 12 条假红。
     修法：GRAV>0 分支里 gain 缺失时**回退 gain=1**（R88⑤ 注释自己写着「ks ≤ 默认值时恒为 1，
     逐位兼容 R63/R63b 的全部标定」），并在诊断里记 `gain_fallback`。**不许静默**。
     ⇒ 通则（与 r74/r62/r63 的「夹具浮在出厂默认上」同族，但方向相反）：
       **「比期望值」的尺子要检查期望值依赖的符号在该基线上存不存在**；缺了就回退到那时代的
       等价语义，而不是报红。报红的正确理由是「行为不对」，不是「我算不出来」。

本套件**不覆盖**（已有别的套件管，不重复造第二套夹具 —— 同 r62/r63 重建的纪律）：
  · 水平力偶掀翻的加速度限幅 limX/limY（SPR_AX_G/SPR_AY_G）→ `_verify_r63.py`
  · R88⑤ 的 gain(ks) 缩放本身（含 gain(5000)=8）→ `_verify_r63.py` A5（本套件只借它验「tlim 不含 gain」）
  · R74-D① 高中模式无力矩 → `_probe_r74.py` D2/D3（场景级）
  · 静伸长标定 mg/k → `_verify_r58.py`；k 上限与并联预算 → `_probe_r88.py` 组 D/E
  · 「弹簧不推自己拴住的字母宿主」→ `_verify_r62.py` 组 B
  · ω×r 必须进阻尼范围（springHostVel 那项）→ 属阻尼通道，本套件不许拿它当判据

用法： D:/python3.12.1/python.exe _verify_r60b.py [index.html]
"""
import sys

from _harness import Suite

# ────────────────────────────────────────────────────────────────────────────
# 仪器：把一具刚体摆进空场，直调 springForceOn，在**同一次 evaluate 内**取 ω 的前后值。
#   ★原子取数（§43.5 / R105⑫）：产品写下的 ω 下一帧就会被求解器/springHostVel 改掉，
#     所以「写 → 读」必须在同一帧内完成，中间不许有任何 rAF 缝。
#   ★GRAV 用完恢复（通则⑨：扫描类尺子必须显式设置每一档，且**存下再恢复**，不许靠泄漏）。
# ────────────────────────────────────────────────────────────────────────────
TAUJS = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=cfg.mode||'uni';
  if(typeof ensureMatter==='function')ensureMatter();
  var g0=GRAV;
  if(cfg.grav!=null)GRAV=cfg.grav;
  var gUsed=GRAV;
  var cx=700,cy=430,h=null;
  if(cfg.shape==='circle'){
    var pts=[],n=24,aa;
    for(i=0;i<n;i++){aa=i/n*6.283185307179586;pts.push([cx+Math.cos(aa)*cfg.rad,cy+Math.sin(aa)*cfg.rad]);}
    h=mkBoundary(pts,{shape:'circle',rad:cfg.rad,closed:true});
  }else{
    var hw=cfg.hw,hh=cfg.hh;
    h=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                 {shape:'poly',closed:true});
  }
  if(!h)return {err:'mkBoundary null（半宽半高太小 ⇒ 周长 < BND_MIN_LEN=50？）'};
  if(!h.mb)return {err:'no mb'};
  Matter.Sleeping.set(h.mb,false);
  if(cfg.lockRot)h._lockRot=true;
  var mb=h.mb;
  var w0=mb.angularVelocity;
  var px=null,py=null,armUsed=null;
  if(cfg.armKind==='side'){
    armUsed=(cfg.arm!=null)?cfg.arm:(h.rad?h.rad:(h.hw||0));
    px=mb.position.x+armUsed;py=mb.position.y;
  }else if(cfg.armKind==='centroid'){
    armUsed=0;px=mb.position.x;py=mb.position.y;
  }
  var fx=cfg.fx||0,fy=cfg.fy||0;
  springForceOn(h,fx,fy,cfg.dt,px,py,cfg.ks);      // ← 产品自己的函数，不复制任何算术
  var w1=mb.angularVelocity;
  var m=(h.mass&&h.mass>0)?h.mass:1;
  var rw2=h.hw||0,rh2=h.hh||0;
  var IuLegacy=h.rad?(h.rad*h.rad/2):((rw2>0&&rh2>0)?(rw2*rw2+rh2*rh2)/3:0);
  /* ★★★R143-m（**规格变更，产品没错**）：用户逐字「还有那个画笔在绳子和杆调起来的时候是否也是
     按照质量分布严格计算的？如果不是，请同步修改」⇒ 产品把这条通道的 Iu 从"包围盒矩形"近似
     改成了**引擎按实际几何积出来的** `mb.inertia/mb.mass`（改前实测：环差 50.1%、凹槽 38.1%、
     L 形画笔 20%）。本套件原来把 `Iu=(hw²+hh²)/3` 写进**期望值**里（那是旧契约）⇒ 现在必须
     改成读产品**真正用的那个数**，否则整套会因为"我算的还是旧口径"而假红。
     ★取数口径与产品逐字一致（`index.js` 的 `springForceOn`）：有 mb 就用 `inertia/mass`，
       没有才退回旧口径 —— 兜底那半截一并抄下来，才叫"量产品真正用的那个量"。 */
  var Iu=(mb&&isFinite(mb.mass)&&mb.mass>1e-9&&isFinite(mb.inertia)&&mb.inertia>0)
           ?(mb.inertia/mb.mass):IuLegacy;
  var out={dw:w1-w0, m:m, hw:h.hw, hh:h.hh, rad:h.rad||null,
           Iu:Iu, IuLegacy:IuLegacy,
           IuMap:(mb&&isFinite(mb.mass)&&mb.mass>1e-9&&isFinite(mb.inertia)&&mb.inertia>0)
                   ?(mb.inertia/mb.mass):null,
           BND_INK:(typeof BND_INK!=='undefined')?BND_INK:null,
           parts:(mb&&mb.parts)?mb.parts.length:0,
           kind:h.kind,
           mode:PHYS_MODE, GRAV:gUsed, armUsed:armUsed, lockRot:!!h._lockRot,
           rx:(px==null?null:px-mb.position.x), ry:(py==null?null:py-mb.position.y),
           gotTau:(px!=null), fx:fx, fy:fy, dt:cfg.dt, ks:cfg.ks,
           SPR_TAU_G:(typeof SPR_TAU_G!=='undefined')?SPR_TAU_G:null,
           SPR_AX_G:(typeof SPR_AX_G!=='undefined')?SPR_AX_G:null,
           SPR_AY_G:(typeof SPR_AY_G!=='undefined')?SPR_AY_G:null,
           gain:(typeof springAccGain==='function')?springAccGain(cfg.ks):null};
  GRAV=g0;
  return out;}"""

# 能力体检：往旧基线跑之前先看符号在不在（缺了要**大声**说，不许 Traceback）
CAPSJS = r"""()=>({tauG:typeof SPR_TAU_G!=='undefined',
                    forceOn:typeof springForceOn==='function',
                    gain:typeof springAccGain==='function',
                    mkB:typeof mkBoundary==='function',
                    mode:(typeof PHYS_MODE!=='undefined')?PHYS_MODE:null,
                    gY:typeof groundY!=='undefined'})"""

# ────────────────────────────────────────────────────────────────────────────
# 组 C：真悬挂。静态锚在上方，弹簧端点摆在**圆的右环点**上 ⇒ 锚点偏移 (rad,0)。
#   物理：重力作用在质心 ⇒ 挂点若不在正上方就有回复力矩（重力力矩）⇒ 球必须转到「挂点朝上」。
#   而弹力作用在环点上 ⇒ τ=rad×F 是**唯一**能把这个姿态转过去的通道（无它则 θ 恒 0）。
# ────────────────────────────────────────────────────────────────────────────
HANGJS = r"""(cfg)=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  var g0=GRAV;
  if(cfg.grav!=null)GRAV=cfg.grav;
  var R=cfg.rad,cx=700,cy=430;
  var pts=[],n=24,aa;
  for(i=0;i<n;i++){aa=i/n*6.283185307179586;pts.push([cx+Math.cos(aa)*R,cy+Math.sin(aa)*R]);}
  var K=mkBoundary(pts,{shape:'circle',rad:R,closed:true});
  if(!K)return {err:'ball null'};
  var ax=cx,ay=cy-cfg.dist;
  var anc=mkBoundary([[ax-12,ay-12],[ax+12,ay-12],[ax+12,ay+12],[ax-12,ay+12]],
                     {shape:'poly',closed:true});
  if(!anc)return {err:'anchor null'};
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var S=makeSpring(ax,ay,cx+R,cy);                 // 端点恰好在**右环点** ⇒ 偏移 (R,0)
  S.anc[0]={B:anc};springAnchorOffset(S,0);
  S.anc[1]={B:K};springAnchorOffset(S,1);
  refreshSpringGeom(S);
  window.__K=K;window.__S=S;window.__anc=anc;
  var o=K.mb?{x:K.mb.position.x-cx,y:K.mb.position.y-cy}:null;
  return {rad:R,th0:K.th,dist:cy-ay,len:S.len,cur:S.cur,ks:S.ks,
          ox1:S.anc[1]?S.anc[1].ox:null,oy1:S.anc[1]?S.anc[1].oy:null,
          mbx:K.mb?K.mb.position.x:null,mby:K.mb?K.mb.position.y:null,
          drawX:K.x,drawY:K.y,off:o,
          e0:[S.e0.x,S.e0.y],e1:[S.e1.x,S.e1.y],
          GRAV:GRAV,mode:PHYS_MODE};}"""

READ_HANG = r"""()=>{var K=window.__K,S=window.__S;
  var mb=K.mb;
  var ct=Math.cos(mb.angle),st=Math.sin(mb.angle);
  var ox=S.anc[1]?S.anc[1].ox:0,oy=S.anc[1]?S.anc[1].oy:0;
  var wx=mb.position.x+ox*ct-oy*st, wy=mb.position.y+ox*st+oy*ct;   // 挂点的**世界**位置
  return {th:mb.angle*57.29577951308232, w:mb.angularVelocity,
          mbx:mb.position.x,mby:mb.position.y,cur:S.cur,len:S.len,
          ox:ox,oy:oy,ax:wx,ay:wy,
          dyUp:(mb.position.y-wy),      // >0 ⇒ 挂点在质心**上方**
          dx:Math.abs(wx-mb.position.x)};}"""


def clamp(v, lim):
    return lim if v > lim else (-lim if v < -lim else v)


def asp_of(st):
    rw, rh = st["hw"] or 0, st["hh"] or 0
    return max(0.25, rw / rh) if (rw > 0 and rh > 0) else 1.0


def predict(st, is_circle):
    """按**页面自己的常量**复算 Δω = tq/Iu·dt/60（恒等式，不是标定值）。

    返回 (exp_dw, 诊断字典)；任一必需常量缺失时 exp_dw=None（诊断里写明缺谁）。"""
    d = {"Iu": st["Iu"], "m": st["m"], "arm": st.get("armUsed")}
    if not st["gotTau"]:
        return None, d                                     # ⑤ px=null ⇒ 整段跳过
    if st["mode"] == "high":                               # 高中 R74-D① ⇒ 产品内部置 px=null
        return None, d
    if st.get("lockRot"):                                  # R65 ⇒ 产品内部置 px=null
        return None, d
    if not st["Iu"] or st["Iu"] <= 1e-6:
        return None, d
    fx, fy = st["fx"], st["fy"]
    d["fx_raw"], d["fy_raw"] = fx, fy
    tlim = None
    if st["GRAV"] > 0:                                     # ④ 两条夹子（只在 GRAV>0 时存在）
        gain = st["gain"]
        if gain is None:
            # ★R88⑤ 之前没有 springAccGain，那时的语义就是 gain≡1（R88⑤ 的注释明写
            #   「gain 在 ks ≤ 默认值时恒为 1（逐位兼容 R63/R63b 的全部标定）」）。
            #   缺它**不是**回归 —— 拿它当红会把 R63b_post 这种「本通道的实现轮」误判成坏
            #   （实测 R63b_post 的 Δω 与现产品逐位相同）。大声记一笔，不静默。
            if st["SPR_AX_G"] is None:
                d["missing"] = "SPR_AX_G"
                return None, d
            gain = 1.0
            d["gain_fallback"] = True
        d["limX"] = st["SPR_AX_G"] * st["GRAV"] * st["m"] * asp_of(st) * gain
        d["limY"] = (st["SPR_AY_G"] * st["GRAV"] * st["m"] * gain
                     if st["SPR_AY_G"] is not None else None)
        fx = clamp(fx, d["limX"])
        if d["limY"] is not None:
            fy = clamp(fy, d["limY"])
        else:
            d["missing"] = "SPR_AY_G"
            return None, d
        if not is_circle:                                  # 多边形才有 τ 上限；圆不夹
            if st["SPR_TAU_G"] is None:
                d["missing"] = "SPR_TAU_G"
            else:
                tlim = st["SPR_TAU_G"] * st["GRAV"] * st["m"] * min(st["hw"], st["hh"])
    d["fx_c"], d["fy_c"] = fx, fy
    tq = st["rx"] * fy - st["ry"] * fx                     # ① 2D 叉积 r × F
    d["tq_raw"] = tq
    if tlim is not None:
        tq = clamp(tq, tlim)
        d["tlim"] = tlim
        d["clamped"] = abs(d["tq_raw"]) > tlim
    d["tq"] = tq
    return tq / st["Iu"] * st["dt"] / 60.0, d                # ②③


def close(a, b, rel=1e-6, floor=1e-9):
    return abs(a - b) <= max(floor, rel * max(abs(a), abs(b)))


def div(a, b):
    """安全的比值，只为**信息串**服务：分母为 0 时返回 None。
    ★旧基线（无 τ 通道）上 Δω 恒 0 ⇒ 一排 `x/0` 会把探针打成 Traceback，
      而「缺符号」的正确表现是**大声报红 + 打印实测值**，不是崩掉。"""
    if b == 0 or a != a or b != b:
        return None
    return a / b


def fmt(v, spec="%.6f", none="—"):
    return (spec % v) if v is not None else none


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("=" * 96)
    print("R60b 回归（重建：弹力的力矩通道 τ = r×F，20 条断言）  基线 = %s" % html)
    print("=" * 96)
    with Suite(viewport=(1400, 900), html=html) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(900)
        caps = pg.evaluate(CAPSJS)
        print("\n[能力体检] " + str(caps))
        have_force = bool(caps.get("forceOn"))

        def run(cfg):
            pg.goto(s.url); pg.wait_for_timeout(420)
            return pg.evaluate(TAUJS, cfg)

        # ─────────────────── 组 A：恒等式（GRAV=0，隔离两条夹子） ───────────────────
        print("\n【A】τ→Δω 恒等式（GRAV=0：把 τ 上限与 fx/fy 限幅一起隔离）")
        print("  %-26s %10s %10s %10s   %s" % ("用例", "实测 Δω", "期望 Δω", "比值", "判定"))
        DT = 1.0 / 60.0
        base = dict(shape="poly", hw=70, hh=70, ks=50, dt=DT, grav=0.0,
                    armKind="side", arm=70, fx=0.0, fy=1.0e5)
        A = {}
        for tag, over in (("A1", {}), ("A2", {"armKind": "left_side"}),
                          ("A3", {"armKind": "centroid"}), ("A4", {"armKind": "none"}),
                          ("A5", {"dt": 2 * DT}), ("A7", {"lockRot": True})):
            cfg = dict(base)
            if over.get("armKind") == "left_side":
                cfg["armKind"] = "side"; cfg["arm"] = -70
            elif "armKind" in over:
                cfg["armKind"] = over["armKind"]
            for k, v in over.items():
                if k != "armKind":
                    cfg[k] = v
            st = run(cfg)
            if st.get("err"):
                print("  %-26s 夹具失败 %s" % (tag, st)); A[tag] = None; continue
            exp, d = predict(st, False)
            A[tag] = {"st": st, "exp": exp, "d": d}
            if exp is None and tag in ("A1", "A2", "A5", "A6"):
                # A1/A2/A5 是纯恒等式，不受两条夹子影响 ⇒ GRAV=0 下算不出期望只能是缺符号
                print("  %-26s 期望不可算：缺 %s" % (tag, d.get("missing"))); continue
            ratio = (st["dw"] / exp) if (exp not in (None, 0)) else None
            print("  %-26s %10.6f %10s %10s   %s"
                  % (tag, st["dw"], ("%.6f" % exp) if exp is not None else "—",
                     ("%.4f" % ratio) if ratio is not None else "—",
                     ("吻合" if (exp is not None and close(st["dw"], exp, 1e-6, 1e-12))
                      else ("**不符**" if exp is not None else "（跳过）"))))
        if not have_force:
            s.skip("【A】τ 通道恒等式", "该基线还没有 springForceOn（太旧）⇒ 夹具建不起来")
        else:
            r1 = A.get("A1")
            if r1:
                s.chk("A1 τ→Δω 恒等式：Δω 逐位 == (rx·fy−ry·fx)/Iu·dt/60"
                      "（Iu = 产品真正用的那个数：R143-m 起 = `mb.inertia/mb.mass`，按质量分布）",
                      r1["exp"] is not None and close(r1["st"]["dw"], r1["exp"], 1e-9, 1e-15),
                      "实测 %.9f 期望 %.9f  Iu=%.1f（旧口径会是 %.1f）rx=%.1f fy=%.0f"
                      % (r1["st"]["dw"], r1["exp"] or 0, r1["st"]["Iu"],
                         r1["st"]["IuLegacy"], r1["st"]["rx"], r1["st"]["fy"]))
            r2, r3 = A.get("A2"), A.get("A3")
            if r1 and r2:
                s.chk("A2 镜像锚点 ⇒ Δω **反号且幅值相同**（叉积方向敏感，不是取绝对值）",
                      close(r1["st"]["dw"], -r2["st"]["dw"], 1e-9, 1e-15) and r1["st"]["dw"] != 0,
                      "右缘 %.9f  左缘 %.9f  和 %.3e"
                      % (r1["st"]["dw"], r2["st"]["dw"], r1["st"]["dw"] + r2["st"]["dw"]))
            if r3:
                s.chk("A3 锚点在**质心** ⇒ r=0 ⇒ Δω ≡ 0（旧语义的精确退化，不是「变小」）",
                      r3["st"]["dw"] == 0.0, "Δω=%.3e（r=(%.1f,%.1f)）"
                      % (r3["st"]["dw"], r3["st"]["rx"], r3["st"]["ry"]))
            r4 = A.get("A4")
            if r4:
                s.chk("A4 `px==null` ⇒ 整段 τ 跳过 ⇒ Δω ≡ 0（⑤ 不传作用点 = 力只作用在质心）",
                      r4["st"]["dw"] == 0.0 and not r4["st"]["gotTau"],
                      "Δω=%.3e gotTau=%s" % (r4["st"]["dw"], r4["st"]["gotTau"]))
            r5 = A.get("A5")
            if r1 and r5:
                ratio5 = (r5["st"]["dw"] / r1["st"]["dw"]) if r1["st"]["dw"] else None
                s.chk("A5 量纲 MU-01：dt 翻倍 ⇒ Δω **翻倍**（抓「漏 /60」与 dt² 量纲）",
                      r1["st"]["dw"] != 0
                      and close(r5["st"]["dw"], 2.0 * r1["st"]["dw"], 1e-9, 1e-15),
                      "dt=1/60 → %.9f；dt=1/30 → %.9f（比值 %s，期望 2）"
                      % (r1["st"]["dw"], r5["st"]["dw"],
                         ("%.6f" % ratio5) if ratio5 is not None
                         else "—（基准档 Δω≡0 ⇒ 无 τ 通道）"))
            # A6 惯量口径：**产品真正用的那个数**（R143-m 起 = 引擎按几何积出来的 `inertia/mass`）
            pg.goto(s.url); pg.wait_for_timeout(420)
            sc = pg.evaluate(TAUJS, dict(base, shape="circle", rad=70, arm=None))
            pg.goto(s.url); pg.wait_for_timeout(420)
            sp = pg.evaluate(TAUJS, dict(base, hw=70, hh=70, arm=None))
            okA6 = False; det6 = "夹具失败"
            okA6b = False; det6b = "夹具失败"
            if not sc.get("err") and not sp.get("err") and r1:
                tqc = sc["rx"] * sc["fy"]; tqp = sp["rx"] * sp["fy"]
                dwc = tqc / sc["Iu"] * DT / 60.0
                dwp = tqp / sp["Iu"] * DT / 60.0
                okA6 = (close(sc["dw"], dwc, 1e-9, 1e-15) and close(sp["dw"], dwp, 1e-9, 1e-15)
                        and sc["Iu"] < sp["Iu"])
                det6 = ("圆 Iu=%.1f Δω=%.9f；方块 Iu=%.1f Δω=%.9f；Iu 比 %.4f ⇒ 方块更难转"
                        % (sc["Iu"], sc["dw"], sp["Iu"], sp["dw"], sp["Iu"] / sc["Iu"]))
                # ★R143-m 新增 A6b：Iu 必须落在**各自几何的解析口径**上（独立 oracle，不读 mb.inertia）
                #   圆 ½(rad+BND_INK)² ｜ 方块 ((hw+BND_INK)² + (hh+BND_INK)²)/3（= (w²+h²)/12）
                #   容差 3%：24 边形对圆的面积近似本身低 1.14%，其余留给墨厚取值方式。
                #   ★判别力：改前那套"包围盒"口径在这两档上各差 **6.2% / 6.3%** ⇒ 超容差，会红。
                bink = sc.get("BND_INK")
                if bink is None:
                    bink = sp.get("BND_INK")
                if bink is not None:
                    or_c = (70.0 + bink) ** 2 / 2.0
                    or_p = ((70.0 + bink) ** 2 + (70.0 + bink) ** 2) / 3.0
                    dc = abs(sc["Iu"] - or_c) / or_c
                    dp = abs(sp["Iu"] - or_p) / or_p
                    okA6b = dc < 0.03 and dp < 0.03
                    det6b = ("BND_INK=%.3f ｜ 圆 Iu=%.1f vs 解析 ½(rad+BND_INK)²=%.1f（差 %.2f%%）｜ "
                             "方块 Iu=%.1f vs 解析 ((hw+BND_INK)²+(hh+BND_INK)²)/3=%.1f（差 %.2f%%）"
                             " ｜ 旧口径会差 圆 %.2f%% / 方块 %.2f%%"
                             % (bink, sc["Iu"], or_c, 100 * dc, sp["Iu"], or_p, 100 * dp,
                                100 * abs(sc["IuLegacy"] - or_c) / or_c,
                                100 * abs(sp["IuLegacy"] - or_p) / or_p))
                else:
                    det6b = "页面里没有 BND_INK ⇒ 算不出解析口径"
            s.chk("A6 惯量口径：Δω 逐位 == tq/Iu·dt/60（Iu 取**产品真正用的那个数**）；"
                  "圆与方块的 Iu 不同（按各自几何取，不是常数）", okA6, det6)
            s.chk("A6b ★Iu == 各自几何的**解析口径**（圆 ½(rad+BND_INK)² / 方块 (w²+h²)/12，"
                  "R143-m「按质量分布」的独立证据；旧口径在这两档上各差 6.2%/6.3%）", okA6b, det6b)
            r7, r8, r9 = A.get("A7"), A.get("A8"), A.get("A9")
            if r7:
                s.chk("A7 R65 方向锁宿主（`_lockRot`）⇒ τ ≡ 0（朝向只随整体旋转走，弹力不许拧它）",
                      r7["st"]["dw"] == 0.0 and r7["st"]["lockRot"],
                      "Δω=%.3e lockRot=%s" % (r7["st"]["dw"], r7["st"]["lockRot"]))

        # ─────────────────── 组 B：R63b 的力矩上限（GRAV>0） ───────────────────
        print("\n【B】力矩上限 SPR_TAU_G（GRAV>0；细长板 400×40，力 = 右缘中点的巨大竖直拉力）")
        B = {}
        bbase = dict(shape="poly", hw=200, hh=20, ks=50, dt=DT, grav=2600.0,
                     armKind="side", arm=200, fx=0.0, fy=1.0e7)
        for tag, over in (("B0", {}), ("B4a", {"hh": 40}), ("B4b", {"hw": 20, "hh": 200}),
                          ("B5", {"fy": -1.0e7}), ("B6", {"ks": 5000})):
            st = run(dict(bbase, **over))
            exp, d = predict(st, False)
            B[tag] = {"st": st, "exp": exp, "d": d}
            print("  %-5s hw×hh=%-10s Δω=%12.9f  期望=%s  tq_raw=%.3e tlim=%s 夹住=%s"
                  % (tag, "%g×%g" % (st.get("hw", 0), st.get("hh", 0)), st["dw"],
                     ("%.9f" % exp) if exp is not None else "（缺 %s）" % d.get("missing"),
                     d.get("tq_raw", float("nan")),
                     ("%.4e" % d["tlim"]) if "tlim" in d else "—", d.get("clamped")))
        b0 = B["B0"]
        if b0["st"].get("err"):
            s.skip("【B】力矩上限", "夹具失败：%s" % b0["st"])
        else:
            raw_unclamped = (b0["d"].get("tq_raw", 0.0) / b0["st"]["Iu"] * DT / 60.0)
            sep = div(abs(raw_unclamped), abs(b0["exp"])) if b0["exp"] else None
            s.chk("B0 夹具自证：未夹预测/夹后 ≥ 3× ⇒ 确实落在夹子区间（否则 B1 会在噪声上判）",
                  sep is not None and sep >= 3.0,
                  "tq_raw=%.4e tlim=%s ⇒ 夹后 %.9f（=%.6f）、不夹会是 %.9f ⇒ 分离度 %s×"
                  % (b0["d"].get("tq_raw", 0),
                     ("%.4e" % b0["d"]["tlim"]) if "tlim" in b0["d"] else "—",
                     b0["st"]["dw"], b0["exp"] if b0["exp"] is not None else float("nan"),
                     raw_unclamped, fmt(sep, "%.1f")))
            # ★B1 是负对照的牙齿：不依赖 SPR_TAU_G 存在
            s.chk("B1 **夹住了**：多边形 Δω 绝对值 < 未夹预测的 1/10（R63b 之前这条必红）",
                  abs(b0["st"]["dw"]) < 0.1 * abs(raw_unclamped) and abs(raw_unclamped) > 0,
                  "实测 |Δω|=%.6f vs 未夹 %.6f（比 %s）"
                  % (abs(b0["st"]["dw"]), abs(raw_unclamped),
                     fmt(div(abs(b0["st"]["dw"]), abs(raw_unclamped)), "%.3e")))
            if b0["exp"] is None:
                s.skip("B2 逐位 == tlim/Iu·dt/60",
                       "该基线还没有 SPR_TAU_G（R63b 才引入）⇒ 期望值不可算（B1 已把这条红的责任接住）")
            else:
                s.chk("B2 逐位 == tlim/Iu·dt/60（tlim = SPR_TAU_G·GRAV·m·min(hw,hh)）",
                      close(b0["st"]["dw"], b0["exp"], 1e-9, 1e-15),
                      "实测 %.9f 期望 %.9f（SPR_TAU_G=%.3f m=%.3f min(hw,hh)=%.1f Iu=%.1f）"
                      % (b0["st"]["dw"], b0["exp"], b0["st"]["SPR_TAU_G"], b0["st"]["m"],
                         min(b0["st"]["hw"], b0["st"]["hh"]), b0["st"]["Iu"]))
            # B3 圆不夹
            pg.goto(s.url); pg.wait_for_timeout(420)
            circ = pg.evaluate(TAUJS, dict(bbase, shape="circle", rad=70, arm=None))
            if circ.get("err"):
                s.skip("B3 圆不夹", "夹具失败：%s" % circ)
            else:
                ec, dc = predict(circ, True)
                s.chk("B3 **圆不夹**：同 tq_raw 下圆的 Δω 逐位 == 未夹预测（R60b 的原样保留）",
                      ec is not None and close(circ["dw"], ec, 1e-9, 1e-15)
                      and abs(circ["dw"]) > 10 * abs(b0["st"]["dw"]),
                      "圆 Δω=%.6f（期望 %s） vs 方块 %.6f ⇒ 比 %s×"
                      % (circ["dw"], fmt(ec, "%.6f"), b0["st"]["dw"],
                         fmt(div(abs(circ["dw"]), abs(b0["st"]["dw"])), "%.1f")))
            # B4 口径是 min(hw,hh)：200×40 时 min=40 ⇒ 与 max=200 差 5 倍，直接判别
            b4a, b4b = B["B4a"], B["B4b"]
            exp_max = None; det4 = "夹具失败（b4a 建不起来）"
            if b4a["exp"] is not None and b4a["st"].get("SPR_TAU_G") is not None:
                s4 = b4a["st"]; d4 = b4a["d"]
                tq_max = d4["tq_raw"]                       # tq_raw 与 tlim 都取 max 口径时的值
                exp_max = min(tq_max, s4["SPR_TAU_G"] * s4["GRAV"] * s4["m"]
                              * max(s4["hw"], s4["hh"])) / s4["Iu"] * DT / 60.0
                det4 = ("200×40：实测 Δω=%.9f；min 口径期望 %.9f（→ %s×）；"
                        "max 口径会是 %.9f（差 %s×）"
                        % (s4["dw"], b4a["exp"], fmt(div(s4["dw"], b4a["exp"]), "%.4f"),
                           exp_max, fmt(div(exp_max, b4a["exp"]), "%.2f")))
            elif b4a["exp"] is None:
                det4 = ("200×40：实测 Δω=%.9f；min 口径期望不可算（缺 %s）"
                        % (b4a["st"]["dw"], b4a["d"].get("missing")))
            s.chk("B4 上限用 **min(hw,hh)** 作力臂口径（200×40 时 min 与 max 相差 5 倍，够判别）",
                  b4a["exp"] is not None and close(b4a["st"]["dw"], b4a["exp"], 1e-9, 1e-3)
                  and (exp_max is None or b4a["st"]["dw"] < 0.6 * exp_max),
                  det4)
            s.chk("B4b min 口径**对称**：20×200 与 200×20 同 tlim、同 Iu ⇒ Δω 逐位相同",
                  b4b["exp"] is not None and b0["st"]["dw"] != 0
                  and close(b4b["st"]["dw"], b0["st"]["dw"], 1e-9, 1e-12),
                  "200×20 %.9f vs 20×200 %.9f（min 都是 20）"
                  % (b0["st"]["dw"], b4b["st"]["dw"]))
            b5 = B["B5"]
            s.chk("B5 叉积方向敏感：拉力反号 ⇒ Δω 反号且幅值相同（夹子不许把符号吃掉）",
                  b0["st"]["dw"] != 0 and close(b5["st"]["dw"], -b0["st"]["dw"], 1e-9, 1e-12),
                  "拉 +y %.9f / −y %.9f" % (b0["st"]["dw"], b5["st"]["dw"]))
            b6 = B["B6"]
            # ★判据只留「tlim 与 ks 无关」这一条（那是 R60b/R63b 的契约）。
            #   「gain(5000)==8」是 R88⑤ 的契约，已由 `_verify_r63.py` A5 守着 ⇒ 不在这里造第二套。
            #   ⚠ 且这条**不需要**知道 gain：fx/fy 的限幅若随 ks 缩放，tq_raw 会一起变，而
            #     tlim 不缩放 ⇒ 夹后 Δω 恒定；反过来 tlim 若也乘 gain，Δω 立刻 ×8 ⇒ 红。
            s.chk("B6 tlim **不含** springAccGain：ks=5000（a 上限被放大）时 Δω 逐位不变",
                  b6["exp"] is not None and b0["st"]["dw"] != 0
                  and close(b6["st"]["dw"], b0["st"]["dw"], 1e-9, 1e-12),
                  "ks=5000 时 Δω %.9f vs ks=%s（出厂）%.9f —— tq_raw %.3e vs %.3e（力随 ks 变大，"
                  "夹后角速度却必须一样）"
                  % (b6["st"]["dw"], b0["st"]["ks"], b0["st"]["dw"],
                     b6["d"].get("tq_raw", 0), b0["d"].get("tq_raw", 0)))

        # ─────────────────── 组 C：真悬挂（涌现式） ───────────────────
        print("\n【C】真悬挂：弹簧勾在圆环上，球必须绕挂点**转正**（旧基线恒 0°）")
        pg.goto(s.url); pg.wait_for_timeout(420)
        stc = pg.evaluate(HANGJS, {"rad": 70, "dist": 210, "grav": 2600.0})
        if stc.get("err"):
            s.skip("【C】真悬挂", "夹具失败：%s" % stc)
        else:
            print("  SETUP：rad=%.0f 锚距=%.0f 自然长=%.1f 初始长=%.1f ks=%.1f 偏移=(%.1f,%.1f)"
                  % (stc["rad"], stc["dist"], stc["len"], stc["cur"], stc["ks"],
                     stc["ox1"] or 0, stc["oy1"] or 0))
            pg.wait_for_timeout(2500)
            rl = pg.evaluate(READ_HANG)
            dth = rl["th"] - stc["th0"]
            print("  2.5s 后：θ=%.2f°（Δθ=%.2f°） ω=%.4f  挂点世界偏移 dx=%.2f dyUp=%.2f"
                  % (rl["th"], dth, rl["w"], rl["dx"], rl["dyUp"]))
            s.chk("C0 夹具自证：挂点确实落在**环线**上（|偏移| ≈ rad，不是挂在质心上）",
                  abs(abs(stc["ox1"] or 0) - stc["rad"]) < 2.0
                  and abs(stc["oy1"] or 0) < 2.0,
                  "偏移=(%.2f,%.2f) rad=%.0f" % (stc["ox1"] or 0, stc["oy1"] or 0, stc["rad"]))
            s.chk("C1 球**真的绕挂点转了**（|Δθ| > 30°；旧基线这条通道不存在 ⇒ 恒 0°）",
                  abs(dth) > 30.0, "Δθ=%.2f°" % dth)
            s.chk("C2 挂点转到**上方**（世界纵向偏移 dyUp > 0 ⇒ 不再是「左耳挂着」的姿态）",
                  rl["dyUp"] > 0.3 * stc["rad"],
                  "dyUp=%.2fpx（阈值 %.2f = 0.3·rad）；横向偏移 dx=%.2fpx"
                  % (rl["dyUp"], 0.3 * stc["rad"], rl["dx"]))

        s.chk("Z1 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        print("\n本次 SKIP：%s" % s.skip_report())
    print("R60B_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
