# 录屏 → 逐帧视频 工具链（原名 `REPRO_TOOLING.md`）

> ★★**R140（2026-10-09）**：用户逐字「**那个 bug 复现台以后不要了，可以删了，以后就输出视频文件就行了**」
> ⇒ **录屏复现台 `bug_repro.html` 全链退役**（实现件移入 `backups/repro_removed_20261009/`）。
> 本文件主角随之改为**录屏 → 逐帧视频**（`_mk_bug_video.py`）。复现台章节（§五~§九）**冻结为历史**，
> 只在翻旧账 / 读 `_repro_loader.js`（它还在用）时看。
> ★历史日志里的旧名 `REPRO_TOOLING.md` 指的就是本文件（`2026-10-05.md`/`2026-10-08.md` 两处旧引用）。
> 正文索引 → `MEMORY.md` §0 ｜ `OPS.md` §A。

## 一、活文件 ← → 退役件（R140）

**活（视频链，别删）**

| 文件 | 作用 |
|---|---|
| `_mk_bug_video.py`（437 行） | 录屏 JSON → `bug_videos/<编号>.mp4`；末行 `VIDEO_DONE: True` |
| `_mk_bug_video_index.py` | 生成 `bug_videos/index.html` 逐条点播页 |
| `_tmp_vid_pick.py` | 挑「有录屏且未『已修复』」的条目 |
| `_repro_loader.js` | 场景重建器（`SB.build` / `buildFrame` / `replayEvents`）—— **唯一去处 = 自建页** |

**退役（`backups/repro_removed_20261009/`）**

- 本体：`bug_repro.html`（4 623 114 B）/ `_mk_bug_repro.py` / `_repro_ui.js` / `_repro_data.js` / `_mk_repro_data.py`
- `probes/` 17 个复现台专属探针 ｜ `investigation/` 6 个调研脚本 ｜ `repro_checklist.md`
- golden `1791043250702.mp4` / `1791127892592.mp4` ｜ `index_before_fromrepro.html`

★★**R139 那条高价值提醒随复现台一起退役**：`#panelToggle` 在**黑洞在场期间被刻意锁死**
（`if(trayLocked)return;`）⇒ 复现台里 `_unfoldDock()` 会**静默失效**。
★**视频链根本不用 `_unfoldDock()`**（只 `SB.setUIMode('desktop')`，见 §三）—— 别把这条坑照抄到视频路径上。

### 自建页 `build_page()`

- = `index.html` **原字节** + 注入一段 `_repro_loader.js`（锚点 = **最后一个** `</body>`），
  `pg.set_content(page, wait_until="domcontentloaded")`，**不落盘**（不再有 `bug_repro.html` 中间产物）。
- **故意不带** `_repro_ui.js`（复现台交互层，用不上）、**不带** `_repro_data.js`
  （`buildFrame(sc, frame)` 吃的是**外部传入**的 sc/frame；本工具直接读 `bug_reports/json/` 的原始帧，
  整条链**不经** `__REPRO_DATA`）⇒ 页面 **4.6 MB → 1.55 MB**。
- ★★**就绪判据随之换**：**不再等 `window.__rpReady`**（那是 `_repro_ui.js:603` 设的），
  改等 `() => !!(window.__repro && window.__repro.buildFrame)`。
- `JS_PREP` 里遮 `#rpPanel` 那两行**留着空转**（`if (rp)` 已兜住）—— 不是死代码，别顺手删。
- 注入手法与当年 `_mk_bug_repro.py` 同一套（`newline=""` 读、只在末尾 `rindex` 处切一刀），
  区别只是**不写文件**、且少注入两块。

## 二、★★CDP `Page.captureScreenshot` 不等 rAF（R140 查出的真 bug，别踩回来）

- **症状**：同一份页面**连跑两遍**画面有概率不同 —— 实测差异恒在**地线那一行**
  （**1461 px = 全画布 0.1759%**）随机翻转（旧路 17/83 帧、新路 43/83 帧不同）。
  一度被误判成「自建页改坏了画面」，查了三轮才定位。
- **真因**：Playwright `pg.screenshot` 内部会等到 rAF；**CDP `Page.captureScreenshot` 不等** ⇒
  在 `evaluate` 返回后立刻拍，有概率拍到**上一次合成**的帧。
- **修法**：`JS_STEP` 返回 Promise，`requestAnimationFrame` **嵌两层**再 `res(1)`。
  ★★**单 rAF 不够**（实测仍 17/83 帧不同）。
