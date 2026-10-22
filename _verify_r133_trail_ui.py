# -*- coding: utf-8 -*-
"""R133 运动轨迹的 **UI 层**验收（只读产品，不写任何产品文件）。

★★尺子订正记录（2026-10-07，R133b 规格变更后）：
  用户原话：「我不是要在设置里面加那个总按钮，就是**每个符号物体单独一个**，只控制那个物体，
  而且**一级菜单只有那个开启的按钮和一个外观按钮**，次级菜单才是调节其他的，那个开启按钮我要
  的是那种**左右胶囊切换**的那种按钮，要注意排版」+「在设置界面最下面增加一个更新记录标题，
  下面有一个历史记录按钮，点击进入次级菜单」。
  ⇒ 相对 R133 那一版，**规格变了三处**，尺子必须跟着变（不是放宽阈值）：
     ① 设置面板里的**全局总开关整行已删除** ⇒ 旧 U1「#trailbtn 三态」整条作废；
     ② 一级区块只剩**胶囊 + 外观**两件 ⇒ 旧 U7 的按钮列表 `['','关闭','','实线','虚线','不消失']`
        与 `hasColor/hasRange/hasNum` 三条全部作废，改判「恰为胶囊 + 外观、且无任何输入控件」；
     ③ 次级菜单里的改动**只写该物体**（`ent.trailCfg`），全局 `TRAIL_CFG` 必须一动不动
        ⇒ 新增 U4~U8 五条「写物体、不写全局」的绝对量判据 + U8 的「另一个物体读到的仍是默认」。
  另：`TRAIL_CFG.on` 已退化为「从没动过的物体」的**回落默认值**（= 关），所以「默认关闭」这条
  在数据层的判据不变（见 `_verify_r133_trail.py` A），UI 层改成判**胶囊的初始态**。

为什么单独一个探针：`_verify_r133_trail.py` 量的是「数据 + 画布像素」，量不到**按钮本身**。
本探针一律用**真实点击**（Playwright `click`），并且额外钉一条回归判据：
  ★ 点完**所有**新按钮后，`PHYS_MODE` **必须不变**。
    原因：`#smenu` 的 click 委托把**任何** `.sbtn` 当成物理模式按钮读 `data-mode`，
    命中无 data-mode 的按钮就把 null 写进 `PHYS_MODE`（产品里有这样一条历史警告）。
    历史记录框 `#histbox` 挂在 `<body>` 下、**不是** `#smenu` 后代，事件到不了那个委托
    ⇒ 本判据应当绿；留着它**正是为了钉住**这个前提。
    ★R133f 起轨迹外观**不再是弹层**（原来的 `#tbox/#tmask` 已整块删除）⇒ 这一条的适用面
    只剩 `#histbox` —— 而且外观块现在就在 `#panel` 里面，**更**不可能碰到 `#smenu` 的委托。

判据：
  U1  一级区块**只有两件**控件：胶囊 `.tsw` + 「外观 ›」按钮；行内**没有任何**输入控件，
      且**行内不再有 `.tpane`**（R133g：外观整体搬进次级页，一级参数页不再被撑长）
  U2  胶囊初始为「关」（新物体未设过 ⇒ 回落到 `TRAIL_CFG.on`）；点一下 ⇒ trailOn=1、enabled
  U3  ★★R133g 点「外观 ›」⇒ **整块参数面板切进「运动轨迹」次级页**：`#ptrail` 消失、
      `#tpane.on` 落在 `#pbox` 矩形内、标题 `xx · 运动轨迹`、有 `‹ 返回参数`、
      六件控件齐全、作用对象 == 面板里这个物体（`TRAIL_TGT`）、底部「配对摩擦」主动让位
  U4  线型：虚线/实线互斥 ⇒ 写进**该物体** `trailCfg.dash`，全局 `TRAIL_CFG.dash` 不变
  U5  颜色 ⇒ 写进**该物体** `trailCfg.color`，全局 `TRAIL_CFG.color` 不变
  U6  多久消失（数字框不受滑块量程限制，输 3.5）⇒ 写进**该物体**，全局不变
  U7  是否消失 ⇒ 写进**该物体** `trailCfg.fade`（翻转）
  U8  ★逐物体隔离：换到另一个物体打开外观 ⇒ 它读到的生效值仍是**全局默认**（没被上面污染）
  U9  ★R133g 点「‹ 返回参数」⇒ **退回参数页**：`#ptrail` 回来、`#tpane` **从文档里消失**
      （是拆掉不是只藏）、`trailPaneOpen=False`、`TRAIL_TGT` 复位
  U10 ★胶囊「关」⇒ **只清这个物体**的点（另一个物体的点一个不少）；再开 ⇒ 旧点**不复活**
  U11 设置面板：**没有**全局轨迹开关；底部有「更新记录」分区 + 「历史记录」按钮 ⇒ 历史记录次级菜单
      能开、能关；★★R133g 用户「更新记录里面的更新你不要自己去加，只有我说明了你再加，
      所以现在删掉其他的，只保留那个最初的那一条」⇒ 曾判**恰 1 条且 `v=='R133b'`**；
      ★★R140 用户**点名**新增一条（「在更新记录里面增加一条这次推送的更新：合并了高中和大学模式 /
      重构优化了 bug 反馈通道」）⇒ **规格变更为恰 2 条、`vers==['R140','R133b']`**（新的在最前）、
      历史条目数与之一致；正文里仍**不得**出现「修复」这种缺陷流水口吻（`BUGFIX_LIST` 才是缺陷表）
  U12 ★点完上述所有按钮后 PHYS_MODE 与初始值相同（没被写坏）
  U13 ★★R133d **符号物体**（贴体字母）的开关作用于**本体**：面板挂在字母上时，胶囊写的是宿主体
      （字母自己**不落** `trailOn`）⇒ 本体真的出点；关掉同样清的是本体。**字母点数通道应恒为 -1**。
  U14 ★★R133d **冻结体**（右键固定过的 / Matter 静态体，如传送带）**整行不出** —— 给了开关也永远
      0 点（死开关）；★**取消固定后这一行要自己回来**（不是少给功能，与「固定物体不显示轨迹」一致）。
  U15 ★★R133d **会动的器件**（弹簧）这一行**必须出、且开关真能出点** —— 它的 `mb` 是位置驱动的
      静态壳（`_kinShell`），Matter 的 `isStatic` 不等于「这个实体不会动」；收窄前它被误判冻结、
      整行消失（`_verify_r66.py` 6c 判红）。★同一条里同时钉住「外壳确实是静态的」这个前提。
  U16 ★★R133e/R133g **字符组合体**：① 轨迹只追**体中心**（末点与 `B.x/B.y` 偏差 0、贴体字母的
      `trail` 通道恒 `-2`）；② **两条解散入口口径不同**（R133g 按「谁主动」劈开）：
      · 双击拆分 `splitOne`（**用户主动**）⇒ 体与拆出字符都 `trailOn=0` / `trail=null` /
        `trailEnabled=false`，且再位移**点数仍 0**（不复活）—— R133e 的明确要求；
      · 撞碎 `shatter(B,'split')`（**物理事件**，用户没关过）⇒ 碎出的字符**继承宿主**
        （`trailOn` 同值、`trailCfg` **浅拷贝**、`trail` 清空重采、`trailEnabled=true`）
        —— 用户：「这个字符为什么用力撞到墙壁后，轨迹会自动关闭？」
      ★★16-B/16-C 都是**阳性对照**（先把待拆字母写成「曾被开过轨迹」）：否则「拆完没有字母
      带轨迹」可能只因字母本来就没设过 ⇒ 空集陷阱、尺子失效。
  U17 ★★R133f **撞碎后轨迹仍继续淡出**（用户：「这个字符为什么用力撞到墙壁后，轨迹会自动
      关闭？」）—— 判「撞后**每一帧**仍在画轨迹」「点数**一个不少地留在实体自己身上**
      （`ent.trail` 长度不变，**不许搬走/置 null**）」「实体被登记进 `retiredTrails`」
      「+2.5s（> 寿命）后 `retiredTrails` 自己清空」。
  U18 ★★R133g **轨迹是一条连续长线**（用户：「还是一段一段的，还有很多个点在轨迹中，你就不能
      就搞成那种中线条轨迹吗」）—— 四层量尺，前三条量**绘制原语**、第四条量**画布像素**：
        ① 一帧 stroke 次数 ≤ `TRAIL_SEG_MAX`（24）；旧实现按 96 档断 path ⇒ 78 次 ⇒ 红；
        ② 每段 lineTo 次数 ≥ 8（段内有长度的**折线**）；旧实现每段 1~2 点 ⇒ 红；
        ③ 一帧里 stroke 时 `lineCap` 恒为 `butt`（round 会在每个接缝叠出半圆帽 = **圆点**）；
        ④ 轨迹中心带 alpha 一维剖面的**正向最大跳变 ≤ 6/255** —— 这是用户**眼睛看到**的那一条：
           旧实现剖面是锯齿（`100,82,118,121,98,137,…`，d1max=37），新实现是单调平滑斜坡
           （`42,46,49,…184`，d1max=1）。见 `_diag_r133g_rulers.py` 双版本实录。
      ★另有「渐变接缝 alpha 相等」一条（`CanvasGradient.addColorStop` 的 stop(1) == 下一段 stop(0)，
      容差 0.02）—— 旧实现**一个渐变都没有**（0 段）⇒ 天然判红。
  U20 ★★R133g **次级页首次进入 / 返回后再进入，都要显示该物体自己的设置**（沿用 R133f 抓出的
      真缺陷口径，只是入口从「就地展开」变成「整面板切页」）—— 判「`#tfade` 文案非空且与生效
      fade 一致」「数字框/滑块/颜色/线型选中态 与生效值一致」「返回再进仍一致」
      「页内除行标签外无整句说明文案（L051）」。判别力：夹具四件**全部**偏离创建默认值。
  U19 ★★R133f **面板把手电脑版也显示**（用户：「手机电脑版都一样，都有那个」）—— 判「电脑版
      （非 `touch-ui`）下可见、44×44、**精确对齐第 1 行第 4 格**、★R136 起**初始收起**
      （`folded` + 面板移出视口 + 不 `.open`）」「点一下面板回位、`.open` 出现」
      「再点一下面板移出视口、`.open` 消失」。

★★尺子**重造**记录（2026-10-07，R133g —— 用户当日 6 条反馈里的 5 条都动了规格）：
  用户原话：「我的那个次级菜单不是说展开，而是**整个这个参数面板进入次级菜单**，不然太冗长了，
  还有你这个排版也没排好，很多都超出这个窗口了，还有把下面的说明性文字给删掉」+
  「这个字符为什么用力撞到墙壁后，轨迹会自动关闭？并且还是一段一段的，还有很多个点在轨迹中，
  你就不能就搞成那种中线条轨迹吗」+「更新记录里面的更新你不要自己去加，只有我说明了你再加，
  所以现在删掉其他的，只保留那个最初的那一条」。
  ⇒ 规格变了五处，尺子**逐条重造**（不是放宽阈值）：
    ① `#ptrail` 行内那块**就地展开**的 `.tpane` **整块删除** ⇒ U1 增判「行内无 `.tpane`」；
    ② 「外观」语义从「就地展开」变成「**整面板切进次级页**」（文案 `外观 ›`，带 `‹ 返回参数`）
       ⇒ U3 从「判 `.tpane` 在面板框内」改成「判 `#ptrail` 消失 + `#tpane.on` + `‹ 返回参数`
       + 标题 `xx · 运动轨迹` + 底部说明文字让位」；U9 由「再点一次收起」改成「点 `‹ 返回参数`」；
    ③ 更新记录**只剩用户点名的 1 条** ⇒ U11 由「条目 `>= 2`」改成「**恰 1 条且 v=='R133b'**」；
    ④ 撞碎**不再回默认、改成继承宿主**（R133e 那条只适用于用户主动双击拆分）⇒ U16-C 翻转；
    ⑤ 轨迹绘制从「96 档 + round 帽」改成「按点数分段 + 段内线性渐变 + butt 帽」
       ⇒ U18 的旧量尺（劫持 `strokeStyle` 收 rgba 字串）**整条作废**（现在 `strokeStyle` 是
       `CanvasGradient` 对象，字串化后是 `[object CanvasGradient]`，量到的一律是假值）：
       重造为「绘制原语 + 画布像素剖面」四层尺（见上），阈值由 `_diag_r133g_rulers.py`
       的**双版本实录**钉死（新 d1max=1 / 旧 d1max=37）。
  ★★这次的判别力是**实测过的**，不是推理：`_diag_r133g_rulers.py` 把新（`index.html`）与旧
  （`backups/index_20261007_R133g_pre.html` = R133f）在同一套夹具下并排量了一遍，
  七组读数逐条对照（U1/U3/U9/U11/U16/U18 六条都能明确分开新旧），见 `_diag_r133g_rulers.out.txt`。

★★尺子**新增**记录（2026-10-07，R133f 收尾 —— 这次不是量尺的锅，是**产品真缺陷漏网**）：
  U1~U19 全绿之后，截图自测（`_shot_r133f_04_pane_zoom.png`）**肉眼**看到「是否消失」按钮是个
  **空盒子** ⇒ `_diag_r133f_fadebtn.py` 实测 `#tfade.textContent === ''`，根因是
  `renderTrailPanel` 先建**游离** pane、`syncTrailPane` 却从**文档**按 id 找 ⇒ 扑空 early-return。
  ★★为什么 19 条尺子全绿却漏了：**U4~U7 都是「点一个控件 → 立刻读」**，那一刻 pane 已在 DOM
  里、`trailCfgWrite` 又会就地同步一次 ⇒ **「初次渲染」这条路径根本没被激励过**。
  ⇒ 教训：**「控件能被写对」与「控件初次渲染就对」是两条路径，要各有一条判据**；
  同类漏网要点：面板是「每次重画都重建 DOM」的（`renderParamPanel`），凡依赖
  `getElementById` 做**跨节点同步**的地方，都要先问「此刻它在文档里吗」。

★★尺子订正记录（2026-10-07，R133f 撞碎/丝滑/把手三条首轮全红 —— **三条都是量尺的锅**）：
  · U18/U17 红：夹具用「每 145ms 瞬移 18px」只产出 ~14 个点，而 `trailPush` 是「每帧最多
    1 个点、与上一点两轴位移都 <2px 就丢」⇒ 点数由**夹具写法**决定。14 个点跨 0.83 量程
    ⇒ 相邻跳变天然 ~0.06，**任何实现**都过不了 0.03 ⇒ 判据退化成「量夹具点数」。
    改法 = 夹具改成 **rAF 每帧挪 3px**（≈60 点/秒，与真实使用一致，实测 ~114 点）。
  · U19 红：量到 `isTouchUI=False` 为 **False** ⇒ 页面根本不在电脑版。真因 `isTouchDevice()`
    = `('ontouchstart' in window)||…`，而 **Chromium 桌面版恒有 `ontouchstart`** ⇒ 无头
    Chromium 里 `UI_MODE='auto'` 会被判成触屏（于是「点一下」变成展开而不是折叠）。
    改法 = 夹具显式 `setUIMode('desktop')`
    **再 `applyUIModeClasses()`**（★后者 `setUIMode` 自己不调，少了它 `.open`/对齐都不生效）。
  ★两次都不是放宽阈值，而是**把夹具换成能真正激励产品的写法**（L044/L064）。
  ★★2026-10-08 R136 再订正一次：那时「电脑版初始 = 展开」本身是**规格**；用户拍板
    「电脑版也默认收起」后规格反转 ⇒ 本条把三个相位整体后移一位（见 U19 现场注释）。

★★尺子订正记录（2026-10-07，R133d）：
  用户原话：「为什么我打开了轨迹开关，但是那个的运动还是没有轨迹呢？」
  根因（`_diag_r133d_trailtgt.py` / `_diag_r133d2_deadsw.py` / `_diag_r133d5_symobj.py` 三层实测）：
    · 右键**符号物体**（公式示例 / 带字母的物体）命中的是**字母**（`openMenu(x,y,B,g)` ⇒
      `menuLetter=g`）⇒ `trailTarget()` 返回字母 ⇒ 旧版把 `trailOn` 写在**字母**上；
    · 而 `stepTrails` 对贴体字母显式 `if(d.inBody||d.body)continue;`（理由：体已代表它，
      两边都记会画出两条重叠的线）⇒ **字母永不被采样、宿主又还是关的**
      ⇒ **开关是开的、一个点都出不来**（实测：旧版 `gOn='1' / bOn=undefined / 点数 0`；
      新版 `gOn=undefined / bOn='1' / 点数 29`）。
    · 第二类死开关：**固定体 / 静态体**在 `trailFrozen` 下**连点都不采**
      ⇒ `trailOn=1`、`enabled=True`、点数恒 0（实测：传送带 / 地面器件两条全中）
      ⇒ 整行不出（而不是给一个「开了什么也不发生」的假开关）。
      ★★但「静态体」这条口径**过宽、且给的理由不成立**（R133d 收窄，_diag_r133d10~13 追出）：
        · 原文说「引擎常驻的地面/墙/顶墙也是 isStatic，一并被挡住」——**查证不成立**：
          ground/wl/wr/wt 只 `Composite.add(E.world,…)`，**从来不进 `bodies[]`**
          （ensureMatter 尾部），永远走不到 `trailFrozen`；用户画的「地面/墙面」另有 `makeGround`
          器件、走 `fixed`（= U14 那条路）。
        · 而这条**真的误伤弹簧**：弹簧的 `B.mb` 是 `springMirror` 造的**位置驱动**静态薄板
          （每帧 setPosition/setAngle 跟着 e0→e1 走）⇒ 明明会动的弹簧被判冻结 ⇒ 整行消失
          （`_verify_r66.py` 6c 当场红：`附加=[]`）。
        ⇒ 产品改成 `mb.isStatic && !mb._kinShell`（标记写在 springMirror 创建处），
          并把这条行为立成 **U15**（会动的器件有行 + 开关真出点），配变异体 F 验判别力。
  另：`mkBoundary` 造的体**是动态的**（实测 `frozen:False`、开 `trailOn=1` 跑 1.2s 采到 35 点）——
  旧记忆里那条「boundary 是静态的 ⇒ 永远不出轨迹」是**错的**（真因只是 `shapeOutline` 少传第五参）。

★★三条夹具坑（R133d 新踩，都实测过）：
  ① **落点必须贴近地面**：`spawnWhole(ps, x, groundY-150)` 落地后稳定（`nGlyph:2 / gBodyIsB:True`）；
     而从 `y=180`（自由落体 ~500px）砸下来会「撞墙分裂」⇒ `nGlyph:0 / inBodies:-1`、
     句柄成**陈旧引用**（这是上面老坑①的另一面：不是只有「0.8s 自解体」，**高落点也会**）。
  ② **必须先开开关、再让它动**：`trailPush` 的门控 `if(!trailEnabled(ent))return;` 决定
     「**开关打开之前**走过的位移一个点都不记」（实测：落地后才开关 ⇒ 点数 **1**；
     开完再抬到 `groundY-200` 落一次 ⇒ **29** 点）。所以夹具里那次出生下落**不能**当出点证据。
  ③ **要移动 W 体必须写 Matter，不能裸写 `B.x/B.y`**：`mkBoundary` 造的 W 体有真实刚体，
     位置真源是 `B.mb.position`（产品每帧反向同步回 `B.x/B.y`）⇒ 裸写 `A.y-=200` 被下一帧覆盖
     = **物体根本没动**（U15 首轮假红：`pts` 停在 1、弹簧中点只挪 8px；改用
     `Matter.Body.setPosition` 立刻 22 点）。★与「`spawnWhole` 的公式体**没有**刚体 ⇒ 裸写 `.y` 有效」
     正好相反 —— 同一句写法在两种体上语义不同。
"""
import os
# ★R133g：`import re` 已删 —— 旧 U18 用它解析 `rgba(...)` 字串，R133g 的量尺改成
#   「绘制原语 + 像素剖面」后正则一处都不用了（留着是死代码）。
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
# ★R133g：允许用环境变量把探针指向**别的构建**（默认仍是本目录的产品，`_reg_all.sh` 行为不变）。
#   用途 = **自证判别力**（L044）：把重造后的 7 条尺子对着 `backups/index_20261007_R133g_pre.html`
#   （= R133f 旧规格）跑一遍 —— **该红的必须红**，否则说明尺子被放宽了。
#   例：TRAIL_UI_TARGET=backups/index_20261007_R133g_pre.html python _verify_r133_trail_ui.py
_TGT = os.environ.get("TRAIL_UI_TARGET")
URL = "file:///" + (os.path.abspath(_TGT) if _TGT
                    else os.path.join(HERE, "index.html")).replace("\\", "/")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    ok = {}

    def click(sel, desc):
        """真实鼠标点击；**失败要变成判红、不能把整支脚本崩掉**（纪律：探针绝不许抛异常）。
        Playwright 点击前会等元素 bounding box 连续两帧不变 ⇒ 天然免疫 `clampParamPanel()`
        那种「面板渲染后还在挪」的位移（r61 D10 踩过：面板整体上移 72~83px，动作落在旧坐标上）。"""
        try:
            pg.locator(sel).click(timeout=8000)
            return None
        except Exception as _e:
            return "%s 点不到(%s): %s" % (desc, sel, str(_e)[:120])

    MODE0 = pg.evaluate("()=>PHYS_MODE")

    # ---- 夹具：两个 `mkBoundary` 造的活实体（一直在 `bodies` 里；没有 mb ⇒ 不算 frozen ⇒ 会采样）----
    #   ★不用 `spawnWhole` 的返回值：那个「整块」~0.8s 后自行解体（`bodies=[]`/`freeL=['m','g']`），
    #     句柄变陈旧引用、点数定格（`_tmp_whole_handle.py` 逐帧取证）⇒ 断言会骑在错对象上。
    pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      var o1=shapeOutline('rect',380,180,140,140);
      var o2=shapeOutline('rect',760,180,520,140);
      var A=mkBoundary(o1.pts,{shape:o1.shape});
      var B=mkBoundary(o2.pts,{shape:o2.shape});
      window.__A=A; window.__B=B;
      /* ★这里**不预设** trailOn：U2 要判的正是「新物体的胶囊初始为关」。
         A 的 trailOn 由 U2 的真实点击写进去；B 的由 U8 那段补上（都在 U10 之前，够时间出点）。 */
      openParams(A);
      return {inBodiesA:bodies.indexOf(A),inBodiesB:bodies.indexOf(B)};}""")
    pg.wait_for_timeout(1400)                     # 先让两物体各留下至少一个采样点

    # ---- U1 一级区块只有两件控件（R133g：外观已整块搬去次级页，行内不再有 `.tpane`）----
    #   ★★R133g 规格变更（用户：「我的那个次级菜单不是说展开，而是**整个这个参数面板进入次级
    #     菜单**，不然太冗长了」）⇒ 量尺跟着变（不是放宽阈值）：
    #       ① 一级行（`.prhead`）里**恰 2 件**控件：胶囊 `.tsw` + 「外观」按钮；
    #       ② 文案 `外观 ›`（`›` = 进入下一层；旧版 `外观 ▾` = 就地展开，两种语言别混用）；
    #       ③ 一级行里不许有任何输入控件（颜色 / 滑块 / 数字框都在次级页）；
    #       ④ ★**行内不许再有 `.tpane`** —— 这一条正是用户要的「不然太冗长了」：
    #          外观整体搬进次级页后，一级参数页不再被那块控件撑长。
    #   判别力（实测 `_diag_r133g_rulers.py` R1）：旧版 `hasPane=True` + 文案 `外观 ▾` ⇒ 判红。
    u1a = pg.evaluate("""()=>{var w=document.getElementById('ptrail');
      if(!w)return {found:false};
      var top=w.querySelector('.prhead');
      var bs=top?top.querySelectorAll('button'):[];
      var pane=w.querySelector('.tpane');
      return {found:true,
              nbtn:bs.length,
              txt:[].map.call(bs,function(x){return x.textContent;}),
              nsw:w.querySelectorAll('.tsw').length,
              nkn:w.querySelectorAll('.tsw .kn').length,
              nap:w.querySelectorAll('[data-trailappear]').length,
              ninputTop:top?top.querySelectorAll('input').length:-1,
              ninputRow:w.querySelectorAll('input').length,
              hasPane:!!pane,
              paneOn:pane?pane.classList.contains('on'):null,
              label:(w.querySelector('.plab')||{}).textContent};}""")
    ok["U1"] = (u1a["found"] and u1a["nbtn"] == 2 and u1a["txt"] == ["", "外观 ›"]
                and u1a["nsw"] == 1 and u1a["nkn"] == 1 and u1a["nap"] == 1
                and u1a["ninputTop"] == 0 and u1a["ninputRow"] == 0
                and (not u1a["hasPane"]))
    print("U1 一级只两件控件      : %s  标题=%r 一级按钮=%s 胶囊=%s 圆钮=%s 外观=%s "
          "一级内输入控件=%s 整行输入控件=%s ｜ 行内 .tpane 存在=%s（应 False）"
          % ("✅" if ok["U1"] else "❌", u1a.get("label"), u1a.get("txt"), u1a.get("nsw"),
             u1a.get("nkn"), u1a.get("nap"), u1a.get("ninputTop"), u1a.get("ninputRow"),
             u1a.get("hasPane")))

    # ---- U2 胶囊初始关 → 点一下开 ----
    #   ★`trailOn` 未设过时是 `undefined`，经 Playwright 序列化可能**整键丢失** ⇒ 归一化成字符串读。
    u2a = pg.evaluate("""()=>({cls:document.querySelector('#ptrail .tsw').className,
      onV:(typeof window.__A.trailOn==='undefined'?'undefined':String(window.__A.trailOn)),
      en:!!trailEnabled(window.__A),g:TRAIL_CFG.on})""")
    e2 = click("#ptrail .tsw", "胶囊")
    pg.wait_for_timeout(320)
    u2b = pg.evaluate("""()=>({cls:document.querySelector('#ptrail .tsw').className,
      on:window.__A.trailOn,en:!!trailEnabled(window.__A)})""")
    ok["U2"] = (e2 is None and ("on" not in u2a["cls"]) and u2a["onV"] == "undefined"
                and (not u2a["en"])
                and ("on" in u2b["cls"]) and (u2b["on"] == 1) and u2b["en"])
    print("U2 胶囊关→开           : %s  初始 class=%r trailOn=%s enabled=%s（全局 on=%s）"
          " → 点后 class=%r trailOn=%s enabled=%s%s"
          % ("✅" if ok["U2"] else "❌", u2a["cls"], u2a["onV"], u2a["en"], u2a["g"],
             u2b["cls"], u2b["on"], u2b["en"], ("  异常=%s" % e2) if e2 else ""))

    # ---- U3 ★★R133g 点「外观 ›」⇒ **整块参数面板切进「运动轨迹」次级页** ----
    #   ★用户原话（R133g）：「我的那个次级菜单不是说展开，而是**整个这个参数面板进入次级菜单**，
    #     不然太冗长了」。⇒ 判据从 R133f 的「`.tpane` 在面板框内就地展开」升级成**切页**语义，
    #     全部挂**用户可见**的产品级量（不挂实现位）：
    #       ① 一级页那一行**消失**（`#ptrail` 不在文档里）—— 这就是「整块换页」；
    #       ② 次级页的 `.tpane.on` **落在 `#pbox` 矩形里**、控件齐全（实线/虚线/颜色/滑块/数字框/
    #          是否消失 各 1）；
    #       ③ 页里有 `‹ 返回参数`（用户要能退回去）、标题是 `xx · 运动轨迹`；
    #       ④ 作用对象就是**面板里这个物体**（`TRAIL_TGT`），不会写到别的物体上；
    #       ⑤ 底部那块「全场对象 · 配对摩擦…」**主动让位**（用户：「把下面的说明性文字给删掉」
    #          —— 它本身是 R132 起的既有功能，这里只判「在轨迹页上不出现」，不判它被删）。
    #   判别力（实测 `_diag_r133g_rulers.py` R2）：旧版 `#ptrail 仍在=True`、无 `#trailback`、
    #   标题仍是 `xx · 参数`、`pcontacts.on=True` ⇒ 判红。
    e3 = click("#ptrail [data-trailappear]", "外观")
    pg.wait_for_timeout(420)
    u3 = pg.evaluate("""()=>{
      var box=document.getElementById('pbox');
      var ptrail=document.getElementById('ptrail');
      var pane=document.getElementById('tpane');
      var back=document.getElementById('trailback');
      var pcon=document.getElementById('pcontacts');
      var pr=pane?pane.getBoundingClientRect():null;
      var br=box?box.getBoundingClientRect():null;
      var inside=null;
      if(pr&&br)inside=(pr.left>=br.left-2&&pr.right<=br.right+2
                        &&pr.top>=br.top-2&&pr.bottom<=br.bottom+2);
      return {ptrailGone:!ptrail, hasPane:!!pane,
              paneOn:pane?pane.classList.contains('on'):null,
              inside:inside,
              hasBack:!!back, backTxt:back?back.textContent:null,
              title:(document.querySelector('#pbox .ptitle')||{}).textContent||'',
              tgtIsA:(typeof TRAIL_TGT!=='undefined')?(TRAIL_TGT===window.__A):null,
              nSolid:document.querySelectorAll('#tpane #tlineSolid').length,
              nDash:document.querySelectorAll('#tpane #tlineDash').length,
              nCol:document.querySelectorAll('#tpane #tcolor').length,
              nRng:document.querySelectorAll('#tpane #tlife').length,
              nNum:document.querySelectorAll('#tpane #tlifen').length,
              nFade:document.querySelectorAll('#tpane #tfade').length,
              paneRect:pr?[Math.round(pr.left),Math.round(pr.top),
                           Math.round(pr.width),Math.round(pr.height)]:null,
              boxRect:br?[Math.round(br.left),Math.round(br.top),
                          Math.round(br.width),Math.round(br.height)]:null,
              pconOn:pcon?pcon.classList.contains('on'):null};}""")
    ok["U3"] = (e3 is None and u3["ptrailGone"] and u3["hasPane"] and u3["paneOn"]
                and u3["inside"] and u3["hasBack"] and u3["backTxt"] == "‹ 返回参数"
                and (u3["title"].find("· 运动轨迹") >= 0) and u3["tgtIsA"]
                and u3["nSolid"] == 1 and u3["nDash"] == 1 and u3["nCol"] == 1
                and u3["nRng"] == 1 and u3["nNum"] == 1 and u3["nFade"] == 1
                and (not u3["pconOn"]))
    print("U3★外观=整面板进次级页: %s  一级行消失=%s ｜ 次级页 #tpane=%s on=%s 在面板框内=%s"
          " ｜ 标题=%r 返回按钮=%r 作用对象==A:%s"
          % ("✅" if ok["U3"] else "❌", u3["ptrailGone"], u3["hasPane"], u3["paneOn"],
             u3["inside"], u3["title"], u3["backTxt"], u3["tgtIsA"]))
    print("     pane rect=%s ⊂ box rect=%s ｜ 控件 实/虚/色/滑/数/消失=%s/%s/%s/%s/%s/%s"
          " ｜ 底部说明文字让位=%s%s"
          % (u3["paneRect"], u3["boxRect"], u3["nSolid"], u3["nDash"], u3["nCol"],
             u3["nRng"], u3["nNum"], u3["nFade"], (not u3["pconOn"]),
             ("  异常=%s" % e3) if e3 else ""))

    # ---- U4 线型：写进该物体，全局不动 ----
    e4 = click("#tlineDash", "虚线")
    pg.wait_for_timeout(160)
    d1 = pg.evaluate("""()=>({own:(window.__A.trailCfg||{}).dash,eff:trailCfgOf(window.__A).dash,
      g:TRAIL_CFG.dash,dashAct:document.getElementById('tlineDash').classList.contains('act'),
      solAct:document.getElementById('tlineSolid').classList.contains('act')})""")
    e4b = click("#tlineSolid", "实线")
    pg.wait_for_timeout(160)
    d2 = pg.evaluate("()=>({own:(window.__A.trailCfg||{}).dash,g:TRAIL_CFG.dash})")
    ok["U4"] = (e4 is None and e4b is None and d1["own"] is True and d1["eff"] is True
                and d1["dashAct"] and (not d1["solAct"]) and d1["g"] is False
                and d2["own"] is False and d2["g"] is False)
    print("U4 线型(写物体不写全局): %s  点虚线→own=%s eff=%s 选中=%s ｜ 全局 dash=%s"
          " ｜ 点实线→own=%s 全局=%s"
          % ("✅" if ok["U4"] else "❌", d1["own"], d1["eff"], d1["dashAct"], d1["g"],
             d2["own"], d2["g"]))

    # ---- U5 颜色：写进该物体，全局不动 ----
    pg.evaluate("""()=>{var c=document.getElementById('tcolor');c.value='#ff8800';
      c.dispatchEvent(new Event('input',{bubbles:true}));return true;}""")
    pg.wait_for_timeout(160)
    u5 = pg.evaluate("""()=>({own:(window.__A.trailCfg||{}).color,eff:trailCfgOf(window.__A).color,
      g:TRAIL_CFG.color})""")
    ok["U5"] = (u5["own"] == "#ff8800") and (u5["eff"] == "#ff8800") and (u5["g"] == "#111111")
    print("U5 颜色(写物体不写全局): %s  该物体 color=%s ｜ 全局 color=%s（应仍 #111111）"
          % ("✅" if ok["U5"] else "❌", u5["own"], u5["g"]))

    # ---- U6 多久消失（数字框不受滑块量程限制）----
    pg.evaluate("""()=>{var n=document.getElementById('tlifen');n.value='3.5';
      n.dispatchEvent(new Event('change',{bubbles:true}));return true;}""")
    pg.wait_for_timeout(160)
    u6 = pg.evaluate("""()=>({own:(window.__A.trailCfg||{}).life,eff:trailCfgOf(window.__A).life,
      g:TRAIL_CFG.life,slider:document.getElementById('tlife').value})""")
    ok["U6"] = abs((u6["own"] if u6["own"] is not None else -1) - 3.5) < 1e-6 \
        and abs(u6["eff"] - 3.5) < 1e-6 and abs(u6["g"] - 1.6) < 1e-6
    print("U6 多久消失(写物体)    : %s  该物体 life=%s ｜ 全局 life=%s（应仍 1.6）｜ 滑块=%s"
          % ("✅" if ok["U6"] else "❌", u6["own"], u6["g"], u6["slider"]))

    # ---- U7 是否消失 ----
    f0 = pg.evaluate("()=>trailCfgOf(window.__A).fade")
    e7 = click("#tfade", "是否消失")
    pg.wait_for_timeout(160)
    f1 = pg.evaluate("""()=>({own:(window.__A.trailCfg||{}).fade,eff:trailCfgOf(window.__A).fade,
      g:TRAIL_CFG.fade,txt:document.getElementById('tfade').textContent})""")
    ok["U7"] = (e7 is None and f1["own"] is not f0 and f1["eff"] is not f0
                and f1["g"] is True and f1["txt"] == "一直保持不消失")
    print("U7 是否消失(写物体)    : %s  该物体 fade=%s（点前生效=%s）｜ 全局 fade=%s ｜ 文案=%r"
          % ("✅" if ok["U7"] else "❌", f1["own"], f0, f1["g"], f1["txt"]))

    # ---- U8 ★逐物体隔离：换到第二个物体，它读到的必须仍是全局默认 ----
    #   B 的 trailOn 在这里补上（U10 要它有点数；此时给，到 U10 已够时间采到点）。
    pg.evaluate("()=>{closeTrailBox();window.__B.trailOn=1;openParams(window.__B);return true;}")
    pg.wait_for_timeout(900)
    e8 = click("#ptrail [data-trailappear]", "外观(B)")
    pg.wait_for_timeout(320)
    u8 = pg.evaluate("""()=>{var e=trailCfgOf(window.__B);
      return {tgtIsB:TRAIL_TGT===window.__B,
              own:window.__B.trailCfg||null,
              color:e.color,dash:e.dash,life:e.life,fade:e.fade,
              aStill:trailCfgOf(window.__A)};}""")
    ok["U8"] = (e8 is None and u8["tgtIsB"] and u8["own"] is None
                and u8["color"] == "#111111" and u8["dash"] is False
                and abs(u8["life"] - 1.6) < 1e-6 and u8["fade"] is True
                and u8["aStill"]["color"] == "#ff8800" and u8["aStill"]["dash"] is False
                and u8["aStill"]["fade"] is False)
    print("U8 ★逐物体外观隔离     : %s  作用对象==B:%s B 自己的 trailCfg=%s"
          " → B 生效 color=%s dash=%s life=%s fade=%s ｜ A 仍是 %s%s"
          % ("✅" if ok["U8"] else "❌", u8["tgtIsB"], u8["own"], u8["color"], u8["dash"],
             u8["life"], u8["fade"], u8["aStill"], ("  异常=%s" % e8) if e8 else ""))

    # ---- U9 ★R133g 点「‹ 返回参数」⇒ 退回参数页 ----
    #   ★规格变更（R133f 的出口是「再点一次 `外观 ▾` 收起就地展开块」；R133g 整面板切页之后，
    #     出口是次级页页首那颗 `‹ 返回参数`）。判据钉三件**用户可见**的事：
    #       ① 一级行 `#ptrail` **回来**（用户又看得见轨迹开关了）；
    #       ② 次级页的 `#tpane` **从文档里消失**（是拆掉不是 `display:none` 藏起来 ——
    #          否则「退回去了但控件还挂在 DOM 上」这种假退回会绿）；
    #       ③ 状态复位：`trailPaneOpen=False`、`TRAIL_TGT` 归空（否则下次给**别的**物体开面板时，
    #          一级页的胶囊会拿着**上一次钉住的**对象去写 —— 就是「改 A 结果 B 变了」）。
    #   判别力（实测 `_diag_r133g_rulers.py` R3）：旧版根本没有 `#trailback`，且「收起」后
    #   `#tpane` 仍在文档里（只是掉了 `.on`）、`TRAIL_TGT` 仍是 1（没复位）⇒ 判红。
    e9 = click("#trailback", "返回参数")
    pg.wait_for_timeout(420)
    u9 = pg.evaluate("""()=>{
      var p=document.getElementById('ptrail'),pane=document.getElementById('tpane');
      return {row:p?true:false, paneGone:!pane,
              paneOn:pane?pane.classList.contains('on'):null,
              open:(typeof trailPaneOpen!=='undefined')?trailPaneOpen:null,
              tgtEmpty:(typeof TRAIL_TGT!=='undefined')?(TRAIL_TGT?false:true):null,
              rowTxt:p?[].map.call(p.querySelectorAll('.prhead button'),
                                   function(x){return x.textContent;}):null};}""")
    ok["U9"] = (e9 is None and u9["row"] and u9["paneGone"]
                and u9["open"] is False and u9["tgtEmpty"] is True
                and u9["rowTxt"] == ["", "外观 ›"])
    print("U9★返回参数页          : %s  一级行回来=%s（%s）｜ #tpane 已拆掉=%s ｜ "
          "trailPaneOpen=%s TRAIL_TGT 已复位=%s%s"
          % ("✅" if ok["U9"] else "❌", u9["row"], u9["rowTxt"], u9["paneGone"],
             u9["open"], u9["tgtEmpty"], ("  异常=%s" % e9) if e9 else ""))

    # ---- U10 ★胶囊「关」= 只清这个物体；再开不复活 ----
    pg.evaluate("()=>{openParams(window.__A);return true;}")
    pg.wait_for_timeout(500)
    r0 = pg.evaluate("""()=>({a:(window.__A.trail?window.__A.trail.length:0),
      b:(window.__B.trail?window.__B.trail.length:0),
      cls:document.querySelector('#ptrail .tsw').className})""")
    mark = pg.evaluate("()=>trailTime")          # 「关掉」那一瞬的产品时钟
    e10 = click("#ptrail .tsw", "胶囊(关)")
    pg.wait_for_timeout(420)
    r1 = pg.evaluate("""()=>({on:window.__A.trailOn,en:!!trailEnabled(window.__A),
      a:(window.__A.trail?window.__A.trail.length:0),
      b:(window.__B.trail?window.__B.trail.length:0),
      cls:document.querySelector('#ptrail .tsw').className})""")
    e10b = click("#ptrail .tsw", "胶囊(再开)")
    pg.wait_for_timeout(420)
    r2 = pg.evaluate("""()=>{var L=window.__A.trail||[],m=1e18;
      for(var i=0;i<L.length;i++)if(L[i].t<m)m=L[i].t;
      return {on:window.__A.trailOn,en:!!trailEnabled(window.__A),n:L.length,mn:(L.length?m:-1),
              b:(window.__B.trail?window.__B.trail.length:0)};}""")
    ok["U10"] = (e10 is None and e10b is None
                 and r0["a"] > 0 and r0["b"] > 0 and ("on" in r0["cls"])
                 and r1["on"] == 2 and (not r1["en"]) and r1["a"] == 0 and ("on" not in r1["cls"])
                 and r1["b"] == r0["b"]                    # ★别的物体一个点都没少
                 and r2["on"] == 1 and r2["en"]
                 and (r2["n"] == 0 or r2["mn"] >= mark)     # ★旧点不复活
                 and r2["b"] == r0["b"])
    print("U10★关→只清该物体      : %s  A点数 %d→%d（trailOn=%s enabled=%s class=%r）"
          " ｜ B点数 %d→%d（应一个不少）｜ 再开 A 残留=%d minT=%s（mark=%s）"
          % ("✅" if ok["U10"] else "❌", r0["a"], r1["a"], r1["on"], r1["en"], r1["cls"],
             r0["b"], r1["b"], r2["n"],
             (round(r2["mn"], 2) if r2["mn"] >= 0 else -1), round(mark, 2)))

    # ---- U11 设置：没有全局开关；有「更新记录」+「历史记录」 ----
    pg.evaluate("()=>{if(typeof closeParams==='function')closeParams();"
                "document.getElementById('smenu').classList.add('on');return true;}")
    pg.wait_for_timeout(420)
    u11a = pg.evaluate("""()=>({
      hasOld:!!document.getElementById('trailbtn'),
      hasOldAppear:!!document.getElementById('trailappear'),
      sdiv:[].map.call(document.querySelectorAll('#smenu .sdiv'),function(x){return x.textContent;}),
      hasHist:!!document.getElementById('histbtn'),
      vers:(window.UPDATE_LOG||[]).map(function(u){return u.v;}),
      nlog:(window.UPDATE_LOG||[]).length})""")
    e11 = click("#histbtn", "历史记录")
    pg.wait_for_timeout(420)
    u11b = pg.evaluate("""()=>({box:document.getElementById('histbox').classList.contains('on'),
      mask:document.getElementById('histmask').classList.contains('on'),
      n:document.querySelectorAll('#histlist .histit').length,
      t:(document.querySelector('#histlist .ht')||{}).textContent||'',
      v:(document.querySelector('#histlist .hv')||{}).textContent||'',
      nlog:(window.UPDATE_LOG||[]).length,
      items:[].concat.apply([],(window.UPDATE_LOG||[]).map(function(u){return u.items||[];})),
      li:[].map.call(document.querySelectorAll('#histlist li'),function(x){return x.textContent;})})""")
    e11b = click("#histclose", "关闭历史记录")
    pg.wait_for_timeout(260)
    u11c = pg.evaluate("()=>document.getElementById('histbox').classList.contains('on')")
    #   ★★R133f 用户新立的口径：「在那个设置里面的更新记录，关于 bug 的更新不要记录了，都删掉，
    #     以后**只记录新增功能**」⇒ 这条从"有更新记录"升级为「**不许出现缺陷修复流水**」：
    #     逐条文本里不能含「修复」这种 bug 口吻（`BUGFIX_LIST` 才是缺陷表）。
    #   ★★R133g 用户又把口径收紧到**登记权**：「更新记录里面的更新**你不要自己去加，只有我说明
    #     了你再加**，所以现在删掉其他的，**只保留那个最初的那一条**」⇒ 判据从「条目 `>= 2`」
    #     改成**恰 1 条且 `v=='R133b'`**（= 用户点名的那条）。旧版（R133f）里 AI 自己加了两条
    #     （`R133e`/`R133f`）⇒ `vers==['R133f','R133e','R133b']`、条目 3 ⇒ 判红。
    #     判别力实测见 `_diag_r133g_rulers.py` R4（NEW 1 条 / OLD 3 条）。
    #   ★★R140 规格变更（第六次「改尺子」）：用户**这次点名要加**——
    #     「在更新记录里面增加一条这次推送的更新：合并了高中和大学模式 / 重构优化了 bug 反馈通道」
    #     ⇒ 条数 **1 → 2**、`vers == ['R140','R133b']`（**新的在最前**，倒序是既有口径）。
    #     ★★2026-10-13 **R142**（用户逐字：「在更新记录里面加一条：参数面板现在可以自由拖动」）；
    #       登记口径不变（**只有用户点名才加**）⇒ 条数 **2 → 3**、`vers == ['R142','R140','R133b']`。
    #     ★★2026-10-14 **R143**（用户逐字：「在更新记录里面加一条：新增存档保存功能，可以保存当前
    #       搭建的场景」）⇒ 条数 **3 → 4**、`vers == ['R143','R142','R140','R133b']`。
    #       ★新文案仍**不含「修复」**（讲的是新增功能），这条口径继续成立。
    #     ★★2026-10-16 **R144**（用户逐字：「在更新记录里面记一条新的，**新增了各类图形的形状
    #       调节功能**」）⇒ 条数 **4 → 5**、`vers == ['R144','R143','R142','R140','R133b']`。
    #     ★★2026-10-16（同日**第十批**）**R145**（用户逐字：「在更新记录里面新加一条：**增加了说明书**」）
    #       ⇒ 条数 **5 → 6**、`vers == ['R145','R144','R143','R142','R140','R133b']`。
    #     ★「不含『修复』」这条**保留**：新文案讲的是**新增功能**（不是缺陷流水）⇒ 仍满足；
    #       注意**别**顺手加「不含 bug 二字」—— 用户自己的文案里就有 `bug`。
    ok["U11"] = (e11 is None and e11b is None
                 and (not u11a["hasOld"]) and (not u11a["hasOldAppear"])
                 and any("更新记录" in s for s in u11a["sdiv"]) and u11a["hasHist"]
                 and u11a["nlog"] == 6
                 and u11a["vers"] == ["R145", "R144", "R143", "R142", "R140", "R133b"]
                 and u11b["box"] and u11b["mask"] and u11b["n"] == 6
                 and u11b["n"] == u11b["nlog"]
                 and all(("修复" not in x) for x in u11b["items"])
                 and len(u11b["t"].strip()) >= 8 and len(u11b["v"].strip()) >= 1
                 and all(len(x.strip()) > 0 for x in u11b["li"]) and (not u11c))
    print("U11 更新记录/历史记录  : %s  旧全局开关=%s 旧全局外观=%s ｜ 分区=%s ｜ 条目=%d"
          "（UPDATE_LOG=%d 条 vers=%s，R145 规格应恰 6 条 ['R145','R144','R143','R142','R140','R133b']）含『修复』字样=%s ｜"
          " 时间=%r 版本=%r 关闭后 box.on=%s"
          % ("✅" if ok["U11"] else "❌", u11a["hasOld"], u11a["hasOldAppear"], u11a["sdiv"],
             u11b["n"], u11a["nlog"], u11a["vers"],
             [x for x in u11b["items"] if "修复" in x],
             u11b["t"], u11b["v"], u11c))
    for x in u11b["li"]:
        print("      · %s" % x)

    # ---- U13 ★★R133d 符号物体（贴体字母）⇒ 开关写**本体** ----
    #   夹具：公式示例 `mg`（`spawnWhole(WHOLE_PRESETS[0])`）—— 体 S 带 massG 字母 SG，
    #         `SG.inBody=true, SG.body===S`。面板走**真实产品路径**：右键符号物体 ⇒
    #         `openMenu(x,y,B,g)`（`menuBody=B; menuLetter=g`）⇒ 「参数」⇒ `openParams(B,g)`。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      var sm=document.getElementById('smenu'),sk=document.getElementById('smask');
      if(sm)sm.classList.remove('on'); if(sk)sk.classList.remove('on');
      if(typeof clearAll==='function')clearAll();
      /* ★落点贴地：高空砸下会「撞墙分裂」（整块解体 ⇒ 句柄成陈旧引用） */
      var S=spawnWhole(WHOLE_PRESETS[0], 300, groundY-150);
      var SG=S.massG||S.glyphs[0];
      window.__S=S; window.__SG=SG;
      return true;}""")
    pg.wait_for_timeout(1200)                     # 落地 + 稳定
    s0 = pg.evaluate("""()=>({nGlyph:window.__S.glyphs.length,
      gInBody:!!window.__SG.inBody, gBodyIsS:window.__SG.body===window.__S,
      inBodies:bodies.indexOf(window.__S)})""")
    pg.evaluate("()=>{openParams(window.__S,window.__SG);return true;}")
    pg.wait_for_timeout(220)
    srow = pg.evaluate("()=>!!document.getElementById('ptrail')")
    e13 = click("#ptrail .tsw", "胶囊(符号物体)")
    pg.wait_for_timeout(220)
    s1 = pg.evaluate("""()=>({gOn:(typeof window.__SG.trailOn==='undefined'?'undefined':String(window.__SG.trailOn)),
      sOn:(typeof window.__S.trailOn==='undefined'?'undefined':String(window.__S.trailOn)),
      sEn:!!trailEnabled(window.__S)})""")
    # ★★必须先开开关、再让它动：`trailPush` 门控 ⇒ 开关打开**之前**的位移一个点都不记
    pg.evaluate("()=>{window.__S.y=groundY-200;window.__S.vy=0;window.__S.vx=0;return true;}")
    pg.wait_for_timeout(1300)
    s2 = pg.evaluate("""()=>({pts:(window.__S.trail?window.__S.trail.length:0),
      gPts:(window.__SG.trail?window.__SG.trail.length:-1),
      nGlyph:window.__S.glyphs.length})""")
    e13b = click("#ptrail .tsw", "胶囊(符号物体·关)")
    pg.wait_for_timeout(300)
    s3 = pg.evaluate("""()=>({sOn:(typeof window.__S.trailOn==='undefined'?'undefined':String(window.__S.trailOn)),
      gOn:(typeof window.__SG.trailOn==='undefined'?'undefined':String(window.__SG.trailOn)),
      pts:(window.__S.trail?window.__S.trail.length:0)})""")
    ok["U13"] = (e13 is None and e13b is None
                 and s0["nGlyph"] == 2 and s0["gInBody"] and s0["gBodyIsS"]
                 and s0["inBodies"] >= 0 and srow
                 and s1["gOn"] == "undefined" and s1["sOn"] == "1" and s1["sEn"]
                 and s2["pts"] >= 20 and s2["gPts"] == -1 and s2["nGlyph"] == 2
                 and s3["sOn"] == "2" and s3["gOn"] == "undefined" and s3["pts"] == 0)
    print("U13★符号物体→开关写本体: %s  夹具=%s 行在=%s ｜ 点开开关: 字母=%s 本体=%s en=%s"
          " ｜ 先开后动: 本体点=%d 字母点=%d ｜ 关: 本体=%s 字母=%s 点=%d%s"
          % ("✅" if ok["U13"] else "❌", s0, srow, s1["gOn"], s1["sOn"], s1["sEn"],
             s2["pts"], s2["gPts"], s3["sOn"], s3["gOn"], s3["pts"],
             ("  异常=%s" % (e13 or e13b)) if (e13 or e13b) else ""))

    # ---- U14 ★★R133d 冻结体（固定 / 静态）⇒ 整行不出；取消固定后要回来 ----
    #   ★给一个「开了什么也不发生」的开关不算功能 ⇒ 不如不出这行（与「固定物体不显示轨迹」一致）。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      var o=shapeOutline('rect',300,200,420,60);
      var F=mkBoundary(o.pts,{shape:o.shape});
      var G=makeBelt(820,groundY-40);
      F.fixed=true;                                 // = 右键「固定」
      window.__F=F; window.__G2=G;
      return true;}""")
    pg.wait_for_timeout(260)
    pg.evaluate("()=>{openParams(window.__F);return true;}")
    pg.wait_for_timeout(260)
    f1 = pg.evaluate("""()=>({hasRow:!!document.getElementById('ptrail'),
      frozenF:trailFrozen(window.__F), frozenG:trailFrozen(window.__G2),
      fFixed:!!window.__F.fixed, gMbStatic:!!(window.__G2.mb&&window.__G2.mb.isStatic)})""")
    pg.evaluate("()=>{openParams(window.__G2);return true;}")
    pg.wait_for_timeout(260)
    f2 = pg.evaluate("()=>!!document.getElementById('ptrail')")
    pg.evaluate("()=>{window.__F.fixed=false;openParams(window.__F);return true;}")
    pg.wait_for_timeout(260)
    f3 = pg.evaluate("""()=>({hasRow:!!document.getElementById('ptrail'),
      frozen:trailFrozen(window.__F)})""")
    ok["U14"] = ((not f1["hasRow"]) and f1["frozenF"] and f1["fFixed"]
                 and (not f2) and f1["gMbStatic"] and f1["frozenG"]
                 and f3["hasRow"] and (not f3["frozen"]))
    print("U14★冻结体整行不出      : %s  固定体 row=%s frozen=%s ｜ 传送带 row=%s"
          " (mb.isStatic=%s frozen=%s) ｜ 取消固定后 row=%s frozen=%s"
          % ("✅" if ok["U14"] else "❌", f1["hasRow"], f1["frozenF"], f2,
             f1["gMbStatic"], f1["frozenG"], f3["hasRow"], f3["frozen"]))
    pg.evaluate("()=>{if(typeof closeParams==='function')closeParams();return true;}")
    pg.wait_for_timeout(120)

    # ---- U15 ★★R133d 收窄 `trailFrozen`：**会动的器件**（弹簧）这一行必须出，且开关真能出点 ----
    #   ★为什么单独立一条：R133d 首版把 `mb.isStatic` 直接当「冻结」⇒ 弹簧的**位置驱动静态壳**
    #     （`springMirror` 每帧 setPosition/setAngle，弹簧本身会动）被误判冻结 ⇒ 整行消失
    #     （`_verify_r66.py` 6c 判红）。收窄后必须同时钉住两件事，缺一不可：
    #       ① 壳**确实是静态的**（`mb.isStatic`）且**带 `_kinShell` 标记** —— 否则这条判据测的是别的东西；
    #       ② 行在、点开开关后**真的出点** —— 否则只是把「假开关」又装回去（正是 R133d 要消灭的）。
    #   ★★夹具必须走 Matter 写位置：W 体的位置真源是 `B.mb.position`（产品每帧反向同步 `B.x/B.y`），
    #     裸写 `A.y-=200` 会被下一帧覆盖 ⇒ 看起来「物体没动、点数不涨」的**假红**
    #     （`_diag_r133d14_sprtrail.py` 首轮实测：`pts` 停在 1，而弹簧中点只挪了 8px）。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=2600;
      var y0=groundY-40;
      var r1=shapeOutline('rect',430,y0-30,490,y0+30);
      var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
      var r2=shapeOutline('rect',600,y0-30,660,y0+30);
      var B=mkBoundary(r2.pts,{shape:'poly',closed:true});
      var S=makeSpring(A.x+30,A.y,B.x-B.hw,A.y);
      S.anc[0]={B:A};springAnchorOffset(S,0);
      S.anc[1]={B:B};springAnchorOffset(S,1);springSyncEnds(S);
      window.__SA=A;window.__SB=B;window.__SP=S;
      return true;}""")
    pg.wait_for_timeout(900)                      # 等 springMirror 造出静态壳（首帧还没有 mb）
    pg.evaluate("()=>{openParams(window.__SP);return true;}")
    pg.wait_for_timeout(300)
    g1 = pg.evaluate("""()=>({row:!!document.getElementById('ptrail'),
      mbStatic:!!(window.__SP.mb&&window.__SP.mb.isStatic),
      kinShell:!!(window.__SP.mb&&window.__SP.mb._kinShell),
      frozen:trailFrozen(window.__SP),
      onV:(typeof window.__SP.trailOn==='undefined'?'undefined':String(window.__SP.trailOn))})""")
    e15 = click("#ptrail .tsw", "胶囊(弹簧)")
    pg.wait_for_timeout(300)
    g2 = pg.evaluate("""()=>({on:String(window.__SP.trailOn),en:!!trailEnabled(window.__SP)})""")
    pg.evaluate("""()=>{
      [[window.__SA],[window.__SB]].forEach(function(t){
        var o=t[0];if(!o||!o.mb)return;
        Matter.Body.setPosition(o.mb,{x:o.mb.position.x,y:o.mb.position.y-220});
        Matter.Body.setVelocity(o.mb,{x:0,y:0});
      });
      return true;}""")
    pg.wait_for_timeout(1500)
    g3 = pg.evaluate("""()=>({pts:(window.__SP.trail?window.__SP.trail.length:0)})""")
    e15b = click("#ptrail .tsw", "胶囊(弹簧·关)")
    pg.wait_for_timeout(320)
    g4 = pg.evaluate("""()=>({on:String(window.__SP.trailOn),
      pts:(window.__SP.trail?window.__SP.trail.length:0)})""")
    ok["U15"] = (e15 is None and e15b is None
                 and g1["mbStatic"] and g1["kinShell"] and (not g1["frozen"])
                 and g1["row"] and g1["onV"] == "undefined"
                 and g2["on"] == "1" and g2["en"]
                 and g3["pts"] >= 15
                 and g4["on"] == "2" and g4["pts"] == 0)
    print("U15★会动的器件(弹簧)有行且能出点: %s  壳静态=%s 标记=%s frozen=%s 行在=%s"
          " ｜ 开→on=%s en=%s ｜ 先开后动→点=%d ｜ 关→on=%s 点=%d%s"
          % ("✅" if ok["U15"] else "❌", g1["mbStatic"], g1["kinShell"], g1["frozen"],
             g1["row"], g2["on"], g2["en"], g3["pts"], g4["on"], g4["pts"],
             ("  异常=%s" % (e15 or e15b)) if (e15 or e15b) else ""))
    pg.evaluate("()=>{if(typeof closeParams==='function')closeParams();return true;}")
    pg.wait_for_timeout(120)

    # ---- U16 ★★R133e 组合体「解散」⇒ 轨迹自动回默认 ----
    #   用户原话：「对于**字符组合体**的轨迹，只追踪其**中心**的，而不追踪其某一个字符，
    #   **解散后则自动回到默认没有轨迹的状态**」。
    #   前半句 = 现状本来就成立（`stepTrails` 体采 `B.x,B.y`、贴体字母 `continue`），本条把它
    #   钉成绝对量（末点与体中心偏差 **0**、贴体字母 `trail` 通道恒 `-2`）；
    #   后半句 = R133e 改的产品行为（`trailResetOn`）：两条解散入口都要回默认。
    #   ★★为什么必须带**阳性对照**（16-B/16-C）：只判「解散后没有字母带轨迹」时，若字母本来
    #   就没设过 `trailOn`，这条判据**恒绿**（空集陷阱、尺子失效）⇒ 必须先给待拆字母写上
    #   `trailOn=1` + 旧点（模拟「合并前被单独开过轨迹」），再看它拆出来时是否被打回默认。
    #   ★夹具用 `mg`（`WHOLE_PRESETS[0]`，U13 已验证稳定）+ **`GRAV=0` 悬空**：
    #     `mc²` 之类有 `hasC/cCount>=2` ⇒ `shatterIfFast` 明确 `return false`（撞墙不自爆）
    #     但到点会 `explodeBody`；而其它公式体撞墙会 `shatter('split')` ⇒ 都会污染读数。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=0;                                        /* ★悬空：不落地 ⇒ 不会撞墙/自爆 */
      var S=spawnWhole(WHOLE_PRESETS[0], 340, 300);  /* mg */
      window.__T=S; window.__TG=S.massG||S.glyphs[0];
      return true;}""")
    pg.wait_for_timeout(700)
    pg.evaluate("()=>{openParams(window.__T);return true;}")
    pg.wait_for_timeout(250)
    e16a = click("#ptrail .tsw", "胶囊(组合体)")
    pg.wait_for_timeout(250)
    for _k in range(6):                               # 先开开关、再位移（trailPush 的门控）
        pg.evaluate("()=>{var B=window.__T; if(B){B.y-=22;B.vx=0;B.vy=0;} return true;}")
        pg.wait_for_timeout(150)
    pg.wait_for_timeout(300)
    t1 = pg.evaluate("""()=>{var B=window.__T,L=(B&&B.trail)||[];
      var p=L.length?L[L.length-1]:null;
      return {n:L.length, dx:p?Math.round(p.x-B.x):null, dy:p?Math.round(p.y-B.y):null,
              gTrail:(window.__TG&&window.__TG.trail)?window.__TG.trail.length:-2,
              on:String(B.trailOn), en:!!trailEnabled(B)};}""")
    bx2, by2 = pg.evaluate("()=>[Math.round(window.__T.x),Math.round(window.__T.y)]")
    dbl2 = "ok"
    try:
        pg.mouse.move(bx2, by2)
        pg.mouse.dblclick(bx2, by2, delay=70)
    except Exception as _e2:
        dbl2 = str(_e2)[:90]
    pg.wait_for_timeout(400)
    nT_mem = pg.evaluate("()=>window.__T.mem.length")
    dbl2_used = "真实双击"
    if nT_mem != 0:
        dbl2_used = "兜底 splitOne"
        pg.evaluate("""()=>{var B=window.__T;
          var g=(B.mem&&B.mem.length)?B.mem[B.mem.length-1]:((B.glyphs&&B.glyphs.length)?B.glyphs[0]:null);
          try{splitOne(B,g);}catch(e){return 'ERR:'+e;} return true;}""")
        pg.wait_for_timeout(350)
    t2 = pg.evaluate("""()=>{var B=window.__T, bad=[];
      for(var i=0;i<freeL.length;i++){var d=freeL[i];
        /* ★★判据挂**产品级语义**（"这个字符现在到底会不会显示轨迹"），不挂实现位
           （"`trailOn` 字段有没有被 delete"）—— `trailResetOn` 把开关写成 **0**，而
           `trailEnabled` 里 0 走"回落默认值"那一支 ⇒ 与 undefined **行为完全等价**。
           首轮这里写成"字段已定义就算带轨迹" ⇒ 当场假红（尺子错，不是产品错）；
           改判 `trailEnabled` / 有点之后判别力**不丢**（没复位的字母 `en=true` + 旧点）。 */
        if(d && (trailEnabled(d) || (d.trail && d.trail.length)))
          bad.push({ch:String(d.ch!=null?d.ch:d.type), on:String(d.trailOn),
                    n:(d.trail?d.trail.length:-2), en:!!trailEnabled(d)});}
      return {mem:B.mem.length, on:String(B.trailOn),
              pts:(B.trail===null?-1:(B.trail?B.trail.length:-2)),
              en:!!trailEnabled(B), badLetters:bad};}""")
    for _k in range(3):                               # 解散后再动 ⇒ 不得复活
        pg.evaluate("()=>{var B=window.__T; if(B){B.y-=22;B.vx=0;B.vy=0;} return true;}")
        pg.wait_for_timeout(160)
    pg.wait_for_timeout(300)
    t3 = pg.evaluate("""()=>{var B=window.__T;
      return {on:String(B.trailOn), pts:(B.trail===null?-1:(B.trail?B.trail.length:-2)),
              en:!!trailEnabled(B)};}""")

    # 16-B ★阳性对照：待拆字母**先带着轨迹**，拆出来必须被打回默认
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=0;
      var S=spawnWhole(WHOLE_PRESETS[0], 340, 300);
      var g=(S.mem&&S.mem.length)?S.mem[S.mem.length-1]:null;
      window.__T=S; window.__TX=g;
      if(g){g.trailOn=1; g.trail=[{x:100,y:100,t:0},{x:400,y:300,t:0.1}];}
      return true;}""")
    pg.wait_for_timeout(600)
    tx0 = pg.evaluate("""()=>({on:(window.__TX&&typeof window.__TX.trailOn!=='undefined')
        ?String(window.__TX.trailOn):'undefined',
      n:(window.__TX&&window.__TX.trail)?window.__TX.trail.length:-2,
      en:!!(window.__TX&&trailEnabled(window.__TX)),
      inBody:!!(window.__TX&&window.__TX.inBody)})""")
    pg.evaluate("""()=>{try{splitOne(window.__T,window.__TX);}catch(e){return 'ERR:'+e;} return true;}""")
    pg.wait_for_timeout(400)
    tx1 = pg.evaluate("""()=>{var g=window.__TX;
      return {on:(g&&typeof g.trailOn!=='undefined')?String(g.trailOn):'undefined',
              n:(g&&g.trail)?g.trail.length:(g&&g.trail===null?-1:-2),
              inBody:!!(g&&g.inBody), en:!!trailEnabled(g), stillFree:freeL.indexOf(g)};}""")

    # 16-C ★撞碎路（**物理事件**）：同样先让宿主带轨迹 ⇒ `shatter(B,'split')` 后被释放的字母
    #   **必须继承宿主**（R133g 规格；R133e 那条「回默认」只适用于 16-B 的**用户主动**双击拆分）。
    #   ★判据全挂**产品级语义**：① `trailEnabled(字母)==true`（= 这个字符接下来真的会画轨迹）；
    #     ② 外观跟着过来（`trailCfg` 四个键与宿主同值）；③ 点被清空重采（`trail===null` ⇒ -1）。
    #   ★另外钉一条**浅拷贝**（`trailCfg` 不是共享引用）：宿主此刻可能已被登记进 `retiredTrails[]`
    #     （`shatter` 开头就 `trailRetire(B)`），共享引用会让「之后改碎块的线色」把那条还在淡出的
    #     残影一起改掉 —— 残影应当保持它被撞那一刻的样子。
    #   ★判别力（实测 `_diag_r133g_rulers.py` R5）：旧版（`trailResetOn`）碎出字符 `on=0 /
    #     en=False / cfg=none / 点=-1` ⇒ 判红；新版 `on=1 / en=True / cfg=4 键 / color=#ff8800`。
    pg.evaluate("""()=>{
      if(typeof clearAll==='function')clearAll();
      GRAV=0;
      var S=spawnWhole(WHOLE_PRESETS[0], 340, 300);
      var g=(S.mem&&S.mem.length)?S.mem[S.mem.length-1]:null;
      window.__T=S; window.__TX=g;
      S.trailOn=1;
      S.trailCfg={color:'#ff8800',dash:true,life:3.5,fade:false};
      if(g){g.trailOn=1; g.trail=[{x:100,y:100,t:0}];}
      return true;}""")
    pg.wait_for_timeout(500)
    tz0 = pg.evaluate("()=>String(window.__TX.trailOn)")
    pg.evaluate("()=>{try{shatter(window.__T,'split');return true;}catch(e){return 'ERR:'+e;}}")
    pg.wait_for_timeout(400)
    tz1 = pg.evaluate("""()=>{
      var host=window.__T;
      var out=[], allIn=true, anyReset=false, anyStale=false;
      /* ★「旧点清掉」怎么量：夹具在待碎字母上**注入过一条哨兵点** `{x:100,y:100,t:0}`
         （模拟"合并前被单独开过轨迹"）。`trailInherit` 里的 `trailClearOne` 生效 ⇒ 这条哨兵
         必须**一个不留**。★不能判 `trail===null`：字母被 `freeLetter` 放生时有一次位置跳变
         （≥ `TRAIL_MIN_SEG`）⇒ 清点后的**第一帧**就会合法地采到 1 个**新**点（这正是
         「轨迹从碎点接着往下画」），判 null 属**过度指定**（首轮就是这么假红的）。 */
      function staleOf(d){
        var L=d&&d.trail;if(!L)return 0;
        var n=0;for(var i=0;i<L.length;i++)if(L[i].x===100&&L[i].y===100)n++;
        return n;
      }
      for(var i=0;i<freeL.length;i++){
        var d=freeL[i];
        var en=!!trailEnabled(d);
        var on=(typeof d.trailOn==='undefined')?'undefined':String(d.trailOn);
        var st=staleOf(d);
        if(!en)anyReset=true;
        if(st>0)anyStale=true;
        if(on!=='1'||!en||st>0)allIn=false;
        out.push({ch:String(d.ch!=null?d.ch:d.type),on:on,en:en,
          cfg:d.trailCfg?Object.keys(d.trailCfg).sort():null,
          color:d.trailCfg?d.trailCfg.color:null,
          shared:!!(d.trailCfg&&host&&d.trailCfg===host.trailCfg),
          pts:(d.trail?d.trail.length:(d.trail===null?-1:-2)), stale:st,
          inBody:!!d.inBody, idx:i});
      }
      var tx=window.__TX;
      return {on:(typeof tx.trailOn==='undefined')?'undefined':String(tx.trailOn),
        n:(tx.trail)?tx.trail.length:(tx.trail===null?-1:-2),
        stale:staleOf(tx),
        en:!!trailEnabled(tx),
        cfgKeys:tx.trailCfg?Object.keys(tx.trailCfg).sort():null,
        cfgColor:tx.trailCfg?tx.trailCfg.color:null,
        cfgShared:!!(tx.trailCfg&&host&&tx.trailCfg===host.trailCfg),
        inBody:!!tx.inBody, idx:freeL.indexOf(tx),
        allInherit:allIn, anyReset:anyReset, anyStale:anyStale, letters:out};}""")

    # ★「回默认」一律判 **`trailEnabled==false` + 点已清（`trail===null` ⇒ 读数 -1）** 这两条
    #   产品级语义；`trailOn` 的**具体数值只打印、不进判据**（0 与 undefined 等价，别把
    #   "字段怎么存"钉进尺子 —— 首轮就是这么假红的）。
    ok["U16"] = (e16a is None
                 and t1["n"] >= 5 and t1["dx"] == 0 and t1["dy"] == 0
                 and t1["gTrail"] == -2 and t1["en"]
                 and t2["mem"] == 0
                 and t2["pts"] == -1 and (not t2["en"])
                 and t2["badLetters"] == []
                 and t3["pts"] == -1 and (not t3["en"])
                 and tx0["en"] and tx0["n"] == 2 and tx0["inBody"]
                 and tx1["n"] == -1 and (not tx1["en"])
                 and (not tx1["inBody"]) and tx1["stillFree"] >= 0
                 and tz0 == "1"
                 and tz1["on"] == "1" and tz1["en"] and tz1["stale"] == 0
                 and (not tz1["inBody"]) and tz1["idx"] >= 0
                 and tz1["cfgKeys"] == ["color", "dash", "fade", "life"]
                 and tz1["cfgColor"] == "#ff8800" and (not tz1["cfgShared"])
                 and tz1["allInherit"] and (not tz1["anyReset"]) and (not tz1["anyStale"]))
    print("U16★解散：双击回默认/撞碎继承: %s" % ("✅" if ok["U16"] else "❌"))
    print("   ① 解散前（只追中心）: 点=%d 末点-中心 dx=%s dy=%s ｜ 贴体字母点通道=%s（应 -2）"
          " ｜ on=%s en=%s" % (t1["n"], t1["dx"], t1["dy"], t1["gTrail"], t1["on"], t1["en"]))
    print("   ② 双击拆分（用户主动）⇒ 回默认（%s）: mem=%s ｜ 体 on=%s 点=%s（应 -1=null）en=%s"
          " ｜ 带轨迹的字母=%s%s"
          % (dbl2_used, t2["mem"], t2["on"], t2["pts"], t2["en"],
             t2["badLetters"], ("  双击异常=%s" % dbl2) if dbl2 != "ok" else ""))
    print("   ③ 拆分后再动: on=%s 点=%s en=%s（应 0 / -1 / False）"
          % (t3["on"], t3["pts"], t3["en"]))
    print("   16-B 阳性对照（字母先带轨迹再双击拆）: 拆前 on=%s 点=%s inBody=%s → 拆后 on=%s"
          " 点=%s inBody=%s en=%s 在 freeL=%s"
          % (tx0["on"], tx0["n"], tx0["inBody"], tx1["on"], tx1["n"], tx1["inBody"],
             tx1["en"], tx1["stillFree"]))
    print("   16-C 撞碎（物理事件）⇒ 继承宿主: 撞前 on=%s → 撞后 字母 on=%s en=%s 点=%s"
          "（旧点哨兵残留=%s，应 0）cfg=%s(color=%s 与宿主共享=%s) inBody=%s 在 freeL=%s"
          " ｜ 全部继承=%s 有回默认的=%s 有残留旧点的=%s"
          % (tz0, tz1["on"], tz1["en"], tz1["n"], tz1["stale"], tz1["cfgKeys"],
             tz1["cfgColor"], tz1["cfgShared"], tz1["inBody"], tz1["idx"],
             tz1["allInherit"], tz1["anyReset"], tz1["anyStale"]))
    for L in tz1["letters"]:
        print("        · 碎出 %r on=%s en=%s cfg=%s color=%s 点=%s 旧点残留=%s idx=%s"
              % (L["ch"], L["on"], L["en"], L["cfg"], L["color"], L["pts"],
                 L["stale"], L["idx"]))
    pg.evaluate("()=>{if(typeof closeParams==='function')closeParams();return true;}")
    pg.wait_for_timeout(120)

    # ---- U18/U17 的**渲染层量尺**：只在 `drawTrails` 期间记录「绘制原语 + 渐变 stop」 ----
    #   ★★★为什么不读产品内部变量（L064：判据要挂产品级语义）：用户报的是**屏幕上看到的东西**
    #     ——「一段一段的 / 很多个点在轨迹中 / 你就不能搞成那种线条轨迹吗」。⇒ 量尺直接挂在
    #     **canvas 绘制调用**这一层（它就是"画到哪里去了"的唯一真源）：
    #       · `stroke()` 次数 = 这条轨迹被拆成**几段**（每段一次描边）；
    #       · 两次 `stroke()` 之间的 `moveTo/lineTo` = **这一段有多少个点**；
    #       · `stroke` 时的 `lineCap` = 段两端**是不是圆头**（round ⇒ 接缝叠半圆帽 = 圆点）；
    #       · `CanvasGradient.addColorStop` = 段内透明度的两端（用来判**接缝处 alpha 是否相等**）。
    #   ★★★R133g 为什么必须重写旧量尺：R133f 那版劫持的是 `strokeStyle` 的 **setter**、按
    #     `rgba(...)` 字串正则取透明度。R133g 之后 `strokeStyle` 常被赋成 **`CanvasGradient`
    #     对象**（`createLinearGradient` 的返回值），字串化后是 `[object CanvasGradient]` ⇒
    #     正则一条都匹配不上、`al` 为空、`u18_maxd` 落到兜底值 9.9 ⇒ **判据恒红**（尺子错，
    #     不是产品错）。⇒ 换成语义等价的**原语量尺 + 像素剖面**（见 U18）。
    pg.evaluate("""()=>{
      if(window.__TRAILPROBE)return true;
      window.__TRAILPROBE=1;
      window.__INT=0; window.__FRAMES=[]; window.__CL=0; window.__CM=0;
      window.__GRADS=[]; window.__G=null; window.__LASTG=[];
      var Pt=CanvasRenderingContext2D.prototype;
      var _lt=Pt.lineTo,_mv=Pt.moveTo,_st=Pt.stroke,_clg=Pt.createLinearGradient;
      Pt.lineTo=function(){if(window.__INT)window.__CL++;return _lt.apply(this,arguments);};
      Pt.moveTo=function(){if(window.__INT)window.__CM++;return _mv.apply(this,arguments);};
      Pt.stroke=function(){
        if(window.__INT){
          window.__FRAME.push({cap:String(this.lineCap),lw:this.lineWidth,
            lt:window.__CL,mv:window.__CM});
          window.__CL=0;window.__CM=0;
        }
        return _st.apply(this,arguments);
      };
      if(_clg){Pt.createLinearGradient=function(){
        var g=_clg.apply(this,arguments);
        if(window.__INT)window.__G=null;    /* 新渐变开张 ⇒ 上一条收尾 */
        return g;};}
      var CG=window.CanvasGradient&&CanvasGradient.prototype;
      if(CG&&CG.addColorStop){
        var _acs=CG.addColorStop;
        CG.addColorStop=function(o,c){
          if(window.__INT){
            if(!window.__G){window.__G=[];window.__GRADS.push(window.__G);}
            window.__G.push([o,String(c)]);
          }
          return _acs.apply(this,arguments);};
      }
      var oD=window.drawTrails;
      window.drawTrails=function(){
        window.__INT=1;
        window.__FRAME=[]; window.__FRAMES.push(window.__FRAME);
        if(window.__FRAMES.length>120)window.__FRAMES.shift();
        window.__GRADS=[]; window.__G=null;
        try{return oD.apply(this,arguments);}
        finally{window.__INT=0; window.__LASTG=window.__GRADS.slice();}
      };
      return true;}""")

    # ---- U18 ★★R133g 轨迹是**一条连续长线**（不是一串点 / 一段一段）----
    #   用户原话：「还是一段一段的，还有很多个点在轨迹中，你就不能就搞成那种中线条轨迹吗」。
    #   根因（`_diag_r133g_multi.py` D 组 + `_diag_r133g_rulers.py` R6/R7 双版本实录）：
    #     R133f 的实现按**透明度档**（`TRAIL_NA`=96）断 path ⇒ 一条 98 点的轨迹被切成 **78 段**、
    #     **每段只剩 1~2 个点**，而每段两端各画一个 `round` 半圆帽 ⇒ 接缝处两个半圆叠在一起
    #     ⇒ 画面上就是一串「圆点 / 短杠」。R133g 改成：按**每段最少点数**（`TRAIL_SEG_MIN_PTS`=10）
    #     分段、段内用 `createLinearGradient` 连续过渡、`lineCap` 从 `round` 改 `butt`
    #     （接缝零叠加）⇒ 段内是有长度的折线、段间 alpha 天然相等。
    #   四条判据（前三条是**绘制原语**、第四条是**画布像素**，阈值都由双版本实录钉死）：
    #     ① 一帧 stroke 次数 ≤ `TRAIL_SEG_MAX`（24）：实测 新 10 / **旧 78**；
    #     ② 每段 lineTo 次数 ≥ 8（段内有长度的折线）：实测 新 9~10 / **旧 1~2**；
    #     ③ 一帧里 stroke 时 `lineCap` 恒为 `butt`：实测 新 butt×10 / **旧 round×78**；
    #     ④ 轨迹中心带 alpha 一维剖面的**正向最大跳变 ≤ 6/255**（这是用户**眼睛看到**的那一条）：
    #        实测 新 d1max=1（剖面 `42,46,49,…184` 单调平滑）/ **旧 d1max=37**
    #        （剖面 `100,82,118,121,98,137,142,115,…` = 典型锯齿 = 圆点串）。
    #     ⑤ 渐变接缝：`stop(1)` 与下一段 `stop(0)` 的 alpha 相等（容差 0.02）：新 9 个接缝全 0；
    #        旧实现**一个渐变都没有**（0 段）⇒ 天然判红。
    #   ★夹具必须让透明度**覆盖大半个量程**，否则剖面本身就是平的、两种实现量不出差别（假绿）
    #     ⇒ `life=2.0` 而位移持续 ~1.6s（最老的点已淡到 ~0.2）。`width=6` 让剖面在 dsf=1 下清晰。
    #   ★轨迹必须**走一条直线**（y 恒钉 600）：剖面是一维的才谈得上"相邻列的跳变"；
    #     来回反弹会把剖面变成二维、把这条尺子作废（旧版就是这么写的，所以只能量色带数）。
    #   ★★★夹具必须**按帧数走完**而不是「等固定毫秒」：`trailPush` 是「每帧最多 1 个点」，
    #     固定等 1600ms 时点数完全取决于当时帧率（60fps→96 点 / 30fps→48 点）⇒ 点数会飘、
    #     `pts >= 60` 这条闸门会随机器负载时红时绿。改成「推到 x=900 就自己停」+
    #     `wait_for_function` 等它停，点数与帧率解耦。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      GRAV=0;
      var S=spawnWhole(WHOLE_PRESETS[0],300,600);
      window.__S=S; S.trailOn=1;
      /* life 2.0 让轨迹 alpha 覆盖大半量程（剖面才有意义）；width 6 让剖面在 dsf=1 下清晰；
         fade=true 才会走「分段 + 段内渐变」那条路。 */
      S.trailCfg={color:'#111111',dash:false,life:2.0,fade:true,width:6};
      window.__FRAMES.length=0;
      window.__MX=300; window.__MOVE=1;
      (function loop(){
        if(!window.__MOVE)return;
        var B=window.__S;
        if(B){
          if(window.__MX>=900){window.__MOVE=0;return;}
          window.__MX+=3.0;
          if(window.__MX>900)window.__MX=900;
          B.x=window.__MX; B.y=600; B.vx=0; B.vy=0;
        }
        requestAnimationFrame(loop);
      })();
      return true;}""")
    try:
        pg.wait_for_function("()=>window.__MOVE===0", timeout=20000)
    except Exception as _e18:
        print("   [U18夹具] 等位移结束超时: %s" % str(_e18)[:100])
    pg.wait_for_timeout(300)
    u18 = pg.evaluate("""()=>{
      var L=(window.__S&&window.__S.trail)?window.__S.trail.length:0;
      var fr=window.__FRAMES.filter(function(f){return f.length;});
      var last=fr.length?fr[fr.length-1]:[];
      var segAll=fr.map(function(f){return f.length;});
      var lts=last.map(function(s){return s.lt;});
      var caps={};last.forEach(function(s){caps[s.cap]=(caps[s.cap]||0)+1;});
      /* 渐变接缝：上一段最后一个 stop 与下一段第一个 stop 的 alpha 必须相等 */
      var g=window.__LASTG||[], seams=[];
      for(var i=1;i<g.length;i++){
        var a=g[i-1],b=g[i];
        if(!a.length||!b.length)continue;
        var ra=/,\\s*([0-9.]+)\\s*\\)$/.exec(a[a.length-1][1]);
        var rb=/,\\s*([0-9.]+)\\s*\\)$/.exec(b[0][1]);
        if(ra&&rb)seams.push(Math.abs(parseFloat(ra[1])-parseFloat(rb[1])));
      }
      /* 像素剖面：轨迹是水平线（夹具把 y 恒钉在 600）⇒ 逐列取该带内的 alpha 最大值 */
      var cvs=cvx.canvas, sc=(W>0)?(cvs.width/W):1;
      var TL=(window.__S&&window.__S.trail)||[], xs=[];
      for(var j=0;j<TL.length;j++)xs.push(TL[j].x);
      var xa=(xs.length?Math.min.apply(null,xs):300), xb=(xs.length?Math.max.apply(null,xs):900);
      var x0=Math.round((xa-10)*sc), x1=Math.round((xb+10)*sc);
      var y0=Math.round((600-6)*sc), y1=Math.round((600+6)*sc);
      var wdt=x1-x0, hgt=y1-y0, prof=null, d1max=null, span=null, ink=null;
      if(wdt>0&&hgt>0){
        var d=cvx.getImageData(x0,y0,wdt,hgt).data, pr=[];
        for(var c=0;c<wdt;c++){
          var m=0;
          for(var r=0;r<hgt;r++){var a=d[(r*wdt+c)*4+3]; if(a>m)m=a;}
          pr.push(m);
        }
        var nz=[];for(var q=0;q<pr.length;q++)if(pr[q]>4)nz.push(q);
        var lo=nz.length?nz[0]:0, hi=nz.length?nz[nz.length-1]:0;
        var cut=Math.round((hi-lo)*0.15);       /* 两端各去 15%，避开物体本体与尾部零区 */
        prof=pr.slice(lo+cut,hi-cut+1);
        var d1=[];for(var k=1;k<prof.length;k++)d1.push(prof[k]-prof[k-1]);
        d1max=d1.length?Math.max.apply(null,d1):-1;
        span=prof.length?(Math.max.apply(null,prof)-Math.min.apply(null,prof)):-1;
        ink=hi-lo;
      }
      return {pts:L, frames:fr.length, seg:last.length,
        segMax:Math.max.apply(null,segAll.concat([0])),
        ltMin:lts.length?Math.min.apply(null,lts):-1,
        ltSum:lts.reduce(function(a,b){return a+b;},0),
        caps:caps, nGrad:g.length,
        gLens:g.map(function(x){return x.length;}),
        seamN:seams.length,
        seamMax:seams.length?Math.max.apply(null,seams):-1,
        ink:ink, profLen:prof?prof.length:-1, span:span, d1max:d1max,
        segConst:[(typeof TRAIL_SEG_MIN_PTS!=='undefined')?TRAIL_SEG_MIN_PTS:-1,
                  (typeof TRAIL_SEG_MAX!=='undefined')?TRAIL_SEG_MAX:-1],
        naOld:(typeof TRAIL_NA!=='undefined')?TRAIL_NA:-1};}""")
    #   点数下限 60：夹具密度本身要先达标，否则这条又退化成「量夹具点数」（见上面夹具说明）。
    U18_PTS_MIN = 60
    u18_round = u18["caps"].get("round", 0)
    u18_butt = u18["caps"].get("butt", 0)
    ok["U18"] = (u18["pts"] >= U18_PTS_MIN and u18["frames"] >= 1 and u18["seg"] >= 2
                 and u18["seg"] <= u18["segConst"][1]
                 and u18["ltMin"] >= 8
                 and u18_round == 0 and u18_butt == u18["seg"]
                 and u18["nGrad"] >= 1 and all(x == 2 for x in u18["gLens"])
                 and u18["seamN"] >= 1 and u18["seamMax"] <= 0.02
                 and (u18["span"] is not None) and u18["span"] >= 60
                 and (u18["d1max"] is not None) and u18["d1max"] <= 6)
    print("U18★轨迹是一条连续长线  : %s  点数=%d（应≥%d）"
          % ("✅" if ok["U18"] else "❌", u18["pts"], U18_PTS_MIN))
    print("   ① 一帧 stroke 段数=%s（各帧最多=%s，应 ≤ TRAIL_SEG_MAX=%s；旧实现=96 档）"
          % (u18["seg"], u18["segMax"], u18["segConst"][1]))
    print("   ② 每段 lineTo 最少=%s（应 ≥8=长折线）合计=%s ｜ 常量(SEG_MIN,SEG_MAX,NA_旧)=%s"
          % (u18["ltMin"], u18["ltSum"], u18["segConst"] + [u18["naOld"]]))
    print("   ③ lineCap 分布=%s（round 应 0 ⇒ 接缝零叠加、不出圆点）"
          % (u18["caps"],))
    print("   ④ 渐变段=%s 每段 stop 数=%s ｜ 接缝 alpha 最大差=%s（应 ≤0.02，n=%s）"
          % (u18["nGrad"], u18["gLens"], u18["seamMax"], u18["seamN"]))
    print("   ⑤ 像素剖面: 墨宽=%s 采样=%s alpha跨度=%s（应≥60）"
          % (u18["ink"], u18["profLen"], u18["span"]))
    print("      正向最大跳变 d1max=%s（应 ≤6/255；旧实现实录=37 —— 锯齿=圆点串）"
          % (u18["d1max"],))

    # ---- U17 ★★R133f 撞碎后轨迹**继续淡出**（不再当帧瞬失）----
    #   用户原话：「这个字符为什么用力撞到墙壁后，轨迹会自动关闭？」
    #   实测（`_diag_r133f_shattertrail.py`）：撞碎**当帧**「会被画出来的点数」7 → 0，而
    #   `B.trail` 里那 7 个点一个没少 —— 真因是 `shatter` 把体从 `bodies[]` 摘掉，
    #   `drawTrails` 再也遍历不到它。修法见产品里的 `trailRetire` / `retiredTrails`。
    #   判据（全部是**渲染层/可观测**量）：
    #     ① 撞碎后**每一帧**仍在画轨迹（`__FRAME.length > 0`）—— 这是"不再瞬失"；
    #     ② 点**一个不少地留在实体自己身上**（`__S.trail` 长度 == 撞碎前）—— ★这是
    #        「不许把点搬走 / 置 null」这条不变式的尺子（初版把点搬进伪实体并把
    #        `ent.trail` 置 null，虽不可见却把 `_verify_r133_trail.py` 的 C/G/I 打红）；
    #     ③ 实体被登记进 `retiredTrails`（登记的就是它本人）—— 否则没人继续画它；
    #     ④ 过了寿命后 `retiredTrails` **自己清掉** —— 否则「淡出」就成了「永久留着」。
    pg.evaluate("""()=>{ window.__FRAMES.length=0; return true;}""")
    pg.evaluate("""()=>{try{shatter(window.__S,'split');}catch(e){return 'ERR:'+e;} return true;}""")
    pg.wait_for_timeout(100)
    q1 = pg.evaluate("""()=>({
      inBodies:bodies.indexOf(window.__S),
      bTrail:(window.__S.trail===null?-1:(window.__S.trail?window.__S.trail.length:-2)),
      retired:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1,
      rIsS:(typeof retiredTrails!=='undefined'&&retiredTrails.length)?(retiredTrails[0]===window.__S):false,
      rpts:(typeof retiredTrails!=='undefined'&&retiredTrails.length)?retiredTrails[0].trail.length:0})""")
    segs = []
    for _k in range(5):
        pg.wait_for_timeout(70)
        segs.append(pg.evaluate("()=>{var f=window.__FRAMES.slice();"
                                "return f.length?f[f.length-1].length:0;}"))
    pg.wait_for_timeout(2500)                  # > 残影寿命 2.0s
    q2 = pg.evaluate("()=>({retired:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1})")
    #   判据要点（全部可观测）：① 记下的点**一个不少**地留在**实体自己**身上
    #   （`bTrail == 撞前点数`）—— 这是「不许把点搬走/置 null」这条不变式的尺子；
    #   ② 实体被登记进 `retiredTrails`（且登记的就是它本人）—— 否则没人会继续画它；
    #   ③ 撞后**每一帧**色带数 > 0 —— 这就是「不再当帧瞬失」；
    #   ④ 过了寿命后 `retiredTrails` 自己清空 —— 否则「淡出」会变成「永久留在画布上」。
    ok["U17"] = (u18["pts"] >= U18_PTS_MIN and q1["inBodies"] == -1
                 and q1["retired"] >= 1 and q1["rIsS"] and q1["rpts"] == u18["pts"]
                 and q1["bTrail"] == u18["pts"]
                 and len([s for s in segs if s > 0]) == len(segs)
                 and q2["retired"] == 0)
    print("U17★撞碎后轨迹仍淡出   : %s  撞前点=%d（体上）｜ 撞后 体不在bodies=%s 体点=%s（应==%d，"
          "点须留在实体身上）｜ 退役表=%d 条(是本人=%s 点=%d) ｜ 撞后逐帧色带=%s（应全 >0）"
          " ｜ +2.5s 后退役表=%d（应 0=已过期清理）"
          % ("✅" if ok["U17"] else "❌", u18["pts"], q1["inBodies"], q1["bTrail"], u18["pts"],
             q1["retired"], q1["rIsS"], q1["rpts"], segs, q2["retired"]))
    pg.evaluate("()=>{if(typeof closeParams==='function')closeParams();return true;}")
    pg.wait_for_timeout(120)

    # ---- U19 ★★R133f 面板把手**电脑版也显示**，且真的能折叠/展开面板 ----
    #   用户原话：「手机电脑版都一样，都有那个」。原来 `#panelToggle` 只有 `body.touch-ui`
    #   才 `display:flex`，而 `fixPanelSlot` 的「首行只放 3 个」布局**本来就给第 1 行第 4 格
    #   留了空位**等它 ⇒ 电脑版那块一直是空的。
    #   判据（三条用户可见语义）：
    #     ① 电脑版（非 touch-ui）下把手**可见**、尺寸 44×44、且**精确对齐第 1 行第 4 格**
    #        （右起 24+10+44、上起 24+10 ⇒ 与面板格子重合，不是"没对齐的浮块"）；
    #     ② 点一下面板**整体移出视口**（折叠），把手自己还在屏内（否则没法展开回来）；
    #     ③ 再点一下面板**回到原位**。
    #   ★★★R136 改口径（用户 2026-10-08：「把电脑版的右上角托盘折叠事件改成和手机版一样」
    #     → 拍板「电脑版也默认收起」）：**初始相位反转**。原来电脑版初始是**展开**的
    #     （`folded=false` + `.open` 反白 + `panelOn`），R136 起折叠类与 `touch-ui` 解耦
    #     ⇒ **两版初始都收起**。所以本条的 ①②③ 顺序整体后移一位：
    #       初始 = folded + 面板移出 + 把手**不**反白（把手可见仍是对齐第 1 行第 4 格）
    #       → 点① = **展开**（面板回位 + 反白）
    #       → 点② = **收起**（面板移出 + 不反白）
    #     ★名字与三条语义没变，改的只是「从哪个相位起步」——这正是 L071「规格变更必须重造
    #     尺子」的场景：若只改产品不改本条，它会以「初始必须展开」为由报红（假红）。
    #   ★★★R133f 首轮假红的根因（L064：探针红先审量尺）：量到 `isTouchUI=False` 为 **False**，
    #     即页面**根本没在电脑版**——因为 `isTouchDevice()` = `('ontouchstart' in window)||…`，
    #     而 **Chromium 桌面版恒有 `ontouchstart`**！⇒ 默认 `UI_MODE='auto'` 在无头 Chromium 里
    #     被判成触屏（实测 body 带 `touch-ui` + `touch-panel-folded`，面板初始就是收起的，
    #     于是一次点击是「展开」而不是「折叠」⇒ 后面三条全跟着错）。
    #     ⇒ 夹具必须**显式切到电脑版**：`setUIMode('desktop')`（产品自己的 API = 设置里点「电脑版」）
    #       ★再 `applyUIModeClasses()` —— `setUIMode` 本身**不调它**，少了这句 `.open` 与把手对齐
    #       都不会生效（首轮 `初始反白=False` 的另一半原因）。
    pg.evaluate("()=>{if(typeof clearAll==='function')clearAll();return true;}")
    pg.evaluate("""()=>{ if(typeof setUIMode==='function')setUIMode('desktop');
      if(typeof applyUIModeClasses==='function')applyUIModeClasses(); return true;}""")
    pg.wait_for_timeout(320)
    u19a = pg.evaluate("""()=>{
      var tg=document.getElementById('panelToggle'),pan=document.getElementById('panel');
      if(!tg||!pan)return {found:false};
      var cs=getComputedStyle(tg),r=tg.getBoundingClientRect(),pr=pan.getBoundingClientRect();
      return {found:true,display:cs.display,vis:(r.width>0&&r.height>0),
              isTouchUI:document.body.classList.contains('touch-ui'),
              folded:document.body.classList.contains('touch-panel-folded'),
              left:Math.round(r.left),top:Math.round(r.top),
              w:Math.round(r.width),h:Math.round(r.height),
              /* ★★R143-z：`wantT` 原来是写死的 34（= 旧 `.panel{top:24px}` + padding 10）。
                 本轮按用户要求「把右边的连同整个符号表上移使下拉按钮对齐」把面板 top 改成 **14**
                 ⇒ 把手落到 **24**。这里改成**从面板的计算样式推**（与产品 `alignPanelToggle`
                 同一真源），以后再调布局这条判据不会假红。 */
              wantL:window.innerWidth-24-10-44,
              wantT:(function(){var t=parseFloat(getComputedStyle(pan).top);return (isFinite(t)?t:14)+10;})(),
              panelOn:(pr.bottom>0&&pr.top<window.innerHeight),
              panelHidden:(pr.bottom<=0),
              tgVisible0:(r.width>0&&r.top>=0&&r.bottom<=window.innerHeight),
              openCls:tg.classList.contains('open')};}""")
    e19 = click("#panelToggle", "面板把手")
    pg.wait_for_timeout(520)
    u19b = pg.evaluate("""()=>{
      var tg=document.getElementById('panelToggle'),pan=document.getElementById('panel');
      var cs=getComputedStyle(tg),pr=pan.getBoundingClientRect(),tr=tg.getBoundingClientRect();
      return {folded:document.body.classList.contains('touch-panel-folded'),
              panelHidden:(pr.bottom<=0),
              panelBack:(pr.top>0),
              tgVisible:(tr.width>0&&tr.top>=0&&tr.bottom<=window.innerHeight),
              display:cs.display,
              openCls:tg.classList.contains('open')};}""")
    e19b = click("#panelToggle", "面板把手(收回去)")
    pg.wait_for_timeout(520)
    u19c = pg.evaluate("""()=>{var pan=document.getElementById('panel'),pr=pan.getBoundingClientRect();
      return {folded:document.body.classList.contains('touch-panel-folded'),
      panelBack:(pr.top>0),panelHidden:(pr.bottom<=0),
      openCls:document.getElementById('panelToggle').classList.contains('open')};}""")
    ok["U19"] = (u19a.get("found") and u19a["display"] != "none" and u19a["vis"]
                 and (not u19a["isTouchUI"]) and u19a["folded"] and (not u19a["openCls"])
                 and u19a["panelHidden"]
                 and abs(u19a["left"] - u19a["wantL"]) <= 1 and abs(u19a["top"] - u19a["wantT"]) <= 1
                 and u19a["w"] == 44 and u19a["h"] == 44 and u19a["tgVisible0"]
                 and e19 is None and (not u19b["folded"]) and u19b["panelBack"]
                 and u19b["tgVisible"] and u19b["openCls"]
                 and e19b is None and u19c["folded"] and u19c["panelHidden"] and (not u19c["openCls"]))
    print("U19★电脑版也有面板把手  : %s  电脑版(非touch-ui)=%s display=%s 可见=%s 尺寸=%sx%s"
          " ｜ 对齐第1行第4格: 实(%s,%s) 应(%s,%s) ｜ ★R136 初始=收起: folded=%s 面板移出=%s 未反白=%s"
          " ｜ 点→展开=%s 面板回位=%s 已反白=%s ｜ 再点→收起=%s 面板移出=%s 未反白=%s%s"
          % ("✅" if ok["U19"] else "❌", (not u19a.get("isTouchUI")), u19a.get("display"),
             u19a.get("vis"), u19a.get("w"), u19a.get("h"), u19a.get("left"), u19a.get("top"),
             u19a.get("wantL"), u19a.get("wantT"),
             u19a.get("folded"), u19a.get("panelHidden"), (not u19a.get("openCls", True)),
             (not u19b.get("folded")), u19b.get("panelBack"), u19b.get("openCls"),
             u19c.get("folded"), u19c.get("panelHidden"), (not u19c.get("openCls", True)),
             ("  异常=%s" % (e19 or e19b)) if (e19 or e19b) else ""))

    # ---- U20 ★★次级页**首次进入 / 返回后再进入**都要显示该物体自己的设置 ----
    #   ★为什么立这条：R133f 时 `_diag_r133f_fadebtn.py` 实测抓到一个**真缺陷**（当时自己引入的）
    #     —— `renderTrailPanel` 先建**游离**的 pane、再 `buildTrailPane(pane,ent)`，而
    #     `syncTrailPane()` 当时是从**整篇文档**按 id 找 `#tpane`/子控件 ⇒ 那个 pane 还没进
    #     DOM，`getElementById` 取到 null 直接 return ⇒
    #       ① 「是否消失」按钮的文案（唯一由本函数写的**动态**文案）**空着**（空盒子）；
    #       ② 其余控件显示的是**创建时写死的默认值**（`rng.value='1.6'` / 颜色取
    #          `TRAIL_CFG.color` / 线型无 `.act`）而不是该物体自己的设置
    #          ⇒ 「进一个已被单独调过外观的物体，看到的是默认值」= **陈旧面板**。
    #   ★★旧尺子为什么全绿：U4~U7 都是「点一下 → 立刻读」，那一刻 pane **已在 DOM 里**、
    #     且 `trailCfgWrite` 会就地同步一次 ⇒ 这条**初次渲染**路径根本没被激励过。
    #   ★R133g 入口变了（「就地展开」→「整面板切页」），但**这条真缺陷的风险一模一样**
    #     （`renderTrailSubview` 同样是「先 `buildTrailPane(pane,ent)` 再 `prows.appendChild(pane)`」）
    #     ⇒ 判据整体保留，只把动作换成「进入次级页 / `‹ 返回参数` / 再进入次级页」。
    #   判据（全部用户可见）：① 确实在次级页（`#ptrail` 不在文档里 + 有 `#trailback`）；
    #     ② `#tfade` 文案非空且与该物体**生效 fade** 一致；
    #     ③ 数字框 / 滑块 / 颜色 / 线型选中态 都与该物体生效值一致；
    #     ④ **返回再进入**后仍然一致（走的是重画路径）；
    #     ⑤ 页内除行标签外**没有任何整句说明文案**（L051：「没被要求的说明性文案一律不加」）
    #        —— 标签最长 4 字，故「非控件叶子文本长度 ≤ 4」即可钉住这条口径。
    #   ★判别力来源：夹具把四件控件**全部**设成偏离创建默认值（3.5 / #ff8800 / 虚线 /
    #     一直保持不消失）⇒ 任何「显示默认值」的实现必红。见 `_diag_r133f_panesync_ab.py`。
    pg.evaluate("""()=>{
      if(typeof closeParams==='function')closeParams();
      if(typeof clearAll==='function')clearAll();
      var o=shapeOutline('rect',430,240,150,150);
      var A=mkBoundary(o.pts,{shape:o.shape});
      A.trailOn=1;
      /* ★★四件全部偏离创建默认值（1.6 / #111111 / 无选中 / fade=true） */
      A.trailCfg={color:'#ff8800',dash:true,life:3.5,fade:false};
      window.__U=A; openParams(A); return true;}""")
    pg.wait_for_timeout(900)

    READ20 = """()=>{
      var pane=document.getElementById('tpane');
      var g=function(id){return document.getElementById(id);};
      var val=function(id){var e=g(id);return e?e.value:null;};
      var act=function(id){var e=g(id);return !!(e&&e.classList.contains('act'));};
      var leaf=[];
      if(pane){var all=pane.querySelectorAll('*');
        for(var i=0;i<all.length;i++){var e=all[i];
          if(e.tagName==='BUTTON'||e.tagName==='INPUT')continue;
          if(e.children.length)continue;
          var t=(e.textContent||'').trim(); if(t)leaf.push(t);}}
      var ft=g('tfade');
      return {paneOn:pane?pane.classList.contains('on'):null,
              ptrailGone:!document.getElementById('ptrail'),
              hasBack:!!document.getElementById('trailback'),
              fadeTxt:ft?(ft.textContent||''):null,
              life:val('tlifen'), slider:val('tlife'), color:val('tcolor'),
              dashAct:act('tlineDash'), solidAct:act('tlineSolid'),
              leaf:leaf, eff:trailCfgOf(window.__U)};}"""

    def _u20_ok(r):
        e = r["eff"]
        return (bool(r["paneOn"]) and bool(r["ptrailGone"]) and bool(r["hasBack"])
                and r["fadeTxt"] not in (None, "")
                and r["fadeTxt"] == ("逐渐变淡消失" if e["fade"] else "一直保持不消失")
                and abs(float(r["life"]) - e["life"]) < 1e-6
                and abs(float(r["slider"]) - min(8, e["life"])) < 1e-6
                and (r["color"] or "").lower() == e["color"].lower()
                and r["dashAct"] == bool(e["dash"]) and r["solidAct"] == (not e["dash"])
                and len(r["leaf"]) > 0 and all(len(x) <= 4 for x in r["leaf"]))

    def _u20_fmt(r):
        return ("次级页=%s（一级行已消失=%s 有返回键=%s）｜ 是否消失文案=%r（应 %r）"
                "｜ 数字框=%s 滑块=%s 颜色=%s ｜ 虚线选中=%s 实线选中=%s"
                " ｜ 非控件叶子文本=%s ｜ 生效值=%s"
                % (r["paneOn"], r["ptrailGone"], r["hasBack"], r["fadeTxt"],
                   ("逐渐变淡消失" if r["eff"]["fade"] else "一直保持不消失"),
                   r["life"], r["slider"], r["color"], r["dashAct"], r["solidAct"],
                   r["leaf"], r["eff"]))

    e20a = click("#ptrail [data-trailappear]", "外观(首次进入)")
    pg.wait_for_timeout(420)
    u20a = pg.evaluate(READ20)
    e20b = click("#trailback", "返回参数")
    pg.wait_for_timeout(420)
    e20c = click("#ptrail [data-trailappear]", "外观(再进入)")
    pg.wait_for_timeout(420)
    u20b = pg.evaluate(READ20)
    ok["U20"] = (e20a is None and e20b is None and e20c is None
                 and _u20_ok(u20a) and _u20_ok(u20b))
    print("U20★次级页显示该物体设置: %s" % ("✅" if ok["U20"] else "❌"))
    print("   ① 首次进入: %s" % _u20_fmt(u20a))
    print("   ② 返回后再进入: %s%s"
          % (_u20_fmt(u20b),
             ("  异常=%s" % (e20a or e20b or e20c)) if (e20a or e20b or e20c) else ""))
    pg.evaluate("()=>{if(typeof closeParams==='function')closeParams();return true;}")
    pg.wait_for_timeout(150)

    # ---- U12 ★物理模式没被写坏 ----
    MODE1 = pg.evaluate("()=>PHYS_MODE")
    ok["U12"] = (MODE1 == MODE0) and (MODE1 is not None) and (MODE1 != "")
    print("U12★PHYS_MODE 未写坏   : %s  初始=%r 现在=%r" % ("✅" if ok["U12"] else "❌", MODE0, MODE1))

    print()
    print("PAGEERRORS:", errs if errs else "无")
    allok = all(ok.values()) and not errs
    print("判据汇总:", " ".join("%s=%s" % (k, "✅" if v else "❌") for k, v in sorted(ok.items())))
    print("TRAIL_UI_ALL_OK: %s" % allok)
    b.close()