- **代价**：吞吐 **30 → 14.5 帧/s**（每帧多 ~33 ms）。**别为快删掉这两个 rAF** —— 删了就回到不确定。
- ★**等价性验收口径**（以后动渲染器照这个来）：① 同一份页面**各跑两遍**，两组 mp4 **逐字节一致**；
  ② 再用「**同一份** `index.html` + 全套注入 + `file://`」造**对照路**，两条路**互相逐字节一致**
  （实测 `1791043250702` 83/83、`1791127892592` 378/378）。
  ★**别拿 golden 当对照** —— `bug_repro.html` 内嵌的产品字节是 **pre-R137C** 老版本
  （与当前 `index.html` 差 **867 行**、`'待修复','机检:'` **0 处**、无 `REC_APP_VER`）⇒
  差异里混着**产品变更**，证明不了管线等价。

## 三、录屏 → 逐帧视频（主路径）

> 起因：用户「你那些 bug 复现台根本没法看出复现过程啊，你要不把那些录制的结果直接以视频的形式给我」。
> 复现台是**交互**的（要自己选、自己点、受命中率影响）；视频是**直接看**的。复现台已退役，视频是留下的那条。

### 为什么这条路是忠实的

录屏 JSON **本身就是逐帧状态序列**（`recSnap` 约 60fps 记全部体的 x/y/vx/vy/角度/质量、弹簧两端与锚定、
自由字母）⇒ 把它**一帧一帧重新搭出来再拍下来**，就是录屏当时画面的最忠实还原。
**不依赖事件回放、不受命中率影响**（复现台那条路受，见 §五「回放靠谱度」）。

工具：`_mk_bug_video.py`（渲染）/ `_mk_bug_video_index.py`（生成 `bug_videos/index.html` 逐条点播页）。

### 抓帧方式：★量测选型（别再退回老路）

| 方式 | 吞吐 | 结论 |
|---|---|---|
| 只拍 `#cv` 的 `toDataURL('image/jpeg')` | — | **不可行**：纸色是 CSS 画在 `body` 上、`#cv` 自身透明，丢 alpha ⇒ **全黑** |
| 页内合成 + 手绘 `.char` | 156.9 帧/s | 快，但**丢工具/面板图标**（那是 CSS 画的 `svg/path`）⇒ 不采用 |
| Playwright `pg.screenshot(clip=…)` | 18.5 帧/s | 可用，慢 |
| **CDP `Page.captureScreenshot`（选它）** | **30.1 帧/s** | 与上面**产出逐字节相同**（md5 `d45136219b`）⇒ 白拿的提速 |
| 同上 + §二 的双 rAF（**R140 起是它**） | **14.5 帧/s** | 慢一半，但**确定**（见 §二） |

- ★★**必须整页截图、裁到画布**（`clip=0,0,meta.W,meta.H`）：`.char` 字母/公式/工具图标是 **DOM 层**，
  画布里根本没有 ⇒ 只拍 canvas 会**静默漏掉字母层**（首版就漏了该场景的 `M/M/a`）。
- ★★**视口必须 = 录屏 `meta.W×meta.H`**：产品 UI 全是 `position:fixed` 按**窗口**定位 ⇒ 视口对齐时
  工具条/dock 才落在与当时**一致**的位置。（构造函数里 `max(W,640)/max(H,400)` 只兜极小画布。）
- ★**必须 `#rpPanel.style.display='none'`**（复现台自己的面板不属于录屏）；产品原生 UI（`#tools`/`#panel`）**保留**。
  ★R140 起自建页无 `#rpPanel`，这行空转。
- ★`SB.pause()`（`TIME_SCALE=0`）冻结物理，否则 Matter 抢位姿；逐帧 `SB.buildFrame({meta},{…})`
  后必须**同步** `syncGlyphs()` + `render()`（`buildFrame` 只改数据不重绘）。
- ★**`window.SB = window.__repro`**：`var SB` 是 IIFE 局部名，全局取不到（踩过 `ReferenceError: SB is not defined`）。
- ★**`init` 语义字段回填**：`mem/mMul/muf/rad/nm/shp/ptsF/cl` 只在 `REC.init` 里 ⇒ 按体 `i` 补进每一帧
  （`ptsF` 全量顶点在缺 `pts` 时也补），否则物理身份丢失。

### 编码三坑（都踩过）

1. ★★**H.264+yuv420p 要求偶数宽高**，录屏画布高**经常是奇数**（实测 1912×1075）⇒ `Error while opening
   encoder ... width or height`、**一帧都没写出去**。无条件挂 `-vf scale=trunc(iw/2)*2:trunc(ih/2)*2`。
2. ★★**慢放的正解是把「输入帧率」设成目标帧率**，不是给输出挂 `-r`：`-r` 是**重采样** ⇒ 60→30 会
   **丢一半帧、时长不变**（踩过：半速版反而只有 437 帧/14.5s）。时长恒 = 帧数 / `-framerate`。
3. ★**`pix_fmt` 会是 `yuvj420p`**（JPEG 全范围）⇒ 加 `-color_range tv` 才回标准 `yuv420p`；
   实测颜色不失真（均值 `[242.83,239.89,232.99] → [242.80,238.86,233.00]`，`maxdiff 21` 全是有损压缩）。
4. ★★**「原速」的帧率口径必须用「平均」间隔，不能用「中位」间隔**。
   录屏帧间隔本身有**抖动**（同一条里 60fps 与 85fps 混着）⇒ 中位只反映「最常见的那个间隔」，
   成片会整体偏快或偏慢。**实测最近 30 条里 7 条偏差 >2%**（最大 −25.6%：源 17.10s 的条成片只有
   12.72s；另一条 +18.7%）；改用 `fps = (帧数-1)/总时长` 后 **100 条实测偏差全 <0.1%**。
   中位只在 `span<=0` 或均值落在 `[5,400]` 外时兜底。
   ★**验收判据**：`|成片时长 − 源时长| / 源时长 < 2%`（渲染器把 `dev_pct` 写进 `_index.json`，可直接查）。

### 性能与口径

- 长边限幅 `--scale N`（默认 **1280**，`--scale 0` = 原尺寸，**永不放大**）走 `clip.scale` 让**浏览器侧降采样**
  ⇒ 截图+编码像素量一起降。实测 1912×1075：原尺寸 **20.0 帧/s** → 限 1280 **28.5 帧/s**。
- ★**画布尺寸跨度极大**（实测 355×450 ～ 2552×1308，118 条里 60 多种组合；2 条 `meta` 无 W/H 走 1280×720 兜底）。
- 全量 103 条 = **156081 帧**（帧数分布 `≤100:7 / 101-500:18 / 501-1200:31 / >1200:47`，最长 5400 帧）。
- 命令：`python _mk_bug_video.py <编号…> [--scale N] [--fps-out N] [--q N] [--max-frames N]`
  ｜`--all` / `--list` / `--skip-existing`（断点续跑）；末行 `VIDEO_DONE: True`。
- 输出 `bug_videos/<编号>.mp4` + `_index.json`（账，可续跑合并）；中间帧默认**用完即删**。
- ★★**索引页只列「磁盘上真存在」的成片**（R140 修）：`_index.json` 是**渲染器的账**，它**不保证**
  mp4 实体还在（实测账 32 条 / 磁盘 27 个 ⇒ 5 个点开是空的播放器）。现按 `os.path.isfile` 过滤，
  「幽灵条」在控制台点名、不进页面；页首计数也改用**实际列出**的条数。

### ★★固有限制（必须向用户交代，别让视频背锅）

`recSnap` **不记录**：粒子、射弹、尘、火花、光环、**黑洞**、轨迹、墨迹（笔画）。
⇒ **黑洞类/爆炸类的「主角」在视频里不会出现**（见 §六「黑洞类反馈的固有限制」）。
视频只还原**被录到的**体/字母/弹簧。索引页对这类条目标「主角不在录屏里」。

---

# 以下为复现台历史（R140 已退役，冻结留档）

> 只在两种情况下需要读：① 翻旧账；② 读 `_repro_loader.js`（63 KB，**仍在用**）时理解它为什么长这样。
> 复现台那套交互/命中率/UI 的口径**不会再演进**。

## 五、复现台组成（历史）

- 成品 = `index.html` **原字节** + 三个注入 `<script>`（组装器 `_mk_bug_repro.py`，锚点 `</body>`）；
  `index.html` **只读禁改**（生成前后复核 md5）。44 条逐条「选一种就复现一种」。
- 组件：`_repro_data.js`（790KB，生成器 `_mk_repro_data.py`）/ `_repro_loader.js` / `_repro_ui.js`。
  预览：`python -m http.server 8792`（`file://` 也能双击直接用）。
- 架构：`window.__repro`（别名 `SB`）= 场景注入器；`window.__REPRO_DATA` = 抽稀后的 44 条场景。
  `SB.build(sc)` / `buildFrame(sc,f)` 按录屏帧重建世界；`SB.replayEvents(sc)` 按事件表重放输入。

## 六、硬坑（踩过的，仍适用于读 loader）

- ★★**`refresh(B)` 对 W 体是致命雷**（产品 9596 自写「**不能** refresh(B)」）：5961 `layoutField` else 分支
  5501 写 `B.glyphs=[B.fg]`，W 体 `fg=null` ⇒ `glyphs=[null]` ⇒ ①`syncGlyphs` 每帧读 `null.dead` 报错；
  ②**`clearAll()` 也在 10411 崩** ⇒ 清场失效、场景串味。**只对 T 与场源体 refresh。**
- ★★**`clearAll()` 是清场唯一真源**（10376~10460）：`killLetter+removeMatterBody+bodies.splice`、
  `Composite.clear(MW.wLayer,false)`、**清世界全部 Constraint**（R110：铰链真 Constraint 只能这样清）、
  `freeL/formulas/particles/rings/sparks/BH_MERGE/BH_FINALE`、面板单例归位+清克隆、`sortPanel()`、`bossAbort()`。
- ★★**速度换算 `VK = 1`**（实测钉死，别用 timeScale 推导）：`recSnap` 记 `vx=mb.velocity.x*60`，
  `setVelocity(mb,{x:vx/60})` 恰好还原（`1791127892592` 首帧 6413.66 → 装载后 6413.6600227327335）。
- 回放必须 `TIME_SCALE=0`（产品 18910 `dt=dtReal*TIME_SCALE`），否则 Matter 抢位姿。
- ★`resize()` 会按 `H*0.8` 推 groundY ⇒ **必须锁住**（摘掉产品 resize 监听换自己的），
  并优先用录屏 `meta.groundY`（真实值，如 960×600/gy=480）。
- ★体检必须**延后一帧**（`rAF` + 令牌；`.char` 字母层渲染完再量），否则同场景两次差 12 个（22 vs 34）。
- ★回放期间复现台自己的面板要 `panelTransparent(true)`（`pointer-events:none`），
  否则 `elementFromPoint` 被它吃掉。

## 七、数据（历史）

- 44 条 **59105 帧 / 52.2MB** → 抽稀 **790KB**。
- 可重建性：**24 条有真体 / 10 条只剩字母 / 10 条全空** ⇒ 空场那批只能靠「操作回放」。
- 事件压成 `[t,ty,x,y,btn,elIdx]` **六元组** + 场景级 `els` 名字典 ⇒ 9566 条仅 200KB。
  **`btn` 必须在位（0=左键）**，丢了它「右键 → 参数菜单」整类流程回放不出来。
- ★★**「回放操作」靠谱度必须实测、不能靠标签猜**：正解 `SB.hitProbe`（每个 (x,y) 真喂
  `elementFromPoint`，与录屏 `el` 比 tag+id）。**实测 44 条：1 条 ≥95% / 10 条 60~95% /
  30 条 <60% / 3 无事件**；miss 几乎全是 `CANVAS#cv`。
  ★**产品外框按窗口定位、画布按录屏尺寸** ⇒ 命中率随窗口变（`1791079470959` 2560 下 0%）。
  早先用「tag≠CANVAS 算外框」估出「44 条里全画布 0 条」，**是错的**。
- ★★**「位置离谱」的体多半不是复现器的错**：`1791083198360` 的 `b6` 在**原始 frame 0** 就
  `x=-1.23e7 / vx=-238121`（被赋 m 后飞出）⇒ 那是 bug 现场。UI 有「越界体提示」。
- ★全量命中率扫描：`_rp_hitscan.py` → `_rp_hitscan.json`（**旧口径，已过期**，见 §九 末）。

## 八、黑洞类反馈的固有限制（★仍成立，视频同受此限）

- ★★**黑洞不进录屏**：`recSnap` 的 `if(!mb&&!_isRod&&!_isField)continue;` ⇒ 黑洞（`kind=null`、
  无 `mb`、非 rod/field）**从不被记录**。造洞后直接调 `recSnap()` 得 `bs:[]`（已实测）。
  ⇒ 黑洞类反馈**只能靠「操作序列 + 残局」判**，无法自证洞数。

## 九、关键原语与 R132-10q/r 定稿（历史）

**关键原语（全在 `window`）**：

`mkBoundary` / `buildMatterBody` / `shapeOutline` / `makeSpring` / `makeRope` / `makeHinge` /
`placeDevice` / `spawnField` / `freeLetter` / `placeLetter` / `refreshSpringGeom` / `resize`。
指针坐标产品直取 `e.clientX/clientY`（`6939/7138/7154/7235/7449`），画布固定视口 (0,0)。

**R132-10o 定稿**

- ★★**单黑洞门控已堵**：产品 `refresh(B)` 里的「是否已有洞」判据原为 `_B2.bh.stage>=1`，而新生洞
  在 `stage:0` 停留 **0.8s**（`stepBlackHole` 的 `k=bh.t/0.8`）⇒ 那段窗口里连放两个史瓦西公式会出 2 个洞
  （用户 bug `1791077880063`）。改 `_B2.bh && !_B2.bh.dead && !_B2.dead`（**`!dead` 是保险丝**，
  防残留标志位把后续黑洞永久挡死 —— R131-44 坑）。修前 0/100/300/500ms → 2 个洞；**修后 0~4000ms 全只出 1 个**
  （`_diag_r132_10o_bhgate.py`，10 个间隔）。反向锁：`clearAll()` 之后还能再造（`_verify_r132_10o_fixlist` G2）。
- ★**设置面板「Bug 修复列表」**：`#bugfixbtn` → `#fixmask`/`#fixbox`；5 列 `编号/提交时间/名称/状态/备注`，
  数据 `BUGFIX_LIST`；★**提交时间从编号（毫秒时间戳 UTC）+8h 现算**，走 `getUTC*` ⇒ **与本机时区无关**。
  数据生成器 `_gen_bugfix.py`；验收 `_verify_r132_10o_fixlist.py` **17 条**，**已挂 CORE**。
  ★量「面板里的东西」前先确认面板是开的（U1 假红教训）。
- ★**D3 尺子的验牙变异体**：`_mk_mut_r101.py` 新增 key `stiffspring`（弹性项 ×100）⇒ **只有 D3 红**
  （稳态 d=89.248，下垂 9.25px），其余 39 条全绿；已登记进 `_mk_mut_r101_sweep.py` 的 CASES。
  ★同一次运行里**旧判据读到「末=111.901 > 100」⇒ 旧判据抓不住它**（既 flaky 又瞎）。
  ★★**`_mk_mut_r101.py` 的老 key 会过期**：`norope` 已 MISS（`ropeSolve` 调用点被重构）⇒ 用前先看
  `rep()` 是否报 `!! MISS`（命中 0 次时脚本 `sys.exit(1)` 且**不写文件**）。
- ★D3 波形留档：`_diag_r101_d3wave.py`（12s 全程时序 + 分窗统计 + 峰值定位）。

**R132-10q 定稿：事件回放改口径（否决「按坐标 elementFromPoint」老口径）**

**症状（用户 2026-10-06 原话）**：「bug 回放文件里面没有一个 bug 的复现和录屏成功演示了的」。

**实测两条独立原因**（`_diag_rp_ui.py`，窗口 1600×1000）：

| 原因 | 证据 |
|---|---|
| ① 打开只搭**静帧**，动态要手动点「回放操作」 | `_diag_rp_ui.json` 里 `live` 读数不动（如 `1791079470959` = 体0·最大速率0） |
| ② 事件 (x,y) 是**录屏那一刻的 `window.innerWidth/Height`**（= `meta.W/H`），产品 `#tools`/`#panel`/`#trash` 都是 `position:fixed` 按**本机窗口**定位 ⇒ 复现台窗口不同则 `elementFromPoint` 全落到 `CANVAS#cv` | 三例实测 `hitProbe`：`1791083198360` **0/6**、`1791079470959` **0/220**、`1791127892592` **0/30** |

**修法**（`_repro_loader.js`，`bug_repro.html` 重建后生效；`index.html` 只读字节未变）：

- 新增 `resolveTarget(e)`：正则 `/^([A-Za-z]+)(#[A-Za-z0-9_-]+)?(\.[A-Za-z0-9_-]+)?$/` 解析 `[类型, id, cls]`；
  `querySelectorAll` 命中多个时**取离录屏点最近且可见的那个**。
- ★★**「画布系」必须显式排除**（这些元素位置=画布坐标，录屏坐标本来就能命中，按名字反而不准）：
  `tag ∈ {CANVAS, SVG, PATH, BODY, HTML}`、`cls==='char'`、`id==='cv'`、**`!id && !cls`（裸标签）** ⇒ 返回 `null` 走坐标兜底。
  （静态真源：`.cv/.char/.ground/.shadow/.handle/.ring/.fresize/.arknob/.rodlen` 都是 `position:fixed;left:0;top:0`。）
- `SB.evPoint(e)` 统一出口：**按元素名解析成功 → 返回该元素此刻盒子中心**（`byName=true`）；`SKIP_SEL=['#recbtn']`
  → `skip=true`（**刻意不点 `#recbtn`**：在复现台里点它会真的开始/停止录制并导出文件）；否则退回 `elementFromPoint(录屏坐标)`。
- `SB.hitProbe` 与 `SB.replayEvents` **共用同一条 `SB.evPoint`**；`skip` 单独计数、**不进分母**（`den = n - skip`）。
- UI 文案（`_repro_ui.js`）：删掉「把浏览器窗口调到 W×H」的误导提示与粗筛告警，命中率按 `hit/(n-skip)` 报。

**全库 44 条操作点目标元素分布**（`_diag_rp_data.py` 实测，样本量足够大）：
`CANVAS#cv.cv 4636`、`DIV.char 2224`、`svg 319`、`BUTTON.tbtn 299`、`DIV#trash.trash 288`、`BUTTON#recbtn.rbtn 240`、
`DIV.srow 156`、`DIV#smenu.smenu 92`、`SPAN.fmname 79`、`DIV#smask.fmask 69`、`path 63`、`BUTTON#sclose.fmclose 52`、
`INPUT 46`、`DIV#dsub.tsub 46`、`DIV#rodh0.rodlen 42` …
⇒ 画布系（`CANVAS/char/svg/path/INPUT`）合计约 **7290/9566 ≈ 76%** 走坐标兜底，其余 ~24% 靠名字找回。

★`_rp_hitscan.py` / `_rp_hitscan.json` 是**旧口径**的产物，已过期，别直接引用；要用先按新口径重跑。

**R132-10r 定稿：真回放体检 + 四类落点修复（静态 72.6%→73.5%，动态 76.8%→85.7%）**

**★★方法论教训：静态体检只是下界。** `hitProbe` 把 220~2101 个事件**都拿到同一个冻结状态**上判 ⇒
天然低估三类（全部实测）：① 拖拽串里「被拖着的字母」静态时还在面板格子里；② 右键公式菜单
`SPAN.fmname`/`BUTTON.fmitem` 静态时压根不在 DOM（菜单没开）；③ 面板开关状态。
⇒ 新增 `SB.replayProbe(sc,speed)`（`SB._evHook` 挂钩）**照原速真跑一遍**，每个事件在**派发那一刻**
记落点分类。实测 `1791105218810` 静态 27% → 动态 79%、`1791091207019` 静态 39% → 动态 76%、
`1791090033321` 静态 83% → 动态 98%。**两套读数都留档**（静态 = 下界，动态 = 真值）。

**四类修复**（`_repro_loader.js`）：

1. `CHROME_SEL` + `withChromeOff(fn)` + `hitTest(x,y)`：取点前把产品外框 `pointer-events:none`
   （**只影响命中测试**，`dispatchEvent` 照旧能打到被关掉的元素）。复现台自己的 `#rpPanel` 由
   `SB.panelTransparent(true)` 单独关。
2. `FAMILY_TOL={'DIV.char':48}` + `nearestFamily`：画布层同名最近元素认领，**只认 `position:fixed` 的
   `.char`**（`.panel .char` 是 static，按坐标比会认错人）。
3. `MAP_SEL` + `walkRules/anchorOf/anchored/shiftOf/claimByRecBox`：**★★判锚定必须读样式表声明值，
   不能读 `getComputedStyle`** —— `#panel` 声明 `top:24px;right:24px`，但计算样式的 `bottom` 返回
   **used 值 `710px`** ⇒ 被误判成下锚定 ⇒ 盒认领全灭（修后 `1791091207019` 的 `DIV.char` 认领 0→224）。
   认领规则：取「包含该点且**面积最小**」的固定定位箱；坐标换成映射后的（减去平移量）。
4. ★★**画布本体直取**（`CANVAS#cv.cv`，全库第 1 大目标 4636 点）：`setCanvas` 把 `#cv` 压成 `meta.W/H`，
   而复现台窗口尺寸是另一回事 ⇒ ① 录屏里指针被拖到窗口边缘外（坐标 > `meta.H`）⇒ 点落在画布矩形外
   ⇒ 返回 `BODY`（实测 `1791077092470` 6/11、`1791087524346` 21/239）；② `meta` 更大时坐标落在视口外
   ⇒ 返回 `null`。**产品读的是 `clientX − cv.rect.left`，画布 rect 就是 `meta` 尺寸 ⇒ 录屏坐标原值才是
   那一刻真实的画布坐标**，既不该钳制也不该映射 ⇒ 直接派发给 `G.cv`（新增 `kind:'self'`，探针单列 `本体`）。

★★**复现台默认跑成「触屏版」**（★**此条已被 R136 加强**）：`UI_MODE='auto'` 而 `isTouchDevice()` 在 Chrome 桌面**恒真**
（`window.ontouchstart` 始终存在）⇒ `body.touch-ui.touch-panel-folded` ⇒ `#panel{transform:translateY(-110%)}`
⇒ 实测 dock 盒跑到 **y=−269**（面板字母 = 全库第 2 大目标，全在屏幕外）。修：`SB.uiMode='desktop'` +
`buildFrame` 里显式 `SB.setUIMode()`，UI 加 `#rpUIMode` 下拉框。★`uiTouch()` 其余 13 处调用都还要求
`e.pointerType==='touch'`，而回放合成的是 `pointerType:'mouse'` ⇒ 换模式**不改变画布指针语义**，
只影响面板折叠/悬停提示。
★**视频链只做 `SB.setUIMode('desktop')`，不做 `_unfoldDock()`** —— 视频的视口就设成录屏 `meta.W×meta.H`，
面板态按录屏当时的实际状态走（这正是「忠实还原」要的）。

**验收链（历史，脚本已随复现台退役）**：静态 `_tmp_rp_sweep.py` → 动态 `_tmp_rp_dyn.py 3` →
视觉 `_tmp_rp_shot.py` → 专项 `_tmp_rp_canvas.py`/`_tmp_rp_pos.py`/`_tmp_rp_ui.py`。

**★剩余未中的诚实归因**（1144 个，10r 时）：
- `DIV.char` ≈443：拖拽串里被拖着的字母 + 面板格子字母（靠 `claimByRecBox` 部分救回）；
- `svg`/`path` ≈400：工具条/面板的**裸标签图标**（录屏无 id/class），只能靠录屏盒认领；
- `SPAN.fmname 95` / `BUTTON.fmitem 49` / `SPAN.fmnote 21` / `SPAN.mth 20`：右键公式菜单子项，
  **菜单没被打开**（链式失效：打开菜单的那条 `menu` 事件本身未命中）；
- `INPUT 46`：参数面板输入框；`hid`（元素此刻不可见）那一类**不进分母**。

**★★「录屏首帧就远在画布外」全库 4 条**：`1791083198360`（W#6 circle `x≈−1.5e7`）/ `1791090033321` /
`1791086366554` / `1791088164137`，判据 `max|x|>3W || max|y|>3H`。**复现台忠实保留这些数值**
（`_tmp_rp_pos.py` 实测重建后 `#6` 仍在 `x=-15453032`、`y=1529594`）⇒ 画布上看不到它们，
用户会误以为「复现台建错了」。UI 已在 `fillInfo` 里加提示（`outN`）。
★看 `1791083198360` 的截图别认错：**挂在弹簧上的那个「球」是 `#7 ring`，不是飞出去的 `#6 circle`**。

### R136 连带（历史）

- ★★**`SB.uiMode="desktop"` 从 R136 起不再足够**：R136 把 `touch-panel-folded` 改成**两版出生都带**
  ⇒ 电脑版也默认收起 ⇒ `#panel` 跑到 **y=−269**；面板里的字母（全库**第 2 大目标 `DIV.char`**）
  整体认领失败 ⇒ 静态体检 **73.5% → 68.2%**。★**静默**：不报错、不崩，只掉命中率，极易被误读成
  「数据同步坏了」。
- **修法（`_repro_loader.js`，产品零改动）**：新增 `SB._unfoldDock()`，借**产品自己的把手**
  `#panelToggle` 的 `click()`（产品内 `classList.toggle("touch-panel-folded")` + 同步 `.open`），
  **不手改类名**（避免漏掉副作用）；**仅在 `uiMode==="desktop"` 下调用**。
  实测 `fixPanelSlot()` **不读折叠态** ⇒ 摘掉类即可，无需别的补偿。
  ★**R139 起 `#panelToggle` 在黑洞在场期间被锁死** ⇒ 这条修法对含黑洞的场景**静默失效**（同型坑）。
- ★**定位手段**：`_tmp_rp_sweep.py` 的 `ALT` 参数（传旧成品做**负对照**，同尺量两版）；
  `_tmp_rp_cmp.py` 同编号量双版的 `hitProbe` + 现场 DOM ⇒ 一眼钉出 `y=−269 vs 24`。
- ★★**方法论**：静态命中率突然整体下滑时，先做「**两版各自跑两遍**」把「是不是噪声」锁死
  （实测新 103/103、旧 44/44 **逐条完全一致** ⇒ 确定性差异），再去 DOM 里找机制。
  **不许**拿聚合数字（如「65.8% 那批偏低」）当结论。
- 修后：全库 **74.0%（16280/22009）**、`pageerrors=0`；仅 5 条与旧版小幅不同且**全是变好**（+1~+8）。

**收录口径（历史）：全部录屏 − 已修复 = 118 − 15 = 103 条**

- **排序真源 = 编号本身**（13 位毫秒时间戳 UTC）升序——**不读任何手抄时间列**。
  展示用北京时间 = 编号 +8h 后走 `getUTC*` ⇒ 与本机时区无关。
- **「已修复」真源** = `_bugfix_list.js.txt` 里 `var BUGFIX_LIST=[...]`，是 **JS 单引号字面量** ⇒ 必须
  `ast.literal_eval`（`json.loads` **必崩**）。★**R140 后视频链沿用同一口径**（`_mk_bug_video_index.py` /
  `_tmp_vid_pick.py` 都读这份）。
- **判读来源三级回退**：`_bug_notes.NOTES` → `bug_reports/bug_list.md`（8 列表）→ 录屏 JSON 自带 `desc`。
  ★**口径不动：`ex` 原样搬，绝不把机器预筛升格成人工判定**。
- ★★**`acts` 只能从旧成品回收**：第一批的「人话操作序列」是当年 `_buganalysis.json` 算的，
  **而该文件后来被第二批数据整体覆盖** ⇒ 重算不出来，`load_old_acts()` 直接读旧 `_repro_data.js` 的
  `scenes[*].acts`。**丢了就是第一批 41 条操作序列整栏静默变空**。★R140 起 `_repro_data.js` 已退役
  ⇒ 这份「操作序列」在**视频链里不再需要**（视频不吃 `acts`）。
- ★**组装幂等**：`_mk_bug_repro.py` 连跑两遍 md5 必须一致（实测 `53dfc6e1849e1d4f00dc0b3fd11c8071`，4705792 B）。

### ★R140 数据源切换（复现台退役的连带改动，已验）

- `_mk_bug_video_index.py`：**不再读 `_repro_data.js`**（3 MB），改读一手来源 ——
  `bug_reports/json/*.json` 的 `desc`/`rec.frames` + `bug_list.md` 第 7 列「是否存在」当 `judge`。
- `_tmp_vid_pick.py`：整篇重写，同理。
- ★**索引页归一化（顺带修好）**：旧路 `desc` 走 `a.get("desc") or raw.get("desc")` 归一化**丢过值**；
  改读一手后那 1 条 `（无描述）` **还原成真实 desc**。
- 实测：默认模式 **32 条**；`--all-103` **103 条**（旧基线 102 条 ⇒ 多出的正是上面那条归一化差异，
  抽查 `1791267272540` 判定 `疑似存在`，与 `bug_list.md` 一致 ⇒ **是修好、不是回归**）。
- ★★**`_bugfix_list.js.txt` 必须 `ast.literal_eval`**（单引号 + 备注里有中文引号/撇号，
  `replace("'",'"')` 会踩雷）。

### ★★R143-t 两条硬结论（都实测过，别再踩）

1. **录屏的 `fl`（自由字母）是按需写的** —— 只有变化时才带这个键。
   实测 `1792157366474`：3456 帧里**只有 186 帧**有 `fl`（5%）；`1792159017422` 255/2827（9%）。
   而 `buildFrame` 只吃单帧 ⇒ **其余帧上字母根本不存在**，视频里整段看不见 `m`/`g`。
   ⇒ `render_one` 里按「沿用上一次见到的 `fl`」补齐（空列表不会被写进帧，所以"删除"由更短的列表表达）。
   ★**20 条新一轮里有 6 条受影响**；另 8 条从头到尾 0 帧带 `fl`（那些条本来就没自由字母）。
2. **参数面板可以回放**，不用新的录制数据：面板内容是**物体状态**现算的，
   缺的只有「什么时候、对哪个点开的」—— 这两件事在 `events` 里（`menu-item`+txt=参数 / `pclose`）。
   落点：`_mk_bug_video.py` 的 `panel_plan()` + `JS_STEP` 每帧调 `SB.ctxAt()` → `openParams(B,L)`。
   ★**坑①**：每帧重新命中不行 —— 杆被改成 1px 后右键点不中它，面板停在旧值。
      ⇒ 开面板那一刻解析一次、记住**录屏编号**，之后按编号取（`SB.bodyByRec`）。
   ★**坑②**：坐标不能只认 `CANVAS#cv`（两条是在字母上右键的），也不能直接把「点参数」那一下的坐标当目标
      （那一下的坐标是**菜单项**的位置，下面什么都没有）。⇒ 取「最近一个**不在菜单上**的事件坐标」。
   ★**坑③**：右键点在字母上时，`#cv` 的命中链只找体 ⇒ 要扫 `ALL`（不是 `freeL`，那时 `freeL` 是 0 个），
      用字母自己的 `body`；没有体才 `promoteFreeLetter`。★扫之前必须先 `syncGlyphs()`（`wx/wy` 是它写的）。
