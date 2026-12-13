# game_mode —— 小游戏模式分叉（独立演进，不合并回主干）

> **版本管理（2026-10-22 起）**：本支线已纳入工作区根目录的 git 仓库，**改完请提交**，
> 不再靠 `cp` 备份。仓库位置、跟踪范围、回滚命令、换行坑 ⇒ 见 **`game_mode/GIT约定.md`**。
> 一句话：`git add game_mode && git commit -m "v7i-XX: …"`（在根目录执行）。

## 基线

| 项 | 值 |
|---|---|
| 分叉时间 | 2026-10-06 22:0x |
| 源文件 | `../index.html` |
| 源 md5 | `171a6e80a9c6c0e10da694d93076e0f3`（与 `../backups/index_20261006_post-pend6554.html` 一致，1381425 B / 19515 行） |
| 当前 md5 | `ff8d7b6fd60f8567a94dde244b46b5cb`（1355894 B / 20384 行）= **v7i-17 末态**，即**第四十一批**（2026-10-13，发射体存活超时强杀），见 **§五十五**。★本行于 2026-10-22 更新（此前一直停在 v7g 的 `0083727e`） |
| v7g 末态 md5（历史锚，勿当基线） | `0083727ec6154060fb981ea9586a0f3d`（1242601 B，★**已含第十三批 ~ 第二十三批 + v7d/v7e/v7f/v7g 四轮 + ★注释外移 269 块（见 §三十八）**：第十五批 → §二十九｜第十六批 → §三十｜第十七批 → §三十一｜第十八批 → §三十二｜第十九~二十一批（v5/v6/v7）→ §三十三~§三十五｜第二十二批（v7 追加）→ §三十六｜**第二十三批（v7b）→ §三十七**。<br>**第二十三批（2026-10-08/09，mv²/r「挂上后自己转」真因 + 修法，5 处 Edit）**：真因 = ω 的驱动量是 `sl.pull − sl.pullRef`（**指针到弹弓的绝对距离 − 挂上帧快照**）⇒ 指针**停在**比挂上点更远处（**完全不动**）时它是**恒定正值** ⇒ **匀速永转**（实测 S2：手不动 3.0s，`orb.spin` Δ=**4.31039**、ω 恒 2.09 ⇒ 就是用户说的「一直自己旋转」）。**先否掉三条候选**（都错）：① `pointer.x` 是 **getter**（`_pxRaw+CAM.x`）⇒ 相机何时更新都不漂；② 进 play 态的**前置条件**就是 `|CAM.x−slingT|<2` ⇒ 相机已到位；③ `tickOrbs` 背景自转 v7 已挡死。修法 = **手停即停**：`ω = sl.handV(px/s) × MV2R_HAND_OMEGA(0.004) × (1 + max(0,pull−pullRef)×MV2R_PULL_GAIN(0.006))`，`tickLoad` 改收 **`dt` 参数**算 `sl.handV`，**挂上帧重置速度基线**；★**发射初速不吃这套**（`sl.pull` 口径未动）。双版本标定：改前 **4.31039 FAIL** → 改后 **0.00000 OK**，且**手在动时两版都 >0**（旋转没被改死）。上一代 = `62fef063`（1674359 B / 23237 行）= v7 追加。<br>**第二十二批（2026-10-08，mv²/r 抓握点=圆心，1 处 Edit）**：画布命中扫描里那块"轨道中心命中区"**改成全状态通用**（`(B.x, B.y − orb.R)` 圆盘、半径 `R+10`），并**去掉对 `_orbitCx` 的依赖** —— 旧实现只在挂上弹弓时才有这块命中区，且 `_orbitCx` 从不清理（幽灵命中区）。上一代 = `5e3d2902`（1673018 B / 23224 行）= v7。<br>**第二十一批（v7，2026-10-08，9 处 Edit）**：① 新增 `sl.pullRef`（= 挂上那一刻指针到叉口的距离，只服务 mv²/r 旋转基线）② `tickLoad` 首次挂上分支 ③ `tryLaunch` 清理 ④ `pointercancel` ⑤ `tickOrbs` 关 `_ammoMv2r` 自转 ⑥ `loadPos()` 返回**指针位** ⑦ `tryLaunch` 去重复真源 ⑧ `tryLaunch` mv²/r 起点 ⑨ `gameTick` mv²/r 支路。**★核心 = 冷却期**：`CANCEL_CD=1.0`（时间下限）+ `REARM_R=LOAD_R+60=172`（滞回半径）+ `sl.disarm` —— **两道同时满足**才重新武装（`tickLoad` L20546-20552；取消路径写 `sl.cancelCD=CANCEL_CD; sl.disarm=true;` L20659-20660）。上一代 = `40aa940c`（1661627 B / 23107 行）= v6。<br>**第二十批（v6，4 bug + 4 删减）**：① mv²/r 不自动公转（`MV2R_BASE_OMEGA 2.5→0`）② 体停在弹弓中心 ③ m/M 取消发射后恢复原字号（新增 `downgrade(d)`，逆 `upgrade`）④ 取消冷却期（`sl.cancelCD=0.5`，**v7 已加强到 1.0 并补滞回**）⑤ 删右键字符菜单 ⑥ W 体参数只留 `wmass`（删 `wfrict/wbounc/wair`）⑦ 归档 12 支旧测试（32 → 20）。存档 `_backups/index_20261008_pre-v7_20261008_222854.html`。<br>**第十九批（v5）**：承第十八批 #72 之后的迭代修缮轮（mv²/r 旋转/蓄力口径 + 三角形密铺 + 用户 4 条 bug 反馈；中间态散在 `_backups/index_20261008_pre-tri-fix_*` / `pre-mv2r-fix3/4/5_*`）。存档 `_backups/index_20261008_pre-v6_20261008_214126.html`（`d73b6552`，1662685 B / 23115 行）。<br>**第十五批（2026-10-08，共 10 处 Edit）**：**第十五批（2026-10-08，共 10 处 Edit）**：① 右箭头与建造模式**解耦**（`navR` 只写 `CAM.mode='towerview'`，不再 `setBuildMode(true)`）② 托盘**锁成常关**（推翻第十批 ② 的"默认展开 + 可点开"）③ 爆炸后镜头**停 2.0s**（锚在爆炸那一刻，不是锚在"进入 peek 那一刻"）④ 爆炸半径 **300 → 180**。上一代 = `95b4ed35`（1631674 B / 22740 行）存档 `_backups/index_20261008_pre-batch15_95b4ed35.html`（★是第十五批**四条尺子共用的校准臂**）。<br>此前谱系：第四批 + §十七 + 第五批 + 第六批 + 第七批 + 第八批 + **第八批-续（第九批）** + **第十批：①弹丸瞬移 ②面板默认展开/可点 ③弹弓初始 3m+1M ④普通模式锁建筑 ⑤⑥建造模式 ⑦画笔快速填充** + **第十一批：①初始弹药镜像到弹弓左边 ②建造机位锚在"建筑出生的地方" ③画笔填充不再掉虚空（画迹松手即消失）④填充尺寸改「滑条 + 数字框」** + **第十二批：①画笔「多笔首尾相连成一个区域、闭合才填、一松手就重算」②填充块「无横向力却左右晃」的配对判据** + **第十三批：①画笔常驻 ②松手即闭合 ③垃圾桶拖动偏移 ④填充片自激炸开** + **第十四批：①画笔每笔各填自己那一笔（推翻 ⑫① 拼链）②堆叠摇摆「越摇越大」未复现 ③删净「高中/大学」物理模式 ④可发射的 mc²（另见 §二十八）**，见 §二十三~§二十八） |
| 上一代 md5（v7g 时代的上一代 · 历史锚，勿当基线） | `b9303c10763d4148a119f77f774638a4`（1590305 B / 22279 行）= **第十一批末态 = 第十二批起点**（存档 `_backups/index_20261007_pre-batch12_b9303c10.html`；★同时是 `_gm_q_filljit.py` 的**校准臂①**（P2 红：睡眠率 2%））。<br>**第十二批内的两代中间态**：`711cd51a`（1593227 B）= **② 已修、① 未做**（存档 `_backups/index_20261007_pre-b12a_711cd51a.html`；★是 `_gm_q_filljoin.py` 的**校准臂** —— 单笔语义下 J1/J2/J3 三条全红）；`e7db2837`（1600296 B）= **① 已落、那段已作废的注释还没订正**（存档 `_backups/index_20261007_pre-b12cmt_e7db2837.html`；★这一代当时**漏了 `cp`**，是靠 `_tmp_b12_restore_e7db.py` **逆替换逐字节复原**出来的，重建 md5 与记录值一字不差）。<br>第十二批的**变异体**：`_backups/_mut_nostackfrict_a.html`（1590494 B）= 把 `stepStackFrict` **整段短路**（★`_gm_q_filljit.py` 的**校准臂②** ⇒ 必须报 `FILLJIT_FAIL`；实测连跑 6/6 红）。<br>`786a4ddeaa27ddcab4546b7120ebbe9d`（1577867 B / 22131 行）= **第十批末态**（存档 `_backups/index_20261007_pre-batch11_786a4dde.html`；★同时是 `_gm_q_ammo.py`（弹药在右边）/ `_gm_q_fill.py`（四颗 `data-psize` 按钮 + 有笔画线）/ `_gm_q_camtower.py`（无 `towerAnchorX` 出口）三把尺子的**已知坏样本**）。<br>`7d4a1855fdffc2652ebc7b1a64f479b4`（1559506 B / 21899 行）= **第十批 ④⑤⑥ 之后、⑦ 之前**（存档 `_backups/index_20261007_pre-b10c7_7d4a1855.html`；同时是 `_gm_q_fill.py` 校准臂的"改前形态"样本 —— 那一代连 `#psub` 都还没有）。<br>更早（第十批内）：`009a5312`（1544800 B）= ③ 之后（`…_pre-b10c5_009a5312.html`，是 `_gm_q_build.py` 校准臂）；`e845247c`（1536704 B）= ①② 之后（`…_pre-b10c3_e845247c.html`；★它**已含 ② 的修复**，拿它当 ② 的红样本会假绿）。<br>再早：`31ccb323083ebc6074414b2470813305`（1533118 B / 21571 行）= **第十批起点** = 第九批末态（`…_pre-batch10_31ccb323.html`，是 `_gm_q_shotpos.py` / `_gm_q_panel.py` 校准臂）。<br>更早：`f2669bef79c08d3cdffc73c467631276`（1531059 B / 21551 行）= **第九批中间态**：`#35` 九处改动已落，但**还没修**回填出来的两条（`tickLoad` 顺序 / `shots` 重复入队）—— 存档 `_backups/index_20261007_mid-restfix_f2669bef.html`，是 `_gm_q_restreuse_cal.py` 的**"改后仍坏"校准样本**。<br>再早：`1b4f8f63bbda4169bbd34344d2995efb`（1522115 B / 21457 行）= **第九批动手前**（= 第八批末态：`#33` 粒子泛滥修复 + `#34` M 飞行中点屏分裂）。<br>再早：`5d26734a9db0040acec11df91bf7cd49`（1513659 B / 21345 行）= 第八批动手前（= 第七批末态）。★第七批 #29 的**口径被用户订正**（报的是"一直冒粒子"而不是"抖动"，见 §二十 开头的订正块 + §二十一）<br>再早：`cdb7fd775eb32e9417d584e503197c6f`（1504345 B / 21241 行）= 第七批动手前（= 第六批末态）；中间态 `6d24fcc788568d2a453cc4360a11586e` = 质量耦合已加、但命中流水还没记 `dv` |
| 增量（第二批） | +53182 B / +862 行，落在：① 第 518 行按钮区；② `shapeDefault`（15145）；③ `finishShapeDrag` 末尾（17809）；④ 文件尾新增玩法层 IIFE（19389 起，含 §5b 碎块 / §6 绘制） |
| 增量（第三批） | +27637 B / +351 行，落在：① §1 常量（`TOWER_GAP 560→1500`、`SHOT_KEEP/SHOT_BOUNCE`）；② §4 `impact()/stepShots()` 弹丸能量学；③ 新增 §6b 视角 / §6c 删边界 / §6d 铺地；④ §5b 碎块重写（辐射三角 + 本轮两处再修）；⑤ 拖动旋转关闭（`canRot66=false`）；⑥ §6 弹弓（删木结圆 + 抛物线瞄准串）；⑦ §9 启动改「延后到首帧建塔」 |
| 增量（第四批） | +18745 B，落在：① §1 无新增常量，但新增 `SHOT_TORQUE`；② §4 `shotVsBox()`（圆 vs OBB）**新增**、`stepShots()` 改**子步进**、`impact(B,P,C)` 重写；③ §6b 视角七态→**九态**（+`towerview/towerhold`）、跟随改**硬跟随**、`camSlingTarget()` 去单向锁；④ **新增 §8b 两侧箭头按钮**；⑤ **新增 `placeShot()`** 并接进 `gameTick`；⑥ §9 镜头从弹弓位起步 + resize 跟随；⑦ `window.__game` 增 `camSlingTarget/navInfo` 与 `stats.maxPen` |
| 增量（§十七 修复） | `21d81db0` → `80eaec06`：+3139 B，落在玩法层 ① 新增 `slingScreenX()/glyphScreenOf()`（见 §17.3）；② `loadPos()` 改**屏幕系**并接进 `tickLoad/tryLaunch`；③ `drawSling()` **回加 `CAM.x`**；④ `_gm_shot_sling.py` 改运行时读屏幕锚点 |
| 增量（第五批） | `80eaec06` → `f1575770`：+9047 B，**全部落在玩法层**：① §1 新增 `TUNE.smashK=1.35`，`V_SMASH` 改由 `V_SMASH_0*smashK` **派生**（999 → **1349**）；② 新增 `TUNE.smashKeep=0.72`；③ `impact()` 新增「**撞碎 ⇒ 只损动能、不反弹**」分支（原实现一律按 `SHOT_BOUNCE` 反弹）；④ **新增身份号 `_gidSeq`/`B._gid`**（修 `B.id` 对塔块恒 `undefined` ⇒ 十块共用同一个 `_hitSet` 键）；⑤ `markDoom()` 加 `_doomed` 去重门 + `impact()` 开头 `if(B._doomed)return;`；⑥ `shotVsBox()` 循环加 `if(B._doomed)continue;`；⑦ `stats` 新增诊断出口 `impLog[]` / `shotMaxX` |
| 增量（第六批） | `f1575770` → `cdb7fd77`：+11170 B / +130 行，**全部落在玩法层**：① §1 新增 `TUNE.shock=0.06`（撞碎冲量前传比例）；② **新增 `shockForward(B,P,C,v0x)`**（插在 `shotVsBox` 与 `impact` 之间）+ 常量 `SHOCK_NEAR/SHOCK_REACH/SHOCK_LAT/SHOCK_TAPER`；③ `impact()` 里 `var v0x=P.gvx;`（打折前取入射水平速度）与 `if(smashed)stats.shockN+=shockForward(B,P,C,v0x);`；④ `impact()` 位置修正 `rad+0.5` → **`rad-0.25`**（修「方块震动不停」的极限环，见 §19.1）；⑤ `stats` 新增 `shockN` |
| 增量（第七批） | `cdb7fd77` → `5d26734a`：+9314 B / +104 行，**全部落在玩法层**：① `impact()` 尾部 `shake()` 收进 `if(firstContact)`（修「M 压在方块上时**整个页面**持续抽搐」，见 §20.2）；② **新增 `pointer.sx`**（屏幕系 x 出口，`Object.defineProperty`）+ **拖动链路 6 处改读 `pointer.sx`**（修「相机运动期间拖字符偏移很远」，见 §20.3）；③ §1 新增 `SHOT_MASS/BLK_MASS/shotMass()/shotMassShare()`（质量与动量传递**唯一真源**）；④ `impact()` 的 `TUNE.knock` 与 `SHOT_TORQUE`、`shockForward()` 的 `TUNE.shock` **三处乘 `km`**（M⇒1.5，m⇒精确 1.0）；⑤ `stats.lastLaunch` 增 `mass/ke`；⑥ `impLog` 每行增 `dv/km`；⑦ `window.__game` 增 `shotMass/shotMassShare/SHOT_MASS` |
| 增量（第八批） | `5d26734a` → `1b4f8f63`：+8456 B / +112 行，**全部落在玩法层**：① `impact()` 里 `burstParticles(P.gx,P.gy,12,0.9)` **收进 `if(firstContact)`**，并把 `firstContact` 的计算**上移**到它之前（修「压在方块上**每帧爆 12 个粒子**」，见 §21.2）；② **新增 `splitShot(P)` + `SPLIT_ANG=18`/`SPLIT_N=3`**（插在 `impact` 与「5) 散架消失」之间）；③ **新增 `DD` 的 `document` 捕获 `pointerdown` 监听**（`e.target===cv/body/html` 才认，`TOOL.mode` 武装中不抢，成功才 `stopPropagation`）；④ `stats` 增 `splitN` + `lastSplit`；⑤ `window.__game` 增 `SPLIT_ANG/SPLIT_N/splitShot` |
| 增量（第八批-续 / 第九批） | `1b4f8f63` → `31ccb323`：+11003 B / +114 行，**全部落在玩法层**：① §4 新增常量 `SHOT_REST_V=40` / `SHOT_REST_T=3.0` + 助手 `flyingShot()`（"还在飞"的**唯一口径**，§22.4）；② `stepShots()` 落地滑停分支：`shots.splice(i,1)` → **`_rest=true` 留在队列里**（修「退场后丢相机补偿 ⇒ 跑屏幕右下角、不跟相机」，§22.2）；③ 出界回收分支同样改 `_rest`；④ `stepShots()` 循环头新增 **`_stillT` 静置计时器**（速度 < `SHOT_REST_V` 累计到 `SHOT_REST_T` ⇒ `burstParticles(14,1.0)` + `killLetter` 清场，§22.3），且 `grab.obj===P` 时不计时（手持不清）；⑤ 镜头 `case 'follow'` 的 `shots[0]` → `flyingShot()`；⑥ `splitShot` 取目标改为显式跳过 `_rest`；⑦ `tryLaunch()` 补 `L._rest=false; L._stillT=0;`（复用旧弹丸时清"停演"状态）；⑧ `stats` 增 `restGone`；⑨ `window.__game` 增 `SHOT_REST_T/SHOT_REST_V/flyingShot`；⑩ ★**回填**：`tickLoad()` 从 `stepShots` 之前 **挪到 `placeShot` 循环之后**（修"残弹拖回弹弓挂不上"，§22.5-①）；⑪ ★**回填**：`tryLaunch()` 在 `shots.push(L)` **之前**先把旧的同名对象摘掉（修"复用后同一对象在队列里两份 ⇒ 每帧积分两次"，§22.5-②） |
| 增量（第十批） | `31ccb323` → `786a4dde`：+44749 B / +560 行，分四段（每段一份备份，逐代互差 `+56/−10`、`+108/−0`、`+199/−24`、`+234/−2`）：<br>**①②**：① `stepPhysics` 自由字符循环加 `if(d._shot)continue;`（弹丸位置归 `stepShots`，屏幕系边界钳制不许碰它）；② 折叠状态收敛到唯一真源 `setPanelFolded()`（`setUIMode`/`applyUIModeClasses` 都调它、初始化显式展开）+ 把手改 `pointerup`&`click` 双保险 + 250ms 去重 `togglePanel()`。<br>**③**：新增 `AMMO_SPEC=[{m,96},{m,158},{m,220},{M,292}]` + `spawnAmmo()` + `AMMO_REST=17` + `ammoDy()`（用 `met().bot` 的**墨迹底沿**贴地）；`gameTick` 里按 `wx=gx−CAM.x` 同步世界位；自由字符循环加 `if(d._ammo)continue;`；第一次抓起即摘 `_ammo`。<br>**④⑤⑥**：第一行 5 颗 → 3 颗（`build/fullscreen/settings`），原三颗下移 `#bsub`（`data-build=brush/shape/device`）；新增 `TOOL.build` + `syncSubRows()` + `setBuildMode()/toggleBuildMode()` + `bSub` 点击委托；`_fragile && !TOOL.build` 三处同源闸门（grab / hoverW 含旋转把手 / W 体路径）。<br>**⑦**：新增 `#psub` 行（3 形状 + 4 档大小）+ CSS 四条 + `TOOL.pshape/psize` + `syncToolUI` 高亮段 + `pSub` 点击委托 + `FILL_MAX=360`/`FILL_GAP=6`/`ptInPoly()`/`blockFitsIn()`/`fillPacked()` + `finishStroke()` 接线 + `__game.fillInfo()`。 |
| 增量（第十二批） | `b9303c10` → `d12cd58c`：+11172 B / +135 行，**只有两处功能改动**（其余全是注释与尺子）：<br>**② 配对判据**（`20647`/`20709`）：`stepStackFrict` 的"上下相邻"筛选从**写死塔常量** `SQ=64`（`\|dy\|≤86.4`、`\|dx\|≤56.3`）换成**与块尺寸无关**的 `Σhh / Σhw`，并**补上下限** `\|dy\| ≥ 0.5Σhh`（旧判据只有上限 ⇒ 并排被当成上下、单向灌速度 ⇒ 自激晃动）。<br>**① 多笔拼区域**：`TOOL.chain`（`12914`）+ `PEN_JOIN_TOL=40` / `penDist` / `penJoin` / `penClosed`（`18158`~）+ `fillClearAll`（`18262`）+ `finishStroke` 改**先撤后填**（`18384`）+ `setToolMode` 换模式清链（`17683`/`17688`）+ `drawToolPreview` 画已拼那几笔的**参考线**（`18660`）。<br>**注释**：订正 `18179` 那段**已作废**的"区域口径唯一真源"（"隐式闭合"等说法已不成立；block1 `976650 → 977228`，+578 B 全在注释里）。 |
| 期间备份 | `_backups/index_20261007_pre-batch3_0b168fdf.html`（第三批动手前）、`_backups/index_20261007_pre-shardfix_75fbf5ba.html`（碎片再修前）、`_backups/index_20261007_pre-batch4_96a21268.html`（第四批动手前）、`_backups/index_20261007_pre-slingfix_21d81db0.html`（**装填回归修复前**，同时用作探针 `--url` 的"已知坏样本"）、`_backups/index_20261007_mut-bounce.html` / `_backups/index_20261007_mut-hitid.html`（**第五批的两个变异体**，用途见 §18.4）、`_backups/index_20261007_pre-jitter_f1575770.html`（**第六批动手前** = 第五批末态，1493175 B）、`_backups/index_20261007_pre-shakefix_cdb7fd77.html`（**第七批动手前** = 第六批末态，1504345 B；同时是 `_gm_q_massimp.py` 校准用的"已知坏样本"）、`_backups/index_20261007_post-batch7_5d26734a.html`（**第七批末态**）、`_backups/index_20261007_pre-burstfix_5d26734a.html`（**第八批动手前** = 第七批末态 + #33 坏样本 + #34 校准样本，`_gm_q_particles.py` / `_gm_q_split.py` 的 `--url` 目标）、`_backups/index_20261007_post-batch8_1b4f8f63.html`（**第八批末态**）、`_backups/index_20261007_pre-restfix_1b4f8f63.html`（**第九批动手前** = 第八批末态，同时是 `_gm_q_restshown.py` / `_gm_q_restreuse_cal.py` 校准用的"已知坏样本"）、`_backups/index_20261007_mid-restfix_f2669bef.html`（**第九批中间态**：#35 九处改动已落、两条回填未修 ⇒ `_gm_q_restreuse_cal.py` 的**"改后仍坏"**校准样本）、`_backups/index_20261007_post-batch8x_31ccb323.html`（**第九批末态**）、`_backups/_mut_restslow_d37b6926.html`（**第九批变异体（在册）**：`SHOT_REST_T` 3.0 → 30.0，用途见 §22.5）、`_backups/_mut_restslow_dc878bae_superseded.html`（★**同一变异体的上一代 = `_gm_q_restreuse_cal.py` 的"已知坏样本"**：它由**中间态 `f2669bef`** 造出 ⇒ 校准臂对它必须报 `load=False`，实测确实 **False** ✓）、`_backups/_mut_restslow_154000a3_superseded.html`（同变异体的再上一代 = `f2669bef` + 已修 `tickLoad` 顺序，实测 `load=True`）、`_backups/_diag_loadlog.html`（**一次性诊断变异体**：在 `tickLoad`/`glyphScreenOf` 里插 `window.__tl/__gs` 日志 —— 就是它把 §22.5-① 的"读到世界位 170"抓出来的；只增不减留档）<br>**第十批四代（同一命名族，★注意语义是"第 N 件事**之前**"）**：`_backups/index_20261007_pre-batch10_31ccb323.html`（**第十批起点**；`_gm_q_shotpos.py` / `_gm_q_panel.py` 的校准臂 ⇒ `POS_DRIFT` / `NO_PANEL`）、`_backups/index_20261007_pre-b10c3_e845247c.html`（**①② 之后**；★已含 ② 的修复 ⇒ 不是 ② 的红样本）、`_backups/index_20261007_pre-b10c5_009a5312.html`（**③ 之后**；`_gm_q_build.py` 的校准臂 ⇒ `NO_BUILD`）、`_backups/index_20261007_pre-b10c7_7d4a1855.html`（**④⑤⑥ 之后**；`_gm_q_fill.py` 的校准臂 ⇒ `NO_FILL`）<br>**第十一批（1 代）**：`_backups/index_20261007_pre-batch11_786a4dde.html`（**第十批末态 = 第十一批起点**；★第十一批**三把**尺子的校准臂都指向它 ⇒ `AMMO_BAD`（弹药在右边）/ `FILL_FAIL`（四颗 `data-psize` 按钮 + 笔画线还在）/ `CAMT_BAD`（画一笔 `camTowerTarget` 飘 **1732px**））<br>**第十二批（2 代 + 1 变异体）**：`_backups/index_20261007_pre-batch12_b9303c10.html`（**第十一批末态 = 第十二批起点**；`_gm_q_filljit.py` 校准臂① ⇒ `FILLJIT_BAD`）、`_backups/index_20261007_pre-b12a_711cd51a.html`（**② 已修、① 未做**；`_gm_q_filljoin.py` 的校准臂 ⇒ `FILLJOIN_FAIL`）、`_backups/index_20261007_pre-b12cmt_e7db2837.html`（**① 已落、注释未订正**；★这一代当时**漏了 `cp`**，是靠 `_tmp_b12_restore_e7db.py` **逆替换逐字节复原**出来的，见 §25.6）、`_backups/_mut_nostackfrict_a.html`（**第十二批变异体（在册）**：`stepStackFrict` 整段短路；`_gm_q_filljit.py` 校准臂② ⇒ `FILLJIT_FAIL`，连跑 6/6 红）<br>**第十三批（2 代 + 9 变异体）**：`_backups/index_20261007_pre-batch13_d12cd58c.html`（**第十二批末态 = 第十三批起点**）、`_backups/index_20261007_pre-batch13b_05966b38.html`（① ② ④ 改前存档，1603282 B；★= `_gm_q_fillbig.py` 的**校准臂②** ⇒ `FILLBIG_BAD` 5.50×）、`_backups/_mut_b13_{nostackfrict,nostackfrict2,livev,deadband,db12,db20,db30,db40,symfrict}.html`（**第十三批变异体（在册）**；★`_mut_b13_nostackfrict2.html`（1615041 B，把 `stepStackFrict` 整段短路）同时是 `_gm_q_fillbig.py` 的**上界臂** ⇒ `FILLBIG_OK` 1.62×）。<br>**第十四批（4 代 + 5 变异体）**：`_backups/index_20261007_pre-batch14_3f6bc721.html`（**第十三批末态 = 第十四批起点**）、`_backups/index_20261007_pre-batch14c_17e44c26.html`（1608632 B，① ② / ④ 改前存档）、`_backups/index_20261007_pre-batch14d_3a277d8a.html`（1597589 B）、`_backups/index_20261007_pre-b14d-fix1_34cce493.html`（1627743 B，④ 四处修**改前**）→ 第十四批末态 `95b4ed35`；`_backups/_mut_b14c_danglingPHYSMODE.html`（③ 删模式残留）+ `_backups/_mut_b14d_{pointerupgate,wholecaliber,piny,nodriftstop}.html`（④ 的 4 个单点变异体，全部保留）。（★把第 N 批的四代语义读作"第 N 件事**之前**"。）<br>**第十五批（1 代）**：`_backups/index_20261008_pre-batch15_95b4ed35.html`（**第十四批末态 = 第十五批起点**，1631674 B / 22740 行，md5 `95b4ed35`；★**第十五批四条尺子共用的校准臂** ⇒ `BUILD_FAIL`（只红 B7）/ `TRAY_UNLOCKED` / 打塔爆炸→离开 **0.109s** / 被炸碎 **8 块 · 最远 267.7px**） |
| ★本轮流程疏漏 | **第五批动手前漏了 `cp` 到 `_backups/`** ⇒ `80eaec0622e4269aa6e9bbd3dd0a43cd`（1484128 B）**已不可复原**。造变异体、跑 `--url` 时都只能拿它之后的状态当基线。教训见 §18.6 |

## 隔离约定

1. 本目录**独立演进**，不与主项目合并；对 `game_mode/index.html` 的任何改动不回写 `../index.html`。
2. **禁止**修改 `../` 下主项目任何文件（`index.html`、`bug_repro.html`、`backups/`、`_gen_bugfix.py`、`bug_list.md` 等）——主项目正由另一 agent 并行维护。
3. 主项目回归脚本（`_reg_all.sh` / `_probe_r*.py` / 守卫）**不适用于本目录**，本目录自建验证。
4. 若需重新同步主项目最新状态，**另行确认**后重新复制，并更新上方 md5 基线。

---

## 〇、第二批需求（8 项）→ 落地位置对照

| # | 用户原话（摘） | 落地 | 证据 |
|---|---|---|---|
| 1 | m 太大了，改小一点 | `SYM_FONT 96→77`（含 0.8 缩放） | `_gm_sling_b.png`；探针 `font=77` |
| 2 | m 落到画布后拖到弹弓拉不了 | 玩法层双路径（`letter` / `body`），**不劫持 grab** | 探针 `F okBodyLoad/okBodyFire=True` |
| 3 | m/M 向下的加速度太大 | `TUNE.gravity 1.0→0.45` + `LAUNCH_K` 同权重算 | 探针 `D okLaunch=True`（误差 0%） |
| 4 | 下面运动带动不了上面的方块 | 三层：直写 `mb.friction` / 每帧 `patchFrict` / `stepStackFrict` 自算库仑摩擦 | `_gm_diag_frict.py`：20.9px vs 旧 4.1px |
| 5 | 方块/弹弓统一 0.8 倍 | `GAME_DEF_SIDE 80→64`、`SLING_H 165→132` 等 | 探针 `SQ=64 / slX=170 / restY=588` |
| 6 | 弹弓 UI 去下载/找/生图 | 三路都试过，**结论：用代码画木纹**（见 §七） | `_gm_sling_a.png` / `_gm_sling_b.png` |
| 7 | 方块消失没有散架那一步 | 新增 `shards[]` 碎块系统（§六） | `_gm_6_shards.png`；探针 `G okShard/okShardClean=True` |
| 8 | 位置受窗口宽度影响、有时离很近 | 弹弓钉 `SLING_X`、塔 `sl.x+TOWER_GAP` + 三层夹逼 | `_gm_diag_width.py`：1024~1920 恒 560 |

---

## 〇 bis、第三批需求（8 项）→ 落地位置对照

| # | 用户原话（摘） | 落地 | 证据 |
|---|---|---|---|
| 1 | m/M **不需要撞完消失**，不然怎么撞后面的，只要损失一些动能 | `impact()` 里弹丸**不再 kill**：法向反射 `SHOT_BOUNCE=0.35`、切向保留 `SHOT_KEEP=0.62`；`stepShots()` 命中**不出队**；`_hitSet` 按方块去重（同一块只扣一次能，防连撞反复扣光）；飞出远端才回收 | 探针 `F 场上游离`：第一发 m 打完仍 `state:'free'` 停在 (1345,712)；`E2` 打完塔只剩 9 块（连撞成立） |
| 2 | 弹弓中间那个**圆删了**，不好看 | `drawSling()` 删掉 hip 处的径向渐变木结圆（分叉处改由两遍描边自然收口，见 §6「无接缝」行） | `_gm_sling_a.png` / `_gm_sling_b.png` 特写 |
| 3 | 瞄准的**虚线长一些，更多轨迹** | 瞄准线由「一条短虚线」改成**按 `LAUNCH_K` 与重力积分的抛物线点串**，长度随拉力增长 | `_gm_2_loaded.png`（可见整条弧） |
| 4 | 建筑和弹弓**离远一些** | `TOWER_GAP 560 → 1500`（见 §十） | `_gm_diag_width.py`：1024~1920 各宽度塔距恒 1500 |
| 5 | 拖动物体形状**不用算力矩，平移拖动即可** | `canRot66=false`（14423 段）关掉拖动旋转 + 拖动夹子放开；形状仍可整体拖走 | 拖动后 `B.th` 不变 |
| 6 | **删除上、左、右边界** | 两套机制都要拆（见 §十二）：`unboundWalls()` 摘 Matter 三面墙；`walls()` 关自由字符三面反弹 | `_gm_diag_tower.py` 读 `inWorld` |
| 7 | 增加**视角动画**（先看建筑→回弹弓→发射后横向跟随，缓动不僵硬） | §6b `CAM` 七态机 + 指数缓动 `k=1−e^(−dt/τ)`、`τ=0.34s`（见 §十一） | 探针 H 段四判据 + `_gm_7_intro_tower.png` / `_gm_8_intro_back.png` |
| 8 | 优化撞击效果，**真实的物理效果，模仿愤怒的小鸟** | §5b 碎块由「轮廓弧段」**重写为以命中点为心的辐射三角碎片**；本轮再修两处（见 §6.1） | `_gm_6_shards.png`；探针 `G okShard/okShardClean=True` |

---

## 〇 ter、第四批需求（5 项）→ 落地位置对照

| # | 用户原话（摘） | 落地 | 证据 |
|---|---|---|---|
| 1 | 镜头跟随飞出的物体时**过慢**，要保持其在运动过程中**位于屏幕中部** | 两件事：① `stepCam` 的 follow 档由指数缓动改成**硬跟随**（`hard=true` ⇒ `k=1`）—— 因为一阶缓动跟匀速目标有稳态滞后 `v·τ`（τ=0.34 时 562px、τ=0.05 仍 83px）；② **新增 `placeShot()`** 把弹丸 DOM 字符减去 `CAM.x` 并放在 `stepCam` **之后** —— 否则"镜头在动、字符却按世界坐标钉住"（见 §十四） | 探针 J 段：**屏幕 x 极差 6.5px、均值 699.8（屏心 700.0）**；像素复核四帧字形中心 699.5/699.5/699.5/701.0；`_gm_q_followcam_2.png` |
| 2 | m **直接穿过**那些建筑；m 也有碰撞箱、会被阻挡；物体**真实倾倒**与**真实撞击传递** | 三层一起改：① 判定由**圆-圆近似**换成 `shotVsBox()`（**圆 vs 实心 OBB**，取 AABB 最近点 ⇒ 真实接触点/法向）；② `stepShots` **不再 `break`**，取穿透最深的一块；③ `impact()` 加**力矩**（`SHOT_TORQUE`，按接触点相对质心的力臂给角速度）+ 位置修正**每帧都做**（原 `_hitSet` 一票否决 ⇒ 撞过就永久免疫、可从块内长驱直入）；④ **子步进**（每步位移 ≤8px）堵掉高速隧穿（见 §十五） | 探针 J 段 `maxPen=0.4px`；E2 `轨迹最右采样 x=1568 < 塔左缘 1605`（弹丸从未进入塔体）；`_gm_6_shards.png` 可见方块**倾斜** |
| 3 | 主相机在建筑物那里**停留时间太长**（最开始展示时） | `CAM_HOLD 1.15 → 0.6`（`peek` 的 0.95s 不动 —— 用户点名的是"最开始展示时"） | 探针 H 段 `okHoldShort=True (hold=480ms)` |
| 4 | 转回弹弓后，**屏幕右边要有右箭头按钮**（切到建筑），再点**左边按钮**切回 | 新增 **§8b**：`makeNavBtn()` 造两个 DOM 按钮（全内联样式），`play` 态只显示右箭头、`towerhold` 态只显示左箭头；并把按钮矩形**接进 `inPanel()`** —— 否则主程序在 `document` 捕获阶段的监听会**顺手在画布上落一个字符** | 探针 N 段 `okNavPlay/Tower/Left/Back/Center=True`、`okNoLetter=True`；`_gm_9_tower_btn.png` / `_gm_10_back_btn.png` |
| 5 | 视角转回弹弓时，要把**弹弓置于屏幕中部** | `camSlingTarget()` 去掉 `Math.max(0,…)` **单向锁** ⇒ 变成 `sl.x − W/2`（1400 宽时为 **−530**，镜头要往左看）；`render()` 的相机包装与 play 态机位、resize 跟随同步 | 探针 H 段 `okHome=True(slingT=-530)`、I 段 `okCamHome=True`；`_gm_1_init.png` 弹弓居中（像素质心 698.4） |

---

## 〇 quater、第五批需求（1 项，拆成 3 个子目标）→ 落地位置对照

用户原话：「更改一下 m 和 M 撞击的效果，如果将物体撞碎，则**只损失一部分能量，会继续往后飞**，
并将物体**破碎的阈值速度提高一些**，确保一般弹弓撞击**只能撞碎第一层物体**，到了**第二层往往只能推动一些**」。

| # | 子目标 | 落地 | 证据 |
|---|---|---|---|
| 1 | 撞碎后**只损失部分能量、继续往后飞** | `impact()` 的 `smashed` 分支：`P.gvx*=TUNE.smashKeep; P.gvy*=TUNE.smashKeep;`（0.72）。★**刻意完全不碰法向分量** —— 见 §18.1：走原来的 `−(1+e)·vn·n` 会把前进的 vx 翻成负的、弹丸朝来路弹回 | `_gm_q_smash.py` 第一击 `rel=1653 sm=1 v1=1190 v1x=**+1147**`（v1x>0 = 继续往后飞）；同位置变异体 `mut-bounce` 读到 `v1x=−345` |
| 2 | **提高破碎阈值速度** | §1 新增 `TUNE.smashK=1.35`，`V_SMASH` 由 `V_SMASH_0*TUNE.smashK` **派生**：999 → **1349** px/s | 探针 A 段 `V=1349`；`_gm_q_smash.py` 表头回读 `V_SMASH=1349（原口径 999，倍率 1.35）` |
| 3 | **第一层碎、第二层只推动** | 阈值**反推**选在 `1654·smashKeep(1191) < V_SMASH(1349) < 1654` 之间（见 §18.2）⇒ 第 1 层实测 `rel=1653` 必碎，第 2 层 `rel=1191` 必不碎 | `smashed=1`（10 → 9 块，碎的是左列 x≈1636 的第 3 块）；第二层（右列 x≈1704）位移仅 **6~22px**、**一块未碎** |

---

## 一、玩法层改动清单

| # | 位置 | 改动 | 说明 |
|---|---|---|---|
| ① | 518 行 | 删「公式示例」下拉项 | 原 `<button data-tool="formula">` 换成注释；**容器与 JS 分支保留为死代码**（738 行 `fmhead` 面板、12700 行注释），运行时不可达，不动以免牵连主程序 |
| ② | `shapeDefault`（15145） | 点击召唤尺寸缩小 | `GAME_DEF_SIDE=64` 作**唯一真源**：方形 64×64、圆 `r=32`、ring/tri/trough/tub/arc 同类缩放。**只影响「点击召唤」路径**，拖拽绘制不受影响 |
| ③ | `finishShapeDrag`（17809） | 预设图形打可碎标记 | 末尾 `if(B)B._fragile=true;` |
| ④ | 文件尾 IIFE（19389 起） | 玩法层 | 自包含，见下 |

## 二、玩法层（IIFE）设计

挂在 `init();` 之后、`</script>` 之前。**自包含、不改既有函数语义**，唯一两处「包一层」都是纯追加：`frame` 尾部钩子、`placeLetter` 字体保真。

### 关键常量（§1，玩法层唯一真源）

★**全表按 0.8 倍重算过。基准**：`GAME_DEF_SIDE` 80→64、`SQ`=64、`SLING_H` 165→132。

| 常量 | 值 | 依据 / 推导 |
|---|---|---|
| `SQ` | **64** | = `shapeDefault` 的 `GAME_DEF_SIDE`（80×0.8） |
| `V_SMASH` | `√(2·GRAV·3·SQ)` ≈ **999 px/s** | 用户：「**不是判定高度，而是判定撞击速度**，等效 3 个方形边长的自由落体末速」。由 `SQ` 派生 ⇒ 缩放后语义自动保持 |
| `SLING_H` / `SLING_HALF` | **132 / 26** | 弹弓叉高 / 半叉距（原 165 / 33） |
| `MAX_PULL` / `LAUNCH_K` / `V_MAX` | **132 / 12.86 / 2200** | ★见下方相似性推导 |
| `LOAD_R` | **112** | 符号进这个半径 ⇒ 挂上弹弓（原 140） |
| `SYM_FONT` | **77** | M 墨迹高 ≈0.72×77≈55px，与 64px 方形同量级（原 96） |
| `PY_ROWS/PY_GAP/PY_COLS` | 5 / 2 / 2 | 建筑 = 2 列 × 5 层 = 10 个方形 |
| `SLING_X` / `TOWER_GAP` | **170 / 1500** | 弹弓中心 x **固定、不乘 W**；塔中心 = `sl.x+TOWER_GAP`。★560→1500 的射程论证与实测见 §十 |
| `SHOT_KEEP` / `SHOT_BOUNCE` | **0.62 / 0.35** | 第三批 #1：弹丸命中后保留的切向动能比 / 法向反弹恢复系数 |
| `SHOT_TORQUE` | **0.5** | 第四批 #2：撞击给方块**角速度**的系数（力臂 × 速度 / 半块宽），让方块**真的会转** |
| `CAM_TAU` / `CAM_HOLD` | **0.34 s / 0.6 s** | 第三批 #7 / 第四批 #3：**运镜**缓动时间常数；开场在建筑上的停留时长（1.15→0.6） |
| 跟随档 | **`hard=true`（k=1）** | 第四批 #1：follow **不做缓动** —— 一阶缓动跟匀速目标有稳态滞后 `v·τ`（τ=0.34 ⇒ 562px、τ=0.05 仍 83px），只有 τ→0 才能"恒在屏幕中部"。切换点无跳变（发射时 `P0.gx ≈ sl.x` ⇒ `P0.gx−W/2 == slingT`） |
| 弹丸子步 | **每步位移 ≤8px**（步数上限 20） | 第四批 #2：`shotVsBox` 是**离散采样**判定，dt 上限 0.05s 时满拉弹丸一帧走 85px > 块宽 64px ⇒ 一帧跨过整块（隧穿）。上限 20 的依据：最坏 2200px/s × 0.05 = 110px ⇒ 需 ≥14 步 |
| `NAV_W` / `NAV_HH` | **46 / 28** | 第四批 #4：两侧箭头按钮的宽 / 半高（与内联样式**必须一致**，`navHitRect` 按它算命中区） |
| `TUNE` | `{knock:0.50, gravity:0.45, bFrict:0.6}` | 方块动量系数 / 弹道重力倍率 / 方块间动摩擦 |

**★`LAUNCH_K` 的相似性推导（本目录第 2 贵的一条）**

只想把一切缩到 0.8 倍时，最直觉的写法是「`MAX_PULL` 和 `K` 都乘 0.8」——**那是错的**。
几何相似时速度应缩 `√0.8`（动能 ∝ v² ∝ 长度），不是 0.8。而 `v = MAX_PULL × K`，
`MAX_PULL` 已经乘了 0.8，所以 `K` 必须**除以** 0.8 来抵消：

```
K' = K₀ × √0.8 / 0.8 = 11.5 × 0.8944 / 0.8 = 12.86
```

两条独立验算都指向 12.86：① 上式；② 反过来要求「命中法向速度仍是 `V_SMASH` 的 1.70 倍」
⇒ `K' = 999.2 × 1.70 / 132 = 12.86`。满拉 `132×12.86 ≈ 1698 px/s`（原 1897.5，比值 0.8945=√0.8 ✓）。

**★`knock` 0.67→0.50**：`impact()` 给方块的速度增量是 `P.gv × knock`，所以「手感」由乘积
`knock × v` 决定。旧 `0.45×1897.5=854`，新 `0.50×1698=849`（差 0.6%）⇒ 打击力守恒。

### 各节职责

- **§0 依赖自检**：`GRAV/groundY/frame/W/H/bodies/freeL/GD/met/shapeOutline/mkBoundary/freeLetter/annihBody/placeLetter/burstParticles/isMass/Matter` 任一缺失即整体 `return`，绝不把主程序拖崩。
- **§2 `placeLetter` 包装 + `upgrade(d)`**：主程序每帧把所有场上字符强制写回 48px ⇒ 不拦一下弹丸永远放不大。包装只做「若声明过 `_bigFont` 就把字号写回」。
- **§3 弹弓几何 + `buildTower(opt)`**：`sl.x=SLING_X`（**不乘 W**）、`sl.base=groundY`、`sl.restY=groundY-SLING_H`、`sl.hip=groundY-SLING_H*0.42`。方块建体后**直写 `mb.friction=TUNE.bFrict` 到 `mb` 与每个 part**（绕开 `applyWFrict` 那条把 Matter 摩擦关成 0 的通道）；`buildTower` 可参数化（`opt={rows,cols,gap,cx}`），方块带 `_fragile=true`；`clearTower()` 用 `killBody` 清场供重建。
- **§4 装填 / 发射 / 弹道**：`tickLoad()` 圆-圆吸附，**两条路径**（挂字符 / 挂质量体）；`tryLaunch()` 在 `freeLetter` 前把字形从体里摘出来，并写 `stats.lastLaunch={vx,vy,pull,font,ch}`；`stepShots(dt)` 玩法层自管弹道（**第四批：子步进 + 圆 vs OBB + 不再 `break`**）；`shotVsBox(P,B,rad)` 圆 vs 实心 OBB；`impact(B,P,C)` 手动把动量交给方块、按力臂给**角速度**、**每帧**修正位置，并**唤醒全场可碎块**。
- **§4c `placeShot(P)`**：弹丸的 DOM 定位（`placeLetter` 之后覆盖 `left = wx − CAM.x`）—— ★★**必须在 `stepCam()` 之后调用**，见 §十四 / §8.2。
- **§4b 摩擦守夜人**：`patchFrict()` 每帧幂等 —— 见 §五。
- **§5 散架判据（+ §5b 碎块）**：见 §三 / §六。
- **§6 `drawSling()`**：手柄/叉臂/皮筋/拉伸虚线，画在 `cvx` 上（主程序 `render` 已在本帧画完 ⇒ 天然在上面）。第三批：删 hip 木结圆、瞄准线改抛物线点串。
- **§6b 视角系统**：`CAM={x,target,mode,hold,ft}` + `stepCam(dt)` **九态机**（第四批加 `towerview/towerhold`）；★靠**包 `render()` 注入 `−CAM.x` 平移**实现（主程序**没有相机**，`render()` 内部从不重置变换）—— 见 §十一 / §十四。
- **§6c 删边界**：`unboundWalls()` 把 `MW.wl/wr/wt` 从 Matter 世界摘掉（幂等，只摘一次）；`walls()` 里关掉自由字符的 ±8 三面反弹。**两套机制**见 §十二。
- **§6d 铺地**：`widenGround()` 主动 `ensureMatter()` 并把 `MW.ground` 加宽到盖住塔位 —— ★不铺地就建塔会「塔建在虚空上」，见 §十三。
- **§7 帧钩子**：`frame` 尾部包一层 `gameTick()`（顺序：**铺地 → 摘墙 → 首帧建塔** → 装填 → 物理 → **`stepCam`** → **`placeShot` 补位** → 画弹弓/碎块 → `navTick`），整个 tick 套 `try/catch`，异常只打印一次。
- **§8 捕获阶段 `pointerup`**：发射成功才 `e.stopPropagation()`；`pointercancel` 清 `sl.load`。
- **§8b 两侧箭头按钮（第四批）**：`makeNavBtn()` 造两个 DOM 按钮（全内联样式）、`navTick()` 每帧按 `CAM.mode` 切显隐；★**必须把按钮矩形接进 `inPanel()`** —— 见 §十六。
- **§9 启动 + 诊断出口**：启动只 `relayout()`（**不建塔**，用 `firstBuild` 标志延到 `gameTick` 首帧）+ 镜头从弹弓位起步 + resize 重排（跟随 `play/towerhold`）+ `window.__game`。`BOOT` 快照记录 `bootMW/bootW/bootGroundY/afterW/bootCamX` 等启动时序量。

### §6 弹弓的视觉规范

首版是三段纯色线拼的（一条 15px 深棕竖线 + 两条 11px 木色斜线），看着像「三根棍子搭在一起」——
接头处是硬拐角、没有材质、皮筋是两条等宽细直线，整体廉价。重做后定下这套规范：

| 要点 | 做法 | 为什么 |
|---|---|---|
| 配色族 | **浅木填充 + 深棕描边**（`WOOD_D='#6b4526'` 轮廓、`#7a5230`→`#d3ad80`→`#bc9268`→`#7a5230` 渐变） | 与场上方块「白填充 + 深灰描边」的扁平手绘风**同一族**，不破坏整体调性 |
| 圆柱感 | 每条肢体的渐变沿**线段法向**建（`createLinearGradient` 用 `nx=-dy/L, ny=dx/L` 推） | 中间亮、两侧暗 ⇒ 是根圆木而不是一条色带 |
| 无接缝 | 木身走**两遍描边**：先把手柄+两叉臂的**深色粗描边一次性画完**，再整体画一遍填充 | 逐条「描边→填充」会让后画的描边切进先画的填充里，分叉处出现内部深色线 |
| 分叉过渡 | hip 处压一个**径向渐变**木结圆 | 盖住三线交汇；用纯色会显出一个圆色块 |
| 接地 | 椭圆径向渐变阴影（`SHADOW='72,54,36'` 拼 `rgba`） | 让它「插在地上」而不是浮着 |
| **木纹** | 手柄 2 条 + 两条叉臂各 1 条，`quadraticCurveTo` 微弯，`rgba(122,82,48,0.32)` / `lineWidth=1.3`，偏移写死在 `±2.0` | **纯代码木纹**，不用位图（见 §七）。★偏移**不能用 `Math.random`**，否则每帧抖成"雪花" |
| 皮筋配色 | `BAND='#5a4030'` / `BAND_D='#3a271c'`（**暖深棕皮革**） | 原为冷灰黑 `#414150/#26262e`，在暖木旁边读成"两条黑胶带"，叉尖绑扎点更成了两个扎眼黑球 |
| 皮筋形体 | 两遍描边（宽 8）+ 第三遍 `rgba(255,246,232,0.15)` 细高光（法向偏 `BW*0.22`） | 高光让它读成"圆柱"而非"扁带"；★不用逐帧 `createLinearGradient`（两股方向每帧都变，不划算） |
| 皮筋静止态 | 横跨两叉的微垂弧（下沉 **14px**），不是汇聚成 V 尖 | 松弛的皮筋本来就横挂着；V 尖像被拉住。下沉 11→14：11 太浅，远处看是条直线 |
| 叉尖 | 各画一个 **3.4px** 的 `BAND_D` 小圆 = 皮筋固定点 | 4.5px 在特写里把皮筋的视觉重量抢光了 |
| 方向提示 | 虚线从**弹丸前方 64px** 起笔、向外淡出（`0.26+0.34k` → 0，长度 `80+uL*0.6`） | 从叉口起笔会离弹丸很远、像另一条线 |

**几何量**：`sl.tl/tr` 只被 §6 用到 —— 装填 `tickLoad()` 与发射 `tryLaunch()` 只认 `sl.rx/ry`
⇒ 叉距是**纯视觉量**，改动不影响手感。

## 三、判据演变：为什么散架用「真碰撞事件 + 帧位移差分速度」

### 3.1 阈值从高度来，触发点必须是真的「撞上了」

判的是**撞击速度**（用户明确选了速度而非高度），不能在**半空中**越过阈值就解体 ——
只把高度用来推导那个速度：`h=v²/(2g) ⇒ V_SMASH=√(2·2600·3·64)≈999 px/s`。

### 3.2 旧口径「峰速 + 骤停」为何弃用

摩擦减速、被邻居挡住、被拖拽都会让速度**平滑地**掉下去，那些都不是撞击。实测（`_gm_diag_kick.py`）：
底座方块被注入 776 px/s，在 4 层重压 + 落地即睡（`sleepThreshold=240`）下**只滑 29px 就停**。
按「掉幅 55%」判会误判；阈值调低则「滑行停住」也会被当成撞击而乱炸。

⇒ 改用 Matter 的**接触事件** `collisionStart` 作「撞击」的真源，判**法向相对速度**。

### 3.3 单位陷阱（★本目录最贵的一条）

**同一个 `body.velocity`，帧外读 vs 在 `collisionStart` 回调里读，口径不一致。**

| 场景 | 自由落体单块读到的速度 | 解析值 |
|---|---|---|
| 帧外 `mb.velocity * 60` | 1257 px/s（t=0.487s） | 1267 px/s ✓ |
| `collisionStart` 回调内读同一体 | **330** px/s | ≈1326 px/s ✗（只有 1/4） |

根因指向 `Engine.update(1000/240)` 的 4 子步：回调在子步内触发，读到的不是整帧速度。
⇒ **彻底不用 Matter 的 velocity**：改为 `trackVel(dt)` 在玩法层**按帧位移差分**自量速度，
碰撞事件只回答「何时撞、撞谁」。统一时间基准后单块自由落体实测 `lastHit≈1289~1610` > 999 ✓。

### 3.4 ★★弹丸不是 Matter 体 ⇒ 碰撞钩子对它**永不触发**

本轮最大的坑。实测：弹丸以 1592 px/s 打进塔，`collisionStart` 里量到的只有 **29**。
因为**弹丸是主程序的自由字符 + 手绘碰撞，压根不是 Matter 体** —— 「弹丸撞方块」在引擎层不存在。

⇒ 抽出 `markDoom(B,sp)` 作**判据单一真源**，在 `impact(B,P)` 里用**弹丸相对方块**的速度补判
（`rel=|P.gv − B._pv|`）。修前 `peak=999, maxPk=999, lastHit=0, smashed=0`；修后 `lastHit=1610 ⇒ smashed=1`。

### 3.5 保险丝

`smashByPeak()` 保留旧「峰速 + 骤停」口径，**仅在 `colHookOK=false` 时启用**；
`window.__game.hookInfo()` 可读出是否降级。⚠️ 钩子必须**懒挂**：`MW` 由 `ensureMatter()`
在第一个 W 体出现时才建 ⇒ `installColHook()` 每帧重试，挂上即置 `colHookOK=true`。

## 四、建筑布局为何选 2×5（而不是金字塔）

| 布局 | 顶格落差 | 顶格峰值速度 | 对 999 的余量 | 结论 |
|---|---|---|---|---|
| 4 层金字塔 | 3.09 个方形 | 777~801 | **−22%** | ❌ 打不动：只差 3% 高度，且每块被上下夹住 |
| 2 列 × 5 层 | 4.11 个方形 | ~1308 | **+31%** | ✅ 采用 |

底座**平射**同样打不动 ⇒ 探针默认瞄塔身（`--dx -130 --dy 48`，仰角≈20°）。
★这个角度是**按新初速重算过的**：0.8 缩放后满拉 v≈1698，旧参数 (-130,92) 仰角 35° 会让弹丸
直飞塔顶（`maxPk=0`）；老参数在新初速下命中法向速度恰好 999.0，**差 0.2 卡在门限下**（时碎时不碎）。

## 五、方块摩擦（需求 #4：「下面运动时带动不了上面的」）

根因是**三条独立的**通道各自把摩擦吃掉，必须分别堵：

| 层 | 手段 | 为什么必须 |
|---|---|---|
| ① 建体时 | `buildTower` 直写 `mb.friction` 与**每个 part** | 主程序 `applyWFrict(B)` 在 `wFrict!=null` 时会把 `mb.friction` 设成 **0**，改用只认地面的 `wfSelfFriction` |
| ② 每帧 | `patchFrict()` 幂等守卫（只在该体上，值不等才写） | 切换物理模式（17381 全场遍历）/ `applyWMul` 都会把它抹回 `WFRICT_DEF=0.08`；`applyWFrict` **不是每帧跑**，所以只能自己盯 |
| ③ 接触面切向 | `stepStackFrict(dt)` 自算库仑摩擦 | **Matter 的堆叠效率只有 ~27%**：μ 从 0.6 提到 1.0，上层位移只从 14.5px→15.7px。原因是堆叠里法向冲量周期性归零 ⇒ 摩擦上限跟着变 0 |

`stepStackFrict` 只在**上下相邻**的 `_fragile` 体之间做：`|dy|<SQ*1.35`、`|dx|<SQ*0.88`、
相对切向速度 >4 才动手，每帧最多改变 `TUNE.bFrict*GRV*dt`。

★**判据踩了两次坑**（都是"一次都没触发"）：
- 第一版水平重叠用 `SQ*0.55` —— 一滑动就失效；
- 第二版上下相邻用 `SQ*0.85=54.4` —— **而真实层间距是 `step=SQ+PY_GAP=66`**，把所有相邻对全过滤了。

⇒ 改 `SQ*1.35`（容得下挤压/倾斜，仍排除隔一层的 132）+ `SQ*0.88`。

结果（`_gm_diag_frict.py`，A/B 差分）：

```
上层被带动的峰值：摩擦0.60 = 20.9px / 84px·s⁻¹    旧行为0.08 = 4.1px / 38px·s⁻¹   ⇒ ×5.1
GM_FRICT_OK: True
```

另：`impact()` 里要**唤醒全场**可碎块 —— Matter 不会因「支撑消失」自动唤醒。

## 六、散架动画（第二批 #7 / 第三批 #8）

新增 `shards[]`（§5b），**纯视觉**：不进 `bodies`、不建 Matter 体、不参与任何判据 ⇒ 玩法零影响。

- `stepShards(dt)`：重力（`SHARD_G=GRV×TUNE.gravity`，与弹道同口径）、阻尼 `pow(0.55,dt)`、地面弹跳 `vy*=-0.28`、后 38% 淡出
- `drawShards()`：与方块**同色**的描边（`rgba(38,34,28,1)`、`lineWidth=BND_HH*1.55*sc`），画在弹弓之后（最上层）
- `spawnShards(B)`：见 §6.1（第三批整节重写过一次）

★`stepSmash()` 顺序：**先 `spawnShards` 再 `annihBody`**（`annihBody` 会把 `B` 从 `bodies` 摘掉）。
★探针判据用 `shardsMade`（**单调累计量**，避开取数相位抖动）+ `shardsLive==0`（防泄漏：只增不减的数组会一直吃内存 + 一直画）。
★命中点**同时**写进 `stats.hitX/hitY/hitRel` —— 因为被打中的方块常**当场散架、体被销毁**，只记在 `B._hitPx` 上探针根本读不到（`stats` 活得比任何方块都久 ⇒ 可测的唯一真源）。

### 6.1 第三批 #8：从「轮廓弧段」重写为「辐射三角碎片」

第一版按**弧长把轮廓切成 8~9 段小弧线**。用户仍不满意，自查找到病根：**它只切了「边」、没切「面」**
—— 碎块全是线、没有面积，读起来是「方框散成一把弧线」，不像「被砸碎的块体」。

重写为：**以真实命中点为辐射中心**，把整个多边形面切成 N 个三角形（每个有面积、有质心、沿
「命中点 → 碎片质心」方向飞出）。初速带**距离权重**（离命中点越远飞得越猛）⇒ 近处的被压住、远处的被掀起，
这正是真实碎块的速度分布。

★辐射中心必须是 `B._hitPx/_hitPy`（`impact()` 记的**真实命中点**）：从质心辐射的话，无论打哪一角，
碎块都从正中均匀炸开，读起来还是「整块爆掉」；从命中点辐射才会出现「这一角被砸碎、远端还连着」的不对称。

★切段数按**弧长**定（`clamp(5,12,round(周长/34))`，64px 方形 ⇒ 8 块）：太少像「掰成两半」，太多糊成一团。

**本轮再修两处**（`_gm_6_shards.png` 人工复核后）：

| 问题 | 根因 | 修法 |
|---|---|---|
| 碎片读起来像**尖刺/细针**，没有「块」感 | 辐射中心被 `loX..hiX` 内缩 **16%** 夹过一道（64px 块只有 10px）。而**弹丸命中点常落在方块外面**（实测 `hitPt=[1577,534]`，塔左缘 1605 ⇒ 被夹到 1615）⇒ 中心只贴边 10px，相邻切点离它也 10px、而两点间距 32px ⇒ 碎片退化成 **32×10×10 的等腰细针** | 内缩 0.16 → **0.28**（64px 块内缩 18px，最短边不再低于 18px）。命中点本来就在块中央时距边 32px > 18px，夹取不起作用 ⇒ **不影响正常碎裂形态** |
| 8 个碎片**大小完全一样**，像「均匀切开的披萨」 | 切点按 `m*step` **等弧长** | 给切点加**累加式**弧长抖动（0.55~1.45 倍、均值 1.0）。★必须是**累加**（`jit[j] += rand`）而非「把抖动加在 `m*step` 上」—— 后者会让切点**交叉** ⇒ 碎片互相翻转、出现负面积三角形 |

## 七、弹弓 UI 素材调研（需求 #6）—— 三条路都试了

| 路 | 做法 | 结论 |
|---|---|---|
| ① 下载愤怒的小鸟官方素材 | — | ❌ **不用**。Rovio 版权 IP，且是位图 ⇒ 单文件体积暴涨 |
| ② GitHub 找类似素材包 | 搜到 `smyrmnsr/slingshot-game`(MIT)、`riush03/Slingshot-HTML5-game`(MIT)、`seanpm2001/LibreFlock`(GPL-3.0) | ❌ 全是**完整游戏源码**，没有可单独取用的弹弓 UI 素材包 |
| ③ 生图 | 已执行（样图见 `_asset_research/`） | ❌ 木纹质感好，但**结构不可用**：V 形尖叉口兜不住弹丸、无皮筋、比例不符 |

**最终方案：把③拿到的「木纹质感」用代码实现**（§6 的"木纹"行）。
理由三条：① 零体积增长；② 无版权；③ 叉高/叉距/U 形叉口这些**结构和物理尺寸必须由代码精确控制**，
位图只会把它们锁死。

## 八、自测与结果

本目录自建验证，不使用主项目的回归脚本。

| 脚本 | 作用 |
|---|---|
| `_gm_syntax.py` | 按 `<script>` 切块跑 `node --check`（第五批后：`script blocks: 3 … ALL_OK: True`，block 1 len=**919926**；此数随批次增长，见各批"增量"行） |
| `_gm_probe.py` | 端到端：Playwright + **真实鼠标**；`--dx --dy --tag` 可换瞄准参数，**`--url` 可把同一把尺子指向任意版本（备份/变异体）用于"尺子会不会红"的校准**（§17.2），`window.__game.rebuild(opt)` 可换布局。第四批扩到 **A/C/D/D2/E/E2/F/G/H/I/J/N** 十二段 |
| `_gm_diag_frict.py` | 方块摩擦的 A/B 差分（μ=0.60 vs 0.08，量上层被带动位移） |
| `_gm_diag_width.py` | 弹弓 x 与塔距在 5 种窗口宽度下的恒定性（第三批起 `dist==TOWER_GAP` 严格相等） |
| `_gm_shot_sling.py` | 弹弓 3× 特写证据图（`BOX` 裁剪 + `device_scale_factor=3`） |
| `_gm_diag_ground.py` | 诊断（第三批）：`Matter.Body.scale` 是否存在、地面 bounds 前后值 |
| `_gm_diag_tower.py` | 诊断（第三批）：地面 bounds vs 塔需覆盖区间随时间演化 + 三面墙是否已摘 |
| `_gm_diag_build.py` | 诊断（第三批）：同步 `clearTower()+buildTower()` 后**同一 evaluate 内**读位置 ⇒ 把「建造口径」与「物理漂移」分开 |
| `_gm_diag_drift.py` | 诊断（第三批）：A/B 对照（塔在草地内 / 草地外），逐 50ms 采 `fx` + `mb.velocity*60` + μ |

探针要点：`ctx.add_init_script` 先写 `localStorage['sandbox_ui_mode']='desktop'` 钉住桌面模式
（Playwright 的 Chromium 报 `maxTouchPoints>0` ⇒ `uiTouch()` 为真 ⇒ 面板被 `.touch-panel-folded` 折到屏外）；兜底可点 `#panelToggle`。
★第三批新增：所有涉及装填的探针都必须**先等 `CAM.mode==='play'`** 再拖（视角动画期间 `tickLoad()` 被门控，否则 `loaded` 恒 False）。

最终结果（第四批全 5 项之后）：

```
H 开场视角  intro(x=378,t=970) → hold(x=970,t=970) → back(x=970) → play(x=-530,t=-530)
            okIntro/okFramed(towerT=970)/okOff/okHome(slingT=-530) 全 True
            okHoldShort=True（hold=480ms，原 1150ms）
A/init     okErr/okGame/okTower/okSling/okSettle 全 True
           nFrag=10 fragX=[1636×5,1704×5] slX=170 restY=588 groundY=720
           V=999 rows=5 cols=2 MAXP=132
C          okLoad=True okUpgrade=True（font=77）
D/launch   want=(1592,-588) got=(1592,-588)  font=77 pull=139   ← 误差 0%
D2 follow  发射后 mode=follow（视角开始跟随）
E2 命中实测 hitPt=[1570,525] hitRel=1652 | 塔心=1670 塔区间=[1605,1735]
           ★轨迹最右采样 x=1568 —— **从未进入塔体**（不穿透的直接证据）
E fin      nFrag 10→9，peak=maxPk=lastHit=1652（>999），hook={"ok":true,"tried":2}，smashed=1
F 体路径    load=True kind=body | fire=True  nBody 9->9（旧弹丸留在场上 ⇒ 按落点就近挑）
G 散架      okShard=True okShardClean=True（made=8 last=8 live=0）
I okCamHome=True（打完镜头回到 play，x=−530=slingT）
J okFollowCenter=True（屏幕 x 极差 6.5px、均值 699.8，屏心 700.0）
  okNoTunnel=True（maxPen=0.4px）
N okNavPlay/Tower/Left/Back/Center=True、okNoLetter=True（点按钮不在画布上落字符）
GM_ALL_OK: True，errors = 无
```

### 8.3 第五批复跑（2026-10-07，`--tag FIVE3`）

| 段 | 读数（原文摘录） | 判定 |
|---|---|---|
| A/init | `nFrag=10`、`V=`**`1349`**、`slX=170 restY=588 groundY=720`、`rows=5 cols=2 MAXP=132` | `okErr/okGame/okTower/okSling/okSettle` 全 True |
| C | `okLoad=True`（落点 `clientX=`**`700`** = 弹弓的屏幕位） | ✅ |
| D | `want=(1592,-588) got=(1593,-587) font=77 pull=139` | `okLaunch=True`（误差 <0.1%） |
| E | `okKnock=True okSmash=True (frag 10 -> 9)`、`peak=maxPk=lastHit=`**`1653`**、`smashed=1`、`hook={"ok":true,"tried":2}` | ✅ |
| E2 | `hitPt=[1577,566] hitRel=615`；轨迹最右采样 `x=1575 < 塔左缘 1605` | 从未进入塔体 |
| F | `okBodyLoad=True okBodyFire=True`、`nBody 9->9` | ✅ |
| G | `okShard=True okShardClean=True (made=8 last=8 live=0)` | ✅ |
| H/I | `okIntro/okFramed(towerT=970)/okOff/okHome(slingT=-530)/okHoldShort(480ms)`、`okCamHome=True` | ✅ |
| J | `okFollowCenter=True`（屏幕 x 极差 **7.1px**、均值 699.8，屏心 700.0）`okNoTunnel=True`（**maxPen=1.5px**） | ✅ |
| N | `okNavPlay/Tower/Left/Back/Center=True`；`okNoLetter=`**`SKIP`** | 前提苛刻，见 §18.5 |

`GM_ALL_OK: True`，`errors = 无`；`_gm_syntax.py ALL_OK: True`（block 1 len=**919926**）。

`_gm_diag_width.py`（硬证据）：

```
vw=1024/1280/1400/1600/1920   slX 恒 170，塔距恒 1500（towerCx 恒 1670）
GM_WIDTH_OK: True
```

`_gm_diag_frict.py`（第四批复跑）：`21.0px / 83px·s⁻¹` vs 旧行为 `4.0px / 50px·s⁻¹` ⇒ **×5.3**，`GM_FRICT_OK: True`。
（第三批是 20.9 vs 3.5 = ×6.0 —— 同一判据两次跑出的比值会抖，因为分母是"旧行为"基线、随取数时机变。
★这说明 `GM_FRICT_OK` 的**本质是"有摩擦明显大于没摩擦"**，不要拿倍数的具体数字当硬指标。）

画面复核：`_gm_1_init.png`（**弹弓已居中** + 右侧 `›` 按钮）、`_gm_2_loaded.png`（皮筋被 m 拉开 + 抛物线瞄准串）、
`_gm_3_flight.png`（发射瞬间）、`_gm_6_shards.png`（散架瞬间：辐射三角碎块 + 被撞方块**倾斜**）、
`_gm_7_intro_tower.png`（开场镜头停在建筑）、`_gm_8_intro_back.png`（滑回弹弓途中）、
`_gm_9_tower_btn.png`（建筑视角 + 左侧 `‹` 按钮）、`_gm_10_back_btn.png`（点左箭头回到弹弓视角）、
`_gm_q_followcam_2.png`（**跟随期间弹丸恒在屏幕正中**，弹弓正从左侧移出画面）、`_gm_sling_a/b.png`（弹弓特写）。

★★**注（2026-10-07，§十七 修复后复跑）**：上表 C/F 两段的 `okLoad`/`okBodyLoad` 当时的"绿"是
**假绿**（尺子把世界坐标当屏幕用，与产品的同一个错抵消）。修复后的真值见 **§17.6**：
`C okLoad=True`（落点 clientX=700）、`F okBodyLoad=True`、`J okNoTunnel=True(maxPen=0.4)`、
`GM_ALL_OK: True`；同一把尺子对修前备份报 **`GM_ALL_OK: False`**。

### 8.1 探针两处「证据不成立」（第三批）

| 症状 | 真因 | 修法 |
|---|---|---|
| `E2`（判「弹丸轨迹是否越过塔心」）**恒报没越过** | 这一枪打在塔**左面** x≈1605 就反弹了，**永远不会跨过塔心 1670** ⇒ 网格插值法从原理上量不到 | 改读**产品自报的命中点**。第一版读 `B._hitPx` 失败（`fragHit` 全 null）—— 因为被打中的方块**当场散架、体被销毁**；遂把命中点同时写进 `stats` |
| `F` 段判据 `okBodyLoad=False`（拿到 `'letter'` 而非 `'body'`） | 第三批 #1「弹丸不消失」之后，**第一枪打出去的 m 会留在场上**（实测停在 (1345,712)、`state:'free'`）⇒ `live[0]` 是那颗**旧弹丸**。以前命中即 kill、场上无残留，「取第一条」凑巧是对的 | 按**落点就近**挑（`DROP=(430,300)`）⇒ 选中「离落点 6px」的那个 ⇒ `kind=body`、判据恢复 |

★两条都是同一个教训：**探针选的「目标」必须由被测的那件事决定，不能由数组顺序决定** ——
顺序碰巧对过一次，不代表它对。

★`_gm_shot_sling.py` 第一版把面板 m 坐标**硬编码**成 `(1176,57)`（那是 1400 宽下的实测值），
而它自己用 1280 宽 ⇒ 点空了、两张特写图**长得一模一样**（都是静止态）却"看起来正常"。
⇒ 已改成运行时量 + `assert`，并加「等 `CAM.mode==='play'`」。
**否则人工复核极易把"没装填"当成"木纹没问题"放过去。**

### 8.2 ★★第四批：`okFollowCenter` 一开始是**假绿**（本目录第 3 贵的一条）

第四批 #1 加完"硬跟随"之后，探针 J 段的判据是这么写的：

```python
cen_errs.append(abs(sp["x"] - cm.get("x", 0) - a["W"] * 0.5))   # 世界坐标 − CAM.x − W/2
```

跑出来 **最大偏差 0.0px、14 帧全绿**，于是当时就认为"居中做完了"。

**但那一枪打完，我顺手用 PIL 去数截图里的像素** —— 弹丸的字形中心在 **x≈912**，而屏幕中心是 **700**。
**差了 212px。** 数据说居中，画面说没居中。

根因（两层叠在一起）：

1. **DOM 字符不受 canvas 变换影响。** 我第三批给场景加相机时，只包了 `render()`（canvas 层）。
   弹丸却是 **DOM 元素**（主程序 `placeLetter()` → `el.style.left = wx`），
   而 `wx` 在主程序里的真实语义是**屏幕坐标**（没有相机时它恰好等于世界坐标，所以一直没人发现）。
   ⇒ 镜头的 canvas 在滚，弹丸的 DOM 却按世界坐标钉在屏幕上 ⇒ 它照样飞出屏幕。
2. **判据量的是同源的两个数。** `sp["x"]`（产品报的弹丸世界坐标）与 `cm["x"]`（产品报的 CAM.x）
   都是产品自己算的，`gx − CAM.x` 恒等于它想让我们看到的值 —— **无论画面怎么错都全绿**。
   这是《尺子不准 ≠ 产品有缺陷》的镜像：**产品报的数对，尺子也是"产品自报数之差"**，
   整个判据回路里**没有一个外部观测点**。

修法两条，缺一不可：

- **产品**：新增 `placeShot()`，在 `placeLetter` 之后把显示位置覆盖成 `wx − CAM.x`；
  且**必须放在 `stepCam()` 之后**——放 `stepShots` 里会用上一帧的 `CAM.x`，
  follow 档一帧 `CAM.x` 移动 `1592/60 ≈ 26.6px` ⇒ 弹丸在屏幕上以同样幅度抖（实测极差 **36.7px**，均值 716）。
- **尺子**：`PROBE` 里给弹丸补一个 `sx/sy` = **`el.getBoundingClientRect()`**（元素真实渲染位置），
  J 段改用 `sx`，并且判据改成「**屏幕位置稳定**（极差 ≤12px）」+「**落在屏幕中部**（均值离 W/2 ≤45px）」。
  改完实测：极差 **6.5px**、均值 **699.8**（屏心 700.0）；像素复核四帧字形中心 699.5/699.5/699.5/701.0。

★留给以后的规则：**凡是"画面上看起来怎样"的判据，取样点必须来自渲染层
（`getBoundingClientRect` / 像素），不能来自物理量或产品自报的中间量。**
物理量能证明"物理对不对"，证明不了"用户看到什么"。

## 九、目录内脚本台账

- **在册（不许搬）**：`_gm_syntax.py`、`_gm_probe.py`、`_gm_diag_frict.py`、`_gm_diag_width.py`、`_gm_shot_sling.py` —— 被本文档点名。
  ★`_gm_probe.py` 的 **`okNoLetter`**（N 段"点导航按钮会不会顺手在画布上落个字符"）在**第十二批收尾时被改写**：
  原为**条件项**（点击前场上有在飞弹丸就 SKIP）⇒ 实测**连跑 3/3 全 SKIP**（探针自己前面射击那几节留下的弹丸
  还在 `shots` 队列里 ⇒ 前提**系统性**不成立）⇒ 判据**慢性死亡**。改成**先等前提成立**（最多 8s、每 200ms 一看）
  再判，等不到才诚实退出并**打印为什么**；点击后那个 **150ms 比对窗口一个字没动**（⇒ **不是放宽**）。
  修完 3/3 产出**真判定 `True`**。见 §25.10.2 / §25.10.3。
- **标定夹具（留档，是 §3.3 那张表和 §四 那张表的证据）**：`_gm_diag_unit.py`（px/s = velocity×60）、`_gm_diag_col.py`（`collisionStart` 里 1/4 口径）、`_gm_diag_stack.py`（方块实测 84.7px、互相压住、落地即睡）、`_gm_diag_kick.py`（注入速度后的真实位移）、`_gm_diag_reload.py`（锁定 `grab.kind==='body'`）。
- **第三批诊断（一次性，只报数不入册、不删，留作 §十三 的证据链）**：`_gm_diag_ground.py`、`_gm_diag_tower.py`、`_gm_diag_build.py`、`_gm_diag_drift.py`。
- **进程产物**：`_gm_1_init.png` ~ `_gm_10_back_btn.png`、`_gm_sling_a/b.png`（每次跑覆盖生成）。
  ★`_gm_q_followcam_2.png` 是第四批**唯一留下的一次性诊断图**（`_gm_q_followcam.py` / `_gm_q_dragpos.py`
  两个临时脚本已按约定删除）：它同时是 §8.2「假绿」那件事的**视觉反证**与最终修复的**视觉正证**，
  所以单独留档。
- **第四批回归复现台（一次性，只报数不入册、**不删**，留作 §十七 的证据链）**：
  `_gm_q_loadscreen.py`（字母路径：拖屏幕位 vs 拖世界坐标，两帧结论正好互换）、
  `_gm_q_bodyframe.py`（质量体路径：`B.x` 的口径归属 + 拖到屏幕位能否装填）。
  ★探针新增 **`--url`**：把同一把尺子指向**任意版本**（备份/变异体）⇒ 用于"尺子会不会红"的
  **校准**（对 `_backups/index_20261007_pre-slingfix_21d81db0.html` 实测已红，见 §17.2）。
- **第五批诊断复现台（一次性，只报数不入册、**不删**，留作 §十八 的证据链）**：
  `_gm_q_smash.py` —— 量「撞碎 vs 推动」的**分层**手感：读产品 `stats.impLog` 的逐次命中流水
  （`rel / sm / v0 / v1 / v1x / vn / bx,by / pen`）与 `stats.shotMaxX`；★`v1x` 的**符号**是
  「继续往后飞 vs 被弹回」的决定性判据（只看 `v1` 的大小分不出两者）。
  ★它补的是**分层**这一维 —— 探针 E 段只报"碎了几块"这个**总数**，看不出"**哪一层**碎"。
  `_gm_q_smashshot.py` —— 以「第一击发生」为触发点连拍三帧（`_gm_slam_1/2/3.png`），
  把「第一层碎 → 弹丸继续往后飞 → 第二层被推一下」留成**时间线**的视觉证据；
  并在末尾核对弹丸的**显示位置**（`P.wx − CAM.x` vs `getBoundingClientRect()`）。
- **第六批诊断复现台（一次性，只报数不入册、**不删**，留作 §十九 的证据链）**：
  `_gm_q_jitter.py` —— 量「方块震动」的**极限环**：静止后取 y 极差与 vy 值域
  （修前 `0.327px` / `0↔19.5` → 修后 `0.01px` / 恒 0）。
  `_gm_q_traj.py` —— 把弹丸**整发逐帧轨迹**打出来（每帧 `x/y/vx/vy` + 「塔前/在塔内/已越塔右缘」标签 +
  `max x` 与产品 `stats.shotMaxX` **两通道互验**）。★必须走 **`window.__game.shots`** ——
  `shots` 是玩法层 IIFE 内变量，`evaluate` 里裸写取不到、被 `try/catch` 吞成 **150 帧全 null**。
  ★`_gm_q_smash.py` 本轮**扩出**：`--shock/--knock/--keep/--smashk` 覆盖口（页内改 `TUNE`，
  产品文件一字不动）、**按列分组位移**（`PROBE_SNAP_JS`/`PROBE_READ_JS`，`__pb` 存对象引用、
  身份 = 数组下标、零侵入）、`--shot` 末态截图（用 `CAM.mode='towerhold'` 取景，见 §19.7）。
- **第七批诊断复现台（一次性，只报数不入册、**不删**，留作 §二十 的证据链）**：
  `_gm_q_shakejit.py` —— 量「压在方块上时**整页**被 shake 平移」：读 `document.body.style.transform`
  解析 `translate(dx,dy)`，与 `stats.impacts`、弹丸物理位置**对照**。
  ★★它是本轮唯一能看见子目标①的量尺 —— 那条抖走 `document.body.style.transform`
  （**渲染层**），任何读物理量的探针都**永远看不到**（这正是前两批"修了但用户说还在"的原因）。
  `_gm_q_dragcam.py` —— 量「相机运动期间拖动跟手」：先放字符到画布、**从 dump 读实测落点**再抓
  （`__lastDownLetter` 只在 freedom-letter 分支写，dock 分支没有）、`CAM.mode='towerhold'` 让相机缓动、
  **边移鼠标边采样**「字符 DOM 中心 − 鼠标屏幕 x」是否随 `CAM.x` 漂移。
  `_gm_q_massimp.py` —— 量「M 是 m 的三倍质量 ⇒ 撞过去的动能更大」：两发（m/M）**各自新开一页**
  保证塔是完好的、同一次拉伸；rAF 采样器（**纯读**）逐帧取存活可碎块的最大 `|vx|` +
  按列位移（复用 `_gm_q_smash.py` 的列口径）+ 命中流水的 `dv/km`。
  ★★它同时是**尺子校准**的样板：对 `_backups/index_20261007_pre-shakefix_cdb7fd77.html`（改前）
  实测 `MASS_EFFECT: False`（m/M 比值 **1.000×**，`dv` 为 `-`），对改后实测 `True`。
  ★夹具坑（踩过）：**Windows 文件系统大小写不敏感** ⇒ 截图名不能用 `_m/_M` 区分
  （`_M.png` 把 `_m.png` 覆盖掉了，打印却说"两张都存了" = 假绿）；改用 `_little_m/_big_M`。
- **第八批诊断复现台（一次性，只报数不入册、**不删**，留作 §二十一 的证据链）**：
  `_gm_q_particles.py` —— 量「压在方块上**一直冒粒子**」：在**探针侧**把 `window.burstParticles`
  包一层**只读计数器**（顶层函数声明 ⇒ 就是 `window` 属性；`impact()` 里的调用按调用时词法查找
  解析到它 ⇒ 包一层即拦到，**产品一字节不改、行为不变**），并按参数**签名 `(n===12&&sp===0.9)`**
  把 #33 这条通道单独数出来（该签名全文件唯一，见 §21.3）。
  ★**仪器自检**：先直接调一次签名，`counted==1` 才继续 —— 否则"读到 0"分不清"产品修好了"
  还是"包装没生效"。★`--drop` 注入到塔顶制造"静置贴面"（真发射复现不到，见 §21.3）。
  `_gm_q_split.py` —— 量 #34「M 飞行中点屏分裂」：**真鼠标点屏**（`mouse.click` 在画布上），
  并在 `add_init_script` 里抢在产品那条捕获监听**之前**把分裂瞬间的原 M 速度记进 `window.__pre`；
  判据用**三条与重力无关的精确不变量**反解分裂瞬间的真值（见 §21.5），**不是**直接比对分裂后一帧。
  ★三臂：正臂 `--ch M` 应 `SPLIT`；**反例臂 `--ch m` 应 `NO_SPLIT`**（"只给 M"要真成立）；
  校准臂 `--url pre-burstfix_5d26734a` 应 `NO_SPLIT`。
- **第九批诊断复现台（一次性，只报数不入册、**不删**，留作 §二十二 的证据链）**：
  `_gm_q_restshown.py` —— 量 #35 的**双判据尺子**：① **显示一致性** = `|getBoundingClientRect()`
  渲染中心 x − (wx−CAM.x)|`（"字符该在哪"的**产品级口径**，不是实现位）；② **清场** = 停住后
  是否 `dead`。★**关键手法：跨"退出 `shots`"这一刻盯住同一个对象** —— 页内第一帧把该字符对象
  钉进 `window.__L`，之后每帧读**同一个对象**的 `wx` 与 `el`（退场前后是**同一把尺子**；
  换了对象就失去可比性，这正是"假绿"的常见来源）。参数 `--url/--ch/--dx/--dy/--frames/--vw/--vh`。
  ★**校准臂** `--url pre-restfix_1b4f8f63` ⇒ 11%、最大残差 804.96px、无爆开消失
  = **对已知坏样本报红** ✓（尺子不是假的）。
  `_gm_q_restreuse.py` —— 量 #35-c「停演的残弹还能不能捡回来再打一发」（**我改出来的风险，必须自己量**）：
  **6 项判据**（抓起 / 手持不计时 / 能挂弹弓 / 松手真飞且 `_rest` 清 / `restGone` 保持 0 /
  **该对象在 `shots` 里最多 1 次（`dup ≤ 1`）**），**全走真实鼠标**。
  ★默认**竖直上抛**（`--dx 0 --dy 45`，落回弹弓正上方 ⇒ 必在视口内；`--dx −62` 会让残弹停在
  `cx=1414.7 > 1400` 的视口外、鼠标点空）；带**视口守卫**（越界报 `INCONCLUSIVE`，**不许**报 `NO_REUSE`）。
  ★松手前**必须向后拉开**（`--pull-dx −30 / --pull-dy 40`）：在弹弓正中松手 ⇒ `pull≈0`，产品会当"没拉开"不发射。
  ★末态读数：**`REUSE_OK`**（六项全绿，`shots` 1/1）。★**必须配变异体跑**（只放大静置窗口，见下）
  ——**判据与该常量无关**，这样用是合法的，**不是放宽阈值**。
  `_gm_q_restreuse_cal.py` —— 上面那支的**校准臂（改前/改后都能跑）**。★它**不用 `shots` 定位**
  （改前构建里残弹已被 `splice` 踢出队列 ⇒ `shots[0]` 为空、上面那支直接 `INCONCLUSIVE`），
  改用 **DOM 定位**：在画布上的 `.char` 里找那颗落地的字符（`!e.closest('#panel')` + 有尺寸）。
  用途是回答"**拖回弹弓挂不上**是 #35 引入的，还是本来就不成立？" ⇒ 实测**三臂**：
  **改前 `pre-restfix_1b4f8f63` ⇒ `load=True` ✓ / 中间态 `dc878bae` ⇒ `load=False` ✗（红样本）/ 末态 ⇒ `True` ✓**
  ⇒ 是改出来的回归（见 §22.5-①），修后两侧皆 `True`。
- **第九批变异体**：`_mut_restslow_d37b6926.html`（**在册**：`SHOT_REST_T` 3.0 → 30.0，
  放大量产静置窗口，供 `_gm_q_restreuse.py` 用）；`_mut_restslow_dc878bae_superseded.html`
  （★**红样本**：由**中间态 `f2669bef`** 造出 ⇒ `_gm_q_restreuse_cal.py` 对它**必须**报 `load=False`，实测确实 False ✓）；
  `_mut_restslow_154000a3_superseded.html`（中间态 + 已修 `tickLoad` 顺序，实测 `load=True` ⇒ **不是**红样本，
  ★踩过"靠名字猜红样本"的坑）；`_diag_loadlog.html`（**一次性诊断变异体**：在 `tickLoad`/`glyphScreenOf` 里插
  `window.__tl/__gs` 日志 —— 就是它把 §22.5-① 的"读到世界位 **170**"抓出来的）。
- **第九批一次性诊断脚手架**（不入册、只增不减）：`_tmp_diag_grab.py` / `_tmp_diag_load.py` / `_tmp_diag_tl.py`
  —— 沿 IIFE 作用域逐层探"哪些名字能从页内读到"（结论：`shots/sl/isMass/freeLetter` 在 `window.__game` 里，
  而 `shotCandidate/tickLoad/glyphScreenOf` **不导出**；顶层 `var grab` 反而可读）。
- **第十批诊断复现台（一次性，只报数不入册、**不删**，留作 §二十三 的证据链）**：
  `_gm_q_shotpos.py` —— 量 bug①「弹丸瞬移」：判据 = `|渲染中心x − (wx−CAM.x)|`，
  **分两档**：P1 **停演帧**（`P._rest` 之后，阈值 3px —— 这一段"没人再盖 `wx`"，是真身所在）与
  P2 存活帧（阈值 30px，`mode=follow` 高速取样的固有量）。★三臂：正臂 `POS_OK`；
  校准臂 `--url pre-batch10` ⇒ **`POS_DRIFT`**（改前就是坏的）。
  `_gm_q_panel.py` —— 量 bug②「面板默认折叠 / 点不开」。★★**它是本轮唯一"没有它就量不到"的尺子**：
  其余探针为了能拖面板字符**一律先把 `sandbox_ui_mode` 钉成 `desktop`**，而 ② 的缺陷**只在触屏档**
  出现 ⇒ 那些探针全绿也**不是 ② 的证据**。判据 P1 默认未折叠 / P2 `#panel` 与视口**有实质交叠**
  （"看得见"的产品级口径，不读 `transform` 数值）/ P3 把手可点且 `.open` / P4 折得起来 / P5 展得开；
  P6（250ms 连点净切换次数）是信息项。★它**同时读一遍 auto 档**（不加 init script）只作打印。
  ★★**选红样本踩的坑**：`--url pre-b10c3` 实测 `PANEL_OK`（假绿！）—— 因为 `pre-b10cN` 是
  「第 N 件事**之前**」，`pre-b10c3` 里**已含 ①② 的修复**。真红样本是 `pre-batch10_31ccb323`
  ⇒ 报 `NO_PANEL`。**选样本前先 `grep` 确认它真缺那个东西**（§22.5 老教训第二次现形）。
  `_gm_q_build.py` / `_gm_q_ammo.py` / `_gm_q_fill.py` —— 分别量 ④⑤⑥ / ③ / ⑦，三臂结构
  （正臂 + `--url <改前备份>` 校准臂），详见 §23.2~23.5。
  `_gm_q_towerjit.py` —— **第七批的老尺子，第十批做了口径修正**（见 §23.7-①）：
  改成先按"安定窗口 Δx 极差 ≤ 2px"挑出「静止下来的塔块」再判，并加"无静止块 ⇒ INCONCLUSIVE"
  守卫。★**它目前没有红样本**（四臂含第七批起点全 `NO_TWR_JITTER`）⇒ 只报数、不作门禁。
  `_tmp_b10c7_smash.py` / `_tmp_diag_wx.py` —— 一次性诊断脚手架（前者：填充块帧级掉落定位，
  **必须一场景一页面**；后者：拦截 `wx` 赋值、逐行抓①的真身），只增不减留档。
- **第十一批诊断复现台（一次性，只报数不入册、**不删**，留作 §二十四 的证据链）**：
  `_gm_q_ammo.py`（**改**，第十批新建）：A3 判据**翻符号**成 `slingScreenX − cx`（>0 = 在弹弓**左边**），
  并新增**校准臂②** `--tag CALR`（原有的 `CAL` 指向 `pre-b10c3`，那一代**一颗弹药都没有** ⇒ 报 `NO_AMMO`，
  对"方向"**天然盲**）。⇒ 正臂 `AMMO_OK` / `CALR` `AMMO_BAD`。
  `_gm_q_fill.py`（**大改**，447→~560 行）：F1 从"数四颗按钮"改成"**滑条 + 数字框**逐项属性核验"
  （`[data-psize]` 必须 **0** 颗）；F3 的 `penN` 由 `≥1` **翻成 `==0`**（**负指标**，见 §24.3）；
  新增 `OCC_JS`（产品 `occ` 闸的**独立实现**，`--occ-pad 4px`）与 `occ_clear()` **夹具越界自检**
  ⇒ 非 0 报 `INCONCLUSIVE`、**绝不判 FAIL**；F5 重写成**双向**（真鼠标拖滑条 / 数字框键入，两向回灌都量）；
  判红分两档（无 `#psub` ⇒ `NO_FILL`；`#psub` 在但控件不对 ⇒ `FILL_FAIL`）。⇒ 正臂 `FILL_OK` / `CALL` `FILL_FAIL`。
  `_gm_q_camtower.py`（**新写**，约 340 行）：第十一批 ② 专属尺子。**判据形状（别改，见 §24.2 ★★）**：
  出口 `towerAnchorX` 不存在**只让 C2/C3 红，C4 照跑**。
  ★★**C5 在第十二批被改写**（原为**条件项**：塔心位移 ≥30px 才触发、否则 SKIP ⇒ **四次回归全 SKIP**、
  判据事实上是死的，见 §25.10.1）：现在改成**自己造加载** —— 把**"画第一笔之前就在场上的 `_fragile` 体"**
  （= 塔，与产品版本无关，不依赖第十一批才有的 `_tower` 标记）**整体瞬移** `--c5dx`（默认 120px，
  两参 `Matter.Body.setPosition` = 纯瞬移）。**C5 不再有条件豁免**：
  `allok = C1~C5 全 True`，且"没触发"记 **FAIL（判据空转）** —— 不许再藏在 SKIP 里。
  ⇒ 正臂 `CAMT_OK`（C5 塔心 Δ **120.0** / `camTowerTarget` Δ **0.00** / `CAM.x` Δ **0.00**，连跑 3/3）；
  `CALT` `CAMT_BAD`（C2~C5 全 FAIL，C5 **红在对的原因**上：`camTowerTarget` Δ **596.40**、`CAM.x` Δ **574.40**）。
  `_tmp_b11_diag.py` / `_tmp_b11_tower.py` —— 一次性诊断脚手架（前者：**三笔连画**逐帧量 `camTowerTarget`/`CAM.x`
  /存活填充块/最深 y/落地以下块数/峰值速度，**必须一场景一页面**，且要打印"**本次新增**块数与 x 区间"
  —— 只看全场会被旧块误导；后者：逐个塔块看位移/睡眠/速度），只增不减留档。
- **第十二批诊断复现台（一次性，只报数不入册、**不删**，留作 §二十五 的证据链）**：
  `_gm_q_filljit.py`（**新写**，约 390 行）：第十二批 ② 专属尺子。P1 出生干净（收笔同一 tick 逐对求
  AABB 交叠，非 0 即另一条病因）/ P2 落定不晃（**睡眠率是主判据** —— `stepStackFrict` 每次真灌速度都
  `Sleeping.set(up,false)`；`max|Δx|` 只报数不作门径）/ P3「下带上」仍在（切 `TUNE.bFrict` 0.60/0.08
  两臂量**位移**与**上层峰值速率**，**两条互为冗余**）
  ★★**门径形状（别改，见 §25.2 ★★）**：只看 **0.60 臂的绝对量**（`TH_FRICT_DX=16.5` / `TH_FRICT_V=70.0`），
  **不许用 `da/db` 的比值** —— `TUNE.bFrict` 同时是 Matter 的 `body.friction` 与自算摩擦的 `cap`，
  比值混两条通道、分母只有 3~8px ⇒ 噪声被放大，**曾让校准臂② 假绿一次**。
  ⇒ 正臂 `FILLJIT_OK` / `pre-batch12` `FILLJIT_BAD`（靠 P2 红：睡眠率 2%）/ `_mut_nostackfrict_a`
  `FILLJIT_FAIL`（`14.5px / 57px/s`，**两条都红**，连跑 6/6）。
  `_gm_q_filljoin.py`（**新写**，约 330 行）：第十二批 ① 专属尺子，三条规格**一一对应、不许合并** ——
  J1 没围住就不填（半圆 ⇒ `fillN` 必须 **0**）/ J2 两笔拼成一条才填（`fillN` == **尺子独立重算**的格数）/
  J3 一松手就重算（场上 `_fill` 必须是**新那一批**、不是两批之和）。★每笔前 `ensure_brush()`
  （否则 `made>0 && !TOOL.cont` 会自动解除武装、后两笔派不进去）。
  ⇒ 正臂 `FILLJOIN_OK`（0 ／ 29==29 ／ 29）/ `pre-b12a_711cd51a` `FILLJOIN_FAIL`（13 ／ 26≠29 ／ 55）。
  `_tmp_b12_filljit.py` / `_tmp_b12a_chain.py` —— 一次性诊断脚手架（前者产出 ② 的**三臂证据链**：
  原判据 2.44px/帧·0% 入睡 vs 短路变异体 0.00px/帧·100% 入睡；后者直接读**链首尾距**，
  证实"16 点圆"`close=False ⇒ headTail=54.63 / fillN=0`、`close=True ⇒ fillN=44`）。
  `_tmp_b12_restore_e7db.py` —— **逆替换复原**器：把当前文件的注释修正**逆着替换**回去、
  重建 `e7db2837` 并存档，**验收 = 重建 md5 必须等于记录值**（不符则**不写盘**）。实测 `MATCH ✓`。
- **第十二批变异体（放 `_backups/`，只增不减）**：
  `_mut_nostackfrict_a.html` —— 把 `stepStackFrict` **整段短路**（`if(false){…}`），
  用来证明"晃动就是从这个函数里灌出来的"（短路后 100% 入睡、整堆 bbox 一动不动）；
  ★它同时是 `_gm_q_filljit.py` 的**校准臂②** ⇒ 必须报 `FILLJIT_FAIL`（**判红能力**的活证据）。
- **第五批变异体（放 `_backups/`，只增不减）**：
  `index_20261007_mut-bounce.html`（关掉「撞碎 ⇒ 穿透」：`if(smashed){` → `if(false){`）、
  `index_20261007_mut-hitid.html`（还原"十块共用 `undefined` 命中键"：**读、写两处**的 `B._gid`
  都换回 `B.id` —— ★只改一处是造错的，见 §18.4）。
- **素材调研**：`_asset_research/`（生图样图，只作 §七 的证据）。

---

## 十、建筑为什么挪到 1500（第三批 #4）

用户只说「建筑和这边的弹弓离远一些」，但**挪多远是个需要论证的数**，不能随手给：

① **必须真的「不在这边」**：1280 / 1366 / 1400 下塔心 1670 均落在初始视野（屏宽）之外
⇒ 开场镜头**非移不可**（否则第三批 #7 要求的「先看建筑」动画没有存在理由）。
② **射程要够**：满拉 `132 × 12.86 ≈ 1698 px/s`、`g_eff = 2600×0.45 = 1170` ⇒
45° 射程 `1698²/1170 ≈ 2464px`、22° 时 ≈1890px。打到 1500px 处**余量仍有 26%**。

**★实测复核（探针 `E2`，2026-10-07）**：命中点 `[1577,534]`、命中相对速度 **1654**。
注意**不是塔心**（1670）—— 弹丸在塔**左面**（塔左缘 1605）就撞上了。
（原先注释里写的「22° 仰角在塔心处落点 y≈513」是我按公式推算写进去的，**已作废**。）
竖直 534 落在第 3 行（实测行心 `686/617/548/480/411`、`groundY=720`、共 5 行；该行块区间 516~580）
⇒「打在第 3 层」这个结论成立；`1654 ≥ V_SMASH(999)` ⇒ 必触发散架。

★塔位**与窗口宽度无关**：窗口放不下时不把塔拉回来贴住弹弓，而是改用 §十一 的视角平移过去看
（这正是 `_gm_diag_width.py` 现在要求 `dist == TOWER_GAP` **严格相等**的原因 —— 旧版的「夹逼」已删）。

---

## 十一、视角系统（第三批 #7）

### 11.1 为什么只能「包 `render()`」

主程序**压根没有相机**：全文件只有 `resize()` 里一次 `cvx.setTransform(dpr,0,0,dpr,0,0)`（**仅 DPR 缩放**），
`render()` 内部**从不重置变换**、全程直接用世界坐标绘制。
⇒ 想平移画面，唯一可行路径是**包一层 `render()` 注入 `−CAM.x`**。`CAM.x===0` 时走快路径（play 阶段零额外开销）。

配套收口（不然「镜头动了但交互没动」）：
1. `pointer.x` —— **劫持 getter** 统一 `+CAM.x`。前提已实证：全文件 10+ 处赋值**只有 `pointer.x = e.clientX` 一种写法**，**没有** `pointer.x = pointer.x ± k` 的自增 ⇒ 一个 `Object.defineProperty` 即可，各赋值点一字不改；
2. `inPanel` / `inTrash` —— 包一层（浮层坐标是**屏幕系**，不能被镜头平移带走）；
3. `tickLoad()` —— 加 `if(CAM.mode!=='play') return;` 门控（镜头动画期间不许装填）；
4. **★★DOM 字符层（第四批补）** —— canvas 之外还有一层：自由字母/BOSS 碎片是 **DOM 元素**，
   `setTransform` 对它们**无效**，必须单独减 `CAM.x`。第三批漏了这一层，
   在 `CAM.x=0` 时看不出来；第四批 play 态改成 −530 后立刻暴露（见 §十四 / §8.2）。
   弹丸用 `placeShot()` 处理，且**调用时机必须在 `stepCam()` 之后**；
5. **§8b 两侧箭头按钮** —— 还要把按钮矩形接进 `inPanel()`，否则主程序在 `document` 捕获阶段的
   监听会顺手在画布上落一个字符（见 §十六）。

### 11.2 九态机与缓动（第四批扩到九态）

`CAM={x,target,mode:'intro',hold:0,ft:0}`，`stepCam(dt)` 九态：

```
intro → hold → back → play ──(发射)──→ follow → peek → home → play
  ↑                                                              │
  └────────────(点右箭头) towerview → towerhold ─(点左箭头)──────┘
```

- 缓动用**指数**（与帧率无关）：`k = 1 − e^(−dt/τ)`，`CAM_TAU=0.34s`。
  ★不用「每帧 `x += (target−x)*0.12`」—— 那种写法在掉帧时会明显变慢、看起来僵硬。
- 跟随段**只平移 x、y 不动**（用户明确要求），且到建筑处**停止跟随**（`min(towerT, P0.gx−W/2)`）、缓动回 `play`。
- ★★**follow 档是硬跟随（`hard=true` ⇒ k=1），不走缓动** —— 见 §11.2.1。
- ★`towerview/towerhold`（第四批 #4）复用同一套缓动与收敛阈值，只是"目标"换成 `camTowerTarget()`；
  `towerhold` 是**等待态**（不自动离开，等玩家点左箭头），`play` 同理。

#### 11.2.1 ★★为什么跟随必须"硬"（用户：「过慢，要保持位于屏幕中部」）

一阶指数缓动跟踪**匀速**目标有**稳态滞后**：

```
滞后 = v · τ        弹丸 1654 px/s：τ=0.34 ⇒ 562px（将近半个屏）；τ=0.05 ⇒ 仍 83px
```

所以这不是"调参问题"——**只要 τ>0 就必然偏**，只是偏多偏少。要"恒在屏幕中部"只有 `k=1` 一条路。

- 观感代价：跟随期间弹丸在屏上基本静止、**背景在滚** —— 这恰是「愤怒的小鸟」的手感，
  也正是"位于屏幕中部"的字面实现。
- ★切换点**不跳**：发射瞬间 `P0.gx ≈ sl.x` ⇒ `P0.gx − W/2 ≈ slingT`，**恰好等于 play 态机位**，
  所以 `play → follow` 的位移是 0。这是"弹丸刚好从弹弓出发"这个物理事实给的 ——
  **若以后把发射点挪离弹弓，这里必须重新核。**
- ★`peek` 的 0.95s **没动**（第四批 #3 只缩短了"最开始展示时"的 `CAM_HOLD`，
  用户点名的是开场，别顺手动别的）。

### 11.3 判据（探针 H / D2 / I / J / N 段）

| 判据 | 内容 | 实测（第四批） |
|---|---|---|
| `okIntro` | 过程中**出现过** `hold` 与 `play` | `intro → hold → back → play` ✓ |
| `okIntroFramed` | `hold` 态时 `\|x − towerT\| ≤ 2`（镜头真的停在建筑上） | `x=970, towerT=970` ✓ |
| `okIntroOff` | `towerT > 0`（塔确实在初始视野之外，动画有存在理由） | ✓ |
| `okIntroHome` | 回到 `play` 时 `\|x − slingT\| ≤ 2`（**第四批改**：不再是 `x===0`） | `x=−530, slingT=−530` ✓ |
| `okHoldShort` | 开场在建筑上的停留 **≤900ms**（第四批 #3；旧值 1150 必红） | `hold=480ms` ✓ |
| `okFollow`（D2） | 发射后 `mode==='follow'` | ✓ |
| `okCamHome`（I） | 打完镜头回 `play` **且居中**（第四批改） | ✓ |
| `okFollowCenter`（J） | 跟随时弹丸**屏幕位置**极差 ≤12px 且均值离 W/2 ≤45px（**用 `getBoundingClientRect`**，见 §8.2） | 极差 `6.5px`、均值 `699.8`（屏心 700.0）✓ |
| `okNoTunnel`（J） | `stats.maxPen ≤ 12px`（接触瞬间最大重叠量，见 §十五） | `maxPen=0.4px` ✓ |
| `okNav*`（N） | 走一遍**真实鼠标**回路：`play`(只有右箭头) → 点右 → `towerhold`(只有左箭头) → 点左 → `play` 且居中；外加 `okNoLetter`（点按钮不在画布上落字符） | 全 True ✓ |

★`hold` 态截图 `_gm_7_intro_tower.png`、`back` 中途截图 `_gm_8_intro_back.png`、两个按钮态
`_gm_9_tower_btn.png` / `_gm_10_back_btn.png` —— 静态图只能证明「中间态存在」，
**缓动的观感只能靠连续帧**，所以判据锚在 `mode` 与 `x` 的数值上，不锚在截图上。

---

## 十二、删掉上/左/右边界（第三批 #6）—— **两套机制，只拆一套没用**

| 机制 | 位置 | 做法 |
|---|---|---|
| Matter 静态墙 | `ensureMatter()` 建的 `MW.wl`（左）/ `MW.wr`（右）/ `MW.wt`（上） | `unboundWalls()` 把它们从 Matter 世界摘掉（幂等，`inWorld` 标记判重） |
| 自由字符反弹 | `walls(B)` 的 `±8` 边界钳制 | 关掉三面，只留地面 |

★只摘 Matter 墙的话，**自由字母**（弹丸就是自由字符）撞到屏边仍会被弹回来 —— 用户会看到「建筑能飞出去、弹丸不能」。

★★这条还藏着一个**顺序前提**：`MW.wr` 在常见宽度下**正好压住塔位**（W=1280 时 `wr` 横跨 [1280,1880]，
整个把塔包住；W=1024 时与塔左列重叠 19px）⇒ **摘墙必须发生在方块出生之前**，否则方块出生在**墙体内部**被猛烈弹出。
这也是 §十三 那个「塔散成不同形状」的四个坑之一。

---

## 十三、★★「塔建在虚空上」整条链（第三批最贵的一条）

**现象**：塔位随窗口宽度散成不同形状（1024→1658、1280→1889、1400→1364、1600/1920→1636），
只有 1920 是对的。**四个坑叠在一起**，逐个实证才拆干净：

| # | 坑 | 怎么实证 | 修法 |
|---|---|---|---|
| ① | `MW.ground` 只覆盖 `x∈[−200, W+200]`（`rectangle(W/2, groundY+400, **W+400**, 800)`），而塔心 1670 在**草地之外** | `_gm_diag_drift.py` A/B：`cx=700` 600ms 内**完全静止**（fx 恒 665/734、v=0）；`cx=1670` **直接自由落体**（vy 130→303→433→607→780→910→1083） | 加宽 `MW.ground` 本体（**不是**另建「补丁地板」—— 补丁会被主程序当普通物体，**配对键 / 接触区标签 / μ·e 读数 / 贴地判据四处全乱**）。1920 之所以「正常」纯属巧合：`W+400=2320` 恰好盖住塔 |
| ② | **`MW` 是懒创建的**：`var MW=null` → `ensureMatter()` 在**第一个要建物理体的路径**里才建。启动时 `MW` 还不存在（实测 `BOOT.bootMW === false`） | 产品内加 `BOOT` 启动快照 | `widenGround()` 里**主动** `ensureMatter()`（它自带 `if(MW)return` 幂等、只依赖 `W/groundY/GRAV`） |
| ③ | 修完 ② 变成 **塔永不出现**（`fx=[]`）—— **死锁** | 探针 `fx` 为空 | 因为「没地面就不建方块」⇒ 没方块 ⇒ 永久没人触发 `ensureMatter()`。② 修法的「主动 `ensureMatter()`」正是解开这个环 |
| ④ | 右墙 `MW.wr` 压住塔位（见 §十二），且「先建塔、下一帧才摘墙」⇒ 方块**出生在墙体内部**被弹出 | `_gm_diag_build.py`：同步建造**完全正确**（所有宽度都是 1637/1703）⇒ 差异在「建完之后」 | `gameTick` 顺序改为 **铺地 → 摘墙 → 首帧建塔**；并在 `buildTower()` 内部**也**再调一次 `unboundWalls()`（`rebuild()` 路径同样适用） |

**修毕**：`fx` 在 1024~1920 全部为 1636/1635，`_gm_diag_width.py` → `GM_WIDTH_OK: True`。

★启动时序的最终形态：§9 **只** `relayout()`（不建塔），塔延到 `gameTick` **首帧**建（`firstBuild` 标志）
—— 因为只有到了首帧，`ensureMatter` + 铺地 + 摘墙才**都已经就位**。

**方法论**：四个坑分属「几何覆盖 / 对象生命周期 / 逻辑死锁 / 出生顺序」四个层面，
**A/B 对照法**（同产品同窗口、只变一个自变量）是把它们逐个分开的关键 ——
「看起来没生效」时先用 `_gm_diag_ground.py` 直接读**真实值**（本例中地面其实**已经加宽成功**，
`[−1035, 2435]` 宽 3470 —— 「没生效」是误判，真因是启动时序）。

---

## 十四、★★相机只覆盖了 canvas 层 —— DOM 字符是另一条"世界"（第四批最贵的一条）

第三批加相机时只包了 `render()`，**漏掉了一整层**。第四批把 play 态机位改成 −530 之后，
这个漏洞才被"放大"到肉眼可见（在此之前 `CAM.x=0`，两层恰好重合、看不出问题）。

| 层 | 是什么 | 相机怎么做 |
|---|---|---|
| canvas 场景 | 建筑方块、弹弓、碎块、地面、粒子 | 包 `render()` 注入 `−CAM.x`（§11.1）✓ 第三批已做 |
| **DOM 字符** | **自由字母（弹丸就是其中一员）**、面板字符、BOSS 碎片 | **不受 canvas 变换影响**，必须自己减 `CAM.x` ⚠ 第四批才补 |
| UI 浮层 | 面板、垃圾桶、两侧箭头按钮 | **屏幕系**，绝不能被动 ✅ |

**`wx/wy` 的真实语义是"屏幕坐标"**（主程序从来就没有相机）—— 实证：拖一个字符，
字符中心与鼠标只差 **+4.3px**（跟手）。因为抓取时 `grab.gx = pointer.x − d.wx`，
之后 `wx = pointer.x − grab.gx` ⇒ 里面隐含的 `−CAM.x` 恰好把 `pointer.x` 的"世界"语义**转回屏幕**。
⇒ 拖动链路是自洽的，**这也是它骗过探针的原因**（探针读 `getBoundingClientRect` 定目标再按那位置拖，
逻辑闭环、偏移被自己吃掉）。

**弹丸是唯一例外**：它由玩法层自建，`P.wx = P.gx`（**世界坐标**），所以成了唯一"不跟相机"的
DOM 字符（见 §8.2）。做法：**不碰 `wx`（保住主程序的碰撞/回收口径），只补显示** ——
`placeShot()` 在 `placeLetter()` 之后覆盖 `el.style.left = (wx − CAM.x) − w/2`，
且**必须紧跟在 `stepCam()` 之后**调用（放 `stepShots` 里会用上一帧的 `CAM.x`，
follow 档一帧差 1592/60 ≈ 26.6px ⇒ 屏幕抖动极差 36.7px）。

**已知偏差（记录在案，本轮不修）**：

1. **玩家手放在画布上的 m/M**：DOM 显示跟手 ✓（走主程序屏幕口径），但它静止后 `wx` 就固定在
   "当时的屏幕坐标" ⇒ 相机移动（回弹弓 `−530`、切建筑 `+970`）后，它的**显示位置**与它
   "物理上该在的地方"会错开 `CAM.x` 那么多。
   ★★**这句后面原本还跟着一句「现有玩法链路（丢上去 → 拖回弹弓）只用 `pointer`、不受影响」——
   那句话是错的，当天就炸成了 §十七 那次回归。** 病根是同一个：装填判定拿**屏幕系**的 `wx`
   去减**世界系**的 `sl.rx`。★教训：**在"两层坐标系"的章节底下写"某条链路不受影响"之前，
   要把那条链路上每一个坐标都读一遍** —— 当时只读了 `pointer.x`（它确实自洽，因为 getter 里
   带 `+CAM.x`，而抓取公式又把它减回去），没读 `sl.rx`（它不自洽），于是把"没查"当成了"没问题"。
2. 主程序的 **BOSS 碎片 / 面板飞字**等 DOM 特效同样没有相机补偿（在 play 态会整体偏 `−530`）。
   这些属主程序通用功能，本分叉不主动改。

★以后往这个项目加"跟随/缩放"类镜头时：**先列一遍"画面上有哪些东西"、逐个问它属于哪一层**
（canvas / DOM / UI），再动手 —— 只包 `render()` 一定会漏。

---

## 十五、弹丸碰撞：圆 vs 实心 OBB + 子步进（第四批 #2）

用户原话：「那个 m 怎么对那些建筑**直接穿过去了**？那个 m 也有碰撞箱啊，也和那些物体一样会被
那些物体阻挡啊，就像真实的抛一个物体砸过来一样，那些物体**真实的倾倒**，和**真实的撞击传递**。」

**"穿过去"是三层原因叠出来的**，缺一层都不会这么明显：

| # | 层 | 原来是什么 | 为什么会导致"穿过去" |
|---|---|---|---|
| ① | **物理壳** | 方块的 Matter 碰撞壳只是**四条 6px 边线**（`drawBoundaries` 注释 "ONLY THE LINE IS THE BOUNDARY"），**内部是空的** | 弹丸只要不压到那四条线，就能从方块**身体里**穿过 |
| ② | **玩法层判定** | 圆-圆近似 `hypot(hw,hh)*0.78 = 35.3` + 弹丸半径 20 ⇒ **判定半径 55px**，而方块**半宽只有 32px** | 离表面还有 23px 就算"命中"⇒ 隔空乱弹；反过来视觉上"没碰到就飞了" |
| ③ | **`_hitSet` 一票否决** | 同一块对同一颗弹丸只处理**一次**，之后永久免疫 | 撞过的方块，弹丸可以**从它身体里长驱直入** |

**修法**：

1. **圆 vs 实心 OBB**（新增 `shotVsBox(P,B,rad)`）：把弹丸中心逆旋转到方块**本地系** →
   标准「圆 vs AABB」（取 AABB 上离圆心最近的点，距离 < 半径即相交）→ 最近点即**真实接触点**、
   方向即**真实法向**，再正旋转回世界系。`pen = rad − d` 就是**穿透深度**（挑"最该处理的那一块"用）。
2. **`stepShots` 不再 `break`**：取**穿透最深**的一块做接触响应 —— 塔的列间缝隙只有 2px，
   同一帧可能与相邻两块同时接触，只处理一块会把另一块的穿插留下。
3. **`impact(B,P,C)` 重写**：
   - `firstContact` 门控 —— **施力 / 反弹 / 力矩只做一次**，位置修正**每帧都做**；
   - **真实倾倒**：按接触点相对质心的**力臂**（`(rx·ny − ry·nx)/(SQ/2)`）给角速度
     （`SHOT_TORQUE`）⇒ 撞在正中间不转、撞在角上转得最狠 —— 这才是"真实的力矩"；
   - **位置修正每帧做**（`P.gx = C.cx + nx·(rad+0.5)`）—— **这一条才是"不会穿过"的保证**；
     `_hitSet` 语义收窄成"只用于施力/反弹/力矩判重"。
4. **子步进**（★另一半保证，很容易漏）：`shotVsBox` 是**离散采样**判定，只在弹丸"当前所在位置"查重叠。
   `dt` 上限 0.05s、满拉弹丸 1700px/s ⇒ 一帧位移 **85px > 块宽 64px** ⇒ 弹丸能从块的一侧
   **直接跳到另一侧**、起止两端都在块外，**没有任何一次采样碰得到它**。
   ⇒ 把本帧 `dt` 切成若干份、**每份位移 ≤8px**（步数上限 20：最坏 2200×0.05=110px 需 ≥14 步）。
   切完之后单步穿透深度恒 <8px，位置修正随手就推回表面。

**证据**：探针 J 段 `okNoTunnel`（读产品自报的 `stats.maxPen`）**0.4px**；
E2 段「轨迹最右采样 x=**1568** < 塔左缘 **1605**」⇒ 这一枪**从未进入塔体**；
`_gm_6_shards.png` 里被撞的方块**明显倾斜**（力矩生效）、碎块飞散。

★`maxPen` 是**物理真值**、且是"用户看不到的东西"，所以它是合适的判据；
但**"看起来有没有穿模"仍需渲染层证据**（见 §8.2 的规则）。

---

## 十六、两侧箭头按钮与 `inPanel` 陷阱（第四批 #4）

用户：「在视角转回弹弓后，屏幕右边也要有一个**右箭头**的按钮，点击视角再次切换到建筑物，
然后点击**屏幕左边的按钮**再次切回」。

- **用 DOM 而不是画在 canvas 上**：DOM 天生是**屏幕坐标**、不会被相机平移带走；
  画在 canvas 上则要每帧反算位置 + 自己做命中检测。
- **样式全内联**：不借主程序的 `.rbtn/.sbtn/.sseg` —— 借用后主程序改样式会跟着变。
- 两个按钮 `navR('›')` / `navL('‹')`，`CAM.mode` 决定谁可见：`play` 只看得到右箭头、
  `towerhold` 只看得到左箭头（运镜途中都收起，免得与动画打架）。
- **★★陷阱（必须一起处理）**：主程序在 `document` 上**捕获阶段**监听了 `pointerdown/pointerup`，
  而且注册得比本层早 ⇒ 按钮上单纯 `stopPropagation()` **拦不住**，玩家点一次按钮，
  画布上会**同时在那个位置落一个字符**（按钮在屏幕左右边缘中部，对应世界坐标是一段空中）。
  可靠办法：**把按钮矩形接进主程序的 `inPanel()`**（第二层包装），主程序先问 `inPanel(x,y)`、
  为真就当成"操作浮层"。且**只在按钮真的可见时才拦**（否则屏幕两侧会留下看不见的死区）。
- 判据走**真实鼠标**回路（探针 N 段），并额外量 `okNoLetter`（点按钮前后 150ms 内场上 m/M 不变多）。
  ★这个窗口不能拉长：在飞的弹丸自己滑停落地也会让场上多一个字符，那是真现象、不是缺陷。

---

## 十七、★★拖 m 到弹弓「没反应」（第四批回归，2026-10-07）

用户原话：「不是，怎么现在把 m 什么的拖到弹弓附近**没反应**了」。

### 17.1 症状与根因

第四批把 play 态机位改成 `camSlingTarget() = sl.x − W/2 = −530`（弹弓居中）之后，
弹弓**被画在屏幕中部**（1400 宽 ⇒ 屏幕 700），而 `tickLoad()` 判"有没有拖到弹弓"用的是：

```js
Math.hypot(L.wx − sl.rx, L.wy − sl.ry) <= LOAD_R   // 修前
//              ↑屏幕系(=700)   ↑世界系(=170)
```

**屏幕减世界** ⇒ 恒差 `|CAM.x| = 530 > LOAD_R 112` ⇒ **永远挂不上**；
而拖到弹弓**左边 530px 的空中**（世界 x≈170 那一列）反而命中。这和 §十四 记的是同一个病根，
只是这次炸在了用户手上。

### 17.2 为什么"假绿"骗过了整套回归

| 尺子 | 修前写法 | 结果 |
|---|---|---|
| 探针 C 段 | `restX = a["slX"]`（世界 170）**当鼠标屏幕坐标用** | 落点在弹弓左 530px ⇒ 恰好命中 ⇒ `okLoad=True` ✅假 |
| `_gm_shot_sling.py` | `mouse.move(170, 588)` 同上 | 同上 ⇒ 拖动"成功" ⇒ 绿 ✅假 |
| 产品 | `L.wx − sl.rx` | 同一个口径错 |

**产品错 + 尺子错，两个错恰好互相抵消 ⇒ 全绿。** ★这是本目录第 2 贵的坑，仅次于 §8.2。
**教训：尺子必须能对"已知坏样本"报红。** 本轮为此给探针加了 `--url`（可指向任意版本），
并用 `_backups/index_20261007_pre-slingfix_21d81db0.html` 实测确认它**真的会红**
（`C okLoad=False`、`F okBodyLoad=False`、`GM_ALL_OK: False`）。

### 17.3 修法：屏幕 − 屏幕

新增两个函数（`index.html` 玩法层「弹弓的屏幕锚点／字形的屏幕位置」一节）：

```js
function slingScreenX(){ return sl.rx − CAM.x; }          // 弹弓的屏幕 x
function glyphScreenOf(c){ /* 读 c.d.el.getBoundingClientRect()，读不到退 B.x → wx */ }
function loadPos(){ return glyphScreenOf({d:sl.load, B:sl.loadB}); }   // ⇒ 屏幕系
```

判据改成 `Math.hypot(g.x − slingScreenX(), g.y − sl.ry) <= LOAD_R`。

★为什么用 `getBoundingClientRect()` 而不是 `wx/B.x`：① 那才是**用户眼睛看到的那一个数**；
② 它对"以后把质量体改成世界系"**免疫**（那时 `wx` 语义会变，DOM 位置不会）。

### 17.4 ★★`loadPos()` 有三个调用方，改口径必须**同时**改完

只改 `tickLoad` 会留新伤 —— 这是本轮的第二条教训：

| 调用方 | 画在哪 | 拿到屏幕系后必须 |
|---|---|---|
| `tickLoad()`（挂载判定） | — | 直接与 `slingScreenX()` 比 ✅ |
| `tryLaunch()`（拉伸向量） | — | 用 `p.x − slingScreenX()`；★相机**只做平移** ⇒ 该差值与世界系差值**完全相等**，发射方向/速度不受影响；`freeLetter` 落点仍用世界系 `sl.rx/ry` ✅ |
| `drawSling()`（皮筋/抛物线） | **canvas（世界系）** | **必须 `+CAM.x` 回世界系**，否则皮筋端点、`pulled` 判定、瞄准抛物线整体错 530px ❌ 漏了就是新 bug |

★y 一律不用换算：相机只做**水平**平移。

### 17.5 质量体路径：同源同病，一起被打通

面板拖出来的 `m` 落到画布后是**质量体**（`grab.kind==='body'`）。实测（`_gm_q_bodyframe.py`）：

- 在屏幕 `(430,250)` 松手 ⇒ 体 `B.x = 430`、字形 `wx = 430`、DOM 中心 `(434.3,245.5)`
  ⇒ **`B.x` 也是"屏幕口径"**（体是拿字形的 `wx` 建的 `BODY(L.wx,…)`，而显示在 `B.x`）；
- 拖到弹弓屏幕位 `700` ⇒ 体 `x=696`、DOM 屏幕 `695.5`（差 **0.5px**）、`loaded=True kind=body`。

⇒ "屏幕 vs 屏幕"这**一把尺子**同时打通了字符路径与质量体路径。
（★代价：`B.x` 与世界系差 530px 这件事本身仍没修 —— 见 §14 已知偏差 1，本轮只保证**装填可用**。）

### 17.6 验收（全部实跑）

| 项 | 命令 | 结果 |
|---|---|---|
| 语法 | `_gm_syntax.py` | `ALL_OK: True`（block 1 len 914655） |
| 字母路径 | `_gm_q_loadscreen.py` | VISUAL **True**（拖屏幕 700）/ PROBE **False**（拖世界 170）—— 正好互换 |
| 体路径 | `_gm_q_bodyframe.py` | 拖屏幕 700 ⇒ `loaded=True kind=body` |
| 主探针 | `_gm_probe.py --tag FIX2` | **`GM_ALL_OK: True`**；C `okLoad=True`（落点 clientX=700）；F `okBodyLoad=True okBodyFire=True`；J `okNoTunnel=True(maxPen=0.4)` |
| **尺子校准** | `_gm_probe.py --url <修前备份>` | **`GM_ALL_OK: False`**（C/F 双红）⇒ 尺子能红 |
| 特写 | `_gm_shot_sling.py` | `loaded=True pull=139`（与探针 D 段同值）；特写框已改运行时算 ⇒ 图上真能看到挂弹 |
| 零回归 | `_gm_diag_width.py` / `_gm_diag_frict.py` | `GM_WIDTH_OK: True` / `GM_FRICT_OK: True` |

### 17.7 遗留（记录在案）

- `_gm_shot_sling.py` **原来也是假绿**（`mouse.move(170,588)`）—— 修好产品后它立刻转红，
  这是"尺子开始说真话"的正证。已改为**运行时读** `sl.rx − CAM.x` 算屏幕锚点，特写框同步改为
  运行时算（原来写死 `x=60` 是"相机还在 0 位"的年代值 ⇒ 拍的其实是空地）。
  ★凡"写死了世界坐标当屏幕用"的地方，都要按 §17.2 这条线 grep 一遍。
- 其余 DOM 出口（手柄 / 参数框 / 垃圾桶 / 槽位）仍**没有**相机补偿 —— 本次只修用户报告的装填路径。

---

## 十八、★★第五批：m/M 撞击效果（撞碎⇒穿透 · 阈值反推 · 三个连环 bug，2026-10-07）

用户原话见 §〇 quater。三个子目标里，①「撞碎后只损失部分能量、继续往后飞」需要改**响应分支**，
②「提高破碎阈值」是一个**数**，③「第一层碎、第二层推」是**阈值取在哪**的问题 —— 三者是同一条链。

### 18.1 为什么「撞碎⇒穿透」必须**完全不碰法向分量**

原来的命中响应只有一条式子（不管碎不碎）：

```js
P.gvx-=(1+SHOT_BOUNCE)*vn*nx;    // SHOT_BOUNCE=0.35
P.gvy-=(1+SHOT_BOUNCE)*vn*ny;
P.gvx*=SHOT_KEEP; P.gvy*=SHOT_KEEP;
```

正面撞击时 `nx≈−1`、`vn≈−1592`（弹丸仍在朝 +x 钻）：

```
−(1+0.35)·(−1592)·(−1) = −2149      ⇒  gvx: 1592 → 1592−2149 = −557   ← 负！
```

**翻符号是 `(1+e)` 那一项干的**，后面乘任何小于 1 的系数都救不回来 ⇒ 弹丸朝**来路**弹回。
所以"撞碎后继续往后飞"不能复用这条式子，只能**只缩不放**：

```js
if(smashed){ P.gvx*=TUNE.smashKeep; P.gvy*=TUNE.smashKeep; }   // 0.72
```

实测（`_gm_q_smash.py` 第一击）：`v0=1653 → v1=`**`1190`**、`v1x=`**`+1147`** —— 两个数都能对上
`1592×0.72=1146`、`1653×0.72=1190`，说明**方向确实没被改**、能量确实只掉了 28%。

### 18.2 阈值不是拍的，是**反推**出来的

子目标 ③ 要求"第一层碎、第二层只被推动" ⇒ `V_SMASH` **必须夹在**两层各自的入射相对速度之间：

```
第二层 rel  =  第一层 rel × smashKeep  =  1653 × 0.72  ≈  1190
要求：      1190  <  V_SMASH  <  1653
原口径：    V_SMASH_0 = 999  <  1190        ⇒ 第二层也会碎  ← 正是要修的
取：        TUNE.smashK = 1.35  ⇒  V_SMASH = 1349
下侧余量：  1349 / 1190 = 1.13  (+13%)      上侧余量：1653 / 1349 = 1.22  (+22%)
```

- `1653` 不是理论值，是**满拉直击第 1 层的实测相对速度**（多轮稳定复现，探针 E 段 `peak=lastHit=1653` 同源）；
- `smashKeep` 与 `smashK` **在同一张 `TUNE` 表里**，因为它们是**一对耦合旋钮**：改任一个都要重算上式，
  否则不是"第一层碎不了"就是"第二层也碎"（这类耦合关系在 `TUNE` 的注释里已标明）。
- 上限 `V_MAX=2200` 仍留 39% 空间 ⇒ 更强的撞击（高处坠落 / 更满拉）照样能碎。

### 18.3 ★★失败 1：撞碎后弹丸**卡在残骸表面**（`_doomed` 时序）

`_gm_q_smash.py` 首跑读到的流水：

```
rel=1653  sm=1  v1=1190  @(1636,548)
rel=1191  sm=0  v1=324   @(1636,548)   ← 同一块！v1 掉到 324、方向还反了
```

根因是一处**时序**问题：

- `markDoom()` 只是把方块推进 `doomQ`，**真正移除**发生在**本帧末**的 `stepSmash()`；
- 而 `stepShots()` 是**子步进**的（每步位移 ≤8px）⇒ **同一帧的后续子步**还会再碰到它；
- 那时 `firstContact` 已为假 ⇒ 走"持续接触"分支把法向速度清零 ⇒ 弹丸**当场卡在残骸表面**，
  "撞碎后继续往后飞"完全不成立。

修法：`markDoom()` 加 `_doomed` 去重门（保证只登记一次），`impact()` **第一行**放行：

```js
if(B._doomed)return;   // 已登记散架、本帧末就消失 ⇒ 不再当墙
```

★`_doomed` 与 `_hitSet` 是**两件事**，别混：前者管"这块本帧末要消失、别再挡道"，
后者管"施力/反弹/力矩只做一次"。第一版就是想用 `_hitSet` 兼管两件事，才踩了这个坑。

### 18.4 ★★失败 2：`B.id` 对塔块**恒为 `undefined`**（深 bug）—— 以及**变异体造错**的一次

实测（产品里直接读）：

```
bodies.filter(b=>b._fragile).map(b=>String(b.id))  ⇒  十个 'undefined'
```

`mkBoundary()` 造塔块时**不写 `id`**，而 `P._hitSet[B.id]` 于是让**十块共用一个键**：

- `firstContact` 只在**整发弹丸的第一次命中**为真 ⇒ 之后撞到的每一块都只走"持续接触"分支；
- 后果：① `TUNE.knock`（把方块**推走**的力）**只施加给第一块**；② 力矩也只算一次。

修法：玩法层**自管身份号**，不动 `mkBoundary()`（那是主程序公共咽喉）：

```js
var _gidSeq=0;
if(B._gid==null)B._gid=(++_gidSeq);            // 惰性发放
var firstContact=!(P._hitSet&&P._hitSet[B._gid]);
…
P._hitSet[B._gid]=1;
```

★★**变异体造错的一次（本章最该记住的一条）**：第一版 `mut-hitid` **只改了"读"**：

```js
var firstContact=!(P._hitSet&&P._hitSet[B.id]);   /* 只改这里 */
…  P._hitSet[B._gid]=1;                            /* ← 写还是 _gid！ */
```

于是被读的那个 `undefined` 键**永远没被写过** ⇒ `firstContact` **恒为真** ⇒ 变异体与产品
**行为等价**，读数几乎一样（`v1 537` vs 产品 `539`）—— 我一度据此误判成"**这把尺子对 `_gid` 缺陷
不敏感**"。把**读、写两处都**换回 `B.id` 之后，差异立刻显形：

| 指标 | 产品（两轮一致） | `mut-hitid`（改对后） |
|---|---|---|
| 第 2 击 `v1` | 539 | **811**（+50%） |
| 第 2 击 `v1x` | +64 | **+371**（5.8×） |
| `impacts`（总命中次数） | **3** | **9**（3×） |
| 后续行为 | 第 3 击被弹回、收工 | 在 (1636,617) 残骸里**反复弹 6 次** |

★教训：**"还原一个缺陷"要还原它的完整机制**。只知道"`_hitSet` 的键有问题"不够 ——
得先把它的**读/写闭环**画出来再逐点改；只改一半得到的是"另一个看起来也合理的版本"，
它的**绿是假绿，红也是假红**。

### 18.5 失败 3：`maxPen` 从 0.4px **回涨到 11.9px**

探针 J 段判据上限 12px，11.9 只剩 0.1 余量。根因：`shotVsBox()` 挑"命中哪一块"用的是
**取穿透最深**，而**已登记散架的块**仍参与挑选 ⇒ 弹丸在它体内连走几步、把相邻块也顶深。
修法：挑选循环里加 `if(B._doomed)continue;`（与 §18.3 那条 `_doomed` 兜底**成对**）
⇒ `maxPen` 回到 **1.5px**（余量 8×）。

### 18.6 同轮发现：N 段 `okNoLetter` SKIP + 一条流程疏漏

- **`okNoLetter` 本轮 SKIP**：判据前提是"点击前场上没有在飞的弹丸"（`shots.length==0`），
  而 N 段跑在 E/F **两次射击之后**、弹丸按第三批设计"撞完不消失" ⇒ 前提**天然常不成立**
  （`FIVE2` 那次拿到 True 是弹丸恰好被回收的运气）。**不是产品回归**：同轮
  `okNavPlay/okNavTower/okNavLeft/okNavBack/okNavCenter` 全 True。
  修法建议：把 N 段提到 D 段（发射）**之前**，让前提自然成立 —— 留待专项，
  **不在收尾轮动在册探针**（避免给本轮证据链引入新变量）。
- **流程疏漏**：第五批动手前**漏了 `cp` 到 `_backups/`** ⇒ `80eaec06`（1484128 B）**不可复原**。
  本轮结论不依赖它（有 md5/字节数台账 + `_gm_q_smash.py` 读数 + 两个变异体），
  但违反了"改产品前先备份"的纪律，记一笔。

### 18.7 遗留（记录在案）

- 第二层（右列 x≈1704）当前位移只有 **6~22px**。「只推动一些」的**幅度**够不够是手感问题；
  要更强就调 `TUNE.knock` —— ★但它与"第一层被推倒的力度"是**同一个旋钮**，不能分开调。
- 弹丸**最终没穿过塔**：`shotMaxX=1576 < 塔左缘 1605`。撞碎第一层后又被第二层挡住、第三击被弹回。
  这是"第二层扛住了"的正常表现；若期望"打穿两列"，只能抬 `smashKeep` 或降阈值
  —— 但那会让**第二层也碎**，与子目标 ③ 直接冲突，**需用户确认**后再动。
- `okNoLetter` 的判据前提未修（见 §18.6）。
- **观察（未定性，留待专项核实）**：撞击连帧的**第三帧**（+440ms）里弹丸出现在**画面右缘**，
  而当帧读到 `CAM.mode=`**`peek`**、`CAM.x=`**`788`**、`stats.shots` **已空**（场上弹丸 0 个）。
  即：弹丸此时**已不在 `shots` 数组里**，而 `placeShot()` 的补偿正是**只对 `shots` 里的弹丸**
  生效（`for(var _si=0;_si<shots.length;_si++)placeShot(shots[_si]);`）。
  ⇒ 它**是否**因此在镜头切换后显示错位，本轮**没做像素级核验**，所以**只记观察与读数、不下结论**。
  （★若后续证实，属"弹丸不消失（第三批）× 相机（第三批）"叠加的**既有**问题，与第五批无因果。）

---

## 十九、★★第六批：方块「震动不停」+ 撞碎后「推不动后面的」（2026-10-07）

用户原话（一条消息里两个子目标）：

> 「@"…rec_2026-10-06-18-11-08.json" 这又是什么 bug，怎么这个 m 再这里震动个不停，卡 bug 抽搐了，
>   还有这个符号在打碎第一个物体后，对后面的物体的撞击推动效果不强，都不能推动后面的」

- **子目标 ①**：`m` 在某处**震动不停 / 抽搐** → 见 §19.2，**已修并验证**。
- **子目标 ②**：撞碎第一个物体后，**推不动后面的** → 见 §19.3~19.7，**已实现并标定**。
- ★与第五批 §18.7 的"第二层只有 6~22px"是**同一条**；但第五批当时判它"够不够是手感问题"、
  归入遗留 ⇒ 用户这次明确说"不行"，所以升级为**必须动**。第五批的「第二层不碎」照旧保住。

### 19.1 动手前的纪律（本轮全程只写 `game_mode/`）

主项目 `../index.html` 正由**另一 agent 并行维护**（本轮期间它的指纹从 `1932e68e…` 变到
`e7388a3c…`，1421760 B）⇒ 全程**一字节未碰**主项目。备份只建在 `game_mode/_backups/`。
动手前 `cp` 了 `_backups/index_20261007_pre-jitter_f1575770.html`（第五批末态，1493175 B）。

### 19.2 ★★子目标 ①「震动不停、抽搐」：位置修正**非幂等** ⇒ 每帧极限环

**症状**：方块落到某个位置后**一直高频抖**（不是衰减，是恒定振幅的抽动）。

**根因**（`impact()` 的"持续接触"分支）：位置修正写的是「定到 `rad+0.5`」——
即把弹丸/方块推到**刚好悬空 0.5px** 的地方。而下一帧重力又把它拉下来 **0.325px**
（`GRV*gravity/60² = 2600×0.45/3600`）⇒ 又判"接触" ⇒ 又被推回悬空 ⇒ **无限循环**。
**振幅 = 0.5px 的推回量、周期 = 1 帧** ⇒ 看起来就是"抽搐"。

★★**关键是"非幂等"**：修正量必须保证"修完它**真的**不再接触"，否则每一帧都要重来。
`rad+0.5` 是**欠**修正（留了缝但仍被重力反复压回）；改成 **`rad-0.25`**
（刻意**过冲** 0.25px，让判据 `d>=rad` 是真的不接触）⇒ 修一次就稳定。

**验证**（`_gm_q_jitter.py --drop`，只报数不入册）：

| 量 | 修前 | 修后 |
|---|---|---|
| y 极差（观察窗） | **0.327 px** | **0.01 px** |
| vy 值域 | `0 ↔ 19.5` | 恒 **0** |

**★预期副作用（别当成新回归）**：`maxPen` 从 **1.5px** 变成 **2.6~2.9px**。因为修正现在是
**过冲**的，接触瞬间允许压得更深一点 —— 这正是"不再反复推"的代价。判据上限 12px，**余量仍 4×以上**。

### 19.3 子目标 ② 基线量化：把"推不动"变成一个数

`_gm_q_smash.py` 新增**按列分组位移**（`PROBE_SNAP_JS`/`PROBE_READ_JS`）——
发射前把 10 个方块**对象引用**存进页内闭包 `window.__pb`，列号由发射前 x 聚类得出
（不依赖产品暴露塔心），读回时用 `bodies.indexOf(b)>=0` 判活。
★**身份 = 数组下标**（不能靠 `_gid`：它是产品**懒惰发放**的，发射前塔块还没有）。
★**零侵入**：`__probe*` 前缀在 `index.html` 里 `grep` 计数为 **0** ⇒ 夹具绝不替产品赋值。

**基线读数**（`--shock 0`，即"没有这个旋钮"时的真实表现）：

```
第1列(迎弹面) 存活 4/5  前移均值  −92.0px   （碎 1 块 + 上面两块向左倒）
第2列(背面)   存活 5/5  前移均值  +13.0px  Δy均值 +0.0   ← ★"纹丝不动"
```

第二列 Δy **全部为 0** = 不但没被推走，**连歪都没歪**。这正是用户说的"推不动后面的"。

### 19.4 ★★轨迹探针定性：真因不是"力度小"，是**弹丸根本没走到**

新建 `_gm_q_traj.py`（逐帧轨迹，一次 `evaluate` 原子取数）。★第一版全 `null` 的坑：
`shots` 是玩法层 IIFE 内的变量，`evaluate` 里裸写取不到、被 `try/catch` 吞掉 ⇒
150 帧全 null（看着像"没发射"）。必须用真源 **`window.__game.shots`**（诊断出口）。

**结论（两条独立通道互验一致）**：

- 弹丸中心**最远 x = 1577**，而塔的**前表面在 1604** ⇒ **它从头到尾没越过塔的前表面**；
- 逐帧 vx：`1593 → 1147 → 73 → −241` ⇒ 撞碎第一块后剩的 1147px/s，**两帧之内**
  就被**同一列的相邻块**吃掉了；
- 两列中心只隔 **66px**、弹丸直径 **48px** ⇒ **没有空间**把"剩下的速度"变成位移；
- 命中流水 `bx` 三次全在 **1635/1636** ⇒ **第二列一次都没被弹丸碰到**。

**对比实验（决定性）**：把仰角改陡（`--dy 70`）后弹丸打掉第一列顶层**直接命中第二列**
（`(1704,411)`）⇒ 整列被推飞 **+564px**（Δy+543）。⇒ **力度本身够**，
"推不动"的真因是**弹丸走不到那一列**。所以调 `smashKeep`／阈值**全部无效**
（它们管的是"弹丸还剩多少"，而弹丸根本没有路）。

### 19.5 实现：`shockForward()` —— 把"碎块带走的那份动量"交还给后面那一列

**物理口径**：撞碎的那一块**不能带着动量凭空消失**，否则"打碎第一块"与"那里本来没东西"
对手感完全等价 —— 用户看到的正是"碎了一块，后面纹丝不动"。
`TUNE.shock` = 这份动量里**沿弹丸来向、前传给正后方一列**的比例。

三条口径（都写进 `index.html` 注释）：

- **只前传水平分量**：撞击瞬间竖直分量是**向下**的（实测 vy≈+538），传给方块等于把它
  压进地面 —— 只增摩擦，白给；
- **只给正后方那一列**（`SHOCK_NEAR/SHOCK_REACH/SHOCK_LAT`）：塔只有两列，这正是"后面的物体"；
- **★与 `smashKeep` 是分工不是叠加**：`smashKeep` 留在弹丸身上，`shock` 交给后方那一块。

**挂在 `smashed` 上、不是 `firstContact` 上**：`firstContact` 前提更强（`_hitSet` 门控），
若弹丸"先轻碰再重击撞碎"，`firstContact` 会是假 ⇒ 前传就漏掉。挂在 `smashed` 上才不漏。

**★不碰破碎阈值** ⇒ 第五批「第二层只推动、不碎」原样保住（0.06 档前传的速度增量
约 `1593×0.06 ≈ 96px/s`，离 `V_SMASH=1349` 极远）。

### 19.6 ★★第一版失败 → 第二版：为什么必须"整列同一个增量"

**第一版 `SHOCK_LAT = SQ*1.1`（≈70px）⇒ 只有撞点上下 3 行吃到冲量**，列内其余块没有
⇒ 整列被**剪切**（中间被推走、上下还钉着）。实测响应**完全不可控**：

```
0.00 → +16px ｜ 0.02 → +20 ｜ 0.05 → +28 ｜ 0.08 → +352 ｜ 0.12 → −69（列塌成一团，有块被甩回左边）
```

**0.05 到 0.08 之间直接跳两个数量级，中间没有可用档位。**

**正解**：**整列给同一个速度增量**（`SHOCK_LAT` 取到整列高度、`SHOCK_NEAR=SQ*0.75`
把"被撞碎那一块**自己这一列**的邻居"排除掉 —— 它们本来就由 `TUNE.knock` 推，再前传
等于同一块吃两次力，且**目标错位**）。
刚体平移**不产生剪切** ⇒ 滑动距离只由地面摩擦决定（`d = v²/(2μg)`）⇒ `shock` 变成**单调可调**。

**第二版仍有一个失稳**：整列等速时，**柱脚先被地面摩擦刹住、上半截"超前"** ⇒ 叠堆**前倾** ⇒
实测 `--shock 0.065` 时上面两块被甩到 y=1220/1388（**在空中**）。
修法：**`SHOCK_TAPER=0.6`** —— **越高给得越少**（柱脚 1.0 → 顶层 0.4），
初始就有"底快顶慢"的**后仰**量，正好抵消地面摩擦造成的**前倾** ⇒ 整列保持**刚性平移**。
★等价说法：冲量是**从柱脚往上衰减地**传进这一列的（随与地面/下部的接触传入）。

### 19.7 ★★标定表：这套响应是**阈值型**的，「稳定」与「明显」对立

`_gm_q_smash.py --shock` 扫参数（每档 3 发）：

| `shock` | 第二列前移均值 | Δy 均值 | 稳定性 |
|---|---|---|---|
| 0.05 | **+29.6px** | −0.2 | **3/3 全稳** |
| **0.06** | **+33px** | −0.2 | **3/3 全稳** ← **默认取这里** |
| 0.07 | +40.8 **或** +582.8 | 0 或 +413 | **双稳（随机二选一）** |
| 0.08 | +45 **或** +483 | 0 或 +294 | 双稳 |
| 0.12 | +343 | +138 | 已爆（整列倾倒、有块在空中） |

⇒ **稳定上界 = 0.06，0.07 起进入"双稳悬崖"**（同样的参数，约一半概率整列被推飞）。

★★**诚实结论**：用户选的档位描述是"前移 60~120px、顶部微微歪斜"，但**"明显"无法靠加大
`shock` 拿到** —— 要 60px 就得越过悬崖。这套响应里"稳定"与"明显"是**对立**的，
**0.06 已经是「不散」前提下能给出的最大稳定位移**：整列平移 +33px、且**完全站直**（Δy≈0）。
要再大只能动**别的**旋钮（塔块与地面的摩擦 / 破碎判据），那是另一批的事，**需用户确认**。

**末态对照图**（`--shot`，用产品自带的**建筑视图** `CAM.mode='towerhold'` 取景）：

- `_gm_knock_off.png`（`shock=0`）：第二列**直立不动**，第一列上面两块向左翻倒；
- `_gm_knock_on.png`（`shock=0.06`，新默认）：第二列**整列右移 ~33px**，顶上两块
  相对下层**略错位 ~14px**（TAPER 让顶部慢一点）⇒ 正是"被从后面顶了一下、上面还没跟上"，
  **站直但不死板** —— 与用户选的「推得明显但不散」一致。

★`--shot` 第一次实现**拍到了弹弓和草地**（塔在画面外）：因为 `case 'play': CAM.target=slingT;`
（20805）**每帧**把 target 拉回弹弓位，直接写 `CAM.x` 下一帧就被平滑覆盖。
**正解**：切到产品自己的 `CAM.mode='towerhold'`（该分支只写 `CAM.target=towerT`，
到位后就停）⇒ 取景稳定且与产品口径一致。
★注意 `towerCenterX()` 是**存活可碎块的 x 均值**（20730）⇒ 残局不同则取景中心略不同
（BASE/FINAL 差 ~9px，不影响对照）。

### 19.8 零回归

- `_gm_syntax.py`：**ALL_OK: True**（3 个 script 块，block 1 len 926287）。
- `_gm_probe.py`：**`GM_ALL_OK: True`** ×4 次。E 段 `okKnock=True okSmash=True`
  （frag 10→9）⇒ **第五批"第二层不碎"未被破坏**（因为没碰阈值）。`okNoTunnel=True`
  （`maxPen` 2.6~2.9px，见 §19.2 的预期副作用）。其余 A/C/D/D2/F/G/H/I/N 全绿。
- 单跑复绿：J 段见 §19.9。

### 19.9 ★顺手修准的一条尺子：J 段 `okFollowCenter` 混入了"撞后反弹"

第六批第一次跑探针时 J 段报 **12.0px**（判据上限 **12** ⇒ **贴线通过**），而第五批记录是
**5.3px**。同一产品版本连跑两次：**14 帧 → 12.0px**、**15 帧 → 3.3px**。
⇒ 差异只在"采样窗口末端有没有采到那几帧**弹丸撞塔后反弹**"，是**采样相位**，**不是产品回归**。

**这不是"产品有缺陷"、是"尺子不准"**（L058~L060）：J 段的语义是"镜头跟着弹丸走、
弹丸稳在屏幕中部"，而撞塔瞬间弹丸**自己急刹并反向**（vx 1593 → −241，两帧内），
一阶跟随的镜头**必然**滞后 ⇒ 那是"目标自己变向了"，不是"镜头没跟住"。
把非被测层（撞击响应）混进被测层（相机跟随），就会得到一条**会随机贴线**的判据。

**修法**：采样条件加 `and sp.get("vx",0) > 0`（只在"弹丸尚在朝塔飞"时判居中）。
★**阈值 12 与均值容差 45 一字未动** —— 这不是放宽，是把口径收回到判据真正想量的区间。
**验证**：收窄后连跑两次 → **10 帧 / 屏 x 极差 0.0px / 均值 699.9**（屏心 700.0）。
从"12.0 贴线"变成"零波动"，且揭示了真事实：**撞击前弹丸在屏幕上钉得死死的**。

### 19.10 遗留（记录在案）

- **「明显」的幅度天花板**：见 §19.7 —— **需用户拍板**是否要动更大的旋钮
  （降低塔块与地面的摩擦 / 重定破碎判据）来换取 60~120px 的位移。
- **`shock` 只前传、不回传**：撞点**后方/侧后**的块（`rx<=0`）不参与；
  若期望"崩碎时周围一块被震开"，是另一套（径向冲击）语义。
- **被前传的块若之后又被弹丸撞上，会再吃一份 `TUNE.knock`** —— **有意保留**：
  现实里"碎块砸过去"与"弹丸本身撞上去"本来就是两次。
- `_gm_q_jitter.py` / `_gm_q_traj.py` **只报数、不入册、不删**（与 `_diag_*` 同规）。
- `okNoLetter` 的判据前提未修（承 §18.6）。
- 第五批 §18.7 的"第三帧弹丸在画面右缘"观察**仍只记不判**（本轮未做像素级核验）。

---

## 二十、★★第七批：整页抖动 · 拖动跟手 · M 的三倍质量（2026-10-07）

用户原话（三件，**逐句 = 独立场景**）：

> 「这个 M 还是存在会与那个方块之间不断抖动抽搐的问题，只要落在了方块上面就会这样
>  还有一个 bug，在视角运动期间拖动上面的字符，会导致其定位偏移很远，而不是锁定窗口的绝对坐标进行跟手
>  然后增加一个效果，M 是 m 的三倍质量，所以撞过去的动能也会更大」

> ★★**口径订正（第八批，用户随后澄清）**：上面那句「不断抖动抽搐」我**理解错了**。用户原话：
>
> > 「不是，我的意思不是抖不抖的问题，而是那里一直卡 bug，一直不断冒出**只有碰撞散架才会出现的
> >  粒子效果**，等于是一直在冒粒子」
>
> ⇒ **用户报的现象是"一直冒粒子"**，不是页面在抖。
>
> 本节 ① 的那条修复（`shake()` 收进 `firstContact` 门）**仍然有效、不回退** —— 它确实是一个
> 独立缺陷（实测后半段 `document.body` 非零位移帧 **120/120 → 0/120**，见 §20.2），只是**并不是
> 用户看到的那个东西**。两个现象**同源**：都把"只该发生一次的撞击响应"写进了 `impact()` 里
> **每帧都做**的那一段（`shake` 与 `burstParticles` 是同一段里的两行）。⇒ 第三处（用户真正
> 看到的那条）见 **§二十一**。★教训：用户描述的**现象**与我在代码里找到的**缺陷**都成立时，
> 也只能证明"这是个缺陷"，**不能据此认定这就是用户说的那个**——必须回到现象本身去复现。

### 20.1 三个子目标：根因一句话 + 判据读数

| 子目标 | 根因（一句话） | 判据读数（改前 → 改后） |
|---|---|---|
| ①「M 落在方块上不断抖动抽搐」 | `shake()` 被放在 `impact()` 里**每帧都执行**的那一段 ⇒ `shakeT` 每帧清零、`k` 恒为 1 ⇒ `document.body` 每帧随机平移 ±3px、**永不衰减** | 末段非零位移帧 **120/120(100%) → 0/120(0%)**；\|dx\| 均值 **1.470 → 0.057px**；全程 232/240(97%) → 17/240(7%) |
| ②「视角运动期间拖字符偏移很远」 | 抓取/拖动读的是 `pointer.x`（**世界系**，被 `get` 劫持 `+CAM.x`），而字符的 `wx/wy`・DOM `left` 是**屏幕系**；相机静止时两系相减**恰好抵消**（所以历轮都没发现），一动每帧多出 Δ`CAM.x` | 跟手偏差漂移 **1477.8px → 0.0px**（改后恒 −2.7px = 锚点/DOM 中心的固有量；同期 `CAM.x` 走 **1212.6px**） |
| ③「M 是 m 的三倍质量 ⇒ 撞过去的动能更大」 | `B.mass` 早就是 m⇒1 / M⇒3（5594），**但弹丸这条线一个字都没读它** ⇒ m 与 M 的撞击读数**逐位相同** | 首撞**直传冲量** `dv`：m=826 → M=1239（**1.500×**）；末态方块峰值速度 573 → 1027~1251px/s；第 2 列前移 +32 → **+283px** |

### 20.2 子目标①：抖的不是方块，是**整个页面**（前两批为什么修不到）

**为什么前两批修错了地方**：第六批 §19.1 修的「方块震动不停」修的是 `impact()` 里那条
**位置修正**（`rad+0.5 → rad-0.25`，消掉 `y 344.76↔345.09` 的 0.33px 极限环）——
那是**真的**、也真的修好了（`_gm_q_jitter.py` 至今读数 `0.01px`），但**不是用户说的这一条**。

**真因**（新尺子 `_gm_q_shakejit.py` 才量到）：
`impact()` 尾部的 `if(typeof shake==='function')shake(Math.min(10,3+sp/400),0.28);`
**落在"每帧都做"的那段代码里**（与位置修正同一段，见 `impact()` 里 `rad-0.25` 那条长注释）。
而 `shake(a,d)` 的**第一件事**就是 `shakeAmp=…;shakeDur=…;shakeT=0;shakeOn=true;`：

- `stepShake` 每帧算 `k=clamp(1-shakeT/shakeDur,0,1)`；
- `shakeT` 被 `impact()` **每帧清零** ⇒ `k` **恒为 1** ⇒ 振幅恒 = `3+sp/400`
  （弹丸停住后 `sp≈0` ⇒ **恒 3px**）、方向**每帧随机**；
- 结果：`document.body.style.transform = translate(±3px,±3px)` **每帧换一个随机方向、永不衰减**。

**★为什么"物理采样永远看不到"**：这条抖发生在 **DOM 渲染层**（`document.body` 的 CSS transform），
不在任何 `mb.position / B.x / P.gy` 里。前两批的探针全部读物理量 ⇒ **读数一片太平**。
实测铁证（同一帧）：**弹丸物理 y 极差 0.000px** 而 **后半段 120/120 帧 `body` 都有位移**。

**修法**（一行门控，与 `knock/torque` **共用同一个 `firstContact`**）：

```js
if(firstContact&&typeof shake==='function')shake(Math.min(10,3+sp/400),0.28);
```

★**口径为什么必须共用 `firstContact`**：同一次撞击的"施力 / 反弹 / 力矩 / 震感"是四个侧面，
**必须同生同灭**；单独给 `shake` 另造一个判重门 ⇒ 迟早出现"推了一次、震了三次"这类不对称。

**读数**（`_gm_q_shakejit.py`，注入 M 压到塔顶、采 240 帧）：

| | 前半段 | 后半段 | 全程 | \|dx\| 均值 |
|---|---|---|---|---|
| 改前 | 112/120(93%) | **120/120(100%)** | 232/240(97%) | 1.470px |
| 改后 | 17/120(14%) | **0/120(0%)** | 17/240(7%) | 0.057px |
| 对照：弹丸物理 y 极差 | — | **0.000px（改前后都如此）** | | |

★`impacts` 仍从 0 涨到 230（**每帧都在接触**，这是"压在方块上"的正常状态）——
说明我们关掉的是**震感**，不是**接触**。改后那 17 帧非零位移全部落在"真撞上那一下"的窗口内。

### 20.3 子目标②：`pointer.x` 是世界系，而字符链路是屏幕系

`pointer.x` 在 ~20782 行被 `Object.defineProperty` 劫持：

```js
get:function(){return _pxRaw+CAM.x;},   // ★读 = 世界坐标
set:function(v){_pxRaw=v;}              // ★写 = 原始 clientX（屏幕）
```

⇒ **读 `pointer.x` 得到的是世界坐标**（`pointer.y` **没有**被劫持，仍是屏幕系）。

**为什么历轮都没暴露**：抓取时存 `grab.gx = pointer.x − d.wx`（世界 − 屏幕），
拖动时又 `L.wx = pointer.x − grab.gx`（世界 − …）—— 两个 `CAM.x` **在相减里互相抵消**，
所以相机静止时**结果恰好正确**。相机一动，两次读取之间 `CAM.x` 已经变了 ⇒ 每帧多出 Δ`CAM.x`
（follow 档一帧 `1592px/s × 1/60 ≈ 26.6px`）⇒ 字符**离开指针**、且越拖越远。

**修法**：给 `pointer` 加一个**屏幕系 x 出口** `pointer.sx`（`enumerable:false`），
把**字符拖动链路 6 处**从 `pointer.x` 改成 `pointer.sx`（同系相减）：

| 处 | 行（约） | 改动 |
|---|---|---|
| 面板拖出抓取 ×2 | 7029 / 7055 | `gx/gy/lx/ly/start` 全改 `pointer.sx` |
| 画布抓字符 ×2 | 7078 / 7090 | `gx:pointer.sx-d.wx` |
| letter 拖动分支 | 7413~7419 | `L.wx=pointer.sx-grab.gx` + 速度差分 |
| `_moved` 判定 | 7545 | `Math.abs(pointer.sx-grab.start)` |
| `__lastDownLetter` ×2 | 7080 / 7092 | `x:pointer.sx`（诊断口径也统一） |
| 触摸放置 | 7565~7569 | `gdDown({clientX:pointer.sx,…})` |

★**零侵入**：老代码仍读 `pointer.x`（世界系语义不变），只有这条链路换系。
★**y 不需要改**：劫持只做了 x。

**读数**（`_gm_q_dragcam.py`，边移鼠标边采样）：

| | 跟手偏差（字符 DOM − 鼠标 x） | 同期 `CAM.x` |
|---|---|---|
| 改前 | 随相机漂移，**极差 1477.8px** | — |
| 改后 | 首 −7.8 / 末 −7.8 / **极差 0.0px** | **1212.6px** |

### 20.4 子目标③：质量第一次在这条通道上生效

#### (1) 先证明"改前完全没体现"

`B.mass` 早就是 m⇒1 / M⇒3（5594 行 `B.mass=(B.massG.type==='M')?3:1`），
**但弹丸这条线一个字都没读它**：`tryLaunch()` 用同一个 `LAUNCH_K` 打出去、
`impact()` 用同一个 `TUNE.knock` 推方块。

`_gm_q_massimp.py --tag R7C-BEFORE`（改前实测）：

| 项 | m | M |
|---|---|---|
| 入射 `vx` | 1592.64 | 1592.14（同一次拉伸，差值是拖拽抖动） |
| 入射动能 ½mv² | 1.441（相对） | **4.322**（= 3×） |
| **方块峰值速度** | **573** | **573**（**比值 1.000×**） |
| 第 2 列前移均值 | +35.8 | +33.4 |
| 命中流水 `v0/v1/v1x` | 1653/1190/1147 ｜ 1191/542/71 ｜ 619/296/−240 | 1652/1189/1146 ｜ 1191/518/23 ｜ 606/333/−208 |

⇒ **M 自带 3 倍动能，撞击上零体现**。

#### (2) 口径：动量守恒，而不是"把 knock 乘 3"

碰撞传给对方的动量 ∝ m₁·v，而"对方被推走多快"还要除以**对方自己的质量**：

    Δv₂ = (1+e)·[m₁/(m₁+m₂)]·v

本层所有可碎方块同尺寸 ⇒ 同一个质量 `BLK_MASS=1`。把上式对 `m₁=m₂=1` **归一化**，
得到唯一的**动量传递因子**：

```js
var SHOT_MASS={m:1,M:3};      // 与主程序 B.mass 同口径
var BLK_MASS=1;
function shotMass(ch){var v=SHOT_MASS[ch];return (typeof v==='number')?v:1;}
function shotMassShare(P){var m1=shotMass(P&&P.ch);return 2*m1/(m1+BLK_MASS);}
```

- `m₁=1`（m）⇒ `2·1/(1+1)` = **恰好 1.0**（IEEE 精确）⇒ **m 的行为一字不变**（本轮硬承诺）；
- `m₁=3`（M）⇒ `2·3/(3+1)` = **1.5** ⇒ 方块拿到的动能 ≈ 1.5² = **2.25 倍**，
  而 M 自带的入射动能是 **3 倍**。**"3 倍质量"与"3 倍推力"的差别正在这里。**

★**为什么不直接乘 3**：乘 3 等于宣称方块的惯性为零。真实两体碰撞里对方越重、
传给它的速度增量越小。

#### (3) 只挂在三处"动量传递"上

| 处 | 表达式 | 含义 |
|---|---|---|
| `impact()` | `nvx=cur.x+P.gvx*TUNE.knock*km/60` | **把方块推走** |
| `impact()` | `wAdd=SHOT_TORQUE*km*lever*(…)` | **让方块倾倒**（角冲量） |
| `shockForward()` | `f=TUNE.shock*shotMassShare(P)*v0x/60` | **撞碎后冲量前传** |

★★**三处必须同生同灭**：只挂 `knock` ⇒"推得动但转不起来"；只挂 `torque` ⇒"转得起来推不动"。

**刻意不动的两处**（都是有理由的，不是遗漏）：

- **`SHOT_BOUNCE`（恢复系数）不动**：恢复系数是**材料属性**、与质量无关（教科书口径）；
- **`V_SMASH`（破碎阈值）不动**：它是**速度**口径（第五批用户明确要求）。M 撞得更狠 ⇒
  被推飞的方块自己更快 ⇒ 在 `collisionStart` 那条通道上更可能撞碎邻居 ——
  **强度差是涌现出来的，不是偷偷改阈值**。

#### (4) 读数

`_gm_q_massimp.py --tag R7C`（改后）：

| 项 | m | M | 说明 |
|---|---|---|---|
| 入射 `vx`（前提自检） | 1592.64 | 1592.14（偏差 0.03%） | 同一次拉伸 ⇒ 对比有效 |
| **`km`（因子自检）** | **1.0** | **1.5** | 唯一真源 `shotMassShare` |
| **首撞直传冲量 `dv`** | **826 px/s** | **1239 px/s** | **比值 1.500×**（口径值，绝对断言） |
| 方块峰值速度（末态） | 573 | 1027 ~ 1251 | 1.79 ~ 2.18×（**cascade 会放大**，见下） |
| 第 1 列前移均值 | −144 ~ −194 | −12 | |
| 第 2 列前移均值 | +32 | **+283px** | 背面那列被推出去一个多身位 |

★★**为什么"末态比值"不等于 1.5 而"直传比值"恰好 1.5**：
末态位移里混了**地面摩擦、方块互撞、整列倾倒**这些**非被测层** ——
直传那一份是 1.5，但方块被推得更快之后**撞邻居也更狠**，cascade 把它放大到 1.8~2.2
（连跑三次：1.792 / 1.825 / 2.181，**是混沌放大，不是数值噪声**）。
⇒ **判据必须取"撞击那一下给了多少"（`dv`）**，末态只作参考。
这正是"判据要挂产品级语义、别挂引擎实现位"那条纪律的又一次应用。

**视觉复核**（`--shot _gm_mass_final.png`，`CAM.mode='towerhold'` 取景）：

| | m | M |
|---|---|---|
| 末态 | 塔的后列**原样站着**（5 块叠成柱），前列被推倒、4 块散在地上 | **整座塔被推平**：方块散在地上，一块被推得转了 45°，还有一块飞到屏幕左边 |

⇒ 手感差异**一眼可见**，符合「M 是三倍质量 ⇒ 动能更大」。

#### (5) 尺子校准（必做）

同一把尺子对 `_backups/index_20261007_pre-shakefix_cdb7fd77.html`（改前）实测：

```
[BAD-PRE] ★对照：peakBlkVx  m=573 → M=573  ⇒ 比值 **1.000×**（判据 ≥ 1.05）
[BAD-PRE] ★直传冲量 dv（首撞）：m=None（km=None） → M=None（km=None） ⇒ 比值 n/a
[BAD-PRE] ★因子自检：km(m)=1.0 且 km(M)=1.5 ⇒ ★不符，查 SHOT_MASS
[BAD-PRE] MASS_EFFECT: False
```

⇒ **对已知坏样本报红**（这才是"尺子真的会红"的证据，而不是"改完恰好绿了"）。

### 20.5 回归

| 项 | 命令 | 结果 |
|---|---|---|
| 语法 | `_gm_syntax.py` | `ALL_OK: True`（3 个 script 块全过） |
| 全量探针 | `_gm_probe.py --tag R7C` | **`GM_ALL_OK: True`**（A/C/D/D2/E/E2/F/G/H/I/J/N 全绿；E `okKnock=True okSmash=True`，frag 10→9；J `okNoTunnel=True maxPen=2.7`） |
| 子目标① 复量 | `_gm_q_shakejit.py --tag R7C` | 后半段非零帧 **0/120**、抖动是否持续 = **False** |
| 子目标② 复量 | `_gm_q_dragcam.py --tag R7C` | 跟手偏差**极差 0.0px**（同期 CAM.x 1212.6px）⇒ 判定 OK |
| 子目标③ 复量 | `_gm_q_massimp.py --tag R7C` | **`MASS_EFFECT: True`**（直传 1.500×） |

★**m 路径零回归（逐字对照）**：质量因子对 m 恒为 **1.0**（IEEE 精确），
所以改后 m 的命中流水应与改前**逐字相同**。实测：

| | rel / v0 / v1 / v1x（三行） |
|---|---|
| 改前基线 | 1653/1653/1190/1147 ｜ 1191/1191/543/73 ｜ 619/619/296/−240 |
| 改后 | 1653/1653/1190/1147 ｜ 1191/1191/543/**74** ｜ **621/620**/295/−241 |

前两行**完全一致**，第三行差 1（`619↔621`）—— 来自**鼠标拖拽的松手相位抖动**
（拉伸终点每次差零点几像素），不是本轮改动引入的；`km=1` 时所有表达式原样。
★这类"±1"要在文档里**说清楚是夹具抖动**，而不是当作"零差异"糊过去。

### 20.6 遗留 / 可调旋钮（记录在案）

- **M 的强度只有一个旋钮**：`SHOT_MASS.M`（默认 **3**）。改小它（如 3→2）⇒ 因子
  1.5→1.33、末态推力回落；★**改它同时会改 `stats.lastLaunch.mass/ke` 的口径**，
  所以"三倍质量"这句话本身与这个常量绑定 —— 若不是真要三倍质量，应当**另开一个
  "手感倍率"常量**，而不是偷偷改 `SHOT_MASS`。
- **末态比值的混沌性**：1.79 / 1.83 / 2.18 三次连跑不同 ⇒ **别把末态位移写成阈值判据**，
  它只能当"方向性"参考（这也是 §20.4(4) 那条 ★★ 的理由）。
- **`pointer.x` 仍是世界系**（劫持未撤）。老代码依赖它、**不能撤**；
  但**新写的**任何"屏幕系"逻辑都应显式选 `pointer.sx` / `pointer.y`，
  不要靠"相机恰好静止"来蒙对（§20.3 的根因就是"恰好抵消"）。
- `_gm_q_shakejit.py` / `_gm_q_dragcam.py` / `_gm_q_massimp.py` **只报数、不入册、不删**
  （与 `_diag_*` 同规）。
- 第六批 §19.10 的四条遗留（`shock` 幅度天花板 / 只前传不回传 / 重复吃 knock /
  `okNoLetter` 前提未修 / 第三帧右缘观察）**本轮未动**。

---

## 二十一、★★第八批：#33「一直冒粒子」（口径订正后的真身）· #34 M 飞行中点屏分裂（2026-10-07）

用户原话（两件，**逐句 = 独立场景**）：

> 「不是，我的意思不是抖不抖的问题，而是那里一直卡bug，一直不断冒出只有碰撞散架才会出现的
>  粒子效果，等于是一直在冒粒子
>  还有给M新增一个功能，在飞行过程中，也就是在发射过程中，点击一下屏幕，M会分裂成3个小m
>  以不同角度继续飞行」

### 21.1 两个子目标：根因一句话 + 判据读数

| 子目标 | 根因（一句话） | 判据读数（改前 → 改后） |
|---|---|---|
| ①#33「压在方块上一直冒粒子」 | `impact()` 里的 `burstParticles(P.gx,P.gy,12,0.9)` 与 `shake()` **同在"每帧都做"那一段**（`firstContact` 门只罩住 knock/torque/反弹）⇒ `impact()` 每帧被 `stepShots` 调用 ⇒ **12 个粒子/帧、永不停止** | 静置窗口签名调用 **112/120 帧 → 1 次**（只在首撞）；粒子池峰值 **810 → 12**（12 个粒子、1s 内自然死光） |
| ②#34「M 飞行中点屏 ⇒ 分裂成 3 个小 m」 | 原产品**没有这个功能**（`shots` 里那颗 M 只会一路飞） | 点屏后 `shots` = `['m','m','m']`（**48px**，原 M 是 77px）、`splitN` 0→1、原 M 第 1 帧退场；★反解的分裂瞬间速率/航向与真值差 **0.000 / 0.000°** |

### 21.2 #33 根因：与 §20.2 的 `shake` **同源**（这才是用户看到的那条）

`impact()` 尾部那段代码是这样分层的（改前）：

```js
    burstParticles(P.gx,P.gy,12,0.9);                  // ← 每帧都做（用户看到的就是这行）
    var firstContact=!(P._hitSet&&P._hitSet[B._gid]);  // ← 门只罩住下面三块
    if(firstContact&&...){ knock / torque / 唤醒 }      // ← 只做一次
    if(vn<0){ ... 反弹 ... }                            // ← 受 firstContact 分档
    P.gx=C.cx+nx*(rad-0.25); P.gy=C.cy+ny*(rad-0.25);  // ← 位置修正：每帧都做（**必须有**）
    if(firstContact&&...)shake(...);                    // ← 第七批刚收进来
```

**为什么"每帧都做"这一段不能没有**：位置修正必须每帧做，否则弹丸会穿过方块（§5 的长注释）。
**为什么粒子不能跟着每帧做**：弹丸一旦**停在方块顶面**，就进入一个**幂等极限环** ——

```
重力把它压进方块 0.33px → shotVsBox 判接触 → impact()
  → 爆 12 个粒子 → 位置修正推回 rad-0.25（**仍算接触**，这正是"不穿模"所要的幂等性）
  → 下一帧重力再压下 → 又判接触 → 又爆 12 个 → …
```

★**"仍算接触"是特性不是 bug**（§5 的 `rad-0.25` 就是为它写的），所以这个环**不会自愈**。

**修法：把粒子收进 `firstContact` 门**（与 knock / torque / 反弹 / 震撼**同生同灭**），
并把 `firstContact` 的计算**上移**到 `burstParticles` 之前。

- ★**不是"删粒子"**：撞上**每一块新方块**仍各爆一次（`_hitSet` 按 `B._gid` 分键）；
  贴面静止、缓慢滑动的**持续接触**不再反复炸。
- ★爆点仍在**位置修正之前**取 ⇒ 落点与旧口径**逐点一致**，只有"频率"变了。
- ★口径理由：「撞上那一下」的几个侧面（施力、反弹、力矩、震撼、粒子）语义上本来就该同生同灭。

### 21.3 #33 的尺子：探针侧包装 + `(12,0.9)` **指纹**（不改产品一个字节）

- `burstParticles` 是**顶层函数声明** ⇒ 就是 `window.burstParticles`；`impact()` 里的调用按
  **调用时**的词法查找解析到它 ⇒ **探针侧**把 `window.burstParticles` 包一层只读计数器即可拦到，
  且**不改变任何行为**（`orig.apply`）。
- ★★**指纹**：`(n===12 && sp===0.9)` 这一对参数在**全文件唯一**（另一处 `(…,12,1)` 的 sp 是 1、
  `(…,14,0.9)` 的 n 是 14）⇒ 计数天然免疫其它一次性爆粒子（碎块/黑洞/爆炸）。
- ★**仪器自检必须有**：先直接调一次签名，`counted==1` 才继续 —— 否则"读到 0"分不清是
  "产品修好了"还是"包装没生效"。
- ★`stats` 在 **game_mode 的 IIFE（19431~21189）里**，而 `burstParticles` 在**顶层**⇒
  顶层函数**看不到** `stats`，所以计数只能放探针侧（这条作用域事实是本轮先量出来的）。

**三档读数**（`_gm_q_particles.py`，全部实跑）：

| 样本 | 采样 | 弹丸状态 | 签名调用 | 粒子池 首→末 | 判定 |
|---|---|---|---|---|---|
| 改前（`pre-burstfix_5d26734a`） | 240 帧 | 静置塔顶，y 恒 343.99、vy 恒 0 | **238 / 240 帧**（节奏 `1×0, 119×1`） | 12 → **796**（峰值 831） | `FLOOD` ✓ 报红 |
| 改后（覆盖首撞，`--wait 0`） | 180 帧 | 同上 | **恰 1 次**（节奏 `6×0, 1×1, 113×0`） | 0 → 0（峰值 12） | `OK` |
| 改后（撞后静置） | 240 帧 | 同上 | **0 次** | 12 → 0 | `OK` |

★中间那档是**正对照**：证明"撞上那一下照旧爆 12 个"，而不是把功能删了。

**★诚实记录：真实满拉发射路径复现不到（两版都一样）**。`--no-drop`（真发射、等 700ms 再采 300 帧）
在**改前与改后都是** `签名调用 3 次` —— 因为满拉的 M 会**穿透塔、砸地滑停后离开 `shots`**，
**从未"停在方块上"**。⇒ 复现必须**构造"静置贴面"**（`--drop` 注入到塔顶），与 `_gm_q_jitter.py`
的既有先例一致；这也**反向印证**了用户原话「**只要落在了方块上面**就会这样」不是随口说的。

### 21.4 #34 实现：触发口径 · 只认 M · 「同速三分」的物理口径

**触发（一条规则排除全部 UI）**：只在 `e.target` 是**画布本体**（`cv`/`body`/`html`）时认。
面板、垃圾桶、菜单、两侧箭头按钮、`.char` 字形**全在别的元素上** ⇒ 一条规则就都排除了。

- ★**刻意不调 `inPanel`**：它在 §6b / §8 被**两次包装**，其中一次收的是**世界系**坐标
  （`navHitRect(x-CAM.x,y)`）—— 把屏幕坐标当世界坐标喂进去正是本项目反复踩过的坑（§20.3 同族）。
- 工具武装中（`TOOL.mode` = brush/shape/device）**不抢**：那时点击是"画/放"。
- 在 `pointerdown`（**按下**）就分裂 = 即时反馈；**只有分裂成功才吞事件**。
- ★只用 `stopPropagation()`、**不用** `stopImmediatePropagation()`：后者会连**同一节点同一相位**
  的其它捕获监听一起掐掉（`document` 上还有 BOSS / 菜单等模块的监听）。
- 监听挂在 `document` 的**捕获**相位（不是 `cv`）：捕获自外向内 ⇒ 先于 `cv.pointerdown` 与
  `.char` 的 `gdDown` 执行。主程序那条刷新 `pointer` 的 `document` 捕获监听注册在第 870 行
  （远早于本 IIFE）⇒ 坐标刷新不受影响。

**对象**：`shots` 里**第一颗**存活的 `_shot && ch==='M'`（`shots` 先进先出，镜头 `follow` 也跟
`shots[0]` ⇒ 这就是玩家正在看的那一发）。**只认 M** —— m 点屏**不分裂**（反例臂已验，见 §21.5）。

**产物**：`GD('m')` × 3 —— **`F`=48px 的自然字号**（原 M 是 `upgrade()` 后的 `SYM_FONT`=77）
⇒ 视觉上就是"3 个小 m"。★刻意**不设** `_bigFont`，否则会被 `placeLetter` 的包装（§2）放大回 77。
原 M 走 `killLetter`（从 `freeL` 摘掉 ⇒ `stepShots` 下一帧自动把它从 `shots` 剔除，DOM 同时移除），
分裂点爆一簇粒子 —— ★签名取 `(16,1.0)`，**刻意避开** `(12,0.9)`，免得污染 #33 的指纹尺子。

**★★为什么"同速三分"是唯一自洽的分法**（角度与速率都不是随手挑的）：

- M 的质量是 **3**、m 是 **1**（`SHOT_MASS`）⇒ 一分为三**质量守恒**（3 = 1+1+1）；
- 三颗**取同一个速率** v ⇒ 动能 ½·3·v² = 3·(½·1·v²) **也恰好守恒**。

⇒ "只改方向、不改速率"**同时**保住质量与动能，扇形才有"炸开但不掉劲"的手感。
★代价**刻意留着**：动量**矢量**和 = v·(1+2cosΔ) < 3v（Δ 越大越少）—— 这正是"分裂是一次炸开、
不是纯平移"的物理代价，也是扇形张力的来源。换成"保持动量"则动能会缩水，手感变成"越分越没劲"。

### 21.5 #34 的尺子：三条**与重力无关的精确不变量**（先审量尺，不放宽阈值）

**第一版尺子报红，但红在尺子上**：直接拿"分裂后第 1 帧的三颗速率"比"分裂前的速率"，
读到 1606.97 / 1612.78 / 1618.89 vs 1616.01（偏差最大 0.56%）。**逐项核对**：

| 航向 | vy | 一帧重力对速率的投影 `vy·Δv/|v|`（Δv = 2600×0.45/60 = 19.5） | 实测偏差 |
|---|---|---|---|
| −27.9° | −754 | −9.10 | **−9.04** |
| −9.9° | −277 | −3.34 | **−3.23** |
| +8.1° | +229 | +2.76 | **+2.88** |

⇒ 三项**逐位吻合** ⇒ **分裂本身速率严格不变**，误差全部来自"分裂发生在 `pointerdown`（帧外）、
而我最早只能采到**下一帧**（已经吃过一帧重力）"。这是**仪器误差，不是产品缺陷** ⇒ 修尺子。

**绕法**：把三颗的同一个瞬时速度写成 `v_mid = v0 + g`、`v_± = R(±Δ)v0 + g`（g = 已流逝帧数的重力
增量，三颗**完全相同**）。于是有：

| 不变量 | 表达式 | 为什么与 g 无关 |
|---|---|---|
| (A) 共点 | `(v₊+v₋)/2 − v_mid ≡ (cosΔ − 1)·v0` | g 抵消；★右端**不是 0**：`R(+Δ)v0+R(−Δ)v0 = 2cosΔ·v0` ⇒ 差值恰 `(cosΔ−1)v0`，Δ=18° 时 ≈ **−78.8px/s 的可预测非零量**，比"≈0"更锐（它同时否掉"三颗不是同一 v0 的 ±Δ 旋转"） |
| (B) 差分 | `v₊ − v₋ = 2·sinΔ·\|v0\|·(−sinθ0, cosθ0)` | g 抵消 ⇒ **\|v0\| = \|D\|/(2 sinΔ)**、**θ0 = atan2(−Dx, Dy)**，D = v₊−v₋ |
| (C) 旁证 | `v_mid − v0_rec` 必须**纯竖直** | 重力只改 y |

★这三条**与已经流逝了几帧无关** ⇒ 可以在"**原 M 已退场的第一帧**"取值：既最早（远离碰撞污染）、
又不受帧数影响。

★另外在**页面脚本之前**（`add_init_script`）注册一个 `document` 捕获监听，抢在产品那条之前把
**分裂那一刻**的原 M 速度记进 `window.__pre`（只读观察者）⇒ 参考真值与反解值**同一瞬间**，
容差可以收到 **0.5 px/s / 0.3°**，而不是"放水到 1%"。

★★**尺子自己踩的坑**：`θ0 = atan2(−Dx, Dy)` 被我写成 `atan2(Dy, −Dx)`（`deg()` 是 `atan2(b,a)`，
参数序反了）⇒ 航向差 108°、(A)(C) 连带全崩。**速率那一项当时已经是 `1612.780 vs 1612.780`（差 0.000）**，
正是"一项精确、三项崩"才一眼看出是参数序而不是产品 —— **读数不可能对一半是产品错，那是尺子错**。

**三臂读数**（全部实跑）：

| 臂 | 命令 | `__pre` | 点屏后 | `VERDICT` |
|---|---|---|---|---|
| A 正臂 | `--ch M` | M @77px、sp=1612.780、a=−9.177° | `['m','m','m']` @48px、`splitN=1`、(A) 残差 **0.0000**、(B) **差 0.000 / 0.000°**、(C) 重力增量 **(0.000, 19.422)** 纯竖直 | **`SPLIT`** ✓ |
| B 反例臂 | `--ch m` | `None`（观察者只认 M） | `['m']` @77px、`splitN=0` **不分裂** | `NO_SPLIT` ✓（**期望**） |
| C 尺子校准 | `--ch M --url pre-burstfix_5d26734a` | M @77px | `['M']` 不变、`splitN=0` | `NO_SPLIT` ✓（**期望**：该版没有 #34） |

★(C) 用的备份同时缺 #33 与 #34（够用：本条只关心"有无分裂"）。
★(C) 里"原 M 在第 59 帧退场"是采样末帧弹丸被回收的**显示**，不是分裂。

### 21.6 回归（全部实跑）

| 项 | 结果 |
|---|---|
| `_gm_syntax.py` | `ALL_OK: True`（3 个 script block） |
| `_gm_probe.py --tag R8A`（在册探针） | **`GM_ALL_OK: True`** —— A/C/D/D2/E(**okKnock/okSmash=True**，frag 10→9)/F/G/H/I/J(**okNoTunnel=True**，maxPen=2.7)/N(**五个导航判据全绿**) 全绿 |
| `_gm_q_particles.py` | `FLOOD=False`（见 §21.3） |
| `_gm_q_split.py` | `VERDICT: SPLIT`（见 §21.5） |
| `_gm_q_shakejit.py --tag R8_shake` | 后半段非零位移帧 **0/120** ⇒ 抖动持续 **False**（与第七批一致） |
| `_gm_q_dragcam.py --tag R8_drag` | 跟手偏差漂移 **0.0px**（同期 `CAM.x` 走 1208.3px） |
| `_gm_q_massimp.py --tag R8_mass` | `MASS_EFFECT: True`（直传比 **1.500×**、`km(m)=1.0`/`km(M)=1.5`）；**m 路径命中流水逐字同基线**：`1653/1653/1190/1147 ｜ 1191/1191/543/74 ｜ 621/620/295/−241` |

★顺手修掉一把尺子的**过期判读文案**：`_gm_q_shakejit.py` 里那句
「impacts 涨 ⇒ 每帧都在接触 = 每帧都在 shake」是**改前坏样本**的判读，第七批修好后已不成立
（`impact()` 照旧每帧被调，但 `shake()` 已被门控）⇒ 改成按事实陈述。**注释给的理由也要验真**。

**基线**：`1b4f8f63bbda4169bbd34344d2995efb`（1522115 B / 21457 行），
存档 `_backups/index_20261007_post-batch8_1b4f8f63.html`；上一代 `5d26734a`（第七批末态）。

### 21.7 可调旋钮 / 遗留（记录在案）

- **#34 角度**：`SPLIT_ANG`（默认 **18**，度）= 扇形半角 ⇒ 相邻两发夹角也 = 18°。
  扫它要注意 (A) 的残差量随 `(cosΔ−1)` 变 —— 尺子读的是 `__game.SPLIT_ANG`，改产品即自动跟上。
- **#34 颗数**：`SPLIT_N`（默认 **3**）。★改成非 3 时"同速"的守恒性会变（质量 3 只能被 3 整除），
  **要重新推一遍动能口径**，别只改数字。
- **#34 只认 M**：判据写在 `splitShot` 开头的 `P.ch!=='M'`。若以后要给 m 也开，需同时决定
  "m 的 3 份质量从哪来"。
- **#34 静止不分裂**：`sp>1` 的门（贴面停住的 M 点屏不分）。用户原话是"飞行过程中"，
  这条门就是它的实现；若希望"停住也能炸开"，改这个阈值即可（但会与 #33 的静置场景叠加）。
- **#33 的"节流"替代方案未采用**：也可以给粒子做冷却（如 150ms 一次）而不是首撞门控；
  选门控是因为它与 knock/torque/反弹/震撼**同口径**，而且**不需要新增状态**。
- **`(12,0.9)` 指纹会被 #33 自身的改动打破**：若以后要调 `burstParticles` 的参数或颗数，
  必须**同步改 `_gm_q_particles.py` 的签名**，否则尺子会静默失效（读到 0 而误判为"修好了"）。
  ⇒ 探针里的**仪器自检**（直接调一次签名）就是防这个的。
- **真实发射路径复现不到"压在方块上"**（§21.3）⇒ 以后凡是"贴面/静置"类判据，
  一律走 `--drop` **构造**，不要指望随机发射能撞出这个状态。

---

## 二十二、★★第九批（= 第八批-续）：#35「发射完的字符跑屏幕右下角 / 不爆开消失」（2026-10-07）

> 用户原话（一句话里两个子目标）：
> 「还有一个bug，**发射完的字符怎么一直位于屏幕的右下角，好像随着屏幕的移动也在移动**，
> 而且**发射完不动后几秒应该爆开消失**啊」

### 22.1 两个子目标 + 改前读数（先量后改）

**★先造尺子**：新建 `_gm_q_restshown.py`，一次采两个判据 ——
① **显示一致性** `|渲染中心x − (wx − CAM.x)|`（读 DOM 真值，同时记 `CAM.x`/`mode`）；
② **停住后几秒是否 `dead`**（在册于 `__game`）。

**关键手法：跨"退出 `shots`"这一刻盯住同一对象** —— 页内第一帧把当时的弹丸对象钉进
`window.__L`，此后每一帧都读**同一个对象**，这样"它从队列里被踢出去"的前后两帧可以直接对照。

改前（`_backups/index_20261007_pre-restfix_1b4f8f63.html`）读数：

| 时刻 | 显示残差 `\|rx − (wx−CAM.x)\|` | "按世界坐标摆"残差 `\|rx − wx\|` | 说明 |
|---|---|---|---|
| 退场**前一帧** | **0.20px** | −804.64 | 队列里 ⇒ `placeShot` 补偿正确 |
| 退场**那一帧** | **805.04px** | **0.20** | 被 `splice` 出队列 ⇒ 主程序 `place()` 按**世界坐标**摆 |
| 退场当帧渲染中心 | **(1503.83, 714)**（视口 1400×900） | — | 正好在**右下角** ✓（用户原话） |

★同期：**此后相机走了 1334.8px，而字符在屏上只动了 178.5px** ⇒ 完全印证
「好像随着屏幕的移动也在移动」（其实是"不跟相机"，视觉上像在漂）。

改前 #35-b 侧：退场后**连续 8s `dead` 恒 `false`**、场上 `.char` 恒 **18/18**（从不消失）。

改后（`--tag R8D_rest`）：残差 ≤1.5px 的帧 **244/259（94%）**、最大 **4.81px**（帧 54，`cam=871.9`、
`mode=follow`，高速取样的固有量）；`home` 档残差恒 **0.19~0.21px**。
改后 #35-b 侧：`_stillT` 最大 **3.017s**、`dead=[True,True,True]`、`restGone=1`、
粒子池 **14→0**、场上 `.char` **17/17（不增不减）**。

### 22.2 ★★#35-a 真因：退场 ≠ 退出队列（补偿与队列语义耦合）

`placeShot(P)` 写的是**屏幕系**坐标：

```js
el.style.left = ((P.wx - CAM.x) - w/2) + 'px';
```

而它**只对 `shots` 数组里的弹丸生效** —— `gameTick` 末尾：

```js
for(var _si=0;_si<shots.length;_si++)placeShot(shots[_si]);
```

原产品在弹丸"落地滑停"时用 `shots.splice(i,1)` 把它**踢出队列**。从那一刻起它只是**普通自由字符**，
DOM 由主程序 `place()` 按**世界坐标** `wx` 摆（**不是** `wx − CAM.x`），**差整整一个 `CAM.x`**，
而且不再随相机重摆。⇒ 屏幕右下角 + "不跟相机"。

**★修法核心：把"退场"和"退出队列"拆开**

| 概念 | 旧做法 | 新做法 |
|---|---|---|
| 不想再积分了（落地滑停 / 出界回收） | `shots.splice(i,1)` | **`P._rest = true`** + 速度清零（**留在队列里**） |
| 还要不要每帧摆正 | 踢出去 ⇒ 不摆了 | 队列里 ⇒ `placeShot` **照旧每帧摆正** |

```js
/* 落地滑停分支 */
P._rest = true;  P.gvx = 0;  P.gvy = 0;

/* stepShots 循环内，积分之前 */
if(P._rest) continue;   // ★停演：不积分，留在队列等 placeShot
```

★★**这条是"显示口径一字节未动、只改要不要继续积分"** —— `placeShot` 的公式一个字没改，
补偿却自己回来了。**代价 = 队列变长**（残弹永不退出），所以必须有 #35-b 的清场（下面）。

★出界回收分支同样改 `_rest`（否则飞出屏的弹丸也会把老 bug 带回来）。

### 22.3 ★#35-b 清场：静置超时 ⇒ 爆开消失

判据取**速度**（不是"在不在队列里"）：

```js
var SHOT_REST_V = 40;    // 「不动」的速度阈值（px/s）
var SHOT_REST_T = 3.0;   // 「不动」持续多久 ⇒ 爆开消失（s）

var _held = (grab && grab.obj === P);
var _spRest = Math.hypot(P.gvx, P.gvy);
if(_held)             P._stillT = 0;
else if(_spRest < SHOT_REST_V) P._stillT = (P._stillT||0) + dt;
else                  P._stillT = 0;

if(P._stillT >= SHOT_REST_T){
  burstParticles(P.gx, P.gy, 14, 1.0);
  stats.restGone++;
  try{ killLetter(P); }catch(_e3){}
  shots.splice(i,1);
  continue;              // ★不计 shotGone（它不是因为"撞"离场的）
}
```

**三条刻意的设计决定**：

1. **判据取"速度"而不是"在不在队列里"** ⇒ #33 场景（弹丸**卡在方块顶面**、速度恰为 0）
   也一起被清；若取队列状态则漏掉这一档。
2. **★粒子参数刻意用 `(14,1.0)` 而不用 `(12,0.9)`** —— `(12,0.9)` 是 `impact()` 的**全文件唯一指纹**，
   是 `_gm_q_particles.py` 的签名。清场若复用同一签名，会**污染 #33 的尺子**（把清场误读成"又冒粒子了"）。
   ⇒ 两套参数、两把尺子互不干扰。
3. **`grab.obj === P` 时不计时** —— 否则玩家刚捡起残弹、还没拖动，就被 `killLetter` 删掉 DOM。

**★反向印证**：`_gm_q_particles.py --drop` 报"弹丸在场 **181 帧（0~180）**" —— 3.0s × 60fps = **180 帧**，
正好在计时到点那一帧消失。两条独立的尺子对上了同一个数。

### 22.4 ★"还在飞"的唯一定义：`flyingShot()`

```js
function flyingShot(){
  for(var i=0;i<shots.length;i++){var S=shots[i];if(S&&!S._rest)return S;}
  return null;
}
```

★因为队列里现在**混着**"还在飞的"和"停演的"，凡是要"当前主弹丸"的地方都不能再取 `shots[0]`
或"最后一个"：

| 调用点 | 旧写法 | 新写法 |
|---|---|---|
| 镜头 `case 'follow'` | `shots[0]` | `flyingShot()` |
| `splitShot(P)` 取目标 | 遍历取第一个 `_shot` | **显式跳过 `_rest`**：`if(S&&!S.dead&&S._shot&&!S._rest&&S.ch==='M')` |

★`splitShot` 那条正好码到用户第八批的原话上：「**飞行过程中**点屏才分裂」—— 停演的残弹点屏**不该分裂**。

### 22.5 ★★回填：我改出来的四条缺陷（这条链最贵）

改完 #35 之后，`_gm_q_restreuse.py`（新尺子，量"残弹能不能捡回来再打"）报红。
逐一追，**四条里两条是真回归、两条是尺子自身错**。

#### ① 真回归：残弹拖回弹弓**挂不上**（帧内顺序）

`tickLoad()` 用 `glyphScreenOf()` 读**渲染真值**判断"够不够近"，而它原来排在 `placeShot` 循环**之前**
⇒ 读到的是主程序 `place()` 刚写的**世界系位置**。

诊断变异体 `_backups/_diag_loadlog.html`（在 `tickLoad`/`glyphScreenOf` 里插 `window.__tl/__gs` 日志）
把它抓了出来：

| 量 | 读数 | 含义 |
|---|---|---|
| `glyphScreenOf` 入参 `g.x` | **170.05** = `sl.rx` | **世界位**（不是屏幕位） |
| 弹弓屏幕位 | **700** | `slingScreenX()` |
| `hypot` | **530** | ≫ `LOAD_R 112` ⇒ 永远判定"没靠近" |

**修法**：把 `tickLoad();` 从 `stepShots(dt)` 之前**挪到 `for(...)placeShot(...)` 之后**。

★★**判据级教训**：**帧内顺序本身也是判据** —— 任何"读渲染后真值"的逻辑，必须排在**写渲染真值**（定位）
之后。这条与 §17（屏幕系/世界系）是同一个坑的两面：**读到的坐标系取决于你在哪一帧顺序里读**。

#### ② 真回归：复用旧弹丸 ⇒ 同一对象在 `shots` 里**两份**

`tryLaunch()` 复用旧弹丸对象 `L` 时会 `shots.push(L)`，而被复用的那个**本来就在队列里**
（#35-a 之后残弹永不退出）⇒ 同一对象两份 ⇒ `stepShots` 每帧把它**积分两次**
（位移 / 重力 / 阻尼全 ×2；实测 0.75s 滑出 **416px** 才停演）。

**修法**（push 之前先摘掉旧的同名对象）：

```js
L._rest = false; L._stillT = 0;
/* ★★复用旧弹丸时必须先把它从队列里摘掉，否则同一对象两份 ⇒ 每帧积分两次 */
for(var _qi=shots.length-1;_qi>=0;_qi--) if(shots[_qi]===L) shots.splice(_qi,1);
```

并给探针**新增判据⑥ `dup`**（该对象在 `shots` 里的出现次数必须 ≤ 1）—— 这条是**产品级不变式**，
不是实现位。

#### ③ 尺子错：「抓起了」判错了对象

`_gm_q_restreuse.py` 首版拿**弹丸自己的 `_rest`** 当"抓到了"的证据 ⇒ `NO_REUSE` **全是假红**。
改成**产品级可见效应**：**指针 +30px 处，字符 DOM 是否跟着走**。

#### ④ 尺子错：判据绑到"末帧"

末帧它早落地**重新停演**了 ⇒ 必须改**存在量词**：存在某一帧满足「`_rest===false` 且 sp>300 且
`gx` 净前进 > 20」。★这是 **L064「判据挂到采样点而非语义」**的又一例。

★另有两条**夹具坑**（不改产品，改尺子）：

- **残弹停在视口外**（`--dx −62` ⇒ `cx=1414.7 > 1400`，鼠标点了个空）⇒ 默认改**竖直上抛**
  （`--dx 0 --dy 45`，落回弹弓正上方 = 屏幕中央），并加**视口守卫**（越界 ⇒ `INCONCLUSIVE`，
  **不许**报 `NO_REUSE`）。
- **松手点在弹弓正中 ⇒ `pull≈0`** ⇒ 产品当"没拉开"不发射 ⇒ 加 `--pull-dx −30 / --pull-dy 40`。

#### 三臂校准（★这是本批最重要的一张表）

用 `_gm_q_restreuse_cal.py`（**用 DOM 定位**画布上不在 `#panel` 里的 `.char`，
⇒ **改前/改后同一把尺子**），三臂必须呈现 **True / False / True**：

| 臂 | 样本 | `load` | 含义 |
|---|---|---|---|
| 正臂（改前） | `pre-restfix_1b4f8f63` | **True** | 旧版用 `splice` 退场 ⇒ 残弹是普通字符 ⇒ 拖回去**能挂上** |
| 红样本（中间态） | `_mut_restslow_dc878bae_superseded` | **False** ✓ | `#35` 九处已落、`tickLoad` 顺序**未修** ⇒ 挂不上 |
| 末态 | `index.html` | **True** | 修好 ✓ |

★**红样本的来历**：它由**中间态 `f2669bef`** 造出（`SHOT_REST_T` 3.0 → 30.0，只为让残弹活得久一点
便于观察）。**踩过的坑**：一开始以为 `_mut_restslow_154000a3_superseded`（中间态 + **已修** `tickLoad`）
是红样本，实测 **`load=True`** —— 那已经是好的了。**红样本必须真的是坏的，不能靠名字猜**。

### 22.6 回归（全部实跑，13 支）

| 项 | 结果 |
|---|---|
| `_gm_syntax.py` | `ALL_OK: True`（3 blocks） |
| `_gm_probe.py --tag R8D`（在册探针） | **`GM_ALL_OK: True`** —— A/C/D/D2/E(`okKnock/okSmash=True`, frag 10→9)/F/G/H/I/J(`okFollowCenter=True` 极差 **2.5px**、`okNoTunnel=True` maxPen **2.6**)/N 全绿 |
| `_gm_q_shakejit.py --tag R8D_shake` | 后半段非零帧 **0/120** ⇒ 抖动 **False** |
| `_gm_q_dragcam.py --tag R8D_drag` | 跟手漂移 **0.0px**（同期 `CAM.x` 走 1152.2px） |
| `_gm_q_massimp.py --tag R8D_mass` | **`MASS_EFFECT: True`**（直传比 **1.500×**、末态峰值比 2.083、`km(m)=1.0`/`km(M)=1.5`）；m 路径 `1653/1653/1190/1147 ｜ 1191/1191/543/74 ｜ 621/620/295/−240`（第三行 −241→−240 为 ±1 相位抖动，**非本轮引入**） |
| `_gm_q_split.py --ch M` | **`VERDICT: SPLIT`** |
| `_gm_q_split.py --ch m` | **`NO_SPLIT`**（反例：仍只给 M） |
| `_gm_q_particles.py`（`--drop` / `--no-drop` 两臂） | 均 **`VERDICT: OK`**（`--drop` 签名 **0 次**；`--no-drop` **3 次**，与第八批一致） |
| `_gm_q_restshown.py --tag R8D_rest` | 见 §22.1（94% 帧 ≤1.5px；`dead=[True,True,True]`、`restGone=1`） |
| `_gm_q_restreuse.py --tag R8D_reuse` | **`REUSE_OK`**（六项全绿，`dup` 最多 1、`shots` 1/1） |
| `_gm_q_restreuse_cal.py`（三臂） | **改前 True / 中间态 False（红）/ 末态 True** ✓ |
| 主项目 `../index.html` | **零写入**（全程只读，mtime 未变） |

**基线**：`31ccb323083ebc6074414b2470813305`（1533118 B / 21571 行），
存档 `_backups/index_20261007_post-batch8x_31ccb323.html`；
中间态 `f2669bef79c08d3cdffc73c467631276`（`_backups/index_20261007_mid-restfix_f2669bef.html`）；
上一代 `1b4f8f63bbda4169bbd34344d2995efb`（第八批末态）。

### 22.7 可调旋钮 / 遗留（记录在案）

| 旋钮 | 位置 | 说明 |
|---|---|---|
| 「不动」的**速度阈值** | `var SHOT_REST_V = 40;`（px/s） | 调大 ⇒ 慢速滑行也被视为"停住"、更早开始计时 |
| 「不动」的**持续时间** | `var SHOT_REST_T = 3.0;`（s） | **★这就是用户说的"几秒"**；在册变异体 `_mut_restslow_d37b6926` 把它改成 **30.0**（尺子必须对它报"没消失"） |
| 清场的**粒子参数** | `stepShots` 里 `burstParticles(P.gx,P.gy,14,1.0)` | ★★**与 `impact()` 的 `(12,0.9)` 是两套**；改这里只需同步 `_gm_q_restshown.py`，**不要动** `_gm_q_particles.py` 的签名（那是 #33 的尺子） |
| 手持**不清场** | `if(_held) P._stillT=0;` | 若希望"手上的残弹也会超时消失"就删这行（不推荐：会删掉玩家正拿着的 DOM） |

- **★"退场"以后可以再细分**：现在是"停演（`_rest`，留在队列）→ 3s 后清场（`killLetter`）"两段。
  若以后要加"停演后淡出"或"停演后可被反弹唤醒"，入口都在 `_rest` 这一个位上。
- **★队列不会再自然变短** ⇒ 若以后要加别的"每帧遍历全 `shots`"的逻辑，记得它现在是
  **"活弹丸 + 全部残弹"** 的混合队列，别假设它短。
- **★`flyingShot()` 是"当前主弹丸"的唯一口径** —— 新增镜头 / 瞄准 / 分裂类逻辑一律用它，
  不要再用 `shots[0]` / `shots[shots.length-1]`。
- **★遗留（未闭环）**：本批"复用时队列去重"是**点对点**补的（`tryLaunch` 里摘旧的同名对象）。
  若以后出现**第三个**入队点，需要同样的处理 ⇒ 更彻底的做法是给 `shots` 写一个
  `queueShot(L)` 统一入口（本轮刻意没做，避免扩大改动面）。
- **★调试用文件**（只增不减留档）：`_backups/_diag_loadlog.html`（帧内顺序诊断变异体）、
  `_backups/_mut_restslow_154000a3_superseded.html`（中间态 + 已修 `tickLoad`，实测 `load=True`）。

---

## 二十三、★★第十批（7 个子目标）：瞬移 · 面板 · 初始弹药 · 建造模式（④⑤⑥）· 画笔填充（2026-10-07）

> 用户原话（**一句话里 7 件事**，逐条对号）：
> 「① 还有一个bug，**字符砸到那些东西后，又突然瞬移到屏幕左边的一个位置**，每次发射完都是这样；
>   ② **右上角的那个下拉框默认关闭，而且不能被点击展开**；
>   ③ 然后在左边的弹弓那里，**初始就放置着三个 m 和一个 M**；
>   ④ **现在普通模式下用户不再能拖动那些建筑物的物体了**；
>   ⑤ **左上角前三个按钮合并一下，变成一个建造模式的子按钮**；
>   ⑥ **建造模式点击后进入场景编辑模式，视角转到建筑物那里，开始进行建筑物的编辑**，
>      **这时候用户就又能拖动那些建筑物的物体了**；
>   ⑦ **第一个画笔功能更改一下它的功能，还是能作画，然后画笔画的区域，就会自动填充方块**，
>      相当于一个快速绘制的功能，并且**选中后下面也会展开选项**，可以**选择填充方形还是圆形
>      还是三角形**，并且可以**调控填充的大小**；**填充要以最密的模式填充，就是刚好该区域
>      能装下这么多**」

### 23.0 两个需要用户拍板的岔路 + 指纹链 + 一个命名坑

**AskUserQuestion 的两个答复**（这两条是 ⑤⑥④ 的设计前提，写死在产品里）：

| 岔路 | 用户选择 |
|---|---|
| ⑤⑥ 的建筑模式交互 | **一步到位**：点一下立刻「视角滑到建筑 + 建筑物体恢复可拖 + 按钮下面展开子行」（画笔/预设物体/器件）；再点一下退出 |
| ④ 的「建筑物体」范围 | **塔方块 + 画的图形**：发射时塔上那 10 个方块、以及用「预设物体」画出来的所有图形都不能拖；进建造模式才能编辑 |

**指纹链**（每一代一个 `_backups/` 存档，只增不减）：

| 代 | md5（前 8） | 字节 | 行 | 存档文件 |
|---|---|---|---|---|
| 第十批起点 | `31ccb323` | 1533118 | 21571 | `index_20261007_pre-batch10_31ccb323.html` |
| ①② 之后 | `e845247c` | 1536704 | — | `index_20261007_pre-b10c3_e845247c.html` |
| ③ 之后 | `009a5312` | 1544800 | — | `index_20261007_pre-b10c5_009a5312.html` |
| ④⑤⑥ 之后 | `7d4a1855` | 1559506 | 21899 | `index_20261007_pre-b10c7_7d4a1855.html` |
| **⑦ 之后（当前）** | **`786a4dde`** | **1577867** | **22131** | = `game_mode/index.html` |

差异规模（`git diff --no-index --stat`，逐代互差得到，**不是估的**）：
①② `+56/−10` ｜ ③ `+108/−0` ｜ ④⑤⑥ `+199/−24` ｜ ⑦ `+234/−2`。

★★**命名坑（本轮踩到，务必记住）**：`pre-b10cN` 的含义是「**第 N 件事动手之前**」——
所以 `_pre-b10c3` 里**已经含着 ①② 的修复**。拿它当 ② 的**红样本**会得到**假绿**
（实测确实报 `PANEL_OK`，差点据此认定"尺子不管用"）。
⇒ ② 的真红样本是 `_pre-batch10_31ccb323`（第十批起点）。这条是 §22.5 那条老教训
「**红样本必须真的是坏的，不能靠名字猜**」的第二次现形 —— 选样本前先 `grep` 确认它真缺那个东西。

### 23.1 ①「字符砸到东西后瞬移到屏幕左边」—— 又是那两套坐标系

**真因（一句话）**：弹丸的位置归 `stepShots()`（**世界系**），而 `stepPhysics` 里那段自由字符
循环的**边界钳制是屏幕系**（`20 / W−20 / groundY−8`）。飞行期 `stepShots` 每帧
`P.wx = P.gx`（`index.html:20107`）把它盖住 ⇒ 看不出；**一旦落地 `_rest` 停演，
`stepShots` 走 `if(P._rest)continue;` 不再覆盖** ⇒ 钳制值直接变成渲染真值，
屏幕位置被钉到 `W−20−CAM.x = 1412`，表现为"瞬移"。

**逐行证据**（`_tmp_diag_wx.py` 拦截 `wx` 赋值，play 档）：

| 拦截点 | 写入的 `wx` | 说明 |
|---|---|---|
| `stepPhysics:8145` | `1571.29` | 积分（世界位，正确） |
| `stepPhysics:8147` | `1412.00` | ★屏幕右壁钳制 `W−20` |
| `stepShots :20107` | `1569.96` | 飞行期盖回 ⇒ 看不出 |
| —— 弹丸 `_rest` 之后 —— | | |
| `stepShots :20090` | `1553.51` | 落地最后一次同步 |
| `stepPhysics:8147` | `1412.00` | ★钳，**此后没人再盖** ⇒ 真值 |

末态 `gx=1553.5 / wx=1412`，差 **141.5px**——正是用户看到的"闪一下挪到左边"。

**修法**：`stepPhysics` 那段循环里加一行 `if(d._shot)continue;`。为什么"跳过积分"是干净的：
`_shot` 只在 `tryLaunch()` / `splitShot()` **两处**赋值、**都是弹丸**；弹丸脱离 `shots` 的路径
只有"爆开消失（元素被删）"与"出界回收（仍 `_rest` 留在队列）"两条 ⇒ **不存在**"`_shot` 已
脱离队列却还留在 `freeL` 等积分"的情形。

**尺子 `_gm_q_shotpos.py`（新写，双臂）**：判据 = `|渲染中心x − (wx − CAM.x)|`
（P1 停演帧阈值 3px；P2 存活帧阈值 30px —— 后者放宽是因为 `mode=follow` 高速取样本身有固有量）。

| 臂 | 结果 |
|---|---|
| 正臂 `--tag B10c7_pos` | **`POS_OK`**：停演 **172/260** 帧，P1 超限 **0/172**、最大残差 **0.16px**；P2 超限 **0/260**、最大 **6.03px** |
| 校准臂 `--url pre-batch10_31ccb323`（起点） | **`POS_DRIFT`**（★尺子有真红样本） |

### 23.2 ②「右上角下拉框默认关闭且点不开」—— 折叠状态本来就没有单一真源

**真因其实是三条叠在一起**（只修第一条不够）：

1. **"默认关闭"的源头**：`applyUIModeClasses()` 里只要 `uiTouch()` 为真就
   `body.classList.add('touch-panel-folded')` ⇒ **打开页面就把面板折到屏外**，
   用户第一眼看到的是一个孤零零的把手。
2. **折叠状态两处各写一半**：body 类在一处写、把手 `.open` 在另一处翻 ⇒ **默认折叠那一路
   图标与实际状态是反的**（面板关着、箭头却指着"收起"）。
3. **点按链路**：只绑了一个事件；触摸端**不保证**一定合成 `click`
   （而鼠标点击与 `elementFromPoint` 命中在无头浏览器里**都正常** ⇒ 差异只可能在合成链路）
   ⇒ 用户实测"不能被点击展开"。

**修法**：触屏档只挂 `touch-ui`（= 把手显示），**折叠与否交给唯一真源 `setPanelFolded()`**，
初始化显式置为**展开**；点按改成 `pointerup` + `click` **双保险** + **250ms 去重**
（`togglePanel()`）；`setUIMode()` 与 `applyUIModeClasses()` 都改成调 `setPanelFolded(false)`。
★修完后全文件 `add('touch-panel-folded')` 只剩 **1 处**（`setPanelFolded` 内），**无残留路径**。

**尺子 `_gm_q_panel.py`（新写，双臂）**——★**为什么必须新写**：现有探针（`_gm_probe.py` /
所有 `_gm_q_*.py`）为了能拖面板字符，**一律**先把 `localStorage['sandbox_ui_mode']` 钉成
`desktop`，而 ② 的缺陷**只在触屏档出现** ⇒ 那些探针即使全绿也**不是 ② 的证据**（量的不是同一条路）。

| 判据 | 正臂 `B10_panel`（当前） | 校准臂 `CAL`（`pre-batch10`） |
|---|---|---|
| P1 进页面默认**未折叠**（有 `touch-ui`） | `True` ✅ | **`False`** ❌ |
| P2 `#panel` 与视口**有实质交叠** | `True`（rect `y=24, h=266`）✅ | **`False`**（rect `y=−268.6, b=−2.6`，`transform=matrix(…,−292.6)`）❌ |
| P3 把手可点且 `.open`（展开=反白+箭头翻转） | `True` ✅ | **`False`**（`.open=False`，图标与实际状态相反）❌ |
| P4 点一次 ⇒ 折起来 | `OK`（`folded=True`，rect `y=−268.6`） | FAIL（极性相反） |
| P5 再点一次 ⇒ **展得开**（② 的正文） | `OK`（rect 回 `y=24`） | FAIL |
| P6 250ms 内连点两次的**净切换次数**（信息项） | **1**（去重生效） | **0**（无去重 ⇒ 点两下等于没点） |
| **VERDICT** | **`PANEL_OK`** | **`NO_PANEL`** ✅ 尺子会红 |

★P2 用的是"面板与视口有没有实质交叠"（产品级口径：**看得见**），**不读 `transform` 的具体
数值**（那才是实现位）。★P6 已实测可区分（新 1 / 旧 0），但本轮按**信息项**处理、不作门禁
（它只是"点按链路可靠"的间接代理）。

### 23.3 ③ 弹弓旁初始放三个 `m` 和一个 `M`

`AMMO_SPEC = [{m,dx:96},{m,158},{m,220},{M,292}]`（`dx` 是相对 `sl.x = SLING_X = 170` 的
世界偏移）+ `gy = groundY − AMMO_REST`。三条要点：

1. **世界位同步**：弹药是"场景的一部分"，必须跟着弹弓走 ⇒ 额外给一个世界位 `gx/gy`，
   由 `gameTick` 每帧按 `wx = gx − CAM.x` 同步（与弹丸 `placeShot` 同一手法）；
   同时 `stepPhysics` 的自由字符循环里 **`if(d._ammo)continue;`** —— 那段循环的边界是屏幕系，
   拿它钳世界位就是 **① 那个坑的另一个对象**（"把弹药拽到视野边上"）。
2. **"站在地面上"≠"埋进地面"**：`met(ch,sz)` 给的是**墨迹**相对字形中心的上下沿 ⇒ 中心放
   `groundY − bot`（墨迹底沿正好压地面线）。★一开始抄了自由字符那句 `groundY-8` —— 那是
   **行盒中心**口径，实测字形有半个身子沉到地面线以下（截图一眼可见）。
3. **第一次抓起就摘 `_ammo`**：从那帧起它就是普通字符，会飞会撞会掉。为什么必须摘 ——
   跳过积分 ⇒ `pointerup` 赋的抛出速度**没人用** ⇒ "把弹药甩出去、它却停在半空"。
   而**从没被碰过的**弹药永远钉在弹弓旁（镜头拉到建筑那边也不跟错地方）。

**尺子 `_gm_q_ammo.py`（`AMMO_OK`）读数**：自报 `counts={"m":3,"M":1}` = DOM `.gm-ammo` ✓；
4 颗被钉住时 `|渲染中心 − (世界位−相机)|` 最大 **0.20px**、越界 0 颗；静止 90 帧逐颗极差
**`x0.0/y0.0`**；镜头 `ΔCAM.x=1500` 时仍钉住的 4 颗世界位变化 **0.00px**、回 play 后回位误差
`[0,0,0,0]`；抓起那颗 `M` 拖走 ⇒ `ammo` 摘掉 1 颗、**未被顺手装填**、`shots` 恒 0 ✓。

### 23.4 ④⑤⑥ 建造模式：一个按钮、三处同源闸门、一步到位

**⑤ 结构合并**：第一行由 **5 颗**（`brush/shape/device/fullscreen/settings`）合成 **3 颗**
（`build/fullscreen/settings`）；原三颗**下移**成 `#bsub` 的 `data-build="brush|shape|device"`。
★连带坑：旧代码到处 `tRow.querySelector('[data-tool="brush"]')` —— 合并后**一律拿到 `null`**
⇒ 全部改成从 `bSub` 找（`bSub.querySelector('[data-build="brush"]')`）。

**④ 三处同源闸门**（口径 = **`B._fragile`**：塔的 10 个方块在 `buildTower` 里打标，
用「预设物体」画出来的图形在 `finishShapeDrag` 末尾打标 —— 正好是用户选的"塔方块 + 画的图形"）：

| 位置 | 闸门 |
|---|---|
| 抓起判定 | `if(B._fragile && !TOOL.build) continue;` |
| 悬停高亮 | `if(onRotHandle && handleBody.kind==='W' && !(handleBody._fragile && !TOOL.build)) hoverW=handleBody;` |
| W 体路径 | `if(WB._fragile && !TOOL.build) continue;` |

★三处必须**逐字同源**（`_fragile && !TOOL.build`）——只堵一处就会出现"抓不住但高亮"或
"高亮但抓得住"的割裂。

**⑥ 一步到位**：`setBuildMode(v)` 是唯一真源（进入 = 视角到建筑 `towerhold` + `TOOL.build=true`
+ `#bsub.on`；退出全反），`toggleBuildMode()` 供按钮用；**左右箭头按钮与它同源**
（点右箭头 = 进建造模式，点左箭头 = 回弹弓视角）。

**尺子 `_gm_q_build.py`（`BUILD_OK`）读数**：

| 项 | 读数 |
|---|---|
| B1 结构 | 第一行 `data-tool = ["build","fullscreen","settings"]`（3 颗）｜子行 `data-build = ["brush","device","shape"]`｜`#bsub` 初始不显示｜`buildMode()=False` |
| B3 普通模式锁建筑 | 合成事件按塔块世界位 `(1635.4, 379.2)` → 屏幕 `(2165.4, 379.2)`（**视口外** ⇒ 只能用合成事件）；按下后 `grab.kind=None`、`grab.obj` 不是这块；**最大位移 0.00px**（上限 0.6） |
| B6a 普通模式悬停 | `hoverW = null`（没有假高亮） |
| B2 进入 | 点「建造模式」@(54,110) ⇒ `buildMode()=True`、`#bsub 显示=True`、`CAM.mode=towerhold` |
| B4 建造模式可拖 | **真鼠标**拖同一块 ⇒ `grab.kind=body`、抓到这块=`True`、**位移 374.0px**（下限 20） |
| B5 退出恢复 | 再点一次 ⇒ `buildMode()=False`、`#bsub 不显示`、`CAM.mode=play`、再拖**位移 0.00px** |
| B6b 建造模式悬停 | `hoverW = {"x":1635.4,"y":411.21,"frag":true}`（与靶子同位） |
| B7 箭头同源 | 右箭头 @(1365,450) ⇒ `towerhold`；左箭头 @(35,450) ⇒ `play` |
| 校准臂 `--url pre-b10c5_009a5312` | **`NO_BUILD`**（第一行是 5 颗、`data-build=null`）✅ |

### 23.5 ⑦ 画笔 → 快速绘制（画完自动密集填充）

**用户那 5 件小事逐条落地**：① 仍能作画（墨线薄板照旧，`penN≥1`）② 画完自动填充方块
（`finishStroke()` 里收笔那一刻调 `fillPacked(keep)`）③ 选中画笔后下面展开选项行
（新增 `#psub`，与 `#tsub`/`#dsub` **三行互斥**）④ 形状三选（方形/圆形/三角形 —— 修饰的是
**填充块自己的 shape**，不是笔画）⑤ 大小可调（24/32/48/64 四档）⑥ **最密填充**
（格位步长 = `s`，"刚好该区域能装下这么多"）。

**实现口径**：

* `TOOL.pshape / TOOL.psize`（默认 `rect / 32` = `SQ` 的一半），**只在收笔那一刻被读到**；
* `fillPacked(keep)`：bbox → `s = max(8, TOOL.psize||32)` → 若 `floor(w/s)*floor(h/s) > FILL_MAX(360)`
  就 `s *= 1.08` 直到放得下 → 居中排格 → 逐格 `blockFitsIn()`（**3×3 九点全在区域内**，
  即"整块都装得下"，比"格心在内"严）→ 建块；
* ★**两处中途修正**（都是"填充块自己会碎"这个观感 bug，由正臂截图发现）：
  1. **相邻块的墨线薄板完全重合**（"最密"⇒ 两板中心距 0，而板厚 = `2×BND_INK = 4.65px`
     ⇒ 出生即深度穿透、互相推）⇒ 加 **`FILL_GAP = max(2, ceil(BND_INK*2+0.5)) = 6`**，
     **块按 `s − FILL_GAP` 建**。★格位步长仍是 `s`、格数一个不少、`_fillSize` 仍报 `s`
     （"缝"是格位内部的事）。
  2. **贴地那一排被 `mkBoundary` 的"不许埋进地面"整体上推**，与上面一排重叠 ⇒ 加
     **`if(ty + s/2 > groundY) continue;`**（只填整块在地面以上的格位）。

**帧级证据 `_tmp_b10c7_smash.py`（★单场景、一次一页面）**：

| 落点 | 出生块数 | 187/185 帧 | 帧级「存活数下降」 | 全程最大速度 |
|---|---|---|---|---|
| 高处（屏幕 y=400） | 44 | — | **0 次** | 1040 < `V_SMASH` 1349 |
| 贴地（屏幕 y=672） | **30**（比高处少 14 = 被地面闸门跳掉） | — | **0 次** | 569 < 1349 |

★修前（`88→84→82→81→77`，出生第 1 帧就掉 4 块、当时全场最大速度仅 **916 < 1349**）——
**正是"916 不该碎"这条把"速度撞碎"排除掉、钉死了"重叠"**。
★★**探针坑（第一版被推翻，别改回去）**：三个场景画在**同一页**上时，**前一批块会滚进后一批的
区域**、互相挤压 ⇒ Matter 的位置修正速度**发散**（实测一路涨到 **11765px/s**，是任何真实速度
的十倍），三档读数全部作废 ⇒ **一场景一页面，绝不串联**。

**尺子 `_gm_q_fill.py`（`FILL_OK`）**：F3 `新增 44 == 独立重算 44`、`penN=1`、块尺寸全 `32`；
F4 新增块 `shape` 全 `circle`、数量 = 按 circle 重算值；F5 `4 块 < 44 块` 且尺寸全 `64`；
校准臂 `--url pre-b10c7_7d4a1855` ⇒ **`NO_FILL`** ✅。
★尺子内含**独立重写的规范实现**（`pt_in_poly`/`block_fits`/`cells_for`，**不 import 产品任何东西**）
+ **夹具静定**（采样点到边界最小距离 < 1.2px 就把半径微调 0.2% 重算，直到离开边界）。
★**F4/F5 统计口径错（踩过）**：第一版在断言时扫"场上**全部**填充块"（含 F3 留下的 44 块），
旧块落地滚动 ⇒ 下标切片对不上、读出 `["circle","rect"]` 假红 ⇒ 改成**按 shape/size 取子集**
（前批全是 32 ⇒ 免疫旧块污染），并同时打印"计数差"交叉核验。

★**遗留（诚实记录，未闭环）**：画笔是**开放折线**（`mkBoundary(keep,{closed:false})`）⇒
画一个"看起来闭合的圆"时，收笔处仍有 **22.5° 缺口**，方块会从缺口漏到地面滚开
（截图 `_tmp_b10c7_low.png` 可见 4 块在外面）。这是**画笔工具的既有属性**（改前也这样，
不是填充引入的）；若用户要"画圈即封口"，入口就是 `finishStroke` 里那个 `closed:false`。

### 23.6 回归（全部实跑）

| 项 | 结果 |
|---|---|
| `_gm_syntax.py` | **`ALL_OK: True`**（3 blocks；block1 `@143620 len=965037`） |
| `_gm_probe.py --tag B10c7`（在册探针） | **`GM_ALL_OK: True`** —— A/init 塔 10 块 ／ C `okLoad/okUpgrade` ／ D `okLaunch`(want `(1592,-588)` got `(1593,-587)`) ／ D2 `okFollow` ／ E `okKnock/okSmash`(frag **10→9**) ／ F `okBodyLoad/okBodyFire` ／ G `okShard/okShardClean`(made=8 last=8 live=0) ／ H 开场运镜五段 ／ I `okCamHome` ／ J `okFollowCenter`(屏 x 极差 **0.70px**) `okNoTunnel`(maxPen **2.7px**) ／ N 视角按钮五连 ／ errors 无 |
| `_gm_q_build.py --tag B10c7_build` | **`BUILD_OK`**（见 23.4 表） |
| `_gm_q_ammo.py --tag B10c7_ammo` | **`AMMO_OK`**（见 23.3） |
| `_gm_q_fill.py --tag B10_fill` | **`FILL_OK`**（F1~F5 全绿） |
| `_gm_q_panel.py --tag B10_panel` | **`PANEL_OK`**（+ 校准 `NO_PANEL`） |
| `_gm_q_shotpos.py --tag B10c7_pos` | **`POS_OK`**（+ 校准 `POS_DRIFT`） |
| `_gm_q_dragcam.py --tag B10c7_dragcam` | 跟手偏差漂移 **0.0px** ⇒ 跟手 OK |
| `_gm_q_restreuse.py --tag B10c7_reuse` | **`REUSE_OK`**（六项全绿） |
| `_gm_q_split.py --tag B10c7_split --ch M` | **`SPLIT`**（不变量 A|·|**0.0000**、B 速率差 **0.000**、航向差 **0.000°**） |
| `_gm_q_particles.py --tag B10c7_part` | **`OK`**（静置窗口 imp 增量 **1**，远低于门限 30；粒子池 0→11、峰值 14） |
| `_gm_q_smash.py --tag B10c7_smash` | 碎了 **1** 块（10→9）；★**第二列（背面）存活 5/5、前移均值 +32.8px、Δy 均值 −0.2** ⇒ "撞碎 ⇒ 推后排"仍成立；命中流水 `rel=1653 sm=1 v1x=1147`（继续往后飞） |
| `_gm_q_towerjit.py`（★口径修正，见 23.7-①） | 四臂（当前 / pre-⑦ / 第十批起点 / 第七批起点）全 **`NO_TWR_JITTER`**：安定块 **9** 块、最大 Δy 极差 **0.000px**、未眠 **0/106** 帧 |
| `_gm_q_bodyframe.py`（体路径诊断） | 抓到质量体拖到弹弓屏幕位 ⇒ **`load=True kind=body pull=4`**；终态体世界 x=696 vs DOM 屏幕 x=695.5（差 **−0.5px**）✓。★A 段那 4 颗 `hasBody=False` 的 `m/M` 就是**新的 `_ammo`**（`wx=796/858/920/992` = 弹弓旁弹药堆，DOM 与 `wx` 一致）—— 脚本里那句"应≈530=−CAM.x"是**自由字符**的旧口径，对 `_ammo` 不适用，别再误读 |
| 主项目 `../index.html` | **零写入**（全程只读） |

### 23.7 可调旋钮 / 遗留（记录在案）

| 旋钮 | 位置 | 说明 |
|---|---|---|
| 填充的**缝隙** | `var FILL_GAP=Math.max(2,Math.ceil(BND_INK*2+0.5));`（= **6**） | 必须 **> 2×BND_INK = 4.65**，否则相邻块的墨线薄板重合 ⇒ 出生即互推（23.5-修正①）。嫌缝大就调小（但别越过 4.65） |
| 填充的**上限** | `var FILL_MAX=360;` | 超过就把步长 `s *= 1.08` 放大直到放得下。要"更密"就调大它（代价是块数 = O(面积 / s²)） |
| 填充块**形状** | `#psub [data-pshape]` → `TOOL.pshape` | 三档 `rect/circle/tri`，走 `shapeOutline` 的同一套工厂 |
| 画笔**封口** | `finishStroke` 里 `mkBoundary(keep,{shape:'poly',closed:false})` | 见 23.5 的"遗留"：改成 `closed:true` 就能让"画圈"真的封住（会改变画笔的手感，需用户点头） |

- ① **`_gm_q_towerjit.py` 判据口径修正（本轮唯一的尺子改动，按"先审量尺"办的）**：
  原判据对**全部**塔块取"撞后最大 Δy 极差" ⇒ 被**被撞飞的块**污染，必然假红。实测**三份构建**
  （改前 `CAL7` / 第十批起点 `CAL10` / 本代 `B10c7_twrjit`）**全部报 True**，而其中 x 已停住的块
  Δy 极差只有 **0.534 / 0.638px**；判 True 的那块 Δy 极差 **208~277px**，是**被 M 撞飞**的。
  ⇒ 收敛为**两段**：先按"**安定窗口**"（撞后时段的后 20%）的 `Δx 极差 ≤ STILL_DX(2px)` 挑出
  「**静止下来的塔块**」（= 本尺子文档里原本就写明的口径），再对这批块用**原阈值 1px** 判定；
  **全量读数照旧打印**（【全量·供参照】那行）；并加守卫：**安定块一个都没有 ⇒ `INCONCLUSIVE`**
  （既不许假绿也不许假红）。★**阈值一个字没动**，全量原始读数也没藏。
  ★★**本尺子目前没有红样本**（历史那次"方块自己在抖"走的是 `_gm_q_jitter.py` 那条通道）⇒
  按约定**只报数、不作门禁**，**不要**拿它当"本轮没抖"的唯一证据。
- ② **`_gm_q_panel.py` 的 P6（连点去重）** 已实测可区分（新 = 1 次 / 旧 = 0 次），本轮按**信息项**
  处理；若以后要当门禁，注意它只是"点按链路可靠"的**间接**代理。
- ③ **一次性脚手架（只增不减留档）**：`_tmp_diag_wx.py`（① 的逐行拦截证据）、
  `_tmp_b10c7_smash.py`（⑦ 的帧级掉落诊断，单场景版）。

---

## 二十四、★★第十一批（4 个子目标）：初始弹药镜像 · 建造机位锚点 · 画笔填充不再掉虚空 · 尺寸控件换滑条（2026-10-07）

用户原话（四句，一句一条，各自独立成场景）：

> ① 「那些字符最开始要放到弹弓的**左边**，而不是右边」
> ② 「你这个进入到建筑模式后，**视角偏移到很远的地方去了，都不是之前那个建筑的地方**」
> ③ 「用那个画笔画出的那些方块，怎么松手后**全都往下掉到虚空**去了？不应该掉到地上吗？
>    而且画完松手，那个画笔的**画迹应该消失**啊」
> ④ 「旁边不要用那个**选择框**来改变大小，而是改成一个**滑动条加一个数字输入框**来调节」

指纹链：`786a4dde`（第十一批起点 ＝ 第十批末态）→ **`b9303c10`**（1590305 B / 22279 行，**+12438 B / +148 行**）。
本轮四处改动在**同一批 Edit** 里落完（中间不作备份），动手前那一代存档为
`_backups/index_20261007_pre-batch11_786a4dde.html` —— ★**它同时是第十一批三把尺子的校准臂**。

---

### 24.1 ① 初始弹药镜像到弹弓左边

**改动**：`AMMO_SPEC` 四档 `dx` 由 `+96/+158/+220/+292` 改成 **`−96/−158/−220/−292`**
（`spawnAmmo` 里 `gx = sl.x + dx`）。★**档位数值一个都没改，只是整体镜像** —— 用户点名的是"左边"、
不是"远近"，顺手改间距就是改了没被要求的东西。

**落位核算**：`sl.x = SLING_X = 170` ⇒ 四颗世界 x = **74 / 12 / −50 / −122**，全部 < 170（在弹弓左边）；
最远那颗在 `x=−122`，而加宽后的地面铺到 `x=−1035`（§6d）⇒ 左侧余量 913px，不会悬空。

**尺子**：`_gm_q_ammo.py` —— A3 的判据从「`60 ≤ cx − slingScreenX ≤ 420`」**翻符号**成
「`60 ≤ slingScreenX − cx ≤ 420`」。★写成 `slingScreenX − cx` 是**故意**的：读数 > 0 ⇒ 在左边（要的），
< 0 ⇒ 又跑回右边（改前那种），越界方向一眼可读。
★新增**校准臂②** `--tag CALR --url <pre-batch11>`：那一代弹药**在右边** ⇒ 必须 `AMMO_BAD`。
（原有的 `--tag CAL` 指向更早的 `pre-b10c3`，它**一颗弹药都没有** ⇒ 报 `NO_AMMO`；
那一臂对"方向"是**天然盲**的，所以才有第二臂。）

**实测**（`--tag B11_ammo`）：`A1` 自报 `{m:3,M:1}` == DOM `.gm-ammo` `{m:3,M:1}`（4 颗）；
`A2/A3` 4 颗全部钉住、**最大 |渲染中心 − (世界位−相机)| = 0.20px**、越界 **0** 颗；
`A4` 90 帧极差 **0.00px**；`A5` 点右箭头 ΔCAM.x **1500** 后世界位变化 **0.00px**、回 play 回位误差 0.0px；
`A6` 把 M 拖到 (240,300)（路径离弹弓 314px ≥ 152）⇒ 拖动中 `ammo` 摘掉、弹弓未被顺手装填、松手不回位；
`A7` 全程 `shots=0`。⇒ **`AMMO_OK`**。校准臂 `CALR` ⇒ **`AMMO_BAD`** ✓

---

### 24.2 ② 建造机位锚在「建筑出生的地方」

**病根（两层，缺一层都不够）**：
① `towerCenterX()` 原本是「**全部 `_fragile` 体的 x 平均**」；而第十批 ⑦ 让"画笔填充块"和"画的图形"
   也带 `_fragile`（用户当时要求它们与塔块同级）⇒ **画一笔就把"建筑机位"往画作那边拽**。
② 就算把 `_fragile` 收窄成塔块，"活体平均"仍然是**活的** —— 塔被砸到会挪位，机位跟着挪。

**实测（改前口径，`_tmp_b11_diag.py --tag FIX2`）**：塔前连画三笔，
`camTowerTarget` `969.9 → 391.2`；把 ① 收窄到 `_tower` 之后仍差 `+33.7 → +277.7`（塔被砸走、活体平均跟着走）。

**对照臂（旧产品 + 出生瞬间摘掉笔画线，`--url pre-batch11 --killpen`）**：
**第一笔就把 `camTowerTarget` 从 969.9 打到 −11.9（Δ −981.8）**，第二笔 −1149.6、第三笔 −1237.1；
镜头一路飞出加宽地面的左缘（左缘余量 −1888.7px），方块 90 块掉到 **y=44777**。
⇒ 用户那句"视角偏移到很远的地方、都不是之前那个建筑的地方"，在旧产品上是**一笔就能复现**的。

**改法**：
· ① `buildTower` 里给塔方块另打 **`_tower`**（唯一打标点），`towerCenterX()` 只平均 `_tower`；
  塔整座塌掉时回落 `sl.x + TOWER_GAP`（"看建筑的地方"不该飘到画作上）。★`_fragile` 的语义**一个字没动**。
· ② **机位真源换成 `towerAnchorX() = BOOT.lastBuild.cx`**（`buildTower` 里 `BOOT.lastBuild={cx,slX,W,groundY,rows,cols,step,at}`），
  取不到才回落 `towerCenterX()`；`camTowerTarget(){return towerAnchorX()-W*0.5;}`。
  ⇒ 塔被撞散、被推走、甚至整座塌掉，镜头都还停在"建筑的地方"。
· `__game` 增出口 `towerAnchorX`（`towerCenterX` 保留：① 是上面的兜底；② 是探针问"塔此刻在哪"的出口）。

**实测（改后，`_tmp_b11_diag.py --tag FIX3`，同样三笔）**：每笔 **`camTowerTarget` Δ = 0.0**、
`CAM.x` Δ = 0.0；`塔心` 仍在动（+16.5 / +218.6 / +1541.7）—— 那是方块砸到塔后的**正当物理**，机位不再跟。

**尺子（新写）`_gm_q_camtower.py`**：C1 机位就位 / C2 锚点＝出生点 / C3 两出口一致 /
C4 画一笔不动机位 / C5 塔被推动不动机位（**条件项**：塔心位移 ≥30px 才触发，否则 SKIP，**不**记 FAIL）。
· 正臂 `--tag B11_tower` ⇒ **`CAMT_OK`**：C1 `|CAM.x − camTowerTarget| = 0.00`、锚点 1670 落在屏幕中带；
  C2 `1670 == lastBuild.cx 1670`；C3 差 **0.10px**；C4 画后 `_fragile` 10→54（+44）、`ΔcamTowerTarget = 0.00`、`ΔCAM.x = 0.00`；C5 SKIP（这一笔没砸到塔）。
· 校准臂 `--tag CALT --url <pre-batch11>` ⇒ **`CAMT_BAD`**：C2/C3 红（出口不存在），**C4 Δ = 1732.10 红**、C5 红。
· ★★**判据形状（别改）**：`camTowerTarget()` 在**改前**的产品里也存在 ⇒ 一见"没有 `towerAnchorX`"
  就收工，会让 C4 这条**最贴用户原话**的判据永远校准不到。所以口径是：
  **出口不存在只让 C2/C3 红，C4 照跑**（实测正是靠这条拿到 Δ1732 的真红）。
· ★按同样精神，C1 的"看得见建筑"用 `towerCenterX()`（活体）判 —— 那是"镜头停在那栋建筑那儿"的语义，
  与"锚点取出生点还是活体"无关（否则旧产品会在 C1 上因"缺出口"多红一条，掩盖真因）。

---

### 24.3 ③ 画笔填充不再掉虚空（＋画迹松手即消失）—— 同一刀修掉的两件事

**真凶（不是一个，是一对）**：
(A) `blockFitsIn()` 判定的是"以格心为心、边长 `s` 的正方形**四角 + 四边中点**（3×3 九点）是否都在区域内"，
    而 **W 体的实体不是那个正方形**，是沿它轮廓切出的一圈**薄板**、还要往外探
    `BND_INK = BND_HH*1.55/2 = 2.325px`。于是**贴着圈边走的那几块**（角点恰好落在区域边界 ⇒ 判定通过）
    的墨线薄板，与**笔画线自己的薄板**重叠约 4.6px ⇒ 出生瞬间就吃接触解算的猛推。
(B) 峰值一旦越过散架阈值 `V_SMASH = V_SMASH_0 * TUNE.smashK ≈ 1349`，块就**碎掉**或被横向甩飞几千像素，
    滑出加宽地面的边缘 / 直接穿过地面（Matter 无 CCD）⇒ 一路往下掉 = 用户看到的"掉到虚空"。

**两臂 × 4 次重复实测（`_tmp_b11_diag.py`，同一落点各跑 4 次）**：

| 臂 | 存活块数 | 全场峰值速度 |
|---|---|---|
| 保留笔画线 | 44 / 44 / **38 / 34** | 1040 / 1040 / **1602 / 1735** |
| 出生瞬间摘掉笔画线 | 44 / 44 / 44 / 44 | 1216 / 1852 / 1214 / 1216 |

⇒ 摘掉就**不再碎**。**不是巧合，是同一个东西**：用户要的"画迹应该消失"，与"填充块别掉虚空"是同一刀。

**修法**：`finishStroke()` **不再生成笔画本体** —— 删掉原 `var B=mkBoundary(keep,{shape:'poly',closed:false});`
与 `B._pen=true;` 两行，只保留 `fillPacked(keep)`；落点脉冲 `ringGo()` 改挂在**笔画点集质心**上（画圈时=圆心）。
★画笔语义在第十批已经变成"快速绘制一片积木"，所以"画迹"只在**拖动期间**由 `drawToolPreview()` 预览。

**★★顺带补的第二个闸（不在用户四条里，但不补就是把刚暴露的雷留在原地）**：
第十一批把相机锚住了 ⇒ "画在同一处"从此**真的落在同一处**（以前相机会漂走，反而替人避开了重叠）。
在已有东西的地方再画一笔，新块会生成在**旧块体积内部** ⇒ 出生那帧被几千 px/s 甩飞
（实测第 3 笔峰值 **6783px/s**、22 块被甩到 `x≈−2600`，已飞出加宽地面左缘）。
⇒ `fillPacked` 加 **`occ` 闸**：新格位的**方块范围**（±`s/2`）与既有 `_fragile` 体的**墨线外沿**
（`hw/hh + BND_INK`）在**两个轴上都有交叠** ⇒ 这一格放不下，跳过。用的是 AABB，不引任何新几何。
★代价（有意接受）：格子数、步长、居中口径**一个都没改** ⇒ 空白处仍是"最密 + 刚好装下这么多"
（F3/F4/F5 就是在空地上量的，读数一字不变）；**只有被占住的那几格不填**。

**实测**（`--tag FIX3` 三笔）：每笔 `penN = 0`；第 1、2 笔"落到地面以下的块 = **0**"、峰值 1128 / 905。

**尺子**：`_gm_q_fill.py`
· F3 的 `penN ≥ 1` **翻成 `penN == 0`** —— 这是**负指标**（判"某个东西不在"比判"在"难），必须显式量，
  目的是让"画迹消失"这件事**可量**，而不是靠看截图。它同时守住 `finishStroke` 那一刀。
· F3/F4/F5 新增**夹具越界自检**（`OCC_JS`：把产品那条 `occ` 闸**独立实现**一遍，`--occ-pad 4px` 比
  `BND_INK` 宽一点，宁可多报越界）；非 0 就报 `INCONCLUSIVE` 并点名"哪一格被谁碰了"，**绝不判 FAIL**。
  ★理由：尺子的独立重算**不含**那条闸 ⇒ 有一格擦到既有实体，读数就必然差出来 —— 那是**夹具越界、不是产品错**。
· 正臂 `--tag B11_fill` ⇒ **`FILL_OK`**（F3 `44 == 44` 且 `penN=0`；F4 `44 == 44` 且全 `circle`；F5 见 24.4）。
· 校准臂 `--tag CALL --url <pre-batch11>` ⇒ **`FILL_FAIL`**（那一代 `#psub` 在，但尺寸是**四颗 `data-psize` 按钮**、
  滑条/数字框为 `null`、而且有笔画线）。★红的语义分了两档：连 `#psub`/`fillInfo()` 都没有 ⇒ `NO_FILL`（更早的 `pre-b10c7` 那一臂）。

---

### 24.4 ④ 填充尺寸改「滑动条 + 数字输入框」

**改动**：
· HTML：删掉 `#psub` 里四颗 `data-psize` 按钮，换成
  `<span class="pctl"><input class="prng" id="prange" type="range" min="8" max="96" step="2" value="32">
   <input class="pnum" id="pnum" type="number" min="8" max="96" step="1" value="32"></span>`（前面加一颗 `<i class="psep">`）。
· CSS 五条：`#psub .pctl`（flex 容器）/ `#psub .pctl input{pointer-events:auto}` / `#psub .prng`（自绘滑条 + 圆形滑块）/
  `#psub .pnum`（等宽数字框 + focus 态）；删掉 `#psub .psz` 那条。
· JS：新增 `P_SIZE_MIN=8 / P_SIZE_MAX=96` 与 **`setPSize(v,from)`**（**唯一写入口**：夹区间 + 按 `from`
  决定**不覆盖正在输入的那个框**），`#prange`/`#pnum` 各挂一个 `input` 事件；
  `syncToolUI()` 的尺寸段从"遍历四颗按钮打 `.act`"改成"**只在非焦点时**回灌两个控件"。

**★`pointer-events:auto` 是必需项，不是挑刺**：`.tools` 及其子元素一律 `pointer-events:none`（R60c，为了让手势
穿透到画布），只有 `.tbtn`/`.ttoggle` 被放行 ⇒ **新控件不自己声明 `auto` 就是"看得见、拖不动"**。

**实测（`--tag B11_fill`）**：
· F1：`[data-psize]` 还剩 **0 颗**；滑条 = `{type:range, 8/96, step 2, pe auto}`、数字框 = `{type:number, 8/96, step 1, pe auto}`，
  两者 `value` 都 == `TOOL.psize`；`#psub` 初始**不显示**。
· F2：选中画笔 ⇒ `#psub` 显示、`#tsub`/`#dsub` 同时不显示（三行互斥）。
· F5 ①**真鼠标拖滑条**（30% → 72%）⇒ `TOOL.psize = 74`，**数字框跟着变 74**；
  ②在数字框**键入 64** ⇒ `TOOL.psize = 64`，**滑条跟着变 64**（★两个方向都量：只量一个方向，
  "另一个控件是个装饰"这种毛病照样漏过去）；
  ③按 64 在第三片空地画一笔 ⇒ **新增 4 块**（F3 同条件 32 档 44 块，确实更少）且每块 `size = 64`。
⇒ **`FILL_OK`**

**★判据口径订正（我自己写错了一次）**：第一版要求"两个控件 `step` 必须相等" ⇒ **假红**
（数字框 `step=1` 才允许键入任意整数，滑条 `step=2` 是档位手感，它们**本来就该不同**）。
改成产品级三条：**区间一致且为 8~96 / 滑条 step ∈ [1,8]（档位够细）/ 数字框 step == 1（能键入任意整数）**。
⇒ 教训见 24.7 ⑩。

---

### 24.5 回归（14 支，全部实跑；产品 `b9303c10`）

`_gm_syntax.py` ⇒ **`ALL_OK: True`**（3 blocks，block1 len `970502 → 970754`）
｜`_gm_probe.py --tag B11` ⇒ **`GM_ALL_OK: True`**
｜`_gm_q_build` **`BUILD_OK`**｜`_gm_q_shotpos` **`POS_OK`**｜`_gm_q_panel` **`PANEL_OK`**
｜`_gm_q_dragcam` 跟手偏差漂移 **0.0px**（同期 `CAM.x` 变化 **1209.5px**）
｜`_gm_q_restreuse` **`REUSE_OK`**｜`_gm_q_split` **`SPLIT`**｜`_gm_q_particles` **`OK`**
｜`_gm_q_smash` 碎 **1** 块、**第二列存活 5/5、前移 +31.8px**（"推后排"仍成立）、`shockN=4`
｜`_gm_q_towerjit` **`NO_TWR_JITTER`**（四臂全绿）
｜`_gm_q_bodyframe` 体路径 `loaded=True pull=4`、终态差 **−0.5px**（并顺带打印 4 颗弹药 `hasBody=False`、DOM 中心 604.1/542.1/480.1/407.8 —— 与 24.1 对得上）
｜`_gm_q_ammo` **`AMMO_OK`**｜`_gm_q_fill` **`FILL_OK`**｜`_gm_q_camtower` **`CAMT_OK`**

**校准臂**（全部实跑，必须红）：`CALR` **`AMMO_BAD`**｜`CALL` **`FILL_FAIL`**｜`CALT` **`CAMT_BAD`**

---

### 24.6 记账（**不在**本次 4 条范围内，本轮没动）

1. **同一小块地连画三笔以上会把方块挤爆并甩出地面**（`_tmp_b11_diag.py --tag FIX3` 第 3 笔：
   132 块挤在 `r=140` 的圈里、峰值 **2907px/s**、**97 块**越出地面右缘 `x=2435`、塔被推 **1541px**）。
   · **量级对比（同一手法）**：**改前** 90 块掉到 `y = 44777`（峰值 15163）；改后 97 块最深 `y = 2138` ——
     **降了一个数量级，但没清零**。
   · **性质 = 过度堆叠的物理，不是出生重叠**：132 块 × (32−6)² ≈ 89k px² 铺进 `r=140` 的圈（≈61.6k px²）
     ⇒ **覆盖率 > 100%**，必然外溢。第 1、2 笔（覆盖率 48% / 96%）都是"0 块落地以下、峰值 1128 / 905"。
   · 为什么这轮"相机锚住"反而更容易撞上：见 24.3 ★★那句（以前相机会被画作拖走，反而替人避开了重叠）。
   · 要清零得上密度闸或 CCD（会连带改掉"最密填充"这条用户明确要求的口径）⇒ **本轮只记账**。
2. **塔被填充块砸到会整体缓慢平移**（改前更严重：同条件塔底排 +159px / 顶排 +430px，改后 +58 / +12）。
   正当物理，只记账。

---

### 24.7 本轮三条教训（已进 `OPS.md` §G ⑨⑩⑪）

**⑨ "活体平均"不能当机位锚点**。任何"取当前存在的一批实体的平均位置"当相机目标，都会被**玩家能新增的实体**
污染（第十批的画笔填充块就是）；而且它**天生跟着物理跑**。锚点必须取**不随玩法变化的量**（出生记录 / 布局参数）。
**⑩ 别把自己的臆想写进判据**。`_gm_q_fill.py` 第一版断言"滑条与数字框的 `step` 必须相等" ⇒ **假红**；
用户只说了"一个滑动条加一个数字输入框"。判据要挂**用户能观察到的语义**，不是"我认为实现应该长什么样"。
**⑪ 负指标（"某个东西不在"）必须显式量**。`penN == 0` 这条把"画迹消失"变成可量的；否则"删了两行代码"
与"这两行根本没生效"在读数上**长得一模一样**。
★附带一条方法论：**"用户报的现象"和"我在代码里找到的缺陷"必须落在同一处**（③ 的正题是"掉虚空"，
但真正的两根钉子一根是"笔画线重叠"、一根是"无 CCD + 高速度"）—— 交付前**回到用户原话的场景复量一次**（§G ④ 的老账）。

---

## 二十五、★★第十二批：画笔「多笔拼成一个区域」· 填充块「无横向力却左右晃」（2026-10-07）

用户原话两条（本轮全部内容）：

> ①「我的填充的意思是，**只填充最终线条围住的区域**，**无论画多少笔都是这样**」
> ②「我怎么随意画一个区域的，进行填充后，这些物块总是会**左右晃动**，最后**倒塌**，
>    掉下来后**没有受到左右的力怎么会左右晃动**？」

指纹链：`b9303c10`（**第十二批起点 = 第十一批末态**，存档 `_backups/index_20261007_pre-batch12_b9303c10.html`）
→ `711cd51a`（**② 已修、① 未做**，存档 `_backups/index_20261007_pre-b12a_711cd51a.html`）
→ `e7db2837`（**① 已落、那段已作废的注释还没订正**，存档 `_backups/index_20261007_pre-b12cmt_e7db2837.html`）
→ **`d12cd58c`**（1601477 B / 22414 行）＝ **本轮末态**。

★第十二批**只有两处功能改动**（② 的配对判据、① 的链式填充），其余全是注释与尺子。
★收尾时又发现**一条已经死掉的判据**（`_gm_q_camtower.py` 的 C5，四次回归全 SKIP）⇒ 见 **25.10**。
  ★**这一处只动探针、产品一个字节没改** ⇒ 指纹**仍是 `d12cd58c`**（末态不变）。
★`e7db2837` 那一代**没有当场 `cp`**（流程疏漏，见 25.9 ⑬），后来用「把那段注释**逆替换**回去」
逐字节复原出来（`_tmp_b12_restore_e7db.py`，重建 md5 **与记录值一字不差** ⇒ 同时反证了
"`d12cd58c` 相对 `e7db2837` **只动了注释**"）。★**下次改产品前先存档，别指望事后能复原。**

---

### 25.1 ② 填充块左右晃动 + 最后倒塌

**用户的困惑问得极准**：「掉下来后**没有受到左右的力**怎么会左右晃动」——
一个已经落地、水平方向没有任何外力的块，**本不该**持续横移。所以这不是"物理参数不好"，
是**有东西在往里灌横向速度**。

**病根**：`stepStackFrict(dt)`（§五，主程序自算的库仑摩擦补偿）的**配对筛选写死了塔方块的几何常量**
`SQ=64`（旧代码原文，见 `20664` 那一带）：

```js
if(Math.abs(dy)      > SQ*1.35) continue;   // 64*1.35 = 86.4
if(Math.abs(C.x-A.x) > SQ*0.88) continue;   // 64*0.88 = 56.3
up = (dy<0) ? A : C;
```

对**塔**（两列、列距 **66** = 层距 66 = `SQ+PY_GAP` = 64+2）恰好是对的。对**填充块**
（`fillPacked` 铺的是**一整片 2D 密铺**、步长 = 用户选的那个 `psize`，默认 **32**）两条都失准：

- **同一排**相邻两块 `dx = 32 ≤ 56.3` ⇒ 被当成"上下相邻"；
- 而 `dy ≈ 0` 使 `dy<0` 为假 ⇒ `up=C, lo=A` ⇒ 把 A 的水平速度**单向**灌给 C
  （**只改 C、不改 A ⇒ 动量不守恒**），再叠上 `_pvvx` 固有的一帧**滞后**
  ⇒ 几十块密铺里**每一块都和左右邻居**做这种耦合 ⇒ **自激的水平晃动、永不收敛**，
  晃到最后整堆摊开 —— 这就是用户看到的「左右晃动 + 倒塌」；
- 竖直方向 `dy=32` 通过，但 **`dy=64`（隔一层）也通过**（64 < 86.4）⇒ 还多耦合了一层。

**★塔为什么一直没暴露**：它是**两列**、列距 **66 > 56.3** ⇒ 并排对**恰好被过滤掉**。
所以这个 bug 是**填充块专属**的 —— 与用户观察到的「只有填充出来的那些块晃」完全对得上。

**★先把"出生重叠"这条排掉**（P1）：收笔**同一个 tick** 读 44 块的 `mb.bounds`，逐对求 AABB 交叠
⇒ **交叠对数 = 0**。晃动发生在**落定之后**，不是出生即互推（那是第十批 ⑦ 的老病，已修）。

**★实测（`_tmp_b12_filljit.py`，同一片 44 块 / 尺寸 32 / 同落点，各 360 帧）**：

| 构建 | 后 120 帧 `max\|Δx\|` 均值 | 睡眠率 | 单块最大横移 | 整堆 bbox |
|---|---|---|---|---|
| 原判据（`pre-batch12`） | **2.44 px/帧** | **0%** | 378 px | 224×224 → **652×92**（摊平、变宽 3 倍） |
| 把 `stepStackFrict` **整段短路**（变异体 `_mut_nostackfrict_a`） | **0.00 px/帧** | **100%** | 1.6 px | 224×224 → **224×214**（原样不动） |

⇒ 病因**钉死在"本函数的配对筛选"**上（短路它就完全安静 = 它就是那个"左右力"的来源）。

**改法**（`20647` 起，仅 4 行判据 + 一段注释）：换成**与块尺寸无关**的写法，
"上下相邻"这层语义**直接写进判据里**：

```js
var szH=(+A.hh||0)+(+C.hh||0);          // 两块自己的名义半高之和
if(szH<=0)continue;
if(Math.abs(dy)>szH*1.35)continue;      // 太远：不是"上下相邻"（含隔层、并排两列）
if(Math.abs(dy)<szH*0.5)continue;       // ★★太近 = 同一排/并排 ⇒ 不是"上下"
if(Math.abs(C.x-A.x)>(+A.hw||0)+(+C.hw||0))continue;   // 水平没有实质重叠 ⇒ 不是"上下"
var up=(dy<0)?A:C, lo=(dy<0)?C:A;
```

- `Σhh` 取两块**自己**的 `hh` 之和（塔块 32+32=64、填充 32 档 13+13=26）。
  ★**实测真值**：塔块 `hw/hh = 32/32`；填充 32 档 `hw/hh = 13/13`
  （块按 `s−FILL_GAP = 32−6 = 26` 建、再减半）。
- ★**不用 `mb.bounds` 判**：`bounds` 是**旋转后**的 AABB，块一歪判据就飘；
  `hw/hh` 是 `mkBoundary` 存下的**名义半宽/半高**，与朝向无关。
- ★对**塔逐对等价**（塔只有"同列相邻"这一种对：`dx=0` 通过；`dy=66` 落在 `[32, 86.4]` 内；
  并排 `dx=66` 仍被排除、隔层 `dy=132` 仍被排除）⇒ **「下带上」那条既有手感一个字不改**。
- ★**已落地的配套口径一并核对**：`_gm_diag_frict.py` ⇒ **`GM_FRICT_OK: True`**
  （推下层，`TUNE.bFrict=0.60` 臂上层被带动 **22.4px** vs `0.08` 臂 **3.0px**）。
- ★判据里的数**改过一个**：那段注释原先写"列距 66"是对的，但 `_gm_q_filljit.py` 的文档字符串
  曾把列距写成 **68**（笔误，已按 `buildTower` 的真值订正）—— 差的 2px 正好落在 `56.3` 这条线上，
  **注释里的数错了，读的人就没法判断"到底躲没躲过"**。

---

### 25.2 ② 的尺子：`_gm_q_filljit.py`（新写，约 390 行）

★★**两条判据必须同时守住，缺一不可**。

- **P1 出生干净**（先排除另一条病因）：收笔**同一个 tick** 读每块 `mb.bounds`，逐对求 AABB 交叠 —— 非 0
  就说明"出生即互推"，那是**另一条**病因。实测两支都是 **0**。
- **P2 落定后不晃**（用户要的）：画一片 ⇒ 等落定 ⇒ **后 120 帧**的逐帧 `max|Δx|` **均值**必须 ≈ 0，
  且块要**睡着**（`isSleeping`）。
  ★★**为什么以"睡眠率"为主判据**：`stepStackFrict` 每次真灌了速度都会
  `Matter.Sleeping.set(up,false)` —— **强制唤醒上层**。所以"堆里还有块在动"这件事，读数上最干净的
  体现就是**睡眠率**：未修复 **2%**，已修复 **100%**。
  ★`max|Δx|` **太敏感**（单个块在落定尾声多滑一帧就顶到 6px，正臂第 2 次就撞上了），
  但它**不是"晃动"** ⇒ max 只报数、**不作门径**，门径用**均值**（对单块噪声不敏感）。
- **P3「下带上」仍在**（`stepStackFrict` 存在的**唯一**理由）：切 `TUNE.bFrict` **0.60 / 0.08** 两臂，
  推**下层**、量**上层**被带动的**位移**与**峰值速率** —— 0.60 臂的**两个绝对量都要达标**。
  ★★**没有这一条，把 `stepStackFrict` 整段删掉也会让 P2 变绿** ⇒ 尺子会把"改坏了"报成"修好了"。
- **P4 对照·塔块**：同一场景里的塔块也一起采样 —— 用户没抱怨塔晃，它该是"安静"的基准。
  ★失败模式：塔块若也晃，说明量到的是全局性的东西（帧率 / 相机），不是填充块专属的病。

#### ★★★ P3 的门径**自己出过一次错**（审量尺审出来的，这段是本轮最贵的一条）

第一版门径写的是「`da ≥ 12.0` **且** `da ≥ 3.0 × db`」（两条都过才算 OK）。**它让校准臂②假绿了**：

| 短路臂某次 | `da`（0.60 臂） | `db`（0.08 臂） | 比值 | 判决 |
|---|---|---|---|---|
| 第一次 | 12.9 | 8.5 | 1.5× | ✅ 按设计报红 |
| **第二次** | **13.9** | **3.5** | **3.97×** | ❌ **假绿（`FILLJIT_OK`）** |

**分子分母都在跳**。审量尺（**这是尺子的问题，不是产品**）：`grep -n bFrict index.html` 一看就明白 ——
`TUNE.bFrict` **同时**是两个东西：

1. Matter 的 `body.friction`（`20398 / 20405 / 20635` 三处写进方块）；
2. `stepStackFrict` 的 `cap = TUNE.bFrict*GRV*dt`（`20664`）。

⇒ `0.60 / 0.08` 这个比值**同时改了两条通道**（引擎自带摩擦 ＋ 自算摩擦），
而分母 `db` 只有 3~8px ⇒ **噪声被除法放大**（实测跳 2.5 倍）。
★教训：**别用"两个都含噪声的小量相除"当门径**（已进 `OPS.md` §G ⑮）。

**改成什么**：门径**只看 0.60 臂的绝对量**（它把两条通道**加起来**量，与"只有引擎那条通道"的
短路臂比 ⇒ 干净），而且是**两条互为冗余**的量：

| 门径 | 量的是什么 | 正臂分布 | 短路臂分布 | 阈值 | 余量 |
|---|---|---|---|---|---|
| `TH_FRICT_DX = 16.5` | 上层被带动的**位移**（px） | n=13：`18.1 19.2 19.7 20.0 20.6 20.8 20.9 21.0 21.1 21.1 21.1 22.3 22.4` | n=10：`12.9 13.6 13.6 13.9 14.3 14.5 14.5 14.5 14.6 15.1` | 16.5 | 9% / 9% |
| `TH_FRICT_V = 70.0` | 上层**峰值速率**（px/s） | n=6：`82 82 83 83 83`（+ 一次 138 离群高值） | n=6：**`57 57 57 57 57 57`（零方差）** | 70.0 | 17% / 23% |

- ★`va` 取自上层方块的 `B._pvvx` 峰值，而 `B._pvvx` 是**位置差分**算出来的速度
  （产品 `21364`：`B._pvvx=(px-B._ppx)/dt`）⇒ **是物理量，不是引擎实现位**。
- ★**两条互为冗余、任一条判红即 P3 红**：位移那条的正臂最低读到 18.1（**余量只剩 9%**），
  而速率那条两群分得极开 ⇒ 拿它兜底；将来任一侧漂了都不至于假绿/假红。
- ★**"把门径从比值换成绝对量"不等于放宽**：判据的**判红能力**必须拿校准臂复验 ——
  改完连跑多次，短路臂 **每次**都报 `FILLJIT_FAIL`（实测 6/6 红：`14.5/57 15.4/57 14.5/57 13.6/57 …`）。

**三臂（全部实跑）**：

| 臂 | 构建 | P2 后 120 帧均值 / 睡眠率 | P3（位移 / 峰值速率） | VERDICT |
|---|---|---|---|---|
| 正臂 | `d12cd58c` | **0.000 / 100.0%** | 21.1 / 83（多次） | **`FILLJIT_OK`** ✓ |
| 校准臂① | `pre-batch12_b9303c10` | **2.5~2.7 / 2%** | 22.4 / 83 | **`FILLJIT_BAD`** ✓（靠 P2 红） |
| 校准臂② | `_mut_nostackfrict_a` | 0.000 / 100.0% | **14.5 / 57（两条都红）** | **`FILLJIT_FAIL`** ✓ |

★**残留风险（已识别、未复现，记账）**：`rel` 用的是**上一帧**的 `_pvvx`（一帧滞后），
它本身就是个自激源；但正臂实测后 120 帧均值 **0.000**、**100% 入睡** ⇒ **本轮未观察到残振**。
若日后复现"轻晃"，**第一站就是这里**。

---

### 25.3 ① 多笔拼成一个区域

**用户的语义澄清**（本轮的正题，也是我一开始理解错的）：

> 「我的填充的意思是，**只填充最终线条围住的区域**，**无论画多少笔都是这样**」

三条规格（经 `AskUserQuestion` 由用户**自己定死**，不是我猜的）：

| # | 规格 | 用户的选择 |
|---|---|---|
| ① | 多笔怎么拼 | **首尾相连成一条** |
| ② | 何时填充 | **一松手就重算**（不是"攒够几笔再填"） |
| ③ | 画过的线留不留 | **消失**（填完就没） |

★**追加的一条补问（关键，否则规格①在操作上做不到）**：多笔**还没拼成闭合之前**，先画的那几笔
要不要留在画面上？⇒ 用户答**「未拼成时留参考线」**（画到哪就看到哪，一直显示；
拼成闭合、填充成功、或退出画笔时整条线一起消失）。
★理由很实在：不留参考线，第二笔**没法对准**第一笔的端点，"首尾相连"就成了空话。

**实现（`18158`~ 一段，纯数据 / 纯 canvas，无新增物理体）**：

- `TOOL`（`12914`）加 **`chain:null`** —— 累积线条的点列（**世界系**）。
- `penJoin(chain,seg)`（`18161`）：按**最近的端点对**拼接；★要试**四种**接法
  （新笔的头/尾 × 链的头/尾 ⇒ 必要时把新笔反向，甚至把链反向）——
  用户画了一圈、下一笔顺手**从起点反着画回来**是完全正常的画法，只认"尾接首"会让一半的正常画法拼不上。
  ★容差 **`PEN_JOIN_TOL = 40`** ≈ 4 个 `penKeep` 采样点距（9px）：手画端点差两个点距很常见，
  差四五个点距就已经不是"想接上"了。闭合判定**共用同一个容差**（不另设第二个魔数）。
- ★**"接不上"要以这一笔重开一条链，不许硬连**：硬连会**凭空造出一条用户根本没画过的边**，
  那条边能把两个不相干的形状**围成一个"区域"** —— 填充结果与用户画的完全不是一回事，**比不填更糟**。
- `penClosed(chain)`（`18176`）：链首与链尾距离 ≤ 同一容差 ⇒ 认为"围住了"。
  ★**不再有"隐式闭合"这回事**（旧口径的原文就写在 `18179` 那段注释里，已订正，见 25.4）。
- `fillClearAll()`（`18262`）：倒序遍历 `bodies`，把 `_fill` 且未 `dead` 的全 `killBody`。
  ★**必须倒序**（`killBody` 会 `bodies.splice`）。
- `finishStroke()`（`18384` 起）改成**先撤后填**：

  ```js
  TOOL.chain = penJoin(TOOL.chain, keep);      // ① 拼
  var chain = TOOL.chain;
  fillClearAll();                              // ② 先撤掉上一批
  var made = 0;
  if(penClosed(chain)) made = fillPacked(chain);      // ③ 闭合才填，填的是**整条链**
  if(made > 0){ ringGo(链质心); TOOL.chain = null; }   // ④ 填完了线才不留
  ```

  ★★**"先撤后填"这个顺序不能反**：`fillPacked` 里有一条 `occ` 闸
  （把**已经被占位的格子**当障碍跳过，第十批 ⑦ 加的）。不先撤 ⇒ 上一批填充块**把格子全占了**
  ⇒ **一个格子都填不出来**（校准臂上就是这个形态 ⇒ 场上 55 块、`fillN` 也是 55，两批叠加）。
  这条顺序是**规格②"一松手就重算"**的物理落点。
- `setToolMode(m)` 开头加 `if(m!==TOOL.mode)TOOL.chain=null;` —— **模式一变链就作废**；
  ★**重复武装同一支画笔不清**（否则双击连续模式会在自己身上把链清掉）。
- `drawToolPreview()`（`18660` 起）：在画当前这一笔之前，先把**已拼好的那几笔**用**纯 canvas** 描一遍
  （比当前笔淡：`rgba(38,34,28,0.32)` ＋ 一道 `rgba(201,168,106,0.55)` 细金线）。
  ★**纯 canvas、不建任何物理体** —— 理由见 §24.3：笔画线一旦变成物理薄板，会和填充块**重叠 4.6px**、
  出生就互推（第十一批 ③ 最贵的那一条）。

---

### 25.4 ① 的尺子 `_gm_q_filljoin.py`（新写，约 330 行）

三条规格各一条判据，**一一对应、不许合并**：

| 判据 | 守的是哪条规格 | 怎么量 |
|---|---|---|
| **J1 没围住就不填** | 「只填充**围住的**区域」的**字面** | 画**半圆**（首尾相距 2R=240px）⇒ `fillN` 必须 **0** |
| **J2 两笔拼成一条才填** | 规格①「首尾相连」**拼得对不对** | 两段弧（0°→180°、180°→360°）拼 ⇒ `fillN` 必须 **== 尺子独立重算的格数** |
| **J3 一松手就重算** | 规格② ＋ `fillClearAll` 的**存在与顺序** | 换到别处再画一个闭合圆 ⇒ 场上 `_fill` 总数必须是**新那一批**，**不是两批之和** |

★夹具口径：两段弧用**含两端点**的 16 点采样（180° 处**精确重合**、360° = 0° **精确闭合**）。
★**每笔前调 `ensure_brush()`** —— 校准臂（单笔语义）上"第一笔就填"会触发
`made>0 && !TOOL.cont ⇒ setToolMode(null)` **自动解除武装**，后两笔就派不进去了。

**两臂（全部实跑）**：

| 臂 | 构建 | J1 | J2 | J3 | VERDICT |
|---|---|---|---|---|---|
| 正臂 | `d12cd58c` | **0 块** ✓ | **29 == 29** ✓ | **29**（非 58）✓ | **`FILLJOIN_OK`** ✓ |
| 校准臂 | `pre-b12a_711cd51a`（单笔语义） | **13 块**（半圆就填）✗ | **26 ≠ 29** ✗ | **55**（旧的没撤）✗ | **`FILLJOIN_FAIL`** ✓ |

★J3 的 **29（非 58）** 这一个数就同时把两件事钉住了：`fillClearAll` **在**、且**在 `fillPacked` 之前**。
只量"填出来了"是**看不见**这两件事的（不撤的话 `occ` 闸会让人误以为"产品在正常工作"）。

**顺带把第十一批 ③ 的旧口径对齐**（`_gm_q_fill.py --tag B12b` ⇒ **`FILL_OK`**）：
F3 `44 == 44` 且 `penN == 0`；F4/F5 的"计数差"正好**反向证明"先撤后填"在运行**。

---

### 25.5 ① 的语义变更**打红了四支尺子的夹具**（不是产品错，是量尺失真）

① 把"收笔就按**隐式闭合**填"改成"**闭合才填**"之后，凡是"画一笔就指望它填出东西"的夹具**全部失准**：

| 脚本 | 症状 | 根因 |
|---|---|---|
| `_gm_q_fill.py`（F3/F4/F5） | 报 `新增 0 == 重算 44` | 那笔 16 点采样最后落在 **337.5°**、没回到 0° ⇒ 缺口 **54.63px** |
| `_gm_q_filljit.py` | 同上（填不出块 ⇒ 没得量） | 同上 |
| `_tmp_b12_filljit.py` | 同上 | 同上 |
| **`_gm_q_camtower.py`（C4）** | **`_fragile` 一块都没多 ⇒ `C4 SKIP` ⇒ 汇总判 `CAMT_BAD`** | 同上（**这一支是复跑全量时才暴露的**） |

**缺口是算得出来的、不是猜的**：16 点均匀采样最后一点在 `2π(N−1)/N` ⇒ 缺口弦长
`2R·sin(π/N)`（R=140、N=16 ⇒ **54.63px**）—— 那是**一段没画完的圆弧**，不是"一个圆"。
★用 `_tmp_b12a_chain.py` **直接读链首尾距**证实：`close=False ⇒ headTail=54.63、fillN=0`；
`close=True ⇒ fillN=44`。

**修法（四处，同一行改动）**：在 `pointerup` **之前**补一句「收笔回到起点」——
`ev('pointermove',cx+R,cy,document)`（`cx+R,cy` 就是 `pointerdown` 的落点，两者**精确重合**）。
★**判据侧一个字不用改**：末尾多一个与起点重复的点，奇偶规则的形状**一模一样**。
★修完 `_gm_q_camtower.py` ⇒ **`CAMT_OK`**（C4：`_fragile` **10 → 54（+44）**、
`camTowerTarget` **970 → 970（Δ=0.00）**、`anchor 1670 → 1670`）。

★★**这条的普适教训**：**"产品语义变了"要 `grep` 出所有夹具**（不靠印象）——
`grep -l "PointerEvent" _gm_*.py _tmp_*.py` 一共 **10 个文件**含合成笔画，
其中 4 个要补收笔、`_gm_q_build.py` 只派 `pointerup`（不画笔画）、其余是一次性诊断。
★**别只跑"改动直接相关的尺子"**：`_gm_q_camtower.py` 与"多笔拼接"看着毫无关系
（它量的是机位），但它**靠画一笔来制造 `_fragile` 增量** ⇒ 被同一条语义变更打红。
**全量回归的价值就在这儿。**

---

### 25.6 顺手订正一处**已作废的注释**（产品级，无行为变更）

① 落地后，`18179` 那段「第十批 ⑦」的注释里有两句**变成假话**了：

- `①「还是能作画」= 笔画本体（开链线）**一个字都不改**，照旧生成` —— 第十一批 ③ 早已改成
  **不再生成物理体**（用户原话「画迹应该消失」）；
- 区域口径写着 **「隐式闭合（首尾自动相连）」** —— ① 之后**恰恰相反**：**没有隐式闭合这回事**，
  没画回起点就是没围住。

★这两句就写在自称「**区域口径（唯一真源，就写在这里）**」的那一段里 ⇒ **必须改**，
否则下一个读它的人会照着**已经作废的口径**去实现。
改完 `_gm_syntax.py` ⇒ **`ALL_OK: True`**（block1 `976650 → 977228`，**+578 B 全在注释里**）。
★并且用 `_tmp_b12_restore_e7db.py`（逆替换）**逐字节复原出改前那一代 `e7db2837`** 存档
⇒ 这条"只动注释"的断言是**可复算的**，不是我说了算。

---

### 25.7 回归（17 支，**共跑 7 轮**；产品 **`d12cd58c`** 全程未变）

| 轮次 | 输出文件 | 结果 | 说明 |
|---|---|---|---|
| reg1 | — | — | ① 落地前 |
| reg2 | `_tmp_b12_reg2.txt` | 16/17 | `_gm_q_camtower` 红 ⇒ **夹具失真**（见 25.5） |
| reg3 | `_tmp_b12_reg3.txt` | **17/17** | 补"收笔回到起点"之后 |
| reg4 | `_tmp_b12_reg4.txt` | 16/17 | `_gm_q_dragcam` 偶发点空 ⇒ **探针 flake**（见 25.8 ④） |
| reg5 | `_tmp_b12_reg5.txt` | **17/17** | ——（但 camtower 的 **C5 是 SKIP**） |
| reg6 | `_tmp_b12_reg6.txt` | **17/17** | 修好 C5（见 25.10.1）⇒ **C5 由 SKIP 变 OK** |
| **reg7** | **`_tmp_b12_reg7.txt`** | **17/17（最终）** | 又修好 `okNoLetter`（见 25.10.2）⇒ ★**零 SKIP、零 FAIL**（历次唯一） |

**最终一轮（reg7，`--tag B12r7`）逐支**：
`_gm_syntax.py` ⇒ **`ALL_OK: True`**（3 blocks，block1 `@145293 len=977228`）
｜`_gm_probe.py` ⇒ **`GM_ALL_OK: True`**（`okNoLetter` 终于是**真判定 `True`**）
｜`_gm_q_build` **`BUILD_OK`**（B3~B7 五项）｜`_gm_q_shotpos` **`POS_OK`**（残差 x −0.16 / y +0.00）
｜`_gm_q_panel` **`PANEL_OK`**（P1~P6）｜`_gm_q_dragcam` 跟手偏差漂移 **0.0px**（同期 `CAM.x` 变化 **1215.5px**）
｜`_gm_q_restreuse` **`REUSE_OK`**（六项全绿，`shots` 队列最大出现 1 次）
｜`_gm_q_split` **`SPLIT`**（三颗速率 1603.99/1609.81/1615.93）
｜`_gm_q_particles` **`OK`**｜`_gm_q_smash` 第二列存活 **5/5**、前移均值 **+33.4**、`shockN=4`
｜`_gm_q_towerjit` **`NO_TWR_JITTER`**（安定块 **9** 块，最大 Δy 极差 **0.000px**）
｜`_gm_q_bodyframe` 体路径 `loaded=True pull=4`、终态差 **−0.5px**
｜`_gm_q_ammo` **`AMMO_OK`**｜`_gm_q_fill` **`FILL_OK`**（F1~F5）
｜`_gm_q_camtower` **`CAMT_OK`**（**C1~C5 全 OK**，C5 塔心 Δ **120.0**、`camTowerTarget` Δ **0.00**、`CAM.x` Δ **0.00**）
｜`_gm_q_filljoin` **`FILLJOIN_OK`**（0 ／ 29==29 ／ 29）｜`_gm_q_filljit` **`FILLJIT_OK`**（21.1px / 83px/s）

★**11 支探针全部 `errors = 无`**；`grep -c SKIP _tmp_b12_reg7.txt` ⇒ **0**。

**校准臂**（全部实跑，必须红）：`CALL` **`FILL_FAIL`**｜`CALT` **`CAMT_BAD`**（C2/C3/C4/C5 全 FAIL；
C5 现在红在**对的原因**上：`camTowerTarget` Δ **596.40**、`CAM.x` Δ **574.40**）
｜`CALR` **`AMMO_BAD`**｜`CALJOIN` **`FILLJOIN_FAIL`**｜`CALJ` **`FILLJIT_BAD`**｜`CALF` **`FILLJIT_FAIL`**（连跑 6/6 红）

---

### 25.8 记账（**不在**本轮两条范围内，本轮没动）

1. **同一小块地连画三笔以上会把方块挤爆并甩出地面**（第十一批 ② 已记账，本轮未变）：
   132 块挤进 `r=140` 的圈、峰值 **2907px/s**、**97 块**越出地面右缘。性质 = **过度堆叠的物理**
   （覆盖率 > 100%），**不是出生重叠**；要清零得上密度闸或 CCD（会连带改掉"最密填充"这条用户明确要求的口径）。
2. **`stepStackFrict` 的 `_pvvx` 一帧滞后**（见 25.2 末尾的残留风险）。
3. **含合成笔画的一次性脚本**（`_tmp_b10c7_smash.py` / `_tmp_b11_diag.py` / `_tmp_b11_tower.py`）
   **现在是"按旧单笔语义量"的** —— 它们是一次性诊断，读数只对应各自那一代，
   **要再跑必须先补"收笔回到起点"**。留档不动。
4. ★**`_gm_q_dragcam.py` 的"第二次抓取"曾偶发点空**（**探针 flake，与产品无关**）：
   同一份 `d12cd58c` 上 **reg3 绿、reg4 红**（红的那次抛 `AssertionError: 没抓住字符`，
   打印出来的抓取点是 `(585,408)`）。**审量尺** ⇒ 这是**坐标时效**：松手之后那个字符还在
   **自由落体**，"读一次落点 → 再点下去"之间它已经又掉了一截。
   **修夹具（产品零改动）**：① 先**等它停住**（DOM 中心 120ms 内位移 ≤1px）；
   ② 点空就**重读落点重试**（最多 4 次）。修完点稳定落在 `(525,423)` / `(519,424)`、连跑 3/3 绿。
   ★**没有用"点空了就跳过这条判据"来消 flake** —— 那会把真红（字符压根抓不住）一起吞掉。

---

### 25.9 本轮四条教训（已进 `OPS.md` §G ⑫⑬⑭⑮）

**⑫ ★★配对/相邻判据不能写死"另一类实体"的几何常量**（第十二批 ②）：
见 25.1。★两个可复用的点：**旧判据只有上限没有下限**（并排被当成上下）；**判尺寸要用名义 `hw/hh`、
不要用 `mb.bounds`**（旋转后 AABB 会飘）。
★**"改安静了"不等于"改对了"**：尺子必须**成对**（不晃 ＋ 那个函数存在的唯一理由还在）。

**⑬ ★★"事后复原"不可依赖 —— 改产品前先 `cp`**（第十二批 流程）：见开头那段。
★这次运气好（纯文本替换、可逆），**下次未必**。

**⑭ ★★"产品语义变了"要 `grep` 出全部同类夹具，且 `SKIP` 比 `FAIL` 更危险**（第十二批 ① 的连锁）：
见 25.5。★`SKIP` 自带"空操作不算数"的免责说辞，**不点开明细就会当成"这条判据本来就不适用"**。
★★**这一条在收尾时被验到"更狠的一层"**：`SKIP` 还有一种更隐蔽的形态 = **条件项的前提长期不成立**
⇒ 判据**慢性死亡**、而报告照旧安静地打"通过"。两个活样本（C5 / `okNoLetter`）见 **25.10**。

**⑮ ★★别用"两个都含噪声的小量相除"当门径**（第十二批 尺子修正）：见 25.2 那一大段。
★配套一条：**"把门径换成另一种量"必须拿校准臂复验判红能力**（连跑 ≥2 次），
否则换了也是白换 —— 这一条把"改判据"和"放宽阈值"区分开。

**⑯ ★★条件项的"这次没触发 ⇒ SKIP"是判据的慢性死亡 —— 触发条件要自己造，不能寄托在"顺带"上**
（第十二批收尾；⑭ 的同源加重版）：见 **25.10**。★一句话版：
**一条永远不触发的判据 = 没有判据，而它在报告里的样子和"通过"一模一样。**

---

### 25.10 ★收尾：救回**两条已经死掉**的判据（只动探针，产品 `d12cd58c` 一个字节没改）

收尾复跑时**顺手点开明细**才发现的（★这正是 ⑭/⑯ 的价值 —— 汇总行里它们和"OK"一样安静）：

#### 25.10.1 `_gm_q_camtower.py` 的 **C5**（"塔被推动、机位仍不动"）

- **它才是用户那句话的正题**（原话：进建筑模式后机位跑到别处去了），却写成**条件项**：
  「若这一笔**顺带**把塔砸走 ≥30px 才判，没砸到就 SKIP」。
- **实测四次全量回归全是 SKIP**：那一笔只把塔心推了 **0.0 / 1.6 / 2.6 / 3.3px**。
  ⇒ 门槛 30px 永远够不到，**判据等于没有**，而报告照旧 `VERDICT: CAMT_OK`。
- **修法：自己造触发条件。** 把塔**整体瞬移** `--c5dx`（默认 120px）——
  两参 `Matter.Body.setPosition` 是**纯瞬移**（Matter 把 `positionPrev` 同步平移同样的量 ⇒ 不产生速度）。
  ★**这不违反"夹具不能替产品赋值"**：位移是**物理事件**（等价于"塔被砸走了"），
  产品要算的 `camTowerTarget()` / `CAM.x` 一个字节都没被夹具写过；
  "活体平均 vs 出生锚点"那条分叉照样要被走一遍。
- **两个中途踩到的坑**（都靠校准臂暴露）：
  1. **取体口径不能挂在产品版本上**：第一版按 `_tower` 标记取体 ⇒ 旧版本 **挂上 0 个**
     （该标记是第十一批才有的）⇒ C5 红的理由是"夹具挂不上"，**把真因盖掉了**。
     ⇒ 改成「**画第一笔之前**就在场上的 `_fragile` 体」= 塔（两个版本通用，实测 10 块）。
  2. **位移要用"自己那一组"量，不要用产品口径的中心**：旧版本 `towerCenterX()` 是
     "全部 `_fragile` 平均"（含画笔填充块）⇒ 120px 被**稀释**成 22px，
     会让"加载没施加上"和"产品跟着跑了"混成一团。
     ⇒ **分工**：加载真假由**夹具自己证**（该组中心 Δ=120.0），产品对不对由**产品出口证**。
- **修完（实跑）**：正臂 **3/3 `C5 OK`**（塔心 Δ **120.0**、`camTowerTarget` Δ **0.00**、
  `CAM.x` Δ **0.00**、`anchor` Δ **0.00**）；校准臂 `CALT` 的 C5 **红在了对的原因上**
  （`camTowerTarget` Δ **596.40**、`CAM.x` Δ **574.40**）。
- ★**配套口径**：C5 不再有条件豁免 —— 一旦"没触发"就记 **FAIL**（"判据空转"），
  把"夹具死掉"摆到明面上，而不是让它藏在 SKIP 里。

#### 25.10.2 `_gm_probe.py` 的 **`okNoLetter`**（"点导航按钮会不会顺手在画布上落个字符"）

- 它同样写成条件项：「**点击前**场上没有在飞的弹丸才判，否则 SKIP」。
- **实测连跑 3/3 全 SKIP** —— 探针**自己**前面射击那几节留下的弹丸还在 `shots` 队列里
  ⇒ 前提**系统性**不成立 ⇒ 这条判据同样等于没有。
- **修法：把"等"补进前提检查** —— 点击前最多等 8s（每 200ms 看一眼）直到 `shots` 清空，
  等不到才诚实退出（并**打印为什么**）。
  ★**这不是放宽**：点击后那个 150ms 的比对窗口**一个字没动**，只是"等到能判再判"。
  ★与 25.8 ④（`_gm_q_dragcam` 的 flake）是**同一个手法**：**先等瞬态过去**，而不是"点空就跳过"。
- **修完（实跑）**：`okNoLetter` **3/3 变 `True`**（真判定，不再是 SKIP）。
  ★注意这条判据原先**从未产出过 `True`/`False`** ⇒ 它测的那件事（"点导航按钮会不会顺手在画布上落个字符"）
  在本轮之前**一次都没有被真正验证过**。

#### 25.10.3 ★顺手做的一次全量"SKIP 分支"清点（方法可复用）

发现上面两条之后，把**整个套件**的 `SKIP` 出口扫了一遍，逐条对照最近一轮输出里它的**实际取值**：

```bash
grep -n "SKIP" _gm_*.py          # 列出全部 SKIP 分支
# 再对每一条，回到最近一轮 *_reg*.txt 里看它到底出没出现过
```

| 探针 | SKIP 分支 | 最近几轮实际取值 | 判定 |
|---|---|---|---|
| `_gm_q_camtower.py` | C4 找不到画笔 / 点不亮 / 落点太近 / `_fragile` 没长 | **OK** | 非慢性 |
| `_gm_q_build.py` | B7 到建筑后左箭头没出现 / play 态右箭头不可用 | **OK** | 非慢性 |
| `_gm_q_fill.py` | F4 找不到合适半径或格位被占 / F5 面板没展开 | **OK** | 非慢性 |
| `_gm_q_ammo.py` | A5 没拿到右箭头 / 不可点 / 没到 towerhold / A6 找不到落点 | **OK** | 非慢性 |
| **`_gm_q_camtower.py`** | **C5「塔没被砸走」（条件项）** | **SKIP ×4 轮** | ★**慢性，已修** |
| **`_gm_probe.py`** | **`okNoLetter`「点击前有在飞弹丸」（条件项）** | **SKIP ×3/3** | ★**慢性，已修** |

★**规律很干净**：慢性死亡的两条**都是"条件项"**（有一个"前提不成立就免责"的出口），
而"操作失败型" SKIP（按钮找不到之类）反而会立刻暴露 —— 因为它们一旦发生，
**同一条探针的其它判据也跟着红**，藏不住。
⇒ 结论：**回归清单里要专门盯"条件项"**，它们是最安静的那一类。

---

## 二十六、★★第十三批：画笔常驻 · 松手即闭合 · 垃圾桶拖动偏移 · 填充片自激炸开（2026-10-07）

**用户原话**（附录屏 `rec_2026-10-07-11-30-01.json`）：

> 「还有那个画笔模式，点击了后就是一直处于这个模式而不退出，只有切换或者再次点击才退出
> 　并且每次哪怕没有闭合，只要松手了，不闭合的话，就自动连接收尾两点进行闭合来完成
> 　还有那个右下角垃圾桶的图标，怎么拖动的时候偏移很大，我鼠标在这里，它却偏移到右下角去了
> 　画这个小方块时还是容易倾倒，是不是碰撞箱和什么的判定问题导致的？」

**两条澄清（用户拍板，是①②的最终口径）**：① **「点一下就一直画」**；② **「不管缝多大都自动闭合」**。

**产品指纹链**：
`d12cd58c`（第十二批末态）
→ `05966b38070a58fc2730a158cb4e3ca3`（`_backups/index_20261007_pre-batch13b_05966b38.html`，① ② ④ 改前存档）
→ **`3f6bc721c6fbfdecf0591adcf68ae3b0`**（1614952 B，**本批终态**，`_gm_syntax.py` ⇒ `ALL_OK: True`）。
③ 的改动落在 `d12cd58c` → `05966b38` 之间（会话前段完成，见 26.1）。

---

### 26.1 ③ 垃圾桶拖动「偏移很大，鼠标在这里它却跑到右下角」

- **真因（坐标口径错位）**：`pointer.x` 这个 getter 被劫持成**世界坐标**（读 = `_pxRaw + CAM.x`），
  而 `trash.style.left/top` 要的是**屏幕系**。
- **实测**：偏差**逐位等于 `CAM.x`**（play 位 530、建筑位 970），**y 轴恒 0**
  ⇒ 完全解释用户看到的"往右下角跑"（建筑机位下 `CAM.x=970`，横向偏出一整屏）。
- **修法**：改用 `pointer.sx`（产品本来就留好的屏幕出口），带 `typeof` 三元兜底。
- **尺子 `_gm_q_trashdrag.py`**（新写）：`K1 拖动跟手`（逐点比对光标与垃圾桶中心，容差 2.5px）、
  `K2 松手回位`。★前提检查：两个状态的 `|CAM.x|` 至少一个 ≥50，否则判"判据空转"。
- **两臂实跑**：正臂 **`TRASH_OK`**（最大偏差 **[0.0, 0.0]**）｜校准臂 **`TRASH_FAIL`**
  （偏差 **[530, 970]** —— 红在读数的绝对值就等于 `CAM.x` 上，**病因即判据**）。

### 26.2 ① 画笔「点一下就一直在画」

- **旧口径**（`toolTap`，`17799` 附近）：单击 `TOOL.cont=false`（只画一次）；
  距上次点击 ≤ `TOOL_DBL_MS=330` 才算双击 ⇒ 升级 `cont=true`；再点（隔开）= 取消。
  ⇒ 「画完自动退出」的元凶还在 `finishStroke` 末尾的 `if(made>0&&!TOOL.cont)setToolMode(null);`。
- **新口径**：`var sticky=(mode==='brush');` ⇒ 画笔**单击即 `TOOL.cont=true`**；
  出口只剩两个 —— **再点一下画笔按钮** / **换工具**。形状 / 器件**照旧走双击**逻辑（`sticky` 为假时不进那个分支）。
- ★**没加任何说明性文案**（用户两次点名）：只让按钮角标的 `.act` / `.cont` 状态说话。

### 26.3 ② 松手即闭合（**推翻了第十二批 ① 自己的闭合闸**）

- **旧口径**：`penClosed(chain)`（`18193`）= `chain.length>2 && penDist(chain[0],chain[last])<=PEN_JOIN_TOL(40)`，
  `finishStroke` 里 `if(penClosed(chain))made=fillPacked(chain);` ⇒ 缝 >40px 就**一块都不填**。
- **新口径**：**删掉整个闭合闸**（`penClosed` 函数已删），`var made=fillPacked(chain);` **恒填**。
  依据是产品自己的 `ptInPoly`（`18260`）**本身就是隐式闭合**的（把 `poly[n-1]→poly[0]` 当一条边）
  ⇒ 两边的区域语义这才真正一致。
- ★★**连带必须一起改的第二处**：旧 `finishStroke` 在 `made>0` 分支里写 `TOOL.chain=null`
  ⇒ 不改的话**第二笔永远接不上第一笔**，「无论画多少笔都拼成一条」当场作废（`J2` 会必红）。
  新方案：新增 `TOOL.chainFill`（布尔），填过 ⇒ **参考线收起**（`drawToolPreview` 里 `!TOOL.chainFill` 才画），
  **链本身保留**到换工具 / 再点按钮 / 接不上重开。
- **`penJoin` 返回值改造**：从"数组"改成 `{c, joined}`。`joined=false` 覆盖两种情形（首条链 / 接不上重开），
  语义相同 —— `finishStroke` 靠它判断"是不是刚开的新链"，好把 `TOOL.chainFill` 重置。

### 26.4 ④ 画一小片方块「容易倾倒」——真因**不是碰撞箱**

- **★真因**：`stepStackFrict(dt)` 里的**静摩擦门槛** `if(Math.abs(rel)<4)continue;`（**4px/s**）
  **比静止密铺里 Matter 接触求解器留下的速度噪声还小**；而该函数**只改上方的块**（把下方的当速度源）
  ⇒ 每一帧都把噪声当"滑动"传递、几十对同时注入动量又无对应耗散 ⇒ **大片自激摊开、整片翻倒**。
  ★4px/s 换算成 SI 只有 **0.0154 m/s**（`PX_PER_M=260`）—— 门槛低到没有物理意义。
- **变量分离（`_tmp_b13_diag3/4.py`）**：把该函数**整段短路**（`_mut_b13_nostackfrict2.html`，与产品**仅此一处**不同）
  ⇒ 跨 320→532、倾斜 6/80、入睡 80/80、尾段 0.4px ⇒ **病因钉死在这个函数**。
  ★**不是"落下"**（同尺寸贴地画一样摊开）、**不是"塔"**（挪到塔左边空地一样摊开）；
  **与"块大（34px）+ 片大（块多 80）"强相关**（同尺寸只有 16 块时纹丝不动）
  ⇒ 用户猜的"碰撞箱判定"**不是**病因（第十二批 ② 已经修过配对判据那一层）。
- **四种改法实跑**（`_tmp_b13_diag5.py`，同几何 375×400@psize40 80 块，3.8s）：

  | 臂 | 跨增长 | 尾段 1.2s 位移 | 结论 |
  |---|---|---|---|
  | P 产品（下界） | 2.21× | 43.0px | 坏 |
  | NOSTACK 整段短路（上界） | 1.66× | 1.1px | 好 |
  | SYM 反作用（下层同受力） | 3.65× | 404.6px | **更炸**（还左漂 400px） |
  | **DEADBAND 门槛 4→40** | **1.65×** | **13.5px** | **好** |
  | LIVEV 改用当帧速度（去 `_pvvx` 一帧滞后） | 7.11× | 227.5px | **最炸** |

  ⇒ 只有「**抬高静摩擦门槛**」管用；"动量不守恒"和"一帧滞后"**都不是病根**
  （两者的修法都比原病更糟 —— 病根是「**低于噪声的驱动照传不误**」）。
- **门槛标定（`_tmp_b13_diag6.py`，随后 **复量两轮**，共三次）**：

  | 门槛 | 跨增长（三次） | 尾段位移（三次） |
  |---|---|---|
  | 12 | 8.08× / 5.34× / **1.69×** | 1294.6 / 1069.9 / 3.3 px |
  | 20 | 1.67 / 1.67 / 1.67 | 3.5 / 188.9 / 4.5 px |
  | **30** | **1.67 / 1.64 / 1.66** | 35.3 / 0.0 / 97.8 px |
  | 40 | 1.64 / 1.64 / 1.64 | 0.1 / 32.4 / 0.6 px |

  ⇒ ★两条硬结论：**① 门槛 12 落在不稳区**（三次里两次炸）⇒ 噪声底 ≈ **15~20px/s**；
  **② 尾段位移本体噪声 0~190px** ⇒ **不能当主判据**（这正是 `_gm_q_fillbig.py` 把它降级成 `P5c` 信息项的理由）。
  **取 `STACK_SLIP_MIN=30`**（对 20 留 ≈1.5× 余量）。
- **取值依据（用产品自己的量程标定，不是我拍的）**：带速滑条 `convspeed` 量程 `min:-1040 max:1040 step:10`（px/s），
  **默认 `CONV_DEF=Math.round(0.5*PX_PER_M)=130px/s`** ⇒ 30px/s 相对产品量程是**可忽略的摩擦偏移**。
- **★代价验证（门槛没把「下带上」一起吃掉）**：`_gm_q_filljit.py` 的 P3 正臂实测 **22.4px / 83px/s**，
  与第十二批基线 18.1~22.4 / 82~83 **同档** ⇒ **两类事正交**。

### 26.5 三支（新/改）尺子的三臂读数 —— **九臂全部按预期**

**①② 尺子 `_gm_q_filljoin.py`（改写：J0/J1/J1b/J2/J3/J4）**

| 臂 | J0 单击常驻 | J1 不闭合也填 | J1b 画完不退出 | J2 拼链且**没清链** | J3 先撤后填 | J4 再点退出 | 判 |
|---|---|---|---|---|---|---|---|
| CALJOIN（pre-batch12） | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | **FILLJOIN_FAIL** ✓ |
| CALJ13（pre-batch13b） | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | **FILLJOIN_FAIL** ✓ |
| **B13JOIN（产品）** | ✓ | 13 == 独立重算 13 | ✓ | ✓ 链长 **32** | ✓ | ✓ | **FILLJOIN_OK** ✓ |

★CALJOIN 的 `J1` 是**绿的** —— 这本身是证据：**"闭合闸"是第十二批 ① 自己加进去的**
（pre-batch12 本来就不闭合也填），所以 `J1` 精确咬的是 CALJ13 那一档。
★`J2` 的"链长 32"是**链没被清掉**的直接证据（旧口径这里是 0）。

**④ 尺子 `_gm_q_fillbig.py`（新写）**

| 臂 | 跨增长（闸 ≤2.00） | 倾斜占比（闸 ≤25%） | 判 |
|---|---|---|---|
| CALBIG（门槛仍 4px/s） | **2.12×** ✗ | **64/80 = 80%** ✗ | **FILLBIG_BAD** ✓ |
| NOSF（整段短路 = 上界参考） | 1.66× ✓ | 7/80 = 9% ✓ | **FILLBIG_OK** ✓ |
| **B13BIG（产品，门槛 30）** | **1.62×** ✓ | **4/80 = 5%** ✓ | **FILLBIG_OK** ✓ |

★**`NOSF` 必须绿** —— 它若红说明尺子"永远报红"，此时**不许动产品、先审尺子**。
★阈值定法：`TH_SPAN_GROW=2.00`（好 1.67 留 20% 余量、坏 2.21 只剩 10% ⇒ **这条冗余门径余量偏薄**）；
`TH_TILT_FRAC=0.25`（好 ≤11%、坏 ≥79% ⇒ 两侧差 7 倍以上）⇒ **P5b（倾斜占比）才是主判据**。
★`P5z` 是**夹具自检**：出生 3 帧 `|a|max ≤0.05` 且跨 ≥0.8×格数×步长，不满足判 **INCONCLUSIVE**（不是产品错）。

**④ 门槛正交性尺子 `_gm_q_filljit.py`（原有，跑三臂复核）**

| 臂 | P2 落定不晃 | P3 下带上仍在 | 判 |
|---|---|---|---|
| CALJ（pre-batch12） | ✗ 22.5px/帧、睡眠 37.9% | ✓ 19.0px / 144px/s | **FILLJIT_BAD** ✓ |
| CALF2（整段短路） | ✓ | ✗ 14.5px / 57px/s | **FILLJIT_FAIL** ✓ |
| **B13J（产品）** | ✓ 0.000px/帧、睡眠 100% | ✓ **22.4px / 83px/s** | **FILLJIT_OK** ✓ |

### 26.6 回归（**19 支**，`--tag B13r2`，输出 `_tmp_b13_reg2.txt`；产品 `3f6bc721` 全程未变）

逐支：`_gm_syntax.py` **`ALL_OK: True`**（3 blocks，block1 `@145293 len=984149`）
｜`_gm_probe.py` **`GM_ALL_OK: True`**（`okNoLetter` 仍是**真判定 `True`**）
｜`_gm_q_build` **`BUILD_OK`**（B1~B7）｜`_gm_q_shotpos` **`POS_OK`**（残差 x −0.16 / y +0.00）
｜`_gm_q_panel` **`PANEL_OK`**（P1~P6）｜`_gm_q_dragcam` 跟手偏差漂移 **0.0px**（同期 `CAM.x` 变化 **1211.0px**）
｜`_gm_q_restreuse` **`REUSE_OK`**（六项）｜`_gm_q_split` **`SPLIT`**（速率 1607.03/1612.80/1618.88）
｜`_gm_q_particles` **`OK`**（静置窗口注入增量 1 <30）｜`_gm_q_smash` 第二列存活 **5/5**、前移均值 **+36.2**、`shockN=4`
｜`_gm_q_towerjit` **`NO_TWR_JITTER`**（安定块 **9** 块，最大 Δy 极差 **0.000px**）
｜`_gm_q_bodyframe` 体路径 `loaded=True pull=4`、终态差 **−0.5px**
｜`_gm_q_ammo` **`AMMO_OK`**｜`_gm_q_fill` **`FILL_OK`**（F1~F5）
｜`_gm_q_camtower` **`CAMT_OK`**（**C1~C5 全 OK**）｜`_gm_q_filljoin` **`FILLJOIN_OK`**（新 J0~J4 全绿）
｜`_gm_q_filljit` **`FILLJIT_OK`**（19.1px / 143px/s）
｜`_gm_q_trashdrag` **`TRASH_OK`**｜`_gm_q_fillbig` **`FILLBIG_OK`**（1.66× / **11/80 = 14%**）。

★机器核验：`SKIP` **0**、`FAIL` **0**、`VERDICT` 含 `BAD/FAIL` **0**、非零退出码 **0**、`errors = 无` **14/14**。
★本批新增两支守卫（`_gm_q_trashdrag` / `_gm_q_fillbig`）⇒ 套件从 **17 支 → 19 支**。

### 26.7 记账（**不在**本轮四条范围内，本轮没动）

1. **`psize=32 / 180×180（25 块）` 档有 10 块"凭空消失"**（`_tmp_b13_diag4.py` 的 P32 臂：
   出生 25 块，2.6s 后只剩 **15 块**，`tilt=0`、全入睡、跨 128 不变）。
   与用户在录屏里看到的"块掉到 y≈6000"**可能是同一条残留通道** ⇒ **需要单独量一次再决定要不要动**。
2. **门槛 30 是"噪声底之上的静区"**，不是"静摩擦物理量"：真正的静摩擦应当由
   `TUNE.bFrict`（`cap`）与 Matter 的 `body.friction` 两通道决定；本刀只是**把低于噪声底的驱动掐掉**。
   若后续要"重块更难被推走"，应当调 `bFrict`，**不要再动这个门槛**（门槛与尺寸/质量无关）。
3. `_tmp_b13_diag1~6.py` 与 `_tmp_b13_*.txt` 均为**一次性产物**（不入册、不删）。

---

## 二十七、★★第十四批（4 个子目标）：画笔「画一次出一批」· 堆叠摇摆包络 · 删「高中/大学模式」· 可发射的 mc²（2026-10-07）

**用户四条原话**

> ① 「为什么我那个画笔，画下一次会自动把上一次画的给清除？」
> ② 「当很多个小正方体堆叠时，有一个竖列堆叠后，有一列开始摇摆摆动要倒，这种摇摆应该是要被逐渐
>      削弱才对啊，由于各种能量的损失导致，而不是越摇越大，最后倒塌」
> ③ 「删掉设置里面的模式切换的高中和大学模式，就保留现在的这种模式」
> ④ 「新增一个这个可发射体，首先更改一下 mc² 的逻辑，拼成以后不再爆炸，而是保持，可以挂上弹弓
>      进行发射，撞击效果和 m 一样，不一样的是，撞击到物体后，自动开始膨胀爆炸，用户也可以手动
>      控制爆炸，发射后用户点击屏幕这个组合体立即爆炸，且跳过膨胀过程，直接爆炸」「默认弹弓左边
>      也有一个 mc²」

**★四条澄清回答（口径全靠它们定死，别用"我理解"顶替）**

| 条 | 我问的 | 用户答 |
|---|---|---|
| ① | 多笔要拼成一个区域吗？ | 「就是画一笔出一笔的方块啊，什么多笔拼成，**画一次就出一次方块**，然后再画下一次」 |
| ③ | 只删 UI 还是连代码？ | 「**连高中模式代码一起删干净**」 |
| ④ 手动引爆 | 点哪儿算？ | 「**点屏幕任意位置就炸**」 |
| ④ 撞击引爆 | 拼出来的 mc² 撞了也炸吗？ | 「**只有发射出去的才炸**」 |

⇒ ① 是**撤销**第十二批 ① 的"跨笔拼链"；③ 是**删掉一整个维度**（不是隐藏 UI）；④ 是**新增一条
"发射态才引爆"的判据**。

### 27.1 ① 画笔：每一笔各填自己那一笔（**推翻**第十二批 ①）

`finishStroke` 收笔后只剩三件事：

```js
var made=fillPacked(keep);          // 只填**这一笔**
if(made>0)ringGo(<质心>);           // 质心处一个涟漪（反馈）
if(made>0&&!TOOL.cont)setToolMode(null);
```

· **旧批原地留着** —— 既不撤掉、也不重填（用户那句"画下一次把上一次的清了"的正面反义）。
· 防重叠不再靠"先撤后填"，改由 `fillPacked` 内部的 `occ` 闸（格心已被占 ⇒ 这一格不填）。

**整批删掉的旧实现**（grep 确认全文件只剩注释）：`PEN_JOIN_TOL=40`｜`penDist()`｜`penJoin()`｜
`fillClearAll()`｜`TOOL.chain`｜`TOOL.chainFill`。

**① 尺子 `_gm_q_filljoin.py`（重写：J0/J1/J1b/J2/J3/J4）**

| 臂 | J0 单击常驻 | J1 不闭合也填 | J1b 画完不退出 | J2 不拼链 | J2 旧批留着 | J3 也不撤旧的 | J4 再点退出 | 判 |
|---|---|---|---|---|---|---|---|---|
| CAL12（pre-batch12） | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | **FILLJOIN_FAIL** ✓ |
| CAL13（pre-batch13b） | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | **FILLJOIN_FAIL** ✓ |
| CAL14（pre-batch14） | ✓ | ✓ | ✓ | **✗ 会拼链** | ✗ | ✗ | ✓ | **FILLJOIN_FAIL** ✓ |
| **B14JOIN（产品）** | ✓ | 13 == 独立重算 13 | ✓ | **circle 13 == 后半圆自己 13** | **rect 13 == J1 那批 13** | circle 42 == 13+29 | ✓ | **FILLJOIN_OK** ✓ |

★`J2` 的关键信息项：**整圆口径会填 29 个圆块，实测只填 13** ⇒ 两笔没被拼成一条链；
而 `rect` 仍是 13 ⇒ 旧批没被撤。**这两条合起来才是"每一笔各填自己那一笔"的完整判据。**
（三支校准臂的档位划分见 §27.5 表：CAL14 恰好只红在 J2/J3 —— 那正是第十二批 ① 自己加进去的行为。）

### 27.2 ② 堆叠摇摆：**"越摇越大"未复现**，复现的是「细高竖列会倒」

**用户要的是"摇摆被逐渐削弱"；实测包络斜率本来就是负的。**

`_tmp_b14_diag2.py` 扫七档堆叠（列数 × 层数），**每一档的摆动包络斜率都是负值（−0.30 ~ −0.37）**
⇒ 能量在损失、摇摆在衰减，**"越摇越大最后倒塌"这条现象在本产品里复现不出来**。

真正能复现的是另一件事：**细高竖列会倒**。

| 夹具 | flips（0→最大倾角） |
|---|---|
| **1 列 × 20 层** | **0 → 17**（倒） |
| 2 列 × 10 层 | 不倒 |
| 9 列 × 10 层（共 90 块） | **全静止** |

⇒ 结论：这是**静平衡问题**（细高、单列、无侧向支撑 ⇒ 本来就该倒），不是"自激"。
**本轮不改产品**，只记数据；是否要动（例如加"细高列稳定"）**待与用户确认**。

### 27.3 ③ 删掉「高中 / 大学」模式（**本轮主体**）

**改前备份**：`_backups/index_20261007_pre-batch14c_17e44c26.html`（1608632 B）
**改后**：`3a277d8a98a90355daebd566e4406bf0`｜**1597589 B**｜22280 行（**−11043 B**）

**`PHYS_MODE` 的 37 处落点，逐处处理完毕**（1 处定义 + 20 余处行为分支 + 全部 UI/DOM + 十余处注释）：

| 类 | 落点 |
|---|---|
| **定义** | `var PHYS_MODE='uni';`（原 2232-2236，连注释一起换成 ③ 的说明块） |
| **弹簧（10 处）** | `makeSpring` 轴吸附（原 2248-2257）｜`makeSpring` 自动轴锁 `dirLock.auto`（原 2265-2280）｜`_hsC0/_hsC1`（原 2612-2619）｜`_cap`（原 2628-2630）｜`_hsV0/_hsV1` 定义与 2 处使用｜ω 重建门（原 2859）｜**`springRailRelaxed` 整函数**（原 3442-3473）+ 它的 2 个调用点（`springRailFollow` 内放松分支、`springGuideForce` 门）｜`springSyncLocks` 两条 `auto` 分支（原 3733-3748）｜`springForceOn` 的 `px=null`（原 3797-3800）｜`springRotate` 90° 量化（原 3890-3898）｜`SPR_HIGH_ZETA_DIV`+`springRedMass`+`springDamp` 高中分支（原 4578-4611）｜**`springRotTargetHigh` 整函数**（原 5548-5562）+ 旋钮拖拽里的调用点（原 7606-7618） |
| **W 体口径（9 处）** | `paramLabel`（原 9429-9436）｜`wBouncDef`（原 9544）｜`paramV` wfrict（原 9592）｜`applyWFrict` 的 R89 推导（原 13252-13260）｜`wEffMu`（原 13336）｜`wEffE`（原 13346）｜`wAirDef`（原 13351）｜`applyWAir` 高中恒 0 整块（原 13355-13360）｜`WAIR_GLOBAL` 上方注释（1838） |
| **圆（2 处）** | `circleRestitutionFix`（原 13871）｜`circleRollStep` 的高中质点块（原 13982-13987） |
| **UI / DOM** | `#smenu` 的「物理模式」整行 + 外层嵌套包装（HTML 869-897）｜`#qphys`｜`QPOP_TEXT.qphys`（原 18027-18029）｜`bindQBtn('qphys')`（原 17632）｜`syncModeUI` 的 `.sbtn[data-mode]` 高亮段（原 16888-16900）｜**整段物理模式切换 click 处理器**（原 17643-17693） |
| **录屏 / 常量表** | REC 帧 `mode` 字段（原 16971）｜`recPayload` 常量表的 `'PHYS_MODE'` 条目（原 17364） |
| **注释（12 处）** | CSS 372 / 424-426｜HTML 869｜`springAnchoredWorld` 3303（`_noRot` 现恒 false）｜`applyKXCombo` 5543-5544｜传送带 μ=0 8384｜`applyWMul` 13193｜`wEffMu` 下方 R76 段｜`SPR_DAMP` 1687-1691｜`springRailRelaxed` 墓碑块｜`springRotTargetHigh` 墓碑块｜`syncModeUI` 上方 R74-D 段 |

**★★三条"删了但它本来就不生效"的判断（本轮最重要的推理，都验过）**

1. **`springRailRelaxed` 在 uni 下恒返回 `false`** ⇒ 它的两个调用点（`springRailFollow` 的放松分支、
   `springGuideForce` 的门）**从未执行** ⇒ 整函数 + 两个调用点删除后，行为与原"大学"**逐字一致**。
2. **`_noRot` 现恒为 `false`** —— `springAnchorOffset` 四处赋值（2342 / 2356 / 2364 / 2383）全是
   `a._noRot=false` ⇒ `springAnchoredWorld` 3303 行那个 `if(a._noRot && B.kind!=='T')` 分支**已成死码**，
   但**行为等价** ⇒ 只改注释、不动代码（"看起来多余的代码"的纪律）。
3. **`springDamp` 的签名 `(B,h0,h1)` 刻意保留** —— 两个调用点（3382 导线力、4716 轴向力）照旧传
   `h0/h1`，从此**不再被使用**；改签名等于动两个调用点，收益为零风险不为零。

**★`.sbtn` / `.qbtn` / `.qpop` 的 CSS 与 `#quitipbtn` 通道全部保留**（误删会破外）：
`.sbtn` 被**次级菜单**复用（`9952 tg.className='sbtn'`）；`.qbtn/.qpop` 的宿主现在是 `#quitipbtn`。
⇒ 设置面板现在只剩「交互模式」（`.ubtn` ×3 + `#quitipbtn`）与「Bug 记录 / Bug 修复列表」（`.rbtn` ×2）。
`.fmrow` 那个空壳是 **R132-8 的既有遗留**（搬小字进气泡时留下的、`display:none` 零高度），**不是本次产物**，未动。

### 27.4 ③ 尺子 `_gm_q_b14c.py`（新写，M1~M7）

| 判据 | 量什么（**产品级语义**） |
|---|---|
| **M1** | `#smenu` 内 `.sbtn` **== 0**｜全文档 `[data-mode]` **== 0**｜`#qphys == null`｜面板可见文本**不含**「物理模式/高中/大学」 |
| **M2** | `typeof PHYS_MODE === 'undefined'`（20 余处行为分支的总闸，它还在就说明有残支） |
| **M3** | `QPOP_TEXT` 的键 **== `['quitipbtn']`** |
| **M4** | `.ubtn` **== 3**、`.rbtn` **≥ 2**、`#quitipbtn/#recbtn/#bugfixbtn/#sclose` 四个都在（**删行没删过头**） |
| **M5** | 真鼠标点 `.ubtn[data-ui=auto]` ⇒ `localStorage['sandbox_ui_mode']=='auto'` 且该按钮带 `.act`（**DOM 在 ≠ 接着线**） |
| **M6** | 真 hover `#quitipbtn` ⇒ `#qpop` 拿到 `.on`、`innerHTML` 非空、**不出屏** |
| **M7** | **把 `#smenu` 内所有按钮逐个真点，全程 0 个 `pageerror`**（37 处落点只要漏一处活着，点一下面板就 `ReferenceError`） |

**三臂**

| 臂 | 档 | M1 | M2 | M3 | M4 | M5 | M6 | M7 | 判 |
|---|---|---|---|---|---|---|---|---|---|
| **B14C（产品）** | 删净后 | ✓ 0/0/null/[] | ✓ `'undefined'` | ✓ `['quitipbtn']` | ✓ 3/2/4 个 | ✓ `auto`+`.act` | ✓ 129 字 @ 889,391 不出屏 | ✓ 7 个按钮 **0 error** | **B14C_OK** ✓ |
| CAL14C（pre-batch14c 备份） | 删前 | ✗ **2/2/#qphys 在/['物理模式','高中','大学']** | ✗ `'string'` | ✗ `['qphys','quitipbtn']` | ✓ | ✓ | ✓ | ✓ | **B14C_FAIL** ✓ |
| MUTB14C（变异体：只往面板 click 委托塞一句 `PHYS_MODE` 读取） | 漏一处 | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ **13 个 `PHYS_MODE is not defined`** | **B14C_FAIL** ✓ |

★**差异面精准**：备份臂只红在 M1/M2/M3（UI 层），M4~M7 全绿 ⇒ 说明"物理/交互面"没被这刀碰到。
★**变异体必要性**：M7 是唯一能抓"删漏一处活动引用"的判据，**必须造一个真漏的样本**才能证明它有效
（否则 M7 恒绿 = 套话）。★变异体只用**二进制替换**生成（见 §27.6 的坑）。

### 27.5 ③ 等价性对照：**「删净后 == 原『大学』」**

改前备份（默认就是 `'uni'`）与产品跑**同一支探针**，逐行比末态读数：

| 探针 | 正臂 vs 备份臂 | 结论 |
|---|---|---|
| `_gm_q_ammo.py` | **差异 0 行**（17 行逐位一致） | **硬证据**：弹药 / 落地 / 静止 / 世界位-渲染位同步 **一字未变** |
| `_gm_q_restreuse.py` | 3 行（`still` 1.167 vs 1.133 = 计时量；判定 `REUSE_OK` 两臂同） | 一致（差异是**时间敏感量**） |
| `_gm_q_towerjit.py` | 10 行，**全是抖动幅度的数值**（Δx 极差 2.8 vs 7.0、43 vs 66 …），判定两臂都是 `NO_TWR_JITTER` | **混沌系统逐位不可比**（10 块碰撞+睡眠对时间步极敏感）⇒ 不作等价性证据 |

### 27.6 回归（**20 支**，`_tmp_b14_reg1.txt`，产品 `3a277d8a` 全程未变）+ 两个坑

逐支全绿：`_gm_syntax` **`ALL_OK: True`**（3 blocks）｜`_gm_probe` **`GM_ALL_OK: True`**｜`_gm_q_build` **`BUILD_OK`**
｜`_gm_q_shotpos` **`POS_OK`**｜`_gm_q_panel` **`PANEL_OK`**｜`_gm_q_dragcam` 跟手漂移 **0.0px**（同期 `CAM.x` 变 1216.7px）
｜`_gm_q_restreuse` **`REUSE_OK`**｜`_gm_q_split` **`SPLIT`**｜`_gm_q_particles` **`OK`**｜`_gm_q_smash` 第二列存活 **5/5**
｜`_gm_q_towerjit` **`NO_TWR_JITTER`**｜`_gm_q_bodyframe` `loaded=True pull=4` 终态差 **−0.5px**｜`_gm_q_ammo` **`AMMO_OK`**
｜`_gm_q_fill` **`FILL_OK`**｜`_gm_q_camtower` **`CAMT_OK`**｜`_gm_q_filljoin` **`FILLJOIN_OK`**｜`_gm_q_filljit` **`FILLJIT_OK`**
｜`_gm_q_trashdrag` **`TRASH_OK`**｜`_gm_q_fillbig` **`FILLBIG_OK`**｜`_gm_q_b14c` **`B14C_OK`**（tag `B14REG`）。

★机器核验：`FAIL` **0**、`SKIP` **0**、非零退出码 **0**、`errors = 无` **全 0**。
★套件从 **19 支 → 20 支**（新增 `_gm_q_b14c.py`）。

**★★本轮踩到并记下的两个坑**

1. **尺子自身的排序缺陷会量出假红**：M6（hover 气泡）原本排在 M5（点 `.ubtn` 切 UI 模式）**之后** ⇒
   M5 把 `UI_MODE` 点成 `auto`，而无头浏览器被判成触屏 ⇒ `uiTouch()` 为真 ⇒ `bindQBtn` **正确地**
   走 click 分支、hover 分支不再触发 ⇒ M6 红。**那是产品的正确行为**。
   ⇒ **修尺子（把 M6 提到 M5 之前），不是修产品**；并在文档里写死这条顺序约束。
2. **Windows 上 `pathlib.write_text` 会做换行转换**（`\n` → `\r\n`）⇒ 造变异体时文件从 1597589 B
   虚胖到 1619951 B。改文件一律走 `read_bytes()/write_bytes()`（真值：产品是**纯 LF**，CRLF 数 **0**）。

### 27.7 记账（④ 待做；不在本轮已交付范围内）

1. **④「可发射的 mc²」尚未动手**（★本会话已完成，见 **§二十八**）。落点已清（③ 之后的真实行号）：
   自动爆炸门 **6106**｜`blastAt` **10996**｜`explodeBody` **11079**｜`stepExplode` **11088**（`T=0.9`、`B.infl=1+0.7k`）
   ｜`AMMO_SPEC` **20120**（`dx` 全负）｜`spawnAmmo` **20132**｜`shotCandidate` **20299**（**只接受孤立单字形体**）
   ｜`slingScreenX` **20336**｜`tryLaunch` **20378**（体路径是"把字形从体里摘出来"）｜`stepShots` **20614**
   ｜`impact` **20878**｜弹药同步 **21890-21896**｜mc² 的**预设来源** = `WHOLE_PRESETS` **15313**（`mem:['c','c']`，`mass:'m'`）
   与生成口 `spawnWhole(ps,W/2,H/2)` **17956**。
   ★**待用户确认的两个真歧义**：① 发射时 mc² 是**整体一起飞**还是散成字母；② 点屏引爆是**全炸**还是只炸最近那颗。
2. **② 「细高竖列会倒」** —— 数据在册（§27.2），**要不要动待用户拍板**（本轮没动产品）。
3. `_tmp_b14_diag1/2.py`、`_tmp_b14_reg1.txt`、`_tmp_b14_caleq.txt`、`_gm_q_*.txt` 均为**一次性产物**
   （不入册、不删）。变异体 `_backups/_mut_b14c_danglingPHYSMODE.html` 保留（M7 的校准样本）。

---

## 二十八、★★第十四批 ④ 落地 + 四处产品 bug 的「改后复量」（2026-10-07）

> 本节是 §27.7 记账第 1 条的收口：④「可发射的 mc²」从"落点已清"走到**已交付 + 已量 + 已定档**。
> 主体改造在**上一会话**完成；本会话做的是**改后复量**，并由此抓出**三处真实产品 bug**
> （+ 一处顺手修的边界 bug），然后为 ④ 建尺子、跑**六臂**。

### 28.1 用户口径（五条澄清把歧义全部定死，别再猜）

| 项 | 我问的 | 用户答 |
|---|---|---|
| 手动引爆 | 点哪儿算？ | 「**点屏幕任意位置就炸**」 |
| 引爆范围 | 全炸还是只炸最近那颗？ | 「**所有在飞的都炸**」 |
| 撞击引爆 | 拼出来的 mc² 撞了也炸吗？ | 「**只有发射出去的才炸**」 |
| 发射形态 | mc² 是整体飞还是散成字母？ | 「**整体一起飞**」 |
| 入口 | 要不要加回一条"恢复"入口？ | 「**不恢复，靠手拼 + 默认一颗**」 |
| 默认位置 | 默认那颗摆哪？ | 「**紧跟最近的 m**」⇒ 实测取 `dx = −60`（★**第十六批 ⑦ 已改 −386**，理由见 §三十 30.1 ⑦） |

### 28.2 ★★坐标口径定案（本批的**地基**，三条独立证据）

这颗 mc² 走**世界（画布）口径**，不是主程序那套屏幕口径。三条**互相独立**的证据：

| # | 通道 | 推理 |
|---|---|---|
| ① | **爆炸** | `explodeBody(B)`（11100）取 `cx=B.x` → `spawnExplosion()` 画在 **canvas**（屏幕 = 画布 x − `CAM.x`）+ `blastAt()` 与塔块（`kind==='W'`，**世界口径**）比距离 ⇒ 只有 `B.x` 是世界口径，爆炸画面 / 冲击波 / 塔才**同系** |
| ② | **撞击** | `shotVsBox(P,B,rad)` 读 `P.gx−B.x`，塔块 `towerCenterX()=1670`（世界）⇒ `P.gx` 也必须世界 |
| ③ | **抓取** | 主程序体拖动 `grab.gx=pointer.x−B.x`、`B.x=epx−grab.gx`，而 `pointer.x` 被玩法层劫持成世界系（`_pxRaw+CAM.x`）⇒ 出生时写世界位则**全程世界** |

**反向代价不成立**：曾担心"引擎与玩法层各推一次 ⇒ 方块吃双份冲量"。实测 `BODY()` **不创建 Matter 刚体**
（`B.mb` 为空）⇒ 引擎里**根本不发生**这件事 ⇒ 撞塔的唯一通道是 `impact`，与 m **逐位同源**。

**★★口径不唯一（本批第三个 bug 的根因）**：同一颗体有两种来历 —— 玩法层"接管"的那颗是**世界口径**，
玩家**手拼**的那颗是主程序**屏幕口径**（`spawnWhole(ps,W/2,H/2)` / `BODY(L.wx,…)`）。
⇒ `wholeScreenOf()` **必须按 `B._wholeCtl` 分流**（`true` ⇒ `B.x−CAM.x`；`false` ⇒ **原样返回**）。
★只对 x 分流、y 不分流（相机只做横向平移）。

**★显示补偿走 `syncGlyphs` 包装（无状态）**：字形是 DOM，世界口径必须每帧补 `−CAM.x`；
**刻意不用持久化 `marginLeft`** —— 那颗体一旦被炸散、字形被自由字符复用同一批 `el`，残留偏移会把它们一起挪走 530px。

### 28.3 ④ 的落点（按**通道**归类；上一会话已落，本会话只读核对）

| 通道 | 落点 |
|---|---|
| **默认那颗** | `AMMO_SPEC` 加 `{whole:1,dx:-60}`（★**第十六批 ⑦ 已改 `dx:-386`**，见 §三十 30.1 ⑦）｜`spawnAmmoWhole()`（`spawnWhole(ps, sl.x+dx, groundY-(dy\|\|90))` + `_ammoWhole=true` + `_ammoDX` + `_wholeCtl=true`）｜每帧同步段（钉回世界位 + 清速度） |
| **挂载 / 发射** | `shotCandidate()` 加整颗分支（`isMc2Bomb(B) ⇒ {d:null,B,whole:true}`）｜`tickLoad()` 走 `wholeScreenOf()`｜`loadPos()/loadAlive()`｜`tryLaunch()` 整体分支（**不发 `bombArm`** + 建代理 `WP={_wbody:WB,_shot:true,…}` + `shots.push` + `CAM.mode='follow'`）｜`stepShots()` 入口分流到 `stepBodyShot()` |
| **撞击 ⇒ 膨胀爆炸** | `refresh()` **两道闸是一对**：点火门 `…&&B.bombArm` ⇒ `exploding=true`｜熄火门 `cCount<2\|\|isSchwarzschild ⇒ exploding=false,infl=1,wob=0`｜`armBomb()`（只翻 `bombArm` + 三个膨胀状态）｜`stepExplode()`（`T=0.9`、`infl=1+0.7k`）⇒ `explodeBody()` |
| **点屏 ⇒ 立即爆** | `detonateFlying()`（遍历 `shots` 里所有 `_wbody` ⇒ 逐个 `explodeBody`，**不走** `stepExplode`）｜`DD` 的 `pointerdown` 捕获监听（条件 `e.button===0` && 目标 ∈ {canvas, body, documentElement} && `!TOOL.mode` && 真炸到了才 `stopPropagation()`） |
| **不再"拼成即炸"** | 点火门加 `&&B.bombArm` ⇒ 手拼的那颗**永远**点不着 |
| **诊断出口** | `__game.ammoWhole` / `bombInfo()`（含 `ctl` = `B._wholeCtl`）/ `detonateFlying` / `loadKind()` 新增 `'whole'` |

### 28.4 ★★四处产品 bug（**全部由"改后复量"抓到**，不是靠读代码猜的）

| # | 现象 | 根因 | 修法 | 复量证据 |
|---|---|---|---|---|
| **1** | **默认那颗永远挂不上弹弓** | "被拿起"分支里多写了一句 `_w.y=groundY-(_w.hh\|\|26)`（贴地）⇒ y 钉在 **703.8**，而弹弓锚点 `sl.ry=588` ⇒ `hypot` 的 y 分量**恒 115.8 > `LOAD_R 112`**（光这一项就超限） | 拿起分支只摘 `_ammoWhole`、**不动 y**（位置全归指针） | `_tmp_b14d_drag.py` 逐步读数：修前 20 步全程 `loadWhole=false`、`dist` 最小 **115.8**；修后步 14 起 `kind='whole'` |
| **2** | **发射事件根本进不来** | `DD` 的 `pointerup` 首行 `if(!sl.load)return;` —— 整体路径 `sl.load` **恒 null**（代表这一发的是 `sl.loadB`） | 改成 `if(!sl.load&&!sl.loadWhole)return;` | 修前松手 `shots=[]`；修后 `shots=[{wb:true}]` + `mode=follow` |
| **3** | **手拼那颗挂不上**（连带 D8 红） | `wholeScreenOf()` **无条件** `B.x−CAM.x` ⇒ 手拼那颗（**屏幕口径**）屏幕 700 → **1230**，离弹弓 530px ⇒ 永远挂不上 | 按 `B._wholeCtl` **分流**（见 §28.2） | 修前抓取点 (678.5,446.8) 拖上去 `kind=null`；修后 `loadWhole=true` → 发射 → 点屏 `n=0` |
| **4** | *（顺手修）* **拿起又放下 ⇒ 无阻尼匀速漂走** | 这一颗**没有 Matter 刚体** ⇒ `B.vx/vy`（主程序拖动路径攒下的甩出速度）**没有任何阻尼**去停它 | 同步段尾部对"已摘 `_ammoWhole` 且未发射"的那颗写 `_w.vx=0; _w.vy=0;` | 修前 ≈70~100px/s、8.5s 从世界 x=−66 漂到 −605（**屏幕外拿不回来**）；修后 2.0s 位移 **0.0px** |

### 28.5 ④ 的尺子 `_gm_q_b14d.py`（新写，D1~D9 + E）

| 判据 | 量什么（**产品级语义**） |
|---|---|
| **D1** | 弹弓旁**恰好一颗** mc²（`ammo:true`、`dx:-60`、`ctl:true`）**且** 4 颗字符仍在（`m×3 + M×1`，自报与 DOM 双路一致）★`dx` 现取常量 `MC2_DX = -386`（第十六批 ⑦ 起，见 §三十 30.1 ⑦） |
| **D2** | 那颗的**字形并集矩形中心** == `slingScreenX + dx`（±6px）★漏补 `−CAM.x` 的那版实测 **1148.5** |
| **D3** | 物理位 `B.x == sl.rx + dx`（±1px，**世界口径自证**）｜`mb` 只报告不判定（实现位） |
| **D4** | **真指针**拖默认那颗到弹弓 ⇒ `loadKind()==='whole'` 且 `sl.loadWhole===true` |
| **D5** | 松手 ⇒ `shots` 有 `_wbody`｜`CAM.mode='follow'`｜三格都 `fly:true/expl:false`、**前两格** `arm:false`（引信只由撞击发放）｜|Δx| > 20px |
| **D6** | **引信确实被撞击点着**（观测到 `arm:true`）**且随后确实炸没了**（`bombInfo()` 里不再有它） |
| **D7** | 走 `#fmgrid` 手拼一颗 ⇒ 16/200/600/1400/**2600ms** 全部 `n≥1` 且 `expl:false`（**改前 1400ms 整组消失**） |
| **D8** | 把手拼那颗（`ctl===false`）拖上弹弓发射 ⇒ 在飞 1 颗；点屏 **+50ms** 在飞 **0** 颗（= 跳过膨胀） |
| **D9** | 拿起又放下（不发射）⇒ 2.0s 内位移 ≤ 25px（★落点选**背离弹弓**的左下方，路径离弹弓只增不减 ⇒ 不会被偷装填） |
| **E** | 全程 `pageerror == 0` |

### 28.6 ★★六臂：**每一处修复都有一条"只红它自己"的臂**

| 臂 | 档 | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | E | 判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **B14D（产品 `95b4ed35`）** | 末态 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **B14D_OK** ✓ |
| **CAL14D**（pre-batch14d 备份 `3a277d8a`） | ④ 之前 | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | **B14D_FAIL** ✓ |
| **CALG**（变体：回退 `pointerup` 门） | 修 2 坏 | ✓ | ✓ | ✓ | ✓ | **✗** | **✗** | ✓ | **✗** | ✓ | ✓ | **B14D_FAIL** ✓ |
| **CALC**（变体：拆掉 `_wholeCtl` 分流） | 修 3 坏 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **✗** | ✓ | ✓ | **B14D_FAIL** ✓ |
| **CALY**（变体：把 `_w.y` 钉地写回去） | 修 1 坏 | ✓ | ✓ | ✓ | **✗** | **✗** | **✗** | ✓ | ✓ | ✓ | ✓ | **B14D_FAIL** ✓ |
| **CALV**（变体：删掉 `vx/vy` 清零） | 修 4 坏 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | **✗** | ✓ | **B14D_FAIL** ✓ |

**★★这张表才是本批方法论的落点**：修 3 与修 4 **各自只红一条判据**（D8 / D9）⇒ 它们**不是**
被别的条目顺带带红的；而修 1/修 2 是**前置链**（挂不上就发不出去），所以红成一片 —— 这是
**结构性的**，不是判据失效。★特别注意 **CALG 里 D4 仍是绿的**：**装填**走 `tickLoad`，
与 `pointerup` 那道门无关 ⇒ 恰好证明"这两条判据量的是两件事"。

**关键读数（正臂）**：`unionCX=640.1`（期望 640）｜世界位 `x=110` ｜ `loadWhole=true kind=whole` ｜
松手 60ms `shots=[{wb:true}]`、`mode=follow`、|Δx|=1034px ｜ 点火 `t≈600ms`、**infl 峰值 1.7**、
**爆炸完成 t≈1400ms** ｜ D7 2600ms 仍 `n=1` ｜ 点屏在飞 **1 → 0** ｜ D9 位移 **0.0px**。
**校准臂关键读数**：CALY `loadWhole=false kind=null`（挂不上）｜CALG 松手 `shots=[]`（发射进不来）｜
CALC 手拼那颗拖上去 `kind=null`（口径多减一次）｜CALV 2.0s 位移 **202.6px**（漂走）。

### 28.7 ★★本轮两条"量尺自己坏掉"的坑（都是**"改完复量"**抓出来的）

1. **★★判据卡在"采样瞬间"⇒ 假红**：D6 原本判 `infl > 1`。但 `armBomb` 把 `infl` 置 **1**、
   `stepExplode` **下一帧**才涨 ⇒ **点火那一帧 `infl` 恰好等于 1.0**。
   ⇒ 单独跑 `infl=1.7`（绿），**回归里 `infl=1.0`（红）** —— 这就是"回归红了但产品没坏"。
   **修法**：判据改成**两条合取**（引信点着了 + 随后炸没了），`infl` 降级为**报告量**（峰值 1.7）。
   `_tmp_b14d_d6.py`（50ms 采样）是定位它的关键：`t=1350ms` 点火（`infl=1.0`）→ `t=2050ms` 从场上消失。
2. **★★`explodeBody()` 不置 `dead` ⇒ 读"孤儿引用"会永远骗你**：`explodeBody` 只做
   `bodies.splice(i,1)`。而 D6 的尾巴原来读 `g.ammoWhole[0]`（**孤儿引用**）⇒ 它会**永远**
   停在 `expl:true / infl:1.7 / dead:false`（实测 2050ms 之后读数一次都不变了）。
   ⇒ 唯一可靠的"炸完了"证据 = `bombInfo()`（读 `bodies`）里**不再有它**。

### 28.8 回归（**21 支**，`_tmp_b14_reg3.txt`，产品 `95b4ed35` 全程未变）

逐支全绿：`_gm_syntax` **`ALL_OK: True`**（3 blocks）｜`_gm_probe` **`GM_ALL_OK: True`**｜`_gm_q_build` **`BUILD_OK`**
｜`_gm_q_shotpos` **`POS_OK`**｜`_gm_q_panel` **`PANEL_OK`**｜`_gm_q_dragcam` 跟手漂移 **0.0px**（同期 `CAM.x` 变 **1208.4px**）
｜`_gm_q_restreuse` **`REUSE_OK`**｜`_gm_q_split` **`SPLIT`**｜`_gm_q_particles` **`OK`**｜`_gm_q_smash` 第二列(背面)存活 **5/5**
（前移均值 **+33.8**、`shockN=4`）｜`_gm_q_towerjit` **`NO_TWR_JITTER`**｜`_gm_q_bodyframe` `loaded=True pull=4`
终态差 **−0.5px**｜`_gm_q_ammo` **`AMMO_OK`**｜`_gm_q_fill` **`FILL_OK`**｜`_gm_q_camtower` **`CAMT_OK`**
｜`_gm_q_filljoin` **`FILLJOIN_OK`**｜`_gm_q_filljit` **`FILLJIT_OK`**｜`_gm_q_trashdrag` **`TRASH_OK`**
｜`_gm_q_fillbig` **`FILLBIG_OK`**｜`_gm_q_b14c` **`B14C_OK`**（tag `B14REG`）｜`_gm_q_b14d` **`B14D_OK`**
（tag `B14REG`，**D1~D9+E 十格全 OK**、`pageerror 数 = 0`）。

★机器核验：21 支 / 退出码 `exit=0` **21/21**、`FAIL` **0**、`SKIP` **0**、`errors = 无` **全 0**。
★套件从 **20 支 → 21 支**（新增 `_gm_q_b14d.py`）。
★**为什么重跑**：`_tmp_b14_reg2.txt` 里 `_gm_q_b14d` 报过 `B14D_FAIL`（D6 红）——
那是**量尺自己坏了**（落在点火帧 + 读孤儿引用，见 §28.7 与 `OPS.md §G` ㉒/㉓），
改用产品级语义重写 D6/D5 之后本文件（reg3）才是**干净记录**；★**产品一字节没动**（md5 全程 `95b4ed35`）。

### 28.9 记账

1. **MD5 链**（本批）：`3a277d8a`（⑭①②③ 末态，1597589 B）→ `34cce493`（④ 首轮落完、**未修**，1627743 B，
   = `_backups/index_20261007_pre-b14d-fix1_34cce493.html`）→ `95b4ed35`（**本会话末态**，1631674 B / 22740 行）。
   ★中途还有一个未落备份的中间态 `b7e2f740`（4 处 Edit 之间）。
2. **④ 已交付**：产品 4 处 Edit（同步段拿起点 / `pointerup` 门 / `bombInfo` 加 `ctl` / `wholeScreenOf` 分流）
   + 尺子 `_gm_q_b14d.py` + **4 个单点变异体**（`_backups/_mut_b14d_{pointerupgate,wholecaliber,piny,nodriftstop}.html`，全部保留）。
3. **② 「细高竖列会倒」** 仍**待用户拍板**（数据见 §27.2；本轮没动产品）。
4. 一次性产物（不入册、不删）：`_tmp_b14d_{base,coord,after,drag,hit,d6,mut}.py` 及其 `_out.txt`/`*.png`、
   `_tmp_b14d_arms.sh`/`_tmp_b14d_arms.txt`、`_tmp_b14_reg{1,2,3}.{sh,txt}`、`_gm_q_*.txt`。
5. **人工验证清单** → `第十四批_人工验证清单.md`（期望值全部用实测读数标定）。

---

## 二十九、★★第十五批：① 右箭头解耦 · ② 托盘锁死 · ③ 爆炸后停 2s · ④ 爆炸半径 300→180（2026-10-08）

**用户四条原话（逐字）**：
1. 「不是非建造模式下无法拖动建筑物的那些东西吗，怎么我点右边的按钮视角切换到那边可以拖动那些方块？」
2. 「右上角的托盘要保持关闭状态，用户无法点开，保持锁定状态」
3. 「爆炸后视角回的太快了，炸完后要等两秒看那些建筑物状态如何（建筑物基本稳定后）才回转视角」
4. 「减小那个爆炸的范围，现在的太强了」

**两条歧义 = 前序会话已拍板**：② → 「**锁成常关，把手点不开**」；④ → 「**180px（−40%，推荐）**」。

### 29.1 ① 右箭头与建造模式**解耦**

- **真因**：第十批 ⑤⑥ 的设计是「视角与"能不能编辑"共用一个状态」，代码里
  `navR=makeNavBtn('›','r',function(){ setBuildMode(true); })`。而建筑那把锁判的就是 `TOOL.build` ——
  `cv.pointerdown` 里 `if(B._fragile&&!TOOL.build)continue;`。
  ⇒ 只要视角按钮去写 `TOOL.build`，「非建造模式下拖不动建筑」这条**产品规则就漏了一个入口**。
- **改法**（产品 L22497~L22499）：`navR` 只写 `CAM.mode='towerview'`，**不碰** `TOOL.build`；
  左箭头 `navL` 保持 `setBuildMode(false)`（对 `TOOL.build` 幂等，只走运镜那一支）。
  ★「建造模式」按钮（`[data-tool="build"]` → `toggleBuildMode()`）**仍是唯一**能打开 `TOOL.build` 的入口。
- ★★**`towerview` 是过渡档**（`stepCam` 的 `case 'towerview'`：滑到 `CAM.x≈towerT` 后自动写 `CAM.mode='towerhold'`），
  **不是**"停在建筑前的半路态"。实测**两代都是 t≈2.25s** 到位、`canL`（左箭头）**同时**点亮。
  ⇒ 只切视角**不会**造成"回不去"；反倒是**旧口径**因为顺带打开 `buildMode` 才"摸得着"。
  ★★`_gm_q_build.py` 的 B7 一度把这条误报成「单程票」（`SKIP：左箭头没出现`）—— 真因是尺子**采样太早**
  （见 §29.5-3）。**产品 `navTick()` 的 `canL` 一行都不用改。**
- **判据 `_gm_q_build.py` B7**（★本条**推翻了第十批的旧判据**，见 §29.5-1）：

| # | 操作 | 新（解耦后，`B15B7b`） | 旧（`pre-batch15`，`B15B7bCAL`） |
|---|---|---|---|
| B7a | 点右箭头 ⇒ 等 `towerhold` | `CAM.mode=towerhold`、**`buildMode()=False`**、`#bsub` 不显示 | `CAM.mode=towerhold`、**`buildMode()=True`**、`#bsub` 显示 |
| B7b | 再点左箭头 | `CAM.mode=play`、`buildMode()=False` | 同左 |

- **两臂判据**：正臂 **`BUILD_OK`**（B1~B7 全绿）；校准臂 **`BUILD_FAIL`** ⇒ ★**只红 B7**，
  B1~B6 全绿（B4 真鼠标拖同一块 **351.5 / 360.9 px**）⇒ 差异面**精准**落在"视角解不解锁建造"上。
- **另一条独立臂**（`_gm_q_b15.py` A 组，带**分辨率自检**）：

| # | 操作 | 新 | 旧 |
|---|---|---|---|
| A1 | 点右箭头后读 `buildMode()` | **False** | **True** |
| A2 | 非建造模式下真鼠标拖塔顶块（★靶点 = 方块**顶边中点** `y−32`） | **0.0px（抓不到）** | **290.7px（拖走了）** |
| A3 | ★分辨率自检：点「建造模式」后拖**同一块、同一手法** | 298.0px | — |
| A0 | 点后 `CAM.mode` / `CAM.x` | `towerview` → 970（停稳 966.2→970） | 同 |

★A3 的意义：证明 A2 的"0.0px"是**产品锁住了**，不是**夹具没打到点上**（缺它则 A2 是"假绿"）。
★塔方块是 **W 体**、命中走 `nearInk()`（只认线、不认外接框空白）⇒ 靶点必须是**墨线上**的顶边中点；
`SQ=64` ⇒ 世界 `(x, y−32)`、屏幕 `(x−CAM.x, y)`（口径抄自 `_gm_q_build.py`）。

### 29.2 ② 托盘**锁成常关**（★这是一次**规格反转**，不是新需求）

- **翻转对象**：第十批 ② 的用户原话是「默认关闭 + 不能被点击展开」，当时被当成"报的毛病"⇒ 做成了
  **默认展开 + 能点开**。本批按原话**锁死**。
- **实现**：`TRAY_LOCKED=true`（L4124~L4135）；`setPanelFolded` 里先 `folded = TRAY_LOCKED ? true : !!folded;`
  再算 `var on = folded && uiTouch();`；`togglePanel()` 首行 `if(TRAY_LOCKED)return;`；
  `body` 挂 `tray-locked` 类、把手 `title='符号面板（已锁定）'`；
  CSS `body.tray-locked #panelToggle{cursor:default;opacity:.38;pointer-events:none;}`。
- ★★**成对取舍（本批最容易踩的一处）**：折叠的 CSS **只在触屏档咬人**
  （`body.touch-ui.touch-panel-folded #panel{transform:translateY(-110%)}`，L67）。
  ⇒ 锁定态**只能**写 `folded && uiTouch()`：若电脑版也挂 `touch-panel-folded`，
  **19 支探针**会去点一个 `display:none` 的把手（`rect 0×0` ⇒ 真点到 (0,0) 上）。
  它们全靠 `document.body.classList.contains('touch-panel-folded')` 决定"要不要先点把手展开"
  （`_gm_probe.py` L263、`_gm_q_build.py` L176、`_gm_q_fillbig.py` L177…）。
- **尺子 `_gm_q_panel.py` 整份反转**（旧版量的是"默认展开 + 能点开"）：

| 判据 | 内容 | 正臂（新） | 校准臂（`pre-batch15`） |
|---|---|---|---|
| T1 | 触屏档有 `touch-ui` **且**已 `folded` | True | **False**（`folded=False`） |
| T2 | `#panel` 与视口**无实质交叠** | True（`rect.b=−2.6`） | **False**（`b=290`，在屏内） |
| T3 | 把手中心的 `elementFromPoint` **不是**把手 | True（命中到 `cv`；把手 `pe=none`） | **False**（命中到把手） |
| T4 | **真点一次**把手中心 ⇒ 仍折叠 | ✅ | OK（★旧版点一下就折了 ⇒ 这条**单看无分辨力**） |
| T5 | `.click()` + `togglePanel()` **直调** ⇒ 仍折叠（第二道闸） | ✅ | **FAIL**（又展开了） |
| I | 信息 | `tray-locked=True`、把手 `display=flex pe=none`、`.open=False`、`title='符号面板（已锁定）'` | `tray-locked=False`、`pe=auto`、`.open=True`、`title='符号面板'` |
| D1/D2 | **电脑档**不挂 `touch-panel-folded`、面板在屏内（★19 支探针的前置） | True/True | True/True |

- **两臂出口**：正臂 **`TRAY_LOCKED_OK`**；校准臂 **`TRAY_UNLOCKED`**。
- ★**为什么 T5 必须有**：只挡指针（`pointer-events:none`）挡不住程序化 `.click()`；T5 才是"锁"的实测。

### 29.3 ③ 爆炸后镜头**停 2.0s**（★★锚点选错就整条失效）

- **真因（时序）**：mc² 的引信**撞上就点着**，但还要**膨胀 ~1.7s 才炸开**。实测时间线
  （`_gm_q_b15.py` B1a 那一行）：`t=1.089s peek` → `t=2.037s home` → **`t=2.567s 爆炸`** ——
  **炸开时相机早已在 `home` 往回滑**。
  ⇒ 若在 `case 'peek'` 里判"距上次爆炸多久"，**这条最常走的路覆盖不到**（首版就是这么写的，已回退）。
- **改法**：把"停 2s"锚在**爆炸那一瞬**（L22144~L22169，由 `explodeBody` 调用）：

```js
var PEEK_HOLD=0.95, PEEK_BLAST=2.0;
window.__gmBlast=function(){
  if(CAM.mode==='follow'||CAM.mode==='peek'||CAM.mode==='home'){
    CAM.mode='peek';
    CAM.target=camTowerTarget();
    CAM.hold=(CAM.hold>PEEK_BLAST)?CAM.hold:PEEK_BLAST;
  }
};
```

- ★只动 `mode`/`hold`/`target`，**不动** `CAM.x`；手动 `towerview`/`towerhold`（用户自己按箭头在看）**不抢镜头**。
- ★`CAM.target=camTowerTarget()` **必须有**：否则从 `home` 定格过来会带着"回弹弓"的 target 继续滑。
- ★`(a>b)?a:b` 顺手挡 `undefined/NaN`。`follow` 档两处字面量 `0.95` 换成常量 `PEEK_HOLD`；
  `case 'peek'` 里只留倒计时（不留任何爆炸判断）。
- **判据**（`_gm_q_b15.py` B 组；★爆炸时刻的**两臂通用**口径 = `bombInfo()` 里那颗 `ctl` 弹体**消失**的
  那次采样 —— 校准臂**没有** `__gmBlast` 钩子，钩子时间戳只作交叉核验）：

| # | 场景 | 新（停 2s） | 旧（0.95s） |
|---|---|---|---|
| B1b | 打塔（拉法 `−100,+53`，`sl.pull≈96.6`） | **2.020s**（爆心世界 (1557.5,703.8)） | **0.109s** |
| B1a | 远投（拉法 `−180,+95`，`sl.pull≈186.5`；★炸时相机在 `home`） | **1.958s**（爆心 (2544.4,703.8)） | **0.109s** |
| B2 | 普通弹（面板字符）落定后的 `peek` 停留 —— **不该被改** | 0.943s | 0.989s |

- ★**B1a 是证明"必须锚在钩子上"的那条**：炸时 `mode=home x=970`（新臂里被钩子当场定格成 `peek`）。
- ★**拉法标定**（`_tmp_b15_diag2.py`）：塔几何 = **2 列 × 5 层（10 块）**，x∈[1635.4,1704.3]（**宽仅 69px**）、
  y∈[411.2,685.7]；`towerAnchorX=1670`、`camTowerTarget=970`、`sl.x=170`、`MAX_PULL=132`。
  `(−180,+95)` **飞过头**（爆心 x=2544，落塔右侧 900px）；`(−100,+53)` 命中（距塔最近块 80.2px）。

### 29.4 ④ 爆炸半径 **300 → 180**（−40%）

- **口径**：`explodeBody(B)` → `blastAt(cx,cy,MC2_BLAST_R)`；`blastAt` 里 W 体
  `if(hypot(O.x−cx,O.y−cy)<=R) blastBoundary(O,cx,cy)` ⇒ **闭合图形当场汽化**（`annihBody`）；
  S/T 直接 `killBody`；自由字符 `killLetter`；公式体 `900+500*k2`。
- **判据 `C` 组**（只数 `_fragile` 塔块的"**被炸碎**"= 直接作用；"塔倒塌的**间接**带动"降级为信息项 C3）：

| 读数 | 新（R=180） | 旧（R=300） |
|---|---|---|
| 被炸碎块数 | **5** | **8** |
| 最远一块距爆心（爆炸前） | **173.8px** | **267.7px** |
| 爆心距塔最近块（前置） | 80.3px | — |
| C3 被间接带动（位移>8px 未碎） | 0 块 | — |

★两条读数是**解析值逐位吻合**（R=180 ⇒ 173.8px；R=300 ⇒ 267.7px）⇒ 尺子量的是真几何，不是巧合；
阈值 `≤200px` / `≤6 块` **正好落在两者中间**。
★口径换算：`SQ=64` ⇒ 300px≈4.7 块宽、180px≈2.8 块宽。
★**为什么不能拿"位移"当判据**：塔倒塌会**间接**带动没被炸到的块（第一版把 344px 当成爆炸半径，被这条污染）。

### 29.5 ★★本轮**三处"量尺自己坏掉"**的坑（全是"回归红了先审量尺"抓出来的）

1. **★★`_gm_q_build.py` 的 B7 是第十批的旧判据 ⇒ ① 一落地它必然红。**
   旧判据写死 `sR["build"] is True`（"点右箭头 ⇒ `buildMode()` 必须变 true"）—— **那正是本批要拆掉的东西**。
   ⇒ 这是**规格反转的必然后果**，不是回归。修法：判据改成 `is False` + **同批换校准臂**
   （`--url pre-batch15` ⇒ 只红 B7）。★若把它当"产品坏了"去改产品，就会把用户的 ① **改回去**。
2. **★★`_gm_q_fillbig` 的 P5a 用 bbox 跨 ⇒ 对**单个离群块零鲁棒**。**
   回归里读到 **6.38×（假红）**：查下去是**单块逃逸** —— 一块在最后 1.2s 内从 x=144 滑到 x=−456（**600px**），
   而**主判据 P5b 那次是 13/80=16%（绿）**。   同夹具重跑：现产品 **1.65× / 1.65×**、上一代 `pre-batch15` **1.64×**（**bbox 口径**）
   ⇒ **与第十五批无关**（本批没碰填充块这条通道）。
   ★**换成新估计量再复核一次**（`--tag B15BIGCAL2`，**同一把尺子**量上一代）：**1.47×**（bbox **1.56×**、
   逃逸块 **0**、倾斜 **9%**）`FILLBIG_OK` ⇒ 两代在**同一把尺子**下同龄，"6.38×" 那个数只属于**旧尺子**。
   修法（**阈值一毫不改**，只换**估计量**）：`稳健跨` = 每侧各去掉最极端的 1 块。
   ★为什么够：密铺**每列有多个块** ⇒ 正常片去掉 1 块后跨几乎不变；而单个离群块被整块丢掉。
   **改后三臂**：正臂 **1.49×**（bbox 1.63×）`FILLBIG_OK`｜校准臂 `pre-batch13b` **5.50×**（bbox 6.74×）
   `FILLBIG_BAD`（★余量反而**比原来更足**：旧估计量 2.12× vs 闸 2.00，现在 5.50× vs 2.00）｜
   上界臂 `_mut_b13_nostackfrict2` **1.62×** `FILLBIG_OK`。
   ★另加**信息项**（不进门径）`单块最大|Δx|（对出生位）` + `|Δx|>200px 的块数`：
   正常片 max≈206px / 1~5 块、摊开臂 41 块、单块逃逸 max 上千 px。
   ★**不许不打印**：稳健估计量会把单块异常悄悄盖住，必须让它在日志里现形。
3. **★"采样太早"会把正常状态报成红。** B7 首版用 `wait_any(towerview)` ⇒ 在滑行途中读 `canL`（必然 false）
   ⇒ 打出 `SKIP：左箭头没出现`，看起来像"单程票、回不去"。
   实测（`_tmp_b15_nav.py`，两臂逐 150ms 采样）：`towerview` 在 **t≈2.25s** 自动转 `towerhold`、
   `canL` **同时**点亮 ⇒ 尺子改成等 `towerhold`（+`wait_canL`）。
   ★并把"到了 `towerhold` 而左箭头不亮"从 `SKIP` 升级成**产品级断言** —— 那才是真的回不去。

### 29.6 回归（**22 支**，`_tmp_b15_reg2.txt`，产品 `6541be83` 全程未变）

逐支全绿：`_gm_syntax` **`ALL_OK: True`**（3 blocks）｜`_gm_probe` **`GM_ALL_OK: True`**｜
`_gm_q_build` **`BUILD_OK`**（**B7 换判据后**）｜`_gm_q_shotpos` **`POS_OK`**｜`_gm_q_panel` **`TRAY_LOCKED_OK`**（**整份反转后**）｜
`_gm_q_dragcam` 跟手漂移 **0.0px**（同期 `CAM.x` 变 **1209.5px**）｜`_gm_q_restreuse` **`REUSE_OK`**｜
`_gm_q_split` **`SPLIT`**（残差 0.0000）｜`_gm_q_particles` **`OK`**｜`_gm_q_smash` 第二列(背面)存活 **5/5**（`shockN=4`）｜
`_gm_q_towerjit` **`NO_TWR_JITTER`**｜`_gm_q_bodyframe` 终态差 **−0.5px**｜`_gm_q_ammo` **`AMMO_OK`**｜
`_gm_q_fill` **`FILL_OK`**｜`_gm_q_camtower` **`CAMT_OK`**｜`_gm_q_filljoin` **`FILLJOIN_OK`**｜
`_gm_q_filljit` **`FILLJIT_OK`**｜`_gm_q_trashdrag` **`TRASH_OK`**｜`_gm_q_fillbig` **`FILLBIG_OK`**（**换估计量后**）｜
`_gm_q_b14c` **`B14C_OK`**｜`_gm_q_b14d` **`B14D_OK`**｜`_gm_q_b15` **`B15_OK`**（tag `B15REG`，（四条全绿））。

★机器核验：22 支 / 退出码 `exit=0` **22/22**、`FAIL` **0**、`SKIP` **0**、`errors = 无` **全 0**。
★套件 **21 支 → 22 支**（新增 `_gm_q_b15.py`）。
★★`_tmp_b15_reg1.txt` **保留**为那次抽样假红的原始记录（`_gm_q_build` 红 B7 / `_gm_q_fillbig` 红 P5a）——
**产品一字节没动**（两次头部 md5 都是 `6541be83` / 1640002 B），红的是**两把尺子**（见 §29.5-1/2）。

### 29.7 记账

1. **MD5 链**：`95b4ed35f51fe1676908f963f174b6df`（1631674 B / 22740 行，第十四批末态）
   → `fc50b33eed131a298bca9e7d06ed0d6b`（1638353 B，第十五批 7 处 Edit 后、③ 尚未重写）
   → **`6541be83cc2ee0be868fcf2f86f68012`（1640002 B / 22831 行，本批末态）**。
2. **改前备份 = 本批校准臂**：`_backups/index_20261008_pre-batch15_95b4ed35.html`（1631674 B，只增不减）。
3. **产品 10 处 Edit**（前序会话 7 + 本会话 3；逐处定位见 §29.1~§29.4）：
   ① 1 处（`navR`）｜② 6 处（`TRAY_LOCKED` 定义 / `setPanelFolded` / `togglePanel` / `tray-locked` 类 / `title` / CSS）｜
   ③ 3 处（常量+钩子 / `case 'peek'` 整段 / `follow` 档两处字面量）。
4. **尺子 4 支**：`_gm_q_panel.py`（**整份反转**）｜`_gm_q_build.py`（B7 换判据 + `wait_canL`）｜
   `_gm_q_b15.py`（**新建**，A/B/C 三组 + 分辨率自检）｜`_gm_q_fillbig.py`（P5a 换估计量 + P5c2 信息项）。
5. **一次性产物**（不入册、不删）：`_tmp_b15_diag{1,2}.py`、`_tmp_b15_nav.py` 及
   `_tmp_b15_nav_{NAVNEW,NAVOLD}.txt`、`_tmp_b15_reg{1,2}.{sh,txt}`、`_gm_q_*_B15*.txt`/`*.png`。
6. **人工验证清单** → `第十五批_人工验证清单.md`（期望值全部用实测读数标定）。
7. **读数离散度（记账用）**：`_gm_q_fillbig` 的 P5a 同一支臂多跑在 **1.49× ~ 1.64×** 之间浮动
   （闸 **2.00** ⇒ 余量 ≥ 1.2×）；校准臂 `pre-batch13b` **5.50×**、上界臂 **1.62×**、复核臂（上一代）**1.47×**
   ⇒ ★**判绿不许拿"单次读数"当证据**，要连跑 + 看两臂间距（教训 ⑰ 的老账）。
   `_gm_q_b15` 的四条读数重复性：A2 **0.0px**（两跑一致）、A3 **295.4 / 298.0px**（建造模式拖拽本身有手感抖动
   ⇒ 判据只要求"明显 > 0"）、B1b **1.979 / 2.020s**、B1a **1.977 / 1.958s**、B2 **0.934 / 0.943s**、
   C **5 块 / 173.8px**（逐位一致 ⇒ 解析量，不受时序影响）。

---

## 三十、★★第十六批（7 条）：① 电脑版托盘与手机版一致 · ②③ 支撑体没了⇒上方悬空 · ④ 填充默认 48 · ⑤⑥ 垃圾桶只清建筑区域 · ⑦ mc² 挪到「最左 m 的左边」（2026-10-08）

**用户七条原话（逐字）**：
1. 「把电脑版的托盘改成和手机版一样」
2. 「（把）底下方块炸没（了），上面的方块悬空」
3. 「（建造模式里）移开底下的方块，（上面的）要等松手才掉」
4. 「把那个画区域填充物体的那个默认大小改成 48」
5. 「双击那个垃圾桶会把左边的那些存在着的弹药符号也清除了，改成只清除建筑物区域的那些物体」
6. 「我拖动垃圾桶到那些建筑物的物体上，怎么删除不了他们」
7. 「那个 mc² 的默认放置位置有问题，会随着视角转动偏移，而且我要放的是最左边的 m 的左边，现在怎么在最右边重叠」

**两处歧义 = 前序会话已拍板**：
| 项 | 我问的 | 用户答 |
|---|---|---|
| 电脑版托盘 | 「和手机版一样」具体指哪种？ | 「**折起 + 锁死（完全同手机版）**」（★明知代价：电脑档 0/17 字符可达） |
| 垃圾桶范围 | 「只清建筑区域」指哪些？ | 「**删塔块 + 自由字符/公式，只保弹药**」 |

★★**批次标签的一次事故（本批自查抓出）**：当日初稿把这批写成「第十七批」，且把托盘编成 ④
（而 ④ 已被"填充默认 48"占用）。**实际应为第十六批、托盘是 ①**。
⇒ 批量统一（`_tmp_b16_relabel.py`，17 处）：`第十七批 → 第十六批`、`批 ④（#62 → 批 ①（#62`、
`pre-b17 → pre-b16`、`_tmp_b17 → _tmp_b16`、`B17 → B16`（含备份文件名与目录名）。
终态自查：产品内 `第十六批` **27 处**（①②③④⑤⑥⑦ 齐）、`第十七批` **0 处**。

### 30.1 七条的落点总表

| # | 需求 | 落点（口径级） | 会话 |
|---|---|---|---|
| **①** | 电脑版托盘 = 手机版 | 折叠类与 `touch-ui` **解耦**（`setUIMode`/`applyUIModeClasses`）；两档**初始都收起**、`TRAY_LOCKED` **不再分档位**；`#panelToggle` 一字未动 | 前序 |
| **②** | 底块炸没 ⇒ 上方悬空 | **本节**：`annihBody` / `blastBoundary` / `explodeBlackHole` 三处收口到 `wakeAllSleeping()` | 本会话 |
| **③** | 移开底块要等松手才掉 | **本节**：拖动路径（`stepMatter` 每帧权威摆放）动态 `kind==='W'` ⇒ `wakeAllSleeping()` | 本会话 |
| **④** | 填充默认尺寸 48 | 出厂默认在**两处**（`paramDefVal` 真源 + 面板控件初值），只改一处会"面板显示 48、实际出生 32" | 前序 |
| **⑤** | 垃圾桶只清建筑区域 | 豁免表按**体**与**字形**两半写：`_ammo` / `_ammoWhole`（那颗默认 mc²）+ 字符弹药 | 前序 |
| **⑥** | 拖垃圾桶到建筑物上删不掉 | 垃圾桶命中/落点口径（`_gm_q_trash2.py` 判据） | 前序 |
| **⑦** | mc² 挪到最左 m 左边 | `AMMO_SPEC` 档位 **−60 → −386**；字形偏移**从世界位搬到屏幕位**且**紧跟 `stepCam`**（无状态、每帧一次） | 前序 |

### 30.2 ★★②③ 的真因：「体**真的没了**」的地方**不止 `killBody` 一处**

R109 当初的「全场唤醒睡眠体」**只写在 `killBody` 里**（注释自述理由：「在删除的源头做」）。
但同样"体真没了"的另外三条路径各摘各的体、**一条都没唤醒**：

| 路径 | 位置 | 语义 |
|---|---|---|
| `killBody(B)` | 垃圾桶擦除 / 清屏 | ★R109 已挂唤醒（**本批的已知好样本 = 正对照**） |
| `annihBody(B,i)` | 弹丸撞碎 / 爆炸汽化的**移除源头** | 漏 |
| `blastBoundary(O,cx,cy)` | 爆炸把**开放笔画**撕掉（闭合图形那一支转调 `annihBody`） | 漏 |
| `explodeBlackHole(B)` | 黑洞自己没了 | 漏 |
| **拖动搬走**（交互） | `stepMatter` 的每帧权威摆放 | 旧门 `G.mb.isStatic\|\|G.fixed` ⇒ 拖动**动态**塔块不唤醒 |

⇒ **§30.3 的抽出口 + 三处挂点 + §30.5 的拖动门**，一共 **5 处产品 Edit**。

### 30.3 出口 `wakeAllSleeping()`（★同帧去重是必需的）

紧接 `wakeSleepNear()` 之后新增，收敛「凡体真的没了 ⇒ 唤醒全场睡眠**非静止**体」：

```js
function wakeAllSleeping(){
  if(!MW||typeof Matter==='undefined'||!Matter.Composite||!Matter.Composite.allBodies||!Matter.Sleeping)return 0;
  var ts=(MW.engine&&MW.engine.timing)?MW.engine.timing.timestamp:-1;
  if(ts>=0&&ts===_wakeTs)return 0;                 // ★同一帧只扫一次
  _wakeTs=ts;
  var bs=Matter.Composite.allBodies(MW.engine.world),n=0;
  for(var i=0;i<bs.length;i++){var b=bs[i];
    if(b&&!b.isStatic&&b.isSleeping){Matter.Sleeping.set(b,false);n++;}}
  return n;
}
var _wakeTs=-1;
```

- ★**为什么必须去重**：塔被炸碎时 `annihBody` 会被**连调十几次**（每块一次）⇒ 不去重就是十几次全场扫。
- ★★**`removeMatterBody()` 不能当统一挂点**：它也被 `rebuildWBody()`（拖弧端点时**每帧**重建）调用
  ⇒ 挂那儿等于**每帧全场唤醒**。已把这条理由写进源码注释。
- 另两条既有唤醒链**不动**：`impact()` 那条（弹丸真撞上时顺带唤醒）+ Matter 自己的碰撞唤醒
  —— 本批修的是「**体消失/被搬走**」这一类**不产生碰撞**的事件。

### 30.4 ★证伪：`shatter()` **刻意不挂**唤醒（一次"夹具造出来的不存在的组合"）

`shatter(B,mode)` 只服务**没有 Matter 镜像**的字母/公式体 —— 全函数**不调 `removeMatterBody`**
（只有 `bodies.splice`）。它们不参与 Matter 碰撞、**不构成支撑**。
诊断探针最初的 C 臂拿**塔块**（有 `mb` 的 W 体）去调它 ⇒ `mb` 还留在世界里继续托着上面的块
⇒ 加不加唤醒都 **Δy≈0.01px**。
⇒ **产品侧撤掉 `shatter` 的唤醒**（换成说明注释）、**探针 C 臂换成真实路径** `blastAt(B.x,B.y,60)`
（塔块走 `blastBoundary → annihBody`）⇒ **+68.59px**。
★这是「**探针红先审量尺**」的又一条实例：那条红是**夹具**造的，不是产品的。

### 30.5 ★③ 拖动路径：门是 `G.mb.isStatic||G.fixed`，而 **`G` 是体对象、不是 grab**

`stepMatter(dt)` 里 `var G=grab.obj;` ⇒ **`G` 就是被拖的那个体**（所以 `G.hw/G.hh/G.th` 都成立）。
改后：

```js
if(G.mb){
  if(G.mb.isStatic)wakeSleepNear(G.x,G.y,(G.hw||0)+(G.hh||0)+80);
  else if(G.kind==='W')wakeAllSleeping();
  else if(G.fixed)wakeSleepNear(G.x,G.y,(G.hw||0)+(G.hh||0)+80);
}
```

- ★★**小块支撑体不能走邻域唤醒**：邻域半径 = 自身尺寸+80，对 `SQ=64` 的塔块只有 ~2.25 个方块宽；
  而塔是**堆叠**的 —— 被拖体移开时上一层开始下落、与上上层**分离**（**分离不产生碰撞**）
  ⇒ Matter 的碰撞唤醒链**传不上去**，再上面的层照样悬空。
- ★**顺序不是随手排的**：地面 / 右墙 / 平台都是 `mkBoundary` 造的（`kind==='W'`）**并且**
  被 `Matter.Body.setStatic(...,true)` 钉死（`makeGround` 里 `B.fixed=true` + `setStatic`）
  ⇒ 它们**先被 `isStatic` 拦下**、继续走邻域唤醒（R111 的口径一字不改）。
- ⇒ 能落到 `kind==='W'` 那一条的，只可能是**没被钉住**的动态 W 体（塔方块 / 填充块 / 画的图形）。

### 30.6 两臂读数（口径：事件后 1.2s 内正上方那块 **Δy**；>20px=掉了、<2px=悬空）

| 臂 | 改前 `9c4f8654` | 5 处修复后 `27791052` | **+拖动修复 `b72ff2cc`** |
|---|---|---|---|
| A `killBody`（正对照） | **+68.6** | +68.6 | +68.6 |
| B `annihBody` | **0.0 ★悬空** | +68.6 | +68.6 |
| C `blastAt` | **0.0 ★悬空** | +68.6 | +68.6 |
| D 建造模式拖动搬走 | **0.0 ★悬空**（松手后也 0.0） | 0.0（松手后 0.0） | **拖动期 +56.9 / 松手后 +68.6** |

⇒ 阈值 **20px / 2px** 落在坏样本(0.0)与好样本(68.6)之间，两侧留 **3.4× / 10×** 余量。

### 30.7 尺子 `_gm_q_b16hang.py`（新建，四臂 + **内建正对照**）

- **四条臂**：A `killBody` / B `annihBody` / C `blastAt` / D 拖动搬走（抓点必须落在**边缘描边**上
  —— W 体命中只认「线」`nearInk`，R57 的既有交互模型；点实心块正中 `grab` 恒 null ⇒ 判空转）。
- ★★**内建正对照**：A 是**已知好样本**，A 不掉 ⇒ `FIXTURE_BAD`，**B/C/D 的结论一律不作数**。
- 末行 token：`B16HANG_OK` / `B16HANG_FAIL(…)` / `FIXTURE_BAD`。
- **校准臂**（必须报红）：`_backups/index_20261008_pre-b16hang_9c4f8654.html`
  ⇒ 实测 A +68.6、B/C/D 全 0.0 ⇒ **`B16HANG_FAIL`** ✔；正臂 ⇒ **`B16HANG_OK`** ✔。

### 30.8 回归（**25 支**，`_tmp_b15_reg2.txt`，产品 `b72ff2cc` 全程未变）

逐支全绿：`_gm_syntax` **`ALL_OK: True`**｜`_gm_probe` **`GM_ALL_OK: True`**｜
`BUILD_OK`｜`POS_OK`｜**`TRAY_LOCKED_OK`**｜`REUSE_OK`｜`SPLIT`｜`OK`(particles)｜`NO_TWR_JITTER`｜
`AMMO_OK`｜`FILL_OK`｜`CAMT_OK`｜`FILLJOIN_OK`｜`FILLJIT_OK`｜`TRASH_OK`｜`FILLBIG_OK`｜
**`[B16REG] MC2_OK`**｜**`[B16REG] TRASH2_OK`**｜**★`[B16REG] B16HANG_OK`（本批新增）**｜
`[B15REG] B14C_OK`｜`[B15REG] B14D_OK`｜`[B15REG] B15_OK`。

★机器核验：**25 支 / `exit=0` 25/25 / `FAIL` 0 / `SKIP` 0 / `errors = 无` 全 0 / 末行 `ALLDONE`**。
★套件 **24 支 → 25 支**（新增 `_gm_q_b16hang.py`）。
★smash/towerjit 两支的输出文件名带同一个 tag，逐支结论以 `_tmp_b15_reg2.txt` 为准。

### 30.9 记账

1. **MD5 链**：`6541be83cc2ee0be868fcf2f86f68012`（1640002 B，第十五批末态）
   → **`289e0b0eaf7423ef766a6084ec72daf0`（1658706 B，前序会话 ①④⑤⑥⑦ 落地后 = 本批起点）**
   → `ddd510f6…`（1681755 B，**relabel 脚本把全项目写成 CRLF 的污染态**，见 30.10-1）
   → **`9c4f8654bd0d41576214390995d9acd5`（1658706 B，标签统一 + LF 归一化后 = ②③ 的**校准臂**）**
   → `277910523b63453c06c2d927cc89e666`（1661392 B，②③ 5 处 Edit 后）
   → **`b72ff2cc3db04281e822438f13e7593c`（1663821 B，本批**末态**）**。
2. **改前备份 = 本批校准臂**：`_backups/index_20261008_pre-b16hang_9c4f8654.html`（1658706 B，只增不减）；
   另存定稿快照 `_backups/index_20261008_b16hang-fixed_b72ff2cc.html`。前序会话四支尺子的校准臂：
   `pre-b16mc2_061fcb39` / `pre-b16trash_cceb180e` / `pre-b16tray_db074fb5`（+ `probes_pre-b16tray/` 17 个）。
3. **本会话产品 5 处 Edit**：① `wakeAllSleeping()` 新函数｜② `killBody` 的 R109 段换成调用｜
   ③ `annihBody` 尾部｜④ `blastBoundary` 尾部｜⑤ `explodeBlackHole` 尾部｜
   ⑥ **拖动路径**（`stepMatter`，本会话最后一处）。
   （`shatter` 处**加了又撤**，终态是"刻意不调"的注释。）
4. **尺子 5 支（第十六批合计）**：`_gm_q_panel.py`（整份反转）｜`_gm_q_mc2.py`｜`_gm_q_trash2.py`｜
   **`_gm_q_b16hang.py`（本会话新建）**｜`_gm_q_b14d.py`（⑦ 的 `dx` 换 `MC2_DX=-386`）。
5. **一次性产物**（不入册、不删）：`_tmp_b16_hangdiag.py` + `_tmp_b16_hangdiag_{B16HANG,B16HANG2,
   B16HANG3,B16HANG4,B16HANG5,B16HANGcal}.txt`、`_tmp_b16_relabel.py`、`_tmp_b16_trayreach.py`（+3 png）、
   `_tmp_b16_patch_trayfallback.py`、`_gm_q_panel_{B17TRAY…}` 系列 txt/png、
   `_backups/probes_pre-b16tray/`（17 个）、`_tmp_b15_reg1.txt`（上一轮的抽样假红原始记录）。
6. **人工验证清单** → `第十六批_人工验证清单.md`（期望值全部用实测读数标定）。
7. **遗留（未动，等拍板）**：`psize=32`（25 块）档 **10 块凭空消失**；「细高竖列会倒」。

### 30.10 ★本批踩的坑（三个，都不是产品的错）

1. ★★**`Path.write_text` 的换行陷阱（本批最大的坑）**：Windows 上默认 `newline=None`
   ⇒ 写入时把每个 `\n` **翻译成 `\r\n`** ⇒ **整个文件被悄悄改成 CRLF**。
   本项目全量是 **LF**（`index.html` 23106 行）。批标签统一脚本一跑，`index.html`
   1658706 → **1681755 B（+2049… 恰等于行数级）**、**31 个根目录文件被污染**；
   ★**`_gm_syntax.py` 当时仍报 `ALL_OK: True`**（换行不影响语法）⇒ 靠**字节数比对**才发现。
   **修法**：写侧显式 `p.write_text(t, encoding="utf-8", newline="")`；
   并把「纯 CRLF 且无裸 LF」的文件批量 `\r\n → \n` 归一化（31 个）⇒ 回到 1658706 B。
   ★**教训**：任何"批量改文本"的脚本，改完必须**比字节数/md5**，不能只看语法校验。
2. ★**`Path.read_text(newline=...)` 在 Python 3.12 不存在**：只有 `Path.write_text` 有 `newline`
   ⇒ `TypeError: unexpected keyword argument`。读侧用默认（universal newlines 转 `\n`）即可。
3. ★★**`G.obj` vs `G`（本会话最后一处 Edit 的翻车）**：`stepMatter` 里 `var G=grab.obj`
   ⇒ `G` **已经是体对象**，判据必须写 `G.kind`；我第一版写成 `G.obj&&G.obj.kind==='W'`
   ⇒ 恒 false（体对象没有 `.obj`）⇒ **修复"落地了"但 D 臂读数一字未动（仍 0.0）**。
   ★**这是"改完必须复量"救回来的一次**：只看 `_gm_syntax ALL_OK` 会误判成功。
   （另有一次 `old_string` 写错：实际文件是 `G.fixed` 而 I wrote `G.mb.fixed` ⇒ Edit 直接报
   `String to replace not found` —— **Edit 失败也是有用的信号**。）

---

## §三十一 第十七批 #67~#71（删 BUGFIX_LIST / bug 提交区分 / 删下拉框）

### 31.1 #67 删主项目 BUGFIX_LIST（~12285 B）
`game_mode/index.html` 里 `BUGFIX_LIST`（86 条主项目 bug 记录）是主文件的、不属于小游戏模式。
HTML（`#bugfixbtn` 按钮 + `#fixmask`/`#fixbox` 弹层）、CSS（`.bbox.fixbox`/`.fixtabwrap` 等 18 行）、
JS（`BUGFIX_LIST` 数组 86 条 + `bugFixTime`/`bugFixEsc`/`renderBugFixList`/`openBugFixList`/`closeBugFixList`
+ 事件绑定 + `window.BUGFIX_LIST`，共 140 行）三块全删。残留引用 = 0。`_gm_syntax ALL_OK: True`。

### 31.2 #68 bug 提交区分小游戏
- `REC_APP_VER` 从 `'R132-10u'` → `'R132-10u-game'`。
- `recEnv()` 的 `var e={ver:REC_APP_VER,ms:REC_MS,recv:2}` → `var e={ver:REC_APP_VER,ms:REC_MS,recv:2,fork:'game'}`。
- `bugSubmit()` 的 body 加 `"fork":"game"`。

### 31.3 #71 删左上角下拉框、直接展示一级菜单
用户原话：「把左上角那个下拉框删除，直接展示一级菜单的按钮」。

**根因**：`#ttoggle` 是折叠把手，点一下展开 `#trow`（工具行）。用户要的是**去掉折叠**、`#trow` **直接常显**。

**改动 = CSS + HTML + JS 三块**（改前已 `cp` 到 `_backups/index_20261008_pre-b17task71_20261008_094814.html`）：

| 块 | 改前 | 改后 |
|---|---|---|
| CSS `.trow` 默认 | `display:none` | `display:flex` |
| CSS `.trow.on{display:flex}` | 存在 | **删**（不再用 `.on` 区分显隐） |
| CSS `@keyframes toolsIn` + `.trow.on{animation}` | 存在 | **删**（无入场动画） |
| CSS `.ttoggle` 系列（8 条） | 存在 | **全删** |
| CSS `#ttoggle svg` / `#ttoggle.open` | 存在 | **删** |
| HTML `#ttoggle` 按钮（5 行） | 存在 | **删** |
| JS `TOOL.open` 默认 | `false` | `true` |
| JS `tToggle` 引用 | 存在 | **删** |
| JS `setToolsOpen` 里 `tRow.classList.toggle('on',v)` + `tToggle.classList.toggle('open',v)` | 存在 | **删两行** |
| JS `tToggle.addEventListener('click',…)` | 存在 | **删** |

产品 md5 `2636331a`（1650221 B）；`_gm_syntax ALL_OK: True`；CRLF=0。

**★`setToolsOpen(false)` 仍可用**：它现在只做收口（关 `tSub`/`dSub`/`setToolMode(null)`），不再操作
`tRow` 的显隐。Escape 键调它 ⇒ 子按钮行收、`TOOL.open` 变 false ⇒ `bSub.classList.toggle('on',!!(TOOL.build&&TOOL.open))`
也变 false。但 `tRow` 本身永远可见（`.trow{display:flex}` 不依赖 `.on`）。

### 31.4 回归尺子更新（7 个 `_gm_q_*.py`）
所有引用 `getElementById('ttoggle')` 的正式尺子都删了「展开工具行」代码块：
- `_gm_q_b16hang.py`（手动 Edit）：D 臂直接点 `#trow [data-tool="build"]`。
- `_gm_q_build.py` / `_gm_q_fill.py`：删 ttoggle 块 + `out(…)` 行（Variant A）。
- `_gm_q_fillbig.py` / `_gm_q_filljoin.py` / `_gm_q_filljit.py` / `_gm_q_trashdrag.py`：删 ttoggle 块（Variant B）。

**验证**（6 支全绿）：`BUILD_OK`（B2 @(54,54) 进建造、B4 拖 361.8px、B7 右箭头不解锁）｜
`FILL_OK`｜`TRASH_OK`｜`B16HANG_OK`｜`B14D_OK`。

### 31.5 ★★批量替换脚本教训
`_tmp_fix_ttoggle.py`（行扫描逻辑）有 bug：找到 ttoggle 块后，把从文件开头到 ttoggle 块之间的
**所有行都丢了**。b15 丢了 ~258 行头部（638→335）、camtower 丢了更多。
- `uncompyle6` / `decompyle3` **不支持 Python 3.12**。
- pyc 缓存 `__pycache__/_gm_q_{b15,camtower}.cpython-312.pyc` 仍在，可从字节码 + 常量重建。
- **教训：批量改脚本，先在一个文件上验证、确认无误后再批量跑。**

### 31.6 #70 大方块边界抖动（真因定位 + 修复）
**录屏** `rec_2026-10-07-23-37-29.json`：39 个 52×52 小方块（画笔填充块 `_fill=true`）+ 大矩形 → 疯狂抖动。
**真因**：`fillPacked` 的 `occ` 闸（防重叠）**只认 `_fragile`**（塔块），不认 `_fill`（画笔填充块）。
用户先画一批小方块（`_fill=true` 但 `_fragile` 不存在）→ 再画大矩形 → `occ` 闸跳过已有填充块
→ 新块**直接生成在旧块体积内部** → Matter 接触解算猛推 → 疯狂抖动。
**修复**：L18121 `if(!ob||ob.dead||!ob._fragile)continue;` → `if(!ob||ob.dead||(!ob._fragile&&!ob._fill))continue;`

### 31.7 #69 三角形最密堆积（城墙模式密铺）
**用户原话**：「三角形要以一种稳定态召唤，也就是召唤时按照城墙模式相互拼接，每一层不同角度的那种」。
**澄清**：修改画笔选中三角形（`pshape='tri'`）时的填充逻辑，不是新建预设。
**实现**：在 `fillPacked` 的双层循环里，对 `ps==='tri'` 走特殊路径：
- **等边三角形**（非直角三角形）：高度 = s·√3/2，顶点在上方（▲）或下方（▼）
- **城墙模式密铺**：奇数行朝上（▲）、偶数行朝下（▼），偶数行水平偏移 s/2
- 每层不同角度 = 朝上/朝下交替
- 生成 `{pts:[[顶点],[左下],[右下]],shape:'tri'}`（▲）或 `{pts:[[顶点],[左上],[右上]],shape:'tri'}`（▼）

**产品 md5 `d1a3814e`**（1652720 B）；`_gm_syntax ALL_OK: True`；CRLF=0。
**回归**：`FILL_OK`（矩形 + 圆形填充不受影响）。

### 31.8 遗留（未动，等拍板）
`psize=32`（25 块）档 **10 块凭空消失**；「细高竖列会倒」。

---

## §三十二 第十八批 #72（mv²/r 可发射体）

### 32.1 需求（用户原话）

> 「新增一个可发射体，mv²/r，和目前它的逻辑一样，不过挂上弹弓的中心是这个表达式
> 绕圈的中心，并且弹弓蓄力越大，那个表达式的旋转角速度也会变得越快，
> 其表达式的碰撞效果和 m 一样，并且整体也受和 m 一样的向下的重力加速度，
> 作用在环绕的中心上」

### 32.2 AMMO_SPEC + spawnAmmoWhole

- `AMMO_SPEC` 加 `{whole:1,dx:-478,ammoType:'mv2r'}`（在 mc² `dx=-386` 左边一格）
- `spawnAmmoWhole(sp)` 按 `sp.ammoType` 选 preset：`'mv2r'` → `note==='向心力'`；否则 → `'质能方程'`
- mv²/r 体打 `B._ammoMv2r=true`

### 32.3 isMv2rBomb(B) — 与 isMc2Bomb 平行

- 判据 1：`B._ammoMv2r` 标记
- 判据 2：手拼体（公式体 + mem 含 v,v,r）
- 用途：`shotCandidate` 认 mv²/r 可发射；`bombInfo` 收集 mv²/r 信息

### 32.4 挂在弹弓上 = 绕弹弓中心旋转

gameTick ammoWhole 同步段改动：
- mc²（`_ammoWhole && !_ammoMv2r`）：静止贴在 `sl.x+dx, groundY-hh`（不变）
- mv²/r（`_ammoMv2r`）：绕弹弓中心 `(sl.rx, sl.ry)` 旋转
  - `B.x = sl.rx + cos(θ)·R`
  - `B.y = sl.ry + sin(θ)·R`
  - `B.th += ω·dt`（视觉旋转角，syncGlyphs 按 `B.th` 旋转字形）
  - `θ += ω·dt`
  - `ω = MV2R_BASE_OMEGA + sl.pull × MV2R_PULL_OMEGA`
- **被抓起且挂上弹弓**（`grab.obj===_w && sl.loadWhole && sl.loadB===_w`）：
  保持 `_ammoWhole`（继续旋转，不像 mc² 摘掉归指针）
- **被抓起但未挂上**：摘掉 `_ammoWhole`，归指针（与 mc² 同）

### 32.5 旋转参数（三个可调旋钮）

| 参数 | 值 | 含义 |
|------|-----|------|
| `MV2R_BASE_OMEGA` | 2.5 rad/s | 展示态基础转速 ≈ 0.4 转/s |
| `MV2R_PULL_OMEGA` | 0.02 rad/s/px | 蓄力系数（满拉 ~290px → +5.8 rad/s ≈ 0.92 转/s） |
| `MV2R_ORBIT_R` | 55 px | 旋转半径（略大于体半径） |

### 32.6 蓄力口径

- mc²：`tickLoad` 用 `wholeScreenOf(B)` = 体位置（= 指针位置，因为 grab 控制体）
- mv²/r：`tickLoad` 用**指针位置** `{x:pointer.x-CAM.x, y:pointer.y}`（因为体在旋转不跟指针）
- `tryLaunch` 同理：发射方向取指针拉方向，不是体轨道位置

### 32.7 发射 + 飞行 + 碰撞

- `tryLaunch`：发射时带 `B.th`（视觉旋转角）和 `B._spinOmega`（角速度）；
  `WP.mv2r=true` 标记
- `stepBodyShot`：
  - 不调 `armBomb`（不爆炸）
  - 飞行时 `B.th += _spinOmega·dt`（持续旋转）
  - 停演判定（速度 < SHOT_REST_V 持续 SHOT_REST_T 秒 → 摘出 shots）
- `detonateFlying`：`if(P.mv2r)continue`（跳过 mv²/r）

### 32.8 与 mc² 的对比

| 维度 | mc² | mv²/r |
|------|-----|-------|
| 挂在弹弓上 | 静止贴在弹弓旁 | 绕弹弓中心旋转 |
| 蓄力 | 拉开距离 | 拉开距离 → 旋转加速 |
| 被抓起 | 摘掉 `_ammoWhole`，归指针 | 挂上后保持 `_ammoWhole`，继续旋转 |
| 碰撞效果 | 撞击→膨胀→爆炸 | 撞击→和 m 一样的 `impact`（不爆炸） |
| 重力 | 作用在体中心 | 作用在环绕中心（= 旋转中心） |
| 停演 | 不停演（膨胀到 0.9s 爆炸） | 速度 < REST_V 持续 REST_T 秒 → 摘出 |

### 32.9 bombInfo 出口

新增 `o.mv2rs[]`：`{x,y,hw,hh,cx,cy,ammo,dx,ctl,flying,th,omega,rad,glyphs}`

### 32.10 验证

- `_gm_syntax ALL_OK: True`，CRLF=0
- md5 = `fdc3662a`（1659032 B）
- 回归 `fast` 档：**pass=89 flaky=0 fail=0 stale=0**
- 轨道探针 `_tmp_mv2r_diag.py`：`MV2R_DIAG_OK`（圆形轨道、半径 55px、ω=2.5 rad/s）
- 不爆炸探针 `_tmp_mv2r_launch.py`：`MV2R_LAUNCH_DIAG_OK`（detonateFlying 返回 0，mv²/r 存活）

### 32.11 #69 三角形密铺

用户反馈「不是 ▲▼ 交替的城墙式」，已 AskUserQuestion，用户选择「我来画图说明」。等图。

---

## §三十三 第十九批 / v5（承 #72 之后的迭代修缮轮）

**这一轮没有独立的用户原话块**（是 #72 落地后连续的自我修缮 + 用户口头反馈的混合轮），谱系只靠备份链留痕：

| 时刻 | 存档 | 体积 | 内容 |
|---|---|---|---|
| 16:21 | `_backups/index_20261008_pre-mv2r-fix2_20261008_162125.html` | 1659032 B | = §三十二 #72 末态 `fdc3662a` |
| 17:20 | `…pre-mv2r-fix2_172040.html` | 1659060 B | mv²/r 二次修缮 |
| 17:38 | `…pre-tri-fix_20261008_173824.html` | 1659060 B | 三角形密铺（#69）动手前 |
| 18:53 | `…pre-mv2r-fix3_20261008_185312.html` | 1659201 B | mv²/r 三次修缮 |
| 19:21 | `…pre-mv2r-fix4_20261008_192121.html` | 1659201 B | mv²/r 四次修缮 |
| 20:40 | `…pre-mv2r-fix5_20261008_204038.html` | 1660416 B | mv²/r 五次修缮 |
| 21:41 | `…pre-v6_20261008_214126.html` | 1662685 B | **v5 末态** `d73b6552` / 23115 行 |

★**这一轮的细节没有逐条留档**（当时未写 `FORK.md` 节）⇒ 若日后要追 v5 内部改了什么，只能靠**相邻备份逐支对差**，不要凭记忆断言。

---

## §三十四 第二十批 / v6（4 条 bug + 4 条删减，2026-10-08）

### 34.1 用户原话

> 「你这还是没有修好，还引发了更大的bug，你看这个挂载弹弓上怎么一直在弹弓上自己旋转，而且拖拽，
> 还是拖拽着那个公式，而不是中间 还有那个取消发射的，m和M取消发射后应该要恢复原来的大小啊，
> 而且你这雀食取消了，但我怎么也换不了了，我一拖那个字符，就自动识别挂着那个弹弓了，
> 搞一个取消发射的冷却期 还有你这里怎么还有哦91个回归测试？这只是一个小游戏，不需要像主文件
> 那么多的功能，像那些右键字符的功能都可以删掉，右键物体（方形，三角形，圆形那些建筑物体），
> 里面参数调节里面的单独调节的摩擦系数，空气阻力，弹性都不要了，只留一个质量调节 还有那些
> 关于器件的回归暂时也不用了，因为暂时这里也用不到那些器件」

### 34.2 四条修复

| # | 现象 | 真因 | 落地 |
|---|---|---|---|
| ① | 挂在弹弓上一直自己旋转 | `MV2R_BASE_OMEGA=2.5` 让 mv²/r **不蓄力也公转** | `MV2R_BASE_OMEGA 2.5 → 0` ⇒ 只留 `sl.pull × MV2R_PULL_OMEGA`，**不拉就不转** |
| ② | 拖拽的是"那个公式"，不是在拖中心 | 无蓄力时体被画在**叉口**而不是**弹弓中心** | `B.x=sl.rx, B.y=sl.ry`（抓握点 = 中心 = 体中心） |
| ③ | m/M 取消发射后**没恢复原字号** | 取消路径只清 `sl.load*`，没有逆 `upgrade()` | 新增 **`downgrade(d)`**（逆函数），取消发射路径里调 |
| ④ | 取消后"怎么也换不了了"（一拖就被识别挂上） | 取消时**没有任何冷却**，指针还在弹弓附近 ⇒ 立刻重新挂上 | `sl.cancelCD=0.5` + `tickLoad` 开头检查 + `pointerup` 也吞事件 |

★**④ 的第一次实现不成立**（见 §三十五 35.1）—— `0.5s` 是**纯时间下限**，实测只活 **0.42s**，而"一松手再一拖动"的典型耗时就在这个量级，所以用户说「我tm一松手，再一拖动它就又挂上去了」。**v7 才把它做成与手速无关的滞回。**

### 34.3 四条删减

| # | 删什么 | 落地 |
|---|---|---|
| ⑤ | 右键**字符**菜单 | `el.contextmenu` 只 `preventDefault()`（不再弹菜单） |
| ⑥ | W 体的 `frict / bounce / air` 单独调节，只留质量 | 参数区只留 `wmass`（删 `wfrict/wbounc/wair` 三行） |
| ⑦ | 器件相关回归 | 归档 **12 支**旧测试到 `_archived_tests/`（**32 → 20 支**） |
| ⑧ | 右键**建筑体**里的摩擦/空气阻力/弹性（只留质量） | 同 ⑥ |

**验证**：`_gm_syntax ALL_OK: True`；`_gm_probe.py GM_ALL_OK: True`。存档 `_backups/index_20261008_pre-v7_20261008_222854.html`（`40aa940c` / 1661627 B / 23107 行）。

---

## §三十五 第二十一批 / v7（mv²/r 全链复核 · 冷却期重做 · 体积账目，2026-10-08）

### 35.1 用户原话（3 条）

> 「关于mv²/r的bug都没有成功修复
> 你那个冷却期呢，我tm一松手，再一拖动它就又挂上去了，我的意思是冷却期内，不能被挂上去识别到
> 还有你删了这么多东西怎么还有1.6mb大小，这么大的是什么东西，不是让你删了这么多吗，你是不是还残留着很多静态代码没有删除？」

★**第 2 条把口径钉死了**：不是"冷却期内不能发射"，而是**「冷却期内不能被挂上去识别到」**——判据因此必须打在
`shotCandidate()` / `sl.loadWhole` / `sl.load` 的**"认不认"**上，而不是打在"能不能射出去"上。

### 35.2 ★★冷却期重做（本轮最贵的一条）

**旧实现为什么没用**（v6 的 `sl.cancelCD=0.5`）：

- 它只是**时间下限**，且实测只活 **0.42s**（`_tmp_v7_repro.py` R3 读数）；
- 用户的手势「松手 → 再拖动」典型耗时就在 0.4s 量级 ⇒ **冷却期在手回来之前就过完了**。

**新实现 = 时间下限 + 滞回半径，两道同时满足**（`game_mode/index.html` L19973-19978 / L20530-20552 / L20659-20660）：

```js
var CANCEL_CD=1.0;      // 取消发射后的最短冷却时间（秒）
var REARM_R=LOAD_R+60;  // 超过这个半径才算脱离弹弓（滞回上限，172px）
// sl 增 sl.cancelCD / sl.disarm / sl.pullRef
```

```js
if(sl.disarm){
  var _gp = /* 当前指针位 */;
  var _far = (!_gp) || (Math.hypot(_gp.x - slingScreenX(), _gp.y - sl.ry) > REARM_R);
  if(_far && !(sl.cancelCD > 0)){ sl.disarm = false; }   // ★两道同时满足才重新武装
}
```

取消路径（`tryLaunch` 的 `pull<16` 分支）写：`sl.cancelCD=CANCEL_CD; sl.disarm=true;`

★★**为什么必须加滞回**：只判时间的话，"冷却期一过、指针还停在弹弓口 ⇒ 立刻重新挂上"——这正是用户看到的
「一松手，再一拖动它就又挂上去了」。加了滞回后，**必须先把东西带离弹弓 172px** 才算重新武装，**与手速无关**。

**验证尺子 `_tmp_v7_cd.py`（新建，四臂）**：

| 臂 | 场景 | 结果 |
|---|---|---|
| A | 冷却期内**原地拖**（位移 ≤120 < `REARM_R`） | 不被识别 ✅ |
| B | 冷却期内先出 260px 再拖回 | 不被识别 ✅ |
| C | 冷却期走完 **且** 出 `REARM_R` | **必须**能重新挂上 ✅ |
| D | 同 A，但用 **mv²/r 公式体**（走指针位路径，最易失效） | 不被识别 ✅ |

读数：`cd ∈ [0.2, 0.9]` 期间「被识别为挂上的次数 = **0**」；`V7CD_FAIL = 无（0 条）`。

★★**探针自己踩的坑（值得记）**：D 臂第一次**假红**（`cd=-0.0`，报「取消前 kind=None」）——因为前置的 A/B/C
三臂**都走了取消发射**，各自留下 1.0s 冷却期，D 的前置动作被**上一臂**的冷却期挡住。修法 = 加 `wait_armed()`
（等 `sl.disarm===false && sl.cancelCD<=0`）。**这个假红本身就是冷却期生效的旁证。**

### 35.3 mv²/r 全链复核（`_tmp_v7_mv2r2.py`）

| 判据 | 读数 |
|---|---|
| 出生静止 | ✅ |
| 圆心 = 弹弓叉口 | ✅ |
| 挂上瞬间相位对齐 | 偏差 **0.001 rad** |
| 瞄准预览**非竖直** | 预览点 x 跨度 **678.6** |
| 拉起来会转 | ω = **3.92 rad/s**，轨道半径极差 **0.09 px** |
| 收回即停 | ω = **0.0000** |
| 发射后真飞出去 | 体世界 x 最远 **2890.4** |
| 落地停演后自清 | ✅（见 35.4 的时长口径） |
| **打到塔** | `stats.impacts 0→2~3`、`stats.smashed 0→1` |

探针总判定：**`V7B_FAIL = 无（0 条）`**，`pageerrors = 0`。

### 35.4 ★★本轮两条"尺子自己选错参数"的假红（都不是产品 bug）

**（a）R6「45° 瞄塔 impacts 0→0」——尺子选错了发射参数**

用 `_tmp_v7_r6traj.py`（新建：逐帧记**体的世界 (x,y)** + **塔包围盒**）量清了：

- 塔包围盒（`_tower` 体并集，世界系）**x∈[1603.4, 1736.3]、y∈[379.2, 717.7]、n=10**；`towerCenterX()=1669.9`
- 45° 满拉初速 ≈ **1697 px/s**，抛物线顶点 **y≈−73** ⇒ **比塔顶 y0=379.2 还高约 450px**
- 实测整条轨迹 x∈[70.6, 2696.9]、y∈[−91.8, 684.8]；落在塔 x 区间的 11 帧里 y∈[−61.7, −1.3] —— **全在塔顶之上**
- 换成 **20° 平射**后：塔 x 区间内最小 y = **473.4**（塔顶 379.2，落在命中带内）⇒ `impacts 0→3`、`smashed 0→1`

⇒ **产品没问题，是"45° 从塔顶上飞过去"**。这条已回灌进 `_tmp_v7_mv2r2.py` 的 R6 段（改 20° 平射）。

**（b）R5「发射后真的飞出去」+「落地停演后自清」假红 —— 夹具静不定 + 等待时长不够**

- **静不定**：v7 的发射**起点 = 公式此刻在圆周上的位置**（`B.x = sl.rx + Rk·cos(spin)`），会随松手瞬间的相位在
  **±120px** 内抖动；相位一旦落到轨道最低点，起点被 `tryLaunch` 夹到**离地 2px**，向下分量让每个子步都触发地面规则
  （`gvx *= 0.35`）⇒ 曾只挪 630→800px。
  **修法**：夹具改用 **45° 拉弓**（`dy>0 ⇒ vy<0`，向上，不贴地）⇒ 体世界 x 最远 **2856–2890**。
- **时长**：45° 抛物线要**飞 2.2s 才落地**，落地后还要静止满 `SHOT_REST_T=3.0s` 才爆开自清 ⇒ 自清时刻 ≈ **5.2s**。
  旧夹具（向下射）几乎立刻落地，3.78s 就够 ⇒ 换夹具后**等待上界必须放到 9.0s**（并加 `if nShots==0: break`）。

### 35.5 ★★9 支探针的「展开写法」修缮（既有陈旧，非本批引入）

`TRAY_LOCKED=true`（第十五批 ② 用户拍板「托盘常关 + 点不开」）起，`#panelToggle` 的点击路径**被产品故意锁死**
（`togglePanel()` 开头 `if(TRAY_LOCKED)return;`）⇒ 探针里「点把手展开面板」这条路径**永远打不开**，
面板留在 **y≈−236 屏外**，探针**静默空转**（表现是 `AssertionError: m 没挂上弹弓`）。

**6 支原本假红**：`_gm_q_jitter.py` / `_gm_q_loadscreen.py` / `_gm_q_massimp.py` / `_gm_q_restshown.py` /
`_gm_q_smashshot.py` / `_gm_q_traj.py`；**另 3 支一并修好**：`_gm_q_build.py` / `_gm_q_fill.py` / `_gm_q_trashdrag.py`。

统一改法（**直接摘类 == 展开**，与其余探针写法一致）：

```python
if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
    # ★★TRAY_LOCKED=true 起 `#panelToggle` 被产品故意锁死 ⇒ 直接摘类 == 展开
    pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
    pg.wait_for_timeout(400)
```

★**这 5 支的 rc=1 在改前基线 `_tmp_v7_reg_base/` 里同样存在** ⇒ 属**既有陈旧**，不是本批引入。

### 35.6 回归（L071 双版本标定法）

- **改后**：`_tmp_v7_reg.sh`（21 支 + `_gm_probe.py`）→ `_tmp_v7_reg/`
- **改前**：`_tmp_v7_reg_base.sh`（同 21 支，`--url` 指向 `_backups/index_20261008_pre-v7_*.html` = v6）→ `_tmp_v7_reg_base/`
- ★★**逐支对照结论修正**（本条推翻了我上一轮的口头结论）：**20 支逐支一致**（含 `_gm_q_jitter` / `massimp` /
  `restshown` / `smashshot` / `traj` **5 支两边同 rc=1**），**1 支不同** —— `_gm_q_mc2.py`：
  - v6：`VERDICT: MC2_FAIL`（**P2** 运镜期间「mc² 并集中心 − 最近那颗 m」帧末间距极差 **10.5 px** > 上限 6.0）
  - v7：`VERDICT: MC2_OK`（同判据极差 **0.0 px**）；**P1 两边完全相同**（最小间隙 +28.6 px）
  - ⇒ 方向是**改善**（v7 顺手修掉了 mc² 运镜跟手漂移），**不是新增回归**。尺子 `_gm_q_mc2.py` mtime = 10-08 08:48，
    两轮都在 22:41 / 23:25 之后 ⇒ **同一把尺子，判定真变了**。
  - ★**可复现性已验**（`_tmp_v7_mc2rep/`，各跑 2 遍）：NEW **2/2 = OK**（极差 0.0）；BASE **2/2 = FAIL**（极差 10.5）
    ⇒ **确定性差异，不是 flaky**。
- 修缮后的 9 支另跑 `_tmp_v7_stale.sh` / `_tmp_v7_stale2.sh` ⇒ 全部转绿并打出真实读数。

### 35.7 ★体积账目（回答第 3 条「怎么还有 1.6MB」）

**总账（实测 `_tmp_v7_size2.py`）**：**1673018 B / 23224 行**

| 分块 | 字节 | 占比 |
|---|---|---|
| HTML + CSS | ~83800 | 5.0% |
| Matter.js 第三方库 | ~83700 | 5.0% |
| **主脚本** | **1497434** | **89.5%** |
| 尾块 | ~8300 | 0.5% |

**主脚本里是什么**（`_tmp_v7_dead.py` / `_tmp_v7_devsize.py`）：

| 类别 | 字节 | 占比 |
|---|---|---|
| **JS 注释**（5275 处） | **1012096** | **60.5%** |
| 注释合计（含 HTML/CSS） | 1037722 | **62.0%** |
| 玩法层（L19911 起，小游戏真正的逻辑） | 243391 | **14.5%** |
| 「继承/改写主项目」的那 85.5% | 1429627 | 85.5% |

**⇒ 结论：1.6MB 的大头是「注释 62% + 从主项目继承的器件/物理代码」，「活着的残留静态代码」几乎为 0。**
不是"没删干净"，而是**前几批的删减主要删的是子功能和 UI 入口，代码主体（注释 + 器件链）一直在**。

**删减预测**：

| 方案 | 结果体积 |
|---|---|
| 现状 | 1673018 B（**1.60 MB**） |
| 删**全部注释** | 635296 B（**0.61 MB**，−62%） |
| 再删**器件全套代码** | 438531 B（**0.42 MB**） |

**器件全套字节量**：

| 段 | 字节 |
|---|---|
| L14173..L15469 杆/绳/铰链/弹簧物理 | 95136 |
| L15469..L15608 R96 器件 | 12165 |
| L15608..L16561 R131 柔性绳 | 64522 |
| L16561..L16960 R108 地面/墙面 | 24942 |
| **最宽候选 L14173..L16960** | **196765（11.8%）** |
| 窄口 L15469..L16960 | 101629（6.1%） |

★**可删性证据**：**玩法层对器件的引用 = 0**（`makeRod` / `TOOL.dev` / `spring` / `hinge` / `spawnDevice` 在玩法层全 **0** 次）。

**「已删功能」的残留盘点**（区分活代码 vs 只在注释里的删除记录）：

| 标识 | 活代码处数 | 注释处数 |
|---|---|---|
| `PHYS_MODE` | **0** | 20 |
| `springRailRelaxed` | **0** | — |
| `springRotTargetHigh` | **0** | — |
| `chainFill` | **0** | — |
| `penJoin` | **0** | — |
| `fillClearAll` | **0** | — |
| `syncModeUI` | 4 | — |
| `annihBody` | 6 | — |

⇒ **这些"已删功能"只剩注释里的删除记录，活代码干净**。仍活着的 `syncModeUI`(4 行) / `annihBody`(6 行) 是**主项目共用件**，单删有回归风险。

### 35.8 记账

- `_gm_syntax.py` → `ALL_OK: True`（block1 `@142744 len=1022296` OK）
- 产品 md5 = **`5e3d2902f41dcd98674a4cdd1790b7e8`**（1673018 B / 23224 行）
- 本批备份：`_backups/index_20261008_v7_final_20261008_233404.html`（同 md5）；动手前 = `…pre-v7_20261008_222854.html`
- 本批新建探针：`_tmp_v7_mv2r2.py`（主力）/ `_tmp_v7_cd.py`（冷却期四臂）/ `_tmp_v7_r6traj.py`（弹道 + 塔包围盒）/
  `_tmp_v7_size2.py` / `_tmp_v7_dead.py` / `_tmp_v7_devsize.py` / `_tmp_v7_reg.sh` / `_tmp_v7_reg_base.sh` /
  `_tmp_v7_stale.sh` / `_tmp_v7_stale2.sh`

### 35.9 遗留（等拍板）

1. 是否**删注释**（−62% ⇒ 0.61 MB）
2. 是否**移除器件代码**（再 −11.8% ⇒ 0.42 MB）—— 玩法层引用为 0，但**主项目共用件**要逐个确认
3. `psize=32`（25 块）档 **10 块凭空消失**
4. 「细高竖列会倒」

---

## §三十六 第二十二批（v7 追加反馈：mv²/r 两条现象逐条实测 · 2026-10-08）

### 36.1 用户原话（对我上一轮提问的选择）

> 「拖动时抓的不是中心, 挂上后挂点会自己一直围着弹弓旋转」

### 36.2 ★★第一步是**先证明哪条复现**，不是直接改

新建 `_tmp_v7_sym.py`（只读探针，五臂）。★★**第一版探针整轮读数作废**（留档教训）：

- 我只等了"`__game` 存在"就开跑 ⇒ 相机还在开机运镜（intro→towerhold→back→play），
  叉口屏幕 x = **−712.5**（play 态应为 **700**）。
- 于是"字形并集中心漂移 **1216.7px**"「跟手比 **1.184**」全是**相机在动**，
  **判据挂到了相机上**（L044「该红的没红/不该红的红了先审尺子」）。
- 修：① 开机等 `|forkX − 700| < 2`；② 判据一律用**相机无关量** ——
  `orb.spin` / `B.th` / `(字形并集中心 − 圆心)` / **世界系**位移。

### 36.3 实测读数（当前代）

| 臂 | 判据 | 实测 | 结论 |
|---|---|---|---|
| P1 | 默认态静置 2.4s 不自转 | `spin` 漂移 **0.00000**、`B.th` 漂移 0.00、(字形−圆心) 漂移 (0.0, 0.0) | ✅ |
| **P2** | **挂上弹弓、零蓄力静置 2.4s 不自转** | `spin` 漂移 **0.00000**、ω=0、圆心离弹弓锚点 **0.0px** | ✅ **当前代复现不出来** |
| **P3** | **按"看得到的那个圈的圆心"能抓起** | 按下点离圆心 **120.1px = `orb.R`** ❌ ⇒ 改后：圆心世界位移 **150.0px**、跟手比 **1.000** | ❌→✅ |
| P3n | 负对照：按圆盘外（R+40=160px）不许抓起 | 圆心位移 **0.0px** | ✅ |
| P4 | 跟手比 | **1.000** | ✅ |

⇒ **用户说的「拖动时抓的不是中心」完全成立且已定位；「挂上后自己围着弹弓旋转」在当前代测不出来。**

### 36.4 真因与修法（1 处 Edit，`cv.pointerdown` 的命中扫描 L7209 段）

旧代码（第十八批加的）：

```js
if(B._ammoMv2r&&B._orbitCx!=null){            /* ← 两个洞都在这 */
  var _odx=pointer.x-B._orbitCx,_ody=pointer.y-(B._orbitCy||0);
  ... 方框判定 ...
}
```

| 洞 | 后果 |
|---|---|
| ① 前提 `B._orbitCx != null` **只在挂上弹弓时才成立**（由 gameTick 的 mv²/r 蓄力支路写入） | **默认态（这颗还没挂过弹弓）根本没有这块命中区** ⇒ 只能抓到字母 —— 正是"抓的不是中心" |
| ② `_orbitCx/_orbitCy` **从不清理** | 挂过一次再拖走，命中区**留在旧弹弓锚点上** = 幽灵命中区（在空处按一下把远处的体抓走） |

**修法**（口径全状态通用，见 `orbGeom`）：

```js
if(B._ammoMv2r&&B.orb&&!B._shotBody){
  var _oR=B.orb.R||120;
  var _ocx=B.x,_ocy=B.y-_oR;                 /* 可见圆的圆心：挂上时 B.y=sl.ry+R ⇒ 正好落回 (sl.rx,sl.ry) */
  if(Math.hypot(pointer.x-_ocx,pointer.y-_ocy)<=_oR+10)hit=B;
}
```

- 可见圆的圆心恒为 `(B.x, B.y − R)` ⇒ **挂不挂弹弓都成立**，不再依赖 `_orbitCx`（顺手消掉幽灵命中区）。
- 判据用**圆盘**（半径 `R+10`）而不是方框：用户要抓的是"中间那个圈"。
- **不碰 `.char` 那条入口**：按在字母上时本监听收不到事件（`.char` 自己吃掉 pointerdown，R131-59）
  ⇒ 字母仍走 `gdDown` 的 `d.body` 分支，两条入口互不抢占。

### 36.5 回归（L071 双版本标定法，同一套**已修缮**的尺子）

- **改前** = `_backups/index_20261008_v7_final_20261008_233404.html`（`5e3d2902`）→ `_tmp_v7sym_base/`
- **改后** = 当前 `index.html`（`62fef063`）→ `_tmp_v7sym_new/`
- 跑法：`_tmp_v7sym_reg.sh <OUT> [--url <URL>]`（新建；串行、一支一份输出）
- ★★**逐支比对 rc + VERDICT：21 支全部一致，零新增回归**，且 21 支现在**全部 rc=0**
  （此前 rc=1 的 5 支已在上一轮修缮）。
- 内容差异只有**末位数字抖动**（如 `_gm_probe` J 段屏心极差 5.9→0.0px、
  `_gm_q_shotpos` gx 1556.43→1555.33、`_gm_q_smash` 前移均值 +33.4→+31.2），无一条判定改变。
- `_gm_syntax.py` → `ALL_OK: True`（block1 `@142744 len=1022993`）。

### 36.6 记账

- 产品 md5 = **`62fef06335a90a1b7e3ff88a0d092c99`**（1674359 B / 23237 行，+1341 B / +13 行）
- 改前备份：`_backups/index_20261008_pre-v7sym_20261008_234745.html`（`5e3d2902`）
- 新建探针：`_tmp_v7_sym.py`（五臂）/ `_tmp_v7sym_reg.sh`（双版本跑法）

### 36.7 遗留（等用户指认）

**「挂上后挂点会自己一直围着弹弓旋转」在当前代测不出来**（P2 全 0）。需要用户指认：
① 是**出生那颗** mv²/r，还是**自己手拼**的向心力公式？② 是挂上就转，还是**拉过一段之后**才开始转
（后者是设计：`ω = (pull − pullRef) × 0.02`，满拉 ≈3.4 rad/s）？③ 用的哪一版？
★**已列出的候选真因（未验证）**：hook 发生在**相机还在动**的时候 ⇒ `sl.pull` 取的是
屏幕系距离（`pointer.x − CAM.x`），`CAM.x` 每帧在变 ⇒ 指针不动而 `pull` 漂移 ⇒ ω 恒非零。
若用户确认，按这条做探针。

---

## 三十七、第二十三批：mv²/r「挂上后自己转」真因与修法（v7b）

### 37.1 起因

用户 v7 第 ② 条（承 §35.1）：「你看这个挂载弹弓上怎么**一直**在弹弓上**自己旋转**」。
§36.7 里我留了一条**未验证候选真因**（"相机还在运镜 ⇒ `sl.pull` 漂移"）并请用户指认。
★本轮**不等指认** —— 先把候选逐条否掉，再实测把真因钉死。候选本身是错的（见 37.2 表 #1）。

### 37.2 三条候选被逐一否掉

| # | 候选 | 否掉的依据 |
|---|---|---|
| 1 | 相机运镜 ⇒ `pointer.x − CAM.x` 漂移 | `pointer.x` 是 **getter**（`get(){return _pxRaw+CAM.x;}`，L22303 段）⇒ 与 `CAM.x` **何时**更新无关，恒等于 `_pxRaw`（`pointer.sx` 同源）。**代码自证不成立**。 |
| 2 | play 态相机仍在动 | 进 play 态的**前置条件**就是 `\|CAM.x − slingT\| < 2`（`stepCam` 内）⇒ 到 play 态时相机**已经到位**；此后 `CAM.target = camSlingTarget()` 是常数、不再动。 |
| 3 | `tickOrbs` 的背景自转（`o.spin += dt*0.8`） | v7 已用 `if(!B._ammoMv2r)` 挡死 ⇒ `_ammoMv2r` 的体**永不**自动转（实测 S0/S1 漂移恒 0）。 |

### 37.3 ★★真因（实测，新建探针 `_tmp_v7_spin.py`）

**改前** `ω = (sl.pull − sl.pullRef) × MV2R_PULL_OMEGA(0.02)`，其中

- `sl.pull` = **指针到弹弓的绝对距离**（每帧重算）
- `sl.pullRef` = **挂上那一帧的绝对距离**（一次性快照）

⇒ 指针**停在**比挂上点更远处（**完全不动**）时，`_spinPull` 恒为一个**正值** ⇒ **ω 恒定 ⇒ 匀速永转**。

实测读数（1400×900、play 态、叉口屏幕 `(700,588)`、`pullRef=95.7`）：

| 臂 | 指针状态 | pull / pullRef | ω | 3.0 秒 `orb.spin` Δ | 判定 |
|---|---|---|---|---|---|
| S1 挂上后停住 | 不动 | 0.0 / 95.7 | 0.00 | **0.00000** | OK |
| **S2 拖远 200px 后停住** | **完全不动** | 200.0 / 95.7 | **2.09** | **4.31039** | **FAIL** ← 真因 |
| S3 拖回叉口后停住 | 不动 | 0.0 / 95.7 | 0.00 | 0.00000 | OK |

★ S2 里指针**一动不动**而公式转了 4.31 rad（0.69 圈）——**这就是用户说的「一直自己旋转」**。

★★**为什么上一版 `_tmp_v7_sym.py` 的 P2 测不出**（尺子教训）：那支探针的载荷是
「挂上 → **停住**」，`pull` 全程恒定 ⇒ `_spinPull` 必然 0 ⇒ **必然测不出**。
**缺的不是精度，是那个动作**：真人的手在"挂上"之后**还会继续拉一段**（瞄准/换向），
而 `pull` 就从挂上点一路涨上去。⇒ **判据设计要先问"用户的手在这段时间里做了什么"**。

### 37.4 修法（用户 v7 唯一可推的语义 = **手停即停**）

新口径：

```
ω = sl.handV(px/s) × MV2R_HAND_OMEGA × (1 + max(0, pull − pullRef) × MV2R_PULL_GAIN)
```

- `sl.handV` = **本帧指针屏幕位移 / dt** ⇒ 手不动时**恒为 0** ⇒ **绝不自己转**；
- 蓄力只当**增益** ⇒ 保留用户 v6 要的口径「弹弓蓄力越大，旋转角速度越快」；
- 零点仍是 `pullRef`（挂上帧的拉距）⇒ "刚挂上"增益 = 1 且 handV = 0 ⇒ **静止**；
- ★**发射初速完全不吃这套**：`sl.pull` 的口径与用法**一个字节没动**（`tryLaunch` 照旧读它）。

改动 5 处（**全部 Edit 逐条**，未手写整文件）：

| # | 位置 | 内容 |
|---|---|---|
| 1 | 常量区 | 新增 `MV2R_HAND_OMEGA=0.004`（手速 500px/s ⇒ 2.0 rad/s）、`MV2R_PULL_GAIN=0.006`（拉满超出挂上点 ~200px ⇒ ×2.2）；`MV2R_PULL_OMEGA` 标注**停用**并留档旧口径 |
| 2 | `sl` 初始化 | 新增 `pgx:null, pgy:null, handV:0` |
| 3 | `tickLoad()` → **`tickLoad(dt)`** | `dt` 是 `gameTick` 内的**局部** `var`，`tickLoad` 看不到 ⇒ 只能走参数；调用点仅 1 处 |
| 4 | `tickLoad` 的 mv²/r 每帧分支 | 算 `sl.handV`；**挂上帧把速度基线重置到该帧指针位**（否则"挂上"这个动作本身——指针从公式位置一路拖到弹弓——会攒出一个巨大 `handV` ⇒ 刚挂上就凭空转一圈） |
| 5 | `gameTick` 的旋转段 | 驱动量由 `pull − pullRef` 换成 `handV × 增益` |

### 37.5 双版本标定（L071 口径）

| 版本 | md5 | S2「手停 3.0s」Δ | S2「手在动」Δ |
|---|---|---|---|
| 改前 `_backups/index_20261008_pre-v7b_20261009_000549.html` | `62fef063` | **4.31039**（FAIL） | 0.22710 |
| 改后（当前 `index.html`） | `97e18d70` | **0.00000**（OK） | 0.95300 |

- ★"手在动"两版都 >0 ⇒ **旋转功能没被改死**（这是必须有的负对照，否则"不转"也可能只是"彻底坏了"）。
- ★改后**转得更多**（0.953 vs 0.227）是因为驱动量换成了"手速 × 增益"，而 `pg.mouse.move`
  分步 16ms 走 200px 的等效手速 ≈ **1000px/s**，**高于真人**（约 300~800px/s）
  ⇒ **真人手感会明显慢于这个读数**。两个旋钮就是为调手感留的。
- 探针自身修了两处**尺子自己的错**（留档）：
  ① 抓取点写成 `世界 + CAM.x`（应为 `−`）⇒ 落到屏幕外 −838px、**什么都没抓到**、整轮空转；
  ② 自洽断言还挂着**旧口径** `(pull−pullRef)×0.02` ⇒ 新口径下 S2 报 20/20"不自洽"（假红）。

### 37.6 回归（L071 双版本）

- **改前** = `_backups/index_20261008_pre-v7b_20261009_000549.html`（`62fef063`）→ `_tmp_v7b_base/`
- **改后** = 当前 `index.html`（`97e18d70`）→ `_tmp_v7b_new/`
- 跑法：`_tmp_v7sym_reg.sh <OUT> [<URL>]`（21 支；串行、一支一份输出）
- **结论：21 支 rc 全 `0`、VERDICT 全一致 ⇒ 零新增回归**（跑 9 分 40 秒）。
- ★**读数差异全部在"物理仿真抖动"量级**，逐条核过、与本批改动无关：
  · `_gm_probe` J 段屏心极差 **4.10px**（改前 0.0px）—— ★它的判据是 **≤12px**（`_gm_probe.py:403`），
    且这支在历轮本就在 **0.0~5.9px** 之间抖；follow 态下 `tickLoad` 第一句就 return
    （`CAM.mode!=='play'`）⇒ `sl.handV` 根本不更新 ⇒ **结构上与本次改动无关**。
  · `_gm_q_jitter` 稳态 x `1485.714` vs `1485.670`（判定：后 2/3 段极差 0.000 两版一致）
  · `_gm_q_massimp` v1 `620/620/295/-241` vs `620/620/296/-240`（`MASS_EFFECT: True` 一致）
  · `_gm_q_shotpos` gx `1555.34` vs `1555.45`（`POS_OK` 一致）
  · `_gm_q_smash` 第二列前移均值 `+38.2` vs `+39.0`、第一列 `−41.8` vs `−54.2`（存活 4/5、5/5 一致）
  · `_gm_q_traj` v1 `542` vs `543` / v1x `72` vs `73`
- ★**结论**：所有 VERDICT 与"存活/方向/是否消失"这类**离散热数据**两版完全相同，只有连续量在
  末位抖动 ⇒ 判定无一条改变。
- ★改前已做**冲突普查**（有证据那部分）：没有任何在册探针断言 `pullRef` / `orbitOmega` /
  `orb.spin` / `MV2R_PULL_OMEGA`；读 `pull` 的 5 支（`_gm_probe` / `_gm_q_bodyframe` /
  `_gm_q_loadscreen` / `_gm_q_restreuse` / `_gm_q_shotpos`）读的都是**我没动**的 `sl.pull`
  ⇒ 结构性零冲突。
- `_gm_syntax.py` → `ALL_OK: True`（block1 `@142744 len=1025722`）。

### 37.7 记账

- 产品 md5 = **`97e18d70ee9d7a61b58540b3e453cece`**（1678910 B / +4551 B）
- 改前备份：`_backups/index_20261008_pre-v7b_20261009_000549.html`（`62fef063` / 1674359 B）
- 新建探针：`_tmp_v7_spin.py`（六臂：S0 默认态 / S1 挂上停住 / **S2 拖远** / S3 拖回 / S4 发射 / S5 残弹回收）

### 37.8 遗留（等用户手感/指认）

- **两个手感旋钮待校准**：`MV2R_HAND_OMEGA=0.004`、`MV2R_PULL_GAIN=0.006`。
  用户试过之后一句"太快/太慢/再灵敏点"即可调，**只动这两个数**。
- ★**语义若不符**：若用户其实想要"拉到位就持续转（离心机效果）"，把 37.4 那句换回
  `ω = max(0, pull − pullRef) × 常数` 即可 —— 备份在手、改动是**一处**。
- 其余承 §36.7：`psize=32`（25 块）档 10 块凭空消失；「细高竖列会倒」。

---

## 三十八、注释外移（2026-10-09，v7g 四 bug 修完之后）

### 38.1 做了什么

把 `index.html` 里 **≥10 行的纯注释块**（**269 块 / 4836 行 / 448,552 B**）**整块原文一字不改**
搬进本目录新建的 **`NOTES_MOVED.md`**，产品原位只留**一行指针**：

    /* ★[外移 NM-0123] 原 L17920-17993（74 行）→ NOTES_MOVED.md ｜ 首行：★★第十四批 ①… */

| 项 | 改前 | 改后 |
|---|---|---|
| md5 | `f4257c8024120519ae22ad5c7764a982` | **`0083727ec6154060fb981ea9586a0f3d`** |
| 行数 / 字节 | 23460 / 1,691,153 | **18893 / 1,242,601**（−448,552 B / −26.5%） |
| 注释（块口径） | 1707 块 / 9519 行 / 1,001,338 B（59.2%） | 1707 块 / **4952 行 / 552,786 B（44.5%）** |
| **≥10 行的块** | **269 块** | **0 块**（搬干净，且幂等） |
| 改前备份 | — | `_backups/index_20261009_pre-notemove_f4257c80.html` |

★**为什么不是删、也不是摞进 FORK.md**：删注释不可逆，而把 488 KB 摞进 345 KB 的 FORK.md
会让"game_mode 权威文档"整份不可读 —— 与"瘦身"的初衷正好相反 ⇒ 单独建档 + 本节做指针。
★**锚点稳定**：NM 号按**原行号升序**分配（NM-0001 = 最靠上的那块），指针里同时留
**原 Lx-y**，所以以后行号怎么变都能按 NM 号或原行号搜回原文。

### 38.2 双重硬校验（都在写盘**之前**算完；任一不过 ⇒ 一个字都不写）

1. **唯一性**：每块按**行号切片**取出（天然唯一），再断言这段原文在文件里**恰好出现 1 次** ⇒ 269/269。
2. **执行内容一字未动**：`norm(strip_comments())` 前后 **558477 字符逐字节相等**；
   另用 `_gm_notetok.py <备份> <现文件>` 从**外部**再判一次 ⇒ **`NOTETOK_OK`**。
3. ★**端到端反演**（`_tmp_nt_verify.py`）：把新文件里的 269 个指针**按 NM 号换回存档原文**，
   重建结果 **1,691,153 字节 / md5 `f4257c80…`，与改前逐字节相同** ⇒ **`RESTORE_OK`**。
   ⇒ 这条比 ② 更强：不只"执行内容没动"，而是"**连注释都一字没动、且没有任何别的改动**"，
   且证明这次外移**可逆**。
4. `_gm_syntax.py` ⇒ `ALL_OK: True`；全量回归（25 支）⇒ 见 §38.5。

### 38.3 工具

`_gm_notemove.py`：`--min 10` / `--limit N`（只搬最大的 N 块）/ `--apply`（不给就是只报告）。
- **拒收「非自包含」块**（进入态或离开态不是 `code`，即块陷在更大的注释里 —— 那种块换成
  `/* … */` 指针会把外层注释提前闭合）—— 本次 **0 块被拒**。
- **幂等**：再跑一次报 `NOTEMOVE_IDENT`（指针只有 1 行，够不着 `--min 10`）。
- ★踩过的两个坑（都是**校验在写盘前拦下的**，记下来免得重犯）：
  ① `find_blocks()` 里把 `stripped`（**整串**）当**行数组**用 ⇒ 块数 748（正确 1707）、
     挑出的"块"其实是随机代码行；是**校验②判 token 流少 2417 字符**把它挡住的。
  ② 指针计数的期望值必须写成「**原本就有**的指针 + 本次新增」；只写 `len(entries)`
     会让复跑假红（`NOTEMOVE_DIFF`）。

### 38.4 ★顺带坐实的一条尺子教训（`_gm_q_camhandoff.py` 恒红，**不是产品回归**）

v7g bug② 落地后本支**恒红**，且**改前备份 `5c794a0d` 同样红**（3/3）⇒ 先判"不是回归"，再查载荷：

    竖直下拉（老默认 --dx 0）⇒ 指针 x 正好 = 弹弓屏幕 x
    ★但 tryLaunch 的 dx 取 loadPos().x − slingScreenX()，而**字符路径**的 loadPos()
      读的是**字形渲染后的 DOM 中心**（glyphScreenOf → getBoundingClientRect），**不是指针**
    ⇒ 实测 sl.pdx = **+0.2**（同时 CAM.x 漂移 0.00，排除相机）
    ⇒ 撞上 bug② 的**严格** `dx>0` 门 ⇒ 走取消支路（cancelCD=1.0 / disarm=true / lastLaunch=null）
    ⇒ 一发都没出去 ⇒ H1..H4 全红、时间线只剩一行

修法在**载荷侧**：`--dx` 默认 **0 → −24**（与 `_gm_q_shotpos`/`_gm_q_ammo` 那批"松手点在
弹弓左边"同一姿态），并让探针在「这一发没触发」时**自己打印原因**（cancelCD / disarm / sl.pdx）。
★**不许放宽 H1..H4 阈值来遮** —— 这与「最贵的尺子教训」同类：**缺的不是精度，是那个动作**。
诊断脚本 `_tmp_ho_diag.py --tag d1`。

### 38.5 全量回归

25 支全部 `rc=0` + `_gm_probe.py` `GM_ALL_OK: True`；`_gm_q_camhandoff.py` 由
`HANDOFF_FAIL: H1,H2,H3,H4` → **`HANDOFF_OK`**（rest 2.59 / 清空 5.51 / 回 play 8.89）。
输出目录见 `OUT_v7g_20261009_003_notemove/`。




---

## 三十九、第二十五批 / v7h：mv²/r 六条反馈（2 bug + 4 需求，2026-10-09）

> ★本批**只动 `game_mode/`**（隔离铁律）；`../index.html` 一字节未碰。
> 用户当轮原话（一次给全，6 条）：见 `_gm_q_orbitctr.py` / `_gm_q_spinhandoff.py` /
> `_gm_q_navhold.py` / `_gm_q_meteor.py` / `_gm_q_restburst.py` 各自的文档头（逐条抄了原文）。

### 39.1 六条反馈 → 五个子目标

| # | 用户口径 | 产品落点 | 尺子 |
|---|---|---|---|
| ① | bug⑤「挂到弹弓上后拉长，表达式**一直位于弹弓的平衡位置**，不随拉点动」 | `gameTick` 挂载支路：轨道中心 = **拉点**（并把 `sl.pdx/pdy/pull` 回写） | `_gm_q_orbitctr.py` A*b |
| ② | bug⑥「**松手的一瞬间**旋转速度突然慢一截」 | 两期共用 `mv2rOmega()`；删 `tryLaunch` 里的 `orb.spin=π/2` 与 `clamp(±14)` | `_gm_q_spinhandoff.py` H1/H2 |
| ③ | 需求⑦「继续增加**拉紧时**旋转的速度」 | `MV2R_PULL_OMEGA 0.055→0.07`、`MV2R_SPIN_MAX 14→60` | `_gm_q_spinhandoff.py` H3 |
| ④ | 需求⑧「质量增大几倍 / 不易被反弹 / 一直持续往前 / 旋转的表达式作为碰撞箱不断开辟」 | `MV2R_KM=3.0`、`MV2R_KEEP=0.985`、`MV2R_SMASHKEEP=0.995`、`impact` 里 mv²/r **完全不碰法向**、`mv2rInkToBody()` | `_gm_q_meteor.py` M1~M4 |
| ⑤ | 需求⑨「左右切换按钮**切换时一直存在**，静止时另一边（点不了的）消失」 | `CAM.navSw` 过渡档；`navTick` + `navHitRect` **两处成对**放大谓词 | `_gm_q_navhold.py` N1/N2/N4 |
| ⑥ | 需求⑩「发射体在**一切稳定后 2 秒**就爆炸消失」 | `MV2R_REST_T=2.0`（`m/M` 仍 `SHOT_REST_T=3.0`） | `_gm_q_restburst.py` R1~R4 |

### 39.2 逐条真因（都是**实测**定的，不是推理）

- **bug⑤ 真因**：挂载支路原来把轨道中心钉死在 `sl.rx/sl.ry`（弹弓锚点）⇒ 拉点走多远、
  圆心都不动 ⇒ 表达式看起来"留在平衡位置"。
- **bug⑥ 真因（两条同时存在，缺一不可）**：
  ① 挂载期 ω = `MV2R_BASE_OMEGA + pull·MV2R_PULL_OMEGA`（**不封顶**），发射时再
     `clamp(·, ±14)` ⇒ 拉 300px 时 **16.185 → 14.000**，一步掉 2.185 rad/s；
  ② `tryLaunch` 里 `WB.orb.spin=Math.PI/2` **重置相位** ⇒ 松手当帧相位凭空跳
     （实测 **13.96984 rad ≈ 2.2 圈**，同帧序正常量级只有 0.278 rad）。
- **需求⑧ 真因**：改前 mv²/r 与 `m` 走**同一条**通用分支 ⇒ `km = shotMassShare('m') = 1.0`
  + 镜面反射（`SHOT_BOUNCE=0.35`）× `SHOT_KEEP=0.62` ⇒ 撞两下就停、第二下直接弹回来
  （实测负对照 `v1x = [1147, **−246**]`）。
- **需求⑩ 真因**：mv²/r 复用 `SHOT_REST_T=3.0` ⇒ 实测 **3.0005 s**。

### 39.3 ★★★v7h 自己引入的回归（改后复核时抓到，已修 + 已立尺子）

**症状**：飞行期表达式**不再绕体公转**（`orb.gx/gy` 冻结，实测首 = 末 = −117.5）。

**真因链**（取证脚本 `_tmp_v7h_whosplice.py`，Proxy 抓 `delete k=11` + `length 12→11`）：

    v7h 把挂载位姿摆成「可见圆心 = 拉点」⇒ 体恒在拉点**下方 R(=120px)** 处
    ⇒ 300px 下拉时体已在 groundY 之下 ⇒ 松手当帧 B.vy = −1200（|vy| > SHATTER_SPEED=1100）
    ⇒ stepPhysics 末尾 walls(B) 走地面安全网 shatterIfFast(1200)
    ⇒ shatter(B,'split') 首行 bodies.splice(i,1) **把体从 bodies 摘掉**
    ⇒ tickOrbs 只遍历 bodies ⇒ 飞行期 orb.gx/gy 冻结 ⇒ 表达式不绕体公转
    （栈：shatter ← shatterIfFast ← walls）

**修法（v7h-fix，`stepPhysics` 首段一个守卫）**：

```js
if(B._shotBody&&B._shotBody.mv2r)continue;   // 体**仍留在 bodies**，只跳过主循环的重力/积分/撞墙
```

★为什么不是"从 `walls` 里摘"：`tickOrbs` 要靠 `bodies` 才刷 `orb.gx/gy` ⇒ **体必须留着**，
只是运动全权交给 `stepBodyShot`（它每帧用 `mv2rInkToBody` 写回）。★范围**只限 mv²/r**。

### 39.4 v7g → v7h 的**完整**改动清单（行级 diff 实测：26 个差异块 / +167 行 / −26 行）

第一块是 39.3 的**守卫**（`index.html` L6434-6445 注释 + L6446 那一行）；其余 25 块：

| B 行区间 | 内容 |
|---|---|
| L16740 | `MV2R_PULL_OMEGA` 0.055 → **0.07** |
| L16742 | `MV2R_SPIN_MAX` 14 → **60** |
| L16744-16788 | 新增 `MV2R_REST_T=2.0` / `MV2R_KM=3.0` / `MV2R_KEEP=0.985` / `MV2R_SMASHKEEP=0.995` / `mv2rOmega()` / `mv2rInkToBody()` |
| L17033 | `tryLaunch` 新增 `_inkx/_inky`（墨迹起点 = 碰撞点） |
| L17036-17037 | `_R/_Rk` 拆开算 |
| L17039-17047 | 起跳圆心 = **拉点**（`p.x+CAM.x, p.y`）；**删掉** `WB.orb.spin=Math.PI/2` |
| L17049-17050 | 出生别陷地里 + `mv2rInkToBody(WB,_inkx,_inky)` |
| L17066-17069 | `WB._spinOmega=WB._orbitOmega`（**不再二次 clamp**） |
| L17076-17080 | `WP.gx=_inkx; WP.gy=_inky`（碰撞箱 = 墨迹点） |
| L17250-17255 | `stepBodyShot` **子步内**同步墨迹点（力臂口径） |
| L17297-17300 | 帧末反解（`mv2rInkToBody`）／其余体仍 `B.x=P.gx` |
| L17309-17314 | 停演时长改走 `MV2R_REST_T` |
| L17614-17617 | `km=(P&&P.mv2r)?MV2R_KM:shotMassShare(P)` |
| L17656-17666 | `impact` 新增 `P.mv2r` 支路：**完全不碰法向** + 小折（见 `MV2R_KEEP/SMASHKEEP`） |
| L18281-18282 | `case 'play'` 到位 ⇒ `CAM.navSw=null` |
| L18293-18298 | follow 档镜头目标改跟 `B._ocx`（**弹丸本体**，不是公转的墨迹点） |
| L18348 | `towerhold` 到位 ⇒ `CAM.navSw=null` |
| L18501-18513 | `gameTick` 挂载支路：轨道中心 = 拉点 + 回写 `sl.pdx/pdy/pull` |
| L18518-18519 | 挂载期 ω 走 `mv2rOmega(_pullSm)` |
| L18581-18586 | `navHitRect` 同口径放大（`_trans`） |
| L18612 / L18615-18618 | 两个按钮回调各自置 `CAM.navSw='r'/'l'` |
| L18629-18642 | `navTick` 两档口径（`_trans` 过渡档两侧都在） |
| L18723-18729 | `__game` 导出 `MV2R_*` + `mv2rOmega` |

### 39.5 ★本批新增的 5 把尺子（全部 L071 双版本标定：正臂 OK + 负对照 BAD）

| 尺子 | 判据 | 正臂实测 | 负对照实测 |
|---|---|---|---|
| `_gm_q_orbitctr.py`（**整篇重写**） | A*b 可见圆心 = 指针（世界，取自浏览器 `pointermove`，反自证）<br>A*c 飞行期墨迹不冻结<br>A*d 拉距随指针摆（支撑读数） | `ORBITCTR_OK`：三臂 A*b 全 **0.00px**；A*c **38.92/38.76/43.79**px；A*d 摆 367.7px；孤儿帧 0 | `CAL`（pre-v7h）`ORBITCTR_BAD`：A*b **367.70px**（圆心钉在 `x=170 y=588`）<br>`CALGUARD`（v7h 无守卫）`ORBITCTR_BAD`：孤儿帧 **42~43** |
| `_gm_q_spinhandoff.py`（新建） | H1 交接比 \|ω_飞/ω_挂 − 1\| ≤ 0.08<br>H2 跨松手帧 \|Δspin\| ≤ 1.20 rad<br>H3 挂载末段 ω ≥ 18.5 | `SPINHANDOFF_OK`：**1.0045** / **0.34854** rad（同帧序正常 0.32920）/ **20.9680** | `CAL` `SPINHANDOFF_BAD`：**0.8488** / **13.96984** rad（≈2.2 圈）/ **16.5564** |
| `_gm_q_navhold.py`（新建） | N1/N4 静止档只留能点的那侧（★N4 必须读到**结构稳态** `mode=towerhold && navSw=null`，见 39.6-4）<br>N2 过渡档两侧恒在**且点得到**（`elementFromPoint` 命中测试） | `NAVHOLD_OK`：静止 play `canR=T canL=F`；静止 towerhold `canR=F canL=T`；滑行 **272** 帧、不合格 **0** | `CAL` `NAVHOLD_BAD`：滑行 **408** 帧**全部** `R0 L0` |
| `_gm_q_meteor.py`（新建） | M1 `km=3.0`（绝对量）<br>M2 `v1x` 全正 + `v1/v0 ≥ 0.97`<br>M3 连撞 ≥3 块且末条仍 ≥200px/s<br>M4 `maxPen ≤ 8px` | `METEOR_OK`：4 条命中 `km=[3,3,3,3]`、`v1x=[1584,1577,1569,1561]`、`v1/v0≈0.995`、末条 1651、`maxPen=5.32` | `CAL` `METEOR_BAD`：2 条 `km=[1,1]`、`v1x=[1147,**−246**]`、`v1/v0=[0.7203,0.2173]` ⇒ M1/M2/M3 红 |
| `_gm_q_restburst.py`（新建） | R1 停住→消失 ≈ `MV2R_REST_T`<br>R2 「稳定后」才计时（起点 sp<40 且距采样起点 ≥10 帧）<br>R3 `SHOT_REST_T` 仍 3.0 且 `MV2R_REST_T` 是 2.0<br>R4 体被 `killBody` + 粒子抬升 | `RESTBURST_OK`：**2.0015 s**；计时起点 sp=38.51；粒子 0→14 | `CAL` `RESTBURST_BAD`：**2.9996 s**（走 `SHOT_REST_T`）⇒ R1/R3 红 |

★**L071 的核心**：每条判据都有一条**能把它打红**的负对照，且负对照**必须报 BAD**
（不是 INCONCLUSIVE）—— 五条全部满足。负对照来源：
`CAL` 统一用 `_backups/index_20261009_v7g_0083727e_pre-v7h.html`（md5 `0083727e…` / 1242601 B）；
`CALGUARD` 用 `_backups/index_20261009_v7h_a8ecea81_pre-shotguard.html`（md5 `a8ecea81…` / 1254587 B）。

### 39.6 ★本批新踩的量尺坑（四条，都已修）

1. **跨帧**：`_gm_q_orbitctr.py` 第一版 A*c 写成「`orb.gx/gy` 到圆心的距离 = Rk」⇒ 两端都红
   （实测偏 39.74/32.21/16.31 px）。真因：`orb.gx` 由 `tickOrbs` 在 `_frame0` 里算（**早于**
   `gameTick` 的挂载回写），`B.x/spin` 帧末读 ⇒ 偏差 ≈ `Rk·ω·dt` ≈ 42px。**换成末态绝对量**。
2. **暴露面**：同一支的采样器只遍历 `bodies` ⇒ 体被摘后**看不到它** ⇒ CALGUARD 报
   `INCONCLUSIVE`（0 帧）而不是 FAIL。修法 = 加 `orphan` 记录（`shots` 有代但 `bodies` 无体）。
3. **切片口径**：`_gm_q_navhold.py` 的 N2 原本按 `CAM.navSw` 切片 ⇒ 改前那版"根本没这个量"
   ⇒ 报"帧数不足"（尺子没接上）而非"用户看不到按钮"。**改成按 `CAM.mode ∈ {towerview, back}`**
   （两代同口径）。同支的 N3"反悔终点"在改前会因 `pointer-events:none` **点穿到画布**而假绿
   ⇒ 改用浏览器命中测试当独立真值、N3 降级为**只读数**。
4. ★★★**「等到 `mode` 就读」= 抢读到位那一帧**（`_gm_q_navhold.py` N4，**全量回归首跑暴露**）：
   * 现象：正臂报 `NAVHOLD_BAD: N4`（`静止 towerhold：canR=True canL=True ｜ navSw=r`），
     而同一臂的 N1/N2 全绿。
   * 先量后判（只读诊断 `_tmp_nav_lag.py` 逐帧）：
     ```
      135 | towerview  r     canR=T canL=T
      136 | towerhold  r     canR=T canL=T   <<< mode 已到位、navSw 还没清
      137 | towerhold  None  canR=F canL=T   <<< 稳态
     ```
   * 真因：调用序是 `navTick()` **早于**同帧 `stepCam()`，而清 `navSw` 在 `stepCam` 的
     `case 'towerhold'/'play': CAM.navSw=null;` 里 ⇒ **到位那一帧** `navTick` 已按"过渡中"
     把两侧都点亮；`canR=false` 要到**下一帧**才成立。`wait_mode('towerhold')` 正好停在
     帧 136 ⇒ **量尺抢读 1 帧**，不是产品回归（负对照 pre-v7h 的 N4 一直是绿的，可互证）。
   * 修法 = 加 `wait_steady(m, ms, settle)`：等**结构稳态**（`mode===m` **且** `navSw===null`）
     再补一个固定 settle（≈8 帧，让排在 `stepCam` 之后的 `navTick` 把 inline 样式写到位），
     **判据一个字不放宽**。
   * ★为什么不去等 `navInfo()` 报出目标状态：那会让"等"等于"判"，断言退化成**重言式**（永真）。
     只等与断言无关的结构条件 —— 这是本坑唯一正确的修法。
   * ★这类抢读**只有这一处**（已 grep 全部探针复核）：`_gm_q_build.py` 的 `wait_canL` 是
     **轮询断言条件本身**（不会抢读）；`_gm_q_ammo.py`/`_gm_q_ammofree.py` 只在 `play`
     **静止档**读 `canR`。两代同口径 ⇒ 修复对 `CAL` 臂自动退化为 `wait_mode`。

### 39.7 ★md5 链（v7g → v7h）

    v7g  `0083727ec6154060fb981ea9586a0f3d`  1242601 B
         ↓（v7h 的 26 处改动）
    v7h  `a8ecea81cc5eb4c9f34f77eb01362e89`  1254587 B   ← 备份 `..._pre-shotguard.html`
         ↓（39.3 的守卫）
    v7h+ `1fdfb11c844236ea05e6aab13fcc130d`  1255941 B   ← 备份 `..._pre-orbitcenter.html`

---

## 四十、第二十六批 / v7i：需求⑪⑫（**轨道中心**做抛体）+ M4 穿模的**真因**（2026-10-09）

### 40.1 用户反馈（原文）

> 需求⑪：「把发射体发射出去后，**由于过大**，松手的时候可能这个**有一部分在地面以下**，
> 所以新建一个需求，在发射体**发射蓄力时和发射中**，发射体**不受弹弓左边的地面边界的影响**，
> 指的时间段只是**蓄力时到发射后**」

> 需求⑫（★用户自我更正，这句才是真需求）：「我慢放了后好像发现原因了，这个好像
> **没有按照我之前的需求发射**的，我的意思是，**运动飞出去是这个轨道的中心按照被弹弓
> 发射出去的抛体运动**，然后那个**表达式围绕着这个轨道的中心沿轨道运动**，但是我松手后
> 好像变成了**轨道的中心和这个表达式一起围绕着一个新的中心运动，这个新的中心在做抛体运动**」

> ★用户还留了后门：「有可能是我说的原因，也有可能不是，因为我发现**即使我在地面以上
> 松手也会这样**，你找找原因」⇒ 不许照抄用户的假设，**必须自己回源**。

### 40.2 ★★★真因（源码钉死，不是推理）

`v7h` 把 `P.gx/gy`（推进量）从「轨道中心」换成了**墨迹点**：`mv2rInkToBody()`。
`tickOrbs` 里 `o.gx=B.x+Rk*cos(spin); o.gy=B.y-R+Rk*sin(spin);` ⇒ 墨迹点 = 中心 + `Rk·(cos,sin)`。

* 推进量 = 墨迹点 ⇒ **做抛体的是表达式**；可见中心 = 墨迹 − `Rk·(cos,sin)` ⇒
  **中心绕着表达式转** —— 用户描述的「新的中心在做抛体运动」逐字命中。
* `v7g` 才是用户要的：推进量 = 中心，绘制中心 = `P.g`（与推进量同值）。

### 40.3 v7i 的改动（15 处；行级 diff：+29 / −14）

| # | 处 | 做了什么 |
|---|---|---|
| 1 | `mv2rInkToBody` → **`mv2rCenterToBody(B,cx,cy)`** | `B.x=cx; B.y=cy+R;` + 顺手记 `B._ocx/_ocy`（镜头跟中心，跟表达式会左右摆 ±240px） |
| 2 | **新增 `shotCP(P)`** | 碰撞点 = 中心 + `Rk·(cos,sin)`；普通弹丸返回 `null`（零分配快路径）。**碰撞点不存字段、现算** |
| 3 | `tryLaunch` 起点 | 从墨迹点改成**拉点（= 中心）** |
| 4 | `WP.gx/gy` | `_ocx/_ocy`（推进量 = 中心） |
| 5 | `stepBodyShot` 子步 + 帧末 | 一律 `mv2rCenterToBody`；碰撞判定读 `shotCP` |
| 6 | `shotVsBox` / `impact` | 判据点与 `stats.hitX/hitY` 全改读碰撞点（`_px/_py`） |
| 7 | **新增 `shotGroundLimit(isMv2r,rad,B)`** | 落地线的**唯一真源**：mv²/r ⇒ `groundY − rad − R`；普通 ⇒ `groundY − rad`。★取 `R`（常值）而非当前 `Rk=R·k`：拿 Rk 会让**线本身逐帧下移**（肉眼是"贴地往下滑"） |
| 8 | `tryLaunch` 出生护栏 | 与飞行期**同一条线**（否则"护栏放过的那一帧被当场再钳一次"） |
| 9 | `impact` 位置修正 | mv²/r 只把**偏移差**加到推进量上（直接赋值会把轨道中心硬拽到"方块表面+rad"⇒ 表达式深陷方块里，需求⑧破功） |
| 10 | 停演粒子 | 改取 `B.x/B.y`（= v7g 口径）；取推进会凭空出现在公式上方 130px |
| 11~15 | 三处陈旧注释 + follow 档注释 | `mv2rInkToBody` 改名、`P.gx` 是墨迹点等说法全部回填 |

★**`shotGroundLimit` 的口径不变量（v7g / v7h / v7i 三版视觉等价）**：碰撞箱（那个旋转的
表达式）不越过 `groundY − rad`。三版实现不同（v7g 推进量 = 虚线圆最下点；v7h = 墨迹点；
v7i = 轨道中心，中心到最下点恒为 `R`），**落地时虚线圆最低点都停在 `groundY − rad`**。

### 40.4 ★★★M4「不穿模」是**真红**，不是尺子假象（三步定量归因）

全量回归暴露唯一红点：`_gm_q_meteor.py` 的 **`M4 maxPen 26.85 > 8.0`**（v7h 基线 5.32）。
**按纪律不许直接放宽阈值**，先分清两件事：

* (a) **真实可见穿模** —— 末态里表达式真的插进方块；
* (b) **采样深度虚高** —— `stats.maxPen` 记的是 `shotVsBox()` 返回的 `C.pen`，即
  **检测瞬间、位置修正之前**的量。碰撞点每步跨多少 px，首帧检测时就已经深入多少，
  但**末态已被推出**、肉眼看不见。

**第 1 步（量画面）**：新写 scratch 探针 `_tmp_penvis.py`，在 rAF 采样器里**按
`shotVsBox` 的同一套数学、纯外部复算**（只记 `rad/Rk/墨迹点/最近块`，不读产品任何 `pen` 字段）：

| 口径 | 改前 `f34e2aea` | 说明 |
|---|---|---|
| **渲染末态 `pen_vis` max** | **16.65 px**（>1px 的帧只有 2 个） | (a) **真的存在** |
| 产品口径 `stats.maxPen` | 22.89 px | |
| 差 | 6.24 px | (b) 采样深度虚高 |

**第 2 步（量可见性）**：`syncGlyphs()` L10540 是画字形的唯一出处 ——

```js
var ox=0,oy=0;
if(B.orb&&B.orb.k>=0.02&&B.orb.gx!=null){ox=B.orb.gx-B.x;oy=B.orb.gy-B.y;}
place(g2, B.x+(s2.x-B.x)*sK+ox, B.y+(s2.y-B.y)*sK+oy, th2, sc2, true);
```

`+ox/+oy` ⇒ **表达式字形画在墨迹点上**（冻结帧截图 `_tmp_penvis_CHK_clean.png` 逐像素确认：
`mv²/r` 分数形的中心就在墨迹点，虚线轨道圆半径 `Rk=120` 同图可量）。而碰撞圆的
`rad = wholeRad(B) = min(hw,hh) = 35.25`（该体 `hw=53.72 hh=35.25`）⇒ **碰撞圆就是那个
可见表达式的内切圆**。⇒ 16.65px 的圆-块重叠 = **画面真的重叠**。

**第 3 步（量级对账）**：

| 项 | 理论 | 实测 |
|---|---|---|
| 帧边界上表达式凭空跳 `Rk·ω·dt`（ω≈8.7rad/s、`Rk=120`、60fps） | **17.4 px** | 末态 `pen_vis` **16.65** ✓ |
| 跳 + 帧内平移（≈6.67px） | 24.1 px | 检测口径 `maxPen` **22.89** ✓ |

**第 4 步（真因，源码钉死）**：`orb.spin` 只在**帧末**累加一次
（`if(B.orb)B.orb.spin=(B.orb.spin||0)+(B._spinOmega||0)*dt;`），而碰撞点
（= 那个旋转的表达式，见 `shotCP`）是**每子步**采样的 ⇒

1. 每个帧边界上表达式**凭空跳 17.4px**，而这一跳**没有任何一次碰撞检查看见它**；
2. ★更糟的是**次序**：位置修正发生在子步里，而这一跳发生在**修正之后**
   ⇒ 刚推出去的姿态**当场被作废**（末态又插回方块里 ~17px）。

### 40.5 v7i-2 修法（根因修复，2 处）

1. `stepBodyShot` 子步循环内：`if(_isMv2r){ if(B.orb)B.orb.spin+=B._spinOmega*sdt;
   mv2rCenterToBody(B,P.gx,P.gy); }` —— **自转与平移走同一套子步**（同生同灭）；
2. **删**帧末那次累加（留注释说明：留着 = 每帧多转 `ω·dt`（双计），而且**又是帧末那一跳**）。

★**不改变任何用户可见量**：ω 还是 `_spinOmega`（挂载/飞行共用 `mv2rOmega`），
总转角仍是 `ω·dt`（走满 `nsub` 步时逐位相等）；只是**采样变密**。

**改后实测（同载荷）**：

| 量 | 改前 | 改后 | v7h 基线 |
|---|---|---|---|
| 渲染末态 `pen_vis` | **16.65** | **0.00**（>1px 帧数 **0**） | — |
| 产品口径 `maxPen` | 22.89 | **5.2** | 5.32 |
| 逐次 `impLog[].pen` | [0.6,21.6,1.1,22.9] | [5.2,3.7,4.4,4.4] | — |
| `_gm_q_meteor.py` M4 | **FAIL 26.85** | **OK 3.99** | OK 5.32 |

⇒ **两把口径同时回到基线，M4 一个字都没改**。这是最干净的结局：**修产品而不是放宽阈值**。

### 40.6 量尺（`_gm_q_orbitball.py` 钉需求⑪⑫，L071 双版本标定）

| 臂 | 产品 | `rc` 中位数 | `ri/rc` | F2 散布 | F3b 违规 | VERDICT |
|---|---|---|---|---|---|---|
| 正臂 | v7i 改后 `91e5c183` | **0.011 px** | 239~255 | 0.0 | 0/108~109 | `ORBITBALL_OK` ✓ |
| 正对照 | v7g `0083727e` | 0.01 px | 163.29 | 0.0 | 0/113 | `ORBITBALL_OK` ✓ |
| **负对照** | v7h+ `1fdfb11c`（改前） | 2.685 | **0.18** | 132.84 | **105/105**（最坏 2.729） | `ORBITBALL_BAD` ✓ |

版本指纹：改后 `|推进量 − 墨迹点|` = **120.0px**（= `Rk`，表达式确实绕中心）；
`|推进量 − 绘制中心|` 散布 = **0.0px**（推进量就是轨道中心）。分离度：`rc` **245×**、
F3b **0 ↔ 105**。

★**本批顺手修掉的一处尺子读数 bug**：`_gm_q_orbitball.py` 末尾那行「墨迹最低 y」
原取 `min()` 却标「最低」⇒ 印出来是**最高点**（一度报"墨迹探到地面线以下 756.6px"）。
改 `max()` 并新增「墨迹最低点相对碰撞落地线 = %+.1f px」。**判据不受影响**（整行只是 `[参考]`）。

### 40.7 全量回归

`bash _tmp_v7sym_reg.sh _tmp_reg_v7i2`（30 单元动态收集）。**实测：30 单元全 `rc=0`、
`_gm_probe.txt` 末行 `GM_ALL_OK: True`、全单元无 FAIL / Traceback / INCONCLUSIVE。**
★当轮唯一红点 `METEOR_BAD: M4`（`26.85 > 8.0`）已按 40.5 修掉；复跑 **`M4 6.37 ≤ 8.0`**
（三次跑 `3.99 / 5.53 / 6.37` 的差异来自撞击速度，见 40.12 的「地板」）。
明细见 `_tmp_reg_v7i2/SUMMARY.txt`。

### 40.8 ★本批最贵的四条教训

1. **位姿的每一部分都必须走同一套子步**。这条是本批的**根因级**教训：平移子步化了、
   旋转没有 ⇒ 帧边界上那一跳无人检查，**而且它发生在位置修正之后 ⇒ 修正被作废**。
   凡是"每帧只推进一次、但每子步都被采样"的量，都要查一遍有没有第二份。
2. **「检测瞬间的量」≠「末态的量」**。`stats.maxPen` 是**修正前**的瞬时值；它在 v7h
   恰好接近末态（碰撞点帧内只采样 1 次、无帧边界跳），**一旦碰撞点带上帧级推进的旋转，
   两者立刻分离**（22.89 vs 16.65）。判"可见/不可见"必须用**末态**。
   ⇒ 「判据 = 末态 + 绝对量」第三次生效（第一次 §38.4，第二次 §39.6-1）。
3. **量画面之前不要下结论**。这条红点差点被当成"尺子口径问题"放宽掉：
   `26.85 > 8.0` 里确实**混了 6.24px 的采样虚高**，但**剩下的 16.65px 是画面真的重叠**。
   ⇒ 只有把 (a)(b) 分开量，才能判。
4. **`frame` 的调用序决定了"看到的是什么"**：玩法层在 L18615 把 `frame` 换成
   `function(now){_frame0(now);gameTick();}` ⇒ `syncGlyphs()/render()`（在 `_frame0` 里）
   跑在 `gameTick()` **之前** ⇒ **本帧渲染的是上一帧 `gameTick` 的末态**。探针的 rAF 采样器
   排在两者之后 ⇒ 读到的正是**下一帧会被渲染的那个状态** ⇒ 外部复算的 `pen_vis` 与画面逐位对应
   （已用冻结帧截图交叉验证）。★这条口径不搞清，"末态"会差一个游戏步。

### 40.9 ★md5 链（v7h+ → v7i）

    v7h+  `1fdfb11c844236ea05e6aab13fcc130d`  1255941 B  ← 备份 `..._pre-orbitcenter.html`
          ↓（40.3 的 15 处：推进量回归轨道中心）
    v7i   `f34e2aea811abbffd9764d0ab46c8912`  1261796 B  ← 备份 `..._pre-substepspin.html`
          ↓（40.5 的 2 处：自转并进子步）
    v7i-2 `91e5c183ea3ba3a77415ef3100f21ab7`  1263293 B  ← **当前产品**

### 40.10 需求⑪ 实证（`_tmp_chargefloor.py`，scratch 不入册）

用户原话：「在发射体**发射蓄力时和发射中**，发射体**不受弹弓左边的地面边界的影响**，
指的时间段只是**蓄力时到发射后**。」

**为什么必须拿 `walls()` 的调用数当尺子**（本支方法的全部价值就在这里）：
蓄力期位置由 `gameTick` 的挂载支路**每帧重写**（`_w.x=_pcx; _w.y=_pcy+_R`，L18594），
而它跑在 `stepPhysics` **之后** ⇒ 就算 `walls()` 钳过，下一句又被指针值覆盖
⇒ **「末态跟手」在两代都成立，拿它当判据 = 重言式**。唯一能分辨的观测量是
「`walls()` 到底有没有被调用于这颗体」。

四臂（全绿 ⇒ `CFLOOR_OK`）：

| 臂 | 判据 | 实测 |
|---|---|---|
| A1 | 蓄力窗口内 `walls()` 对该 mv²/r 体调用数 = 0 | **0** ✓ |
| A2 | 飞行窗口内 = 0 | **0** ✓ |
| A3 | 仪器活性：wrapper 被产品调用 > 0 | **330** 次 ✓ |
| B1 | 手动 `walls(B)` 被 wrapper 记到 | 新增 1 条 ✓ |
| B2 | ★灵敏度：**同一函数**作用到**同一颗体**上必须真把它钳回来 | `y 968.00 → 685.26`（`= groundY−hh`），**`dy = −282.74 px`**（would=282.74）✓ |
| C1 | 蓄力期表达式最低点在地面以下 > 30px | 最大 **282.81 px** ✓ |
| D1 | 飞行期该体始终留在 `bodies` | **157/157** 帧 ✓ |

源码两条守卫（都在 `walls(B)` 那次调用 L6482 **之前**）：
- 蓄力期：`grab.kind==='body' && grab.obj===B` ⇒ L6449 `continue`；
- 飞行期：`B._shotBody && B._shotBody.mv2r` ⇒ L6447 `continue`。

★**B 臂是本支存在的理由**：没有它，「调用数 = 0」可能只是**仪器瞎了**。B 臂用**同一个**
`walls()` 手动作用到**同一颗**体上（先快照、跑完逐字段还原 ⇒ 零副作用）⇒ 它确实会把这颗体
从地面以下钳回 `groundY−hh`。**仪器灵敏 + 材料确凿 + 产品零调用**，三者齐了结论才立得住。

★画面证据：`_tmp_chargefloor_shot_clip.png`（以拉点为心裁 560px）—— 表达式（分式 `mv²/r`）
**明确画在地面线以下**、虚线轨道圆整个压下去、**没有任何地面边界把它顶回来**。

★**新尺子坑**：B 臂若**单点采样**，会撞上「墨迹恰好在地面线上方」的**相位** ——
`below = ink.y + hh − groundY` 在同一次蓄力里是**振荡**的（本例 **[−16.45, +283.25]**，
因为墨迹绕中心转 ±`Rk`=120）⇒ 单点正好落在负相位时 `walls()` 当然不动它 = **假红**
（首跑即踩到：`would=−16.45, dy=0`）。修法：**等地面判据真成立的相位再量**
（不放宽阈值、不改成「等目标状态」那种重言式），并把拉点下探量取够
（`--lowdy 260` ⇒ 任一瞬时 `below > 30`）。
★另一处已排除的疑点：`pointer.x` 是**世界系**（相机另加），所以 `B.x=10` 与截图上圆心位置
差一个 `CAM.x`；**y 轴无相机偏移**，`groundY=720` 在两侧同一坐标系 ——
B 臂把 `B.y` 写成 `684.75 = groundY−hh` 已经证明这一点。

### 40.11 ★待用户裁决（已量到、**未改产品**）

把拉点拉到**飞行期落地线以下**时（`shotGroundLimit = groundY − rad − R = 720−35.25−120 = 564.75`），
**松手那一帧**出生护栏（`shotGroundLimit()−2`）会把中心从 **848 一次抬到 562.75**
⇒ 实测 松手前末帧 `cy=848` → 飞行首帧 `cy=539` ⇒ **≈285px 的一帧瞬跳**。

两边都是**既有设计**，互不相让：
- 出生护栏必须与飞行落地线**同源**（两处各写一个数 ⇒ 护栏放过的那一帧会被 `groundContact()`
  当场再钳一次）；
- 飞行落地线是早前「落地不陷入地面」那条要求的产物，也是 v7h 那条 `shatterIfFast` 回归的防线。

⇒ 与需求⑪的字面（"发射后不受地面边界影响"）**有张力**。**不许自己拍板**，交用户选：
(a) 保持现状 —— ⑪ 覆盖 `walls()` 那条屏幕边界，飞行期由自身落地线管（表达式永不低于地面）；
(b) 松手时不抬（保留拉点高度）+ 放宽飞行落地线 ⇒ 有"陷入地面 / 散架"回归风险。

### 40.12 ★M4 的「地板」= `v·sdt`

修好后 `maxPen` 的残差**不是穿模**，而是**撞击瞬间的子步内位移**：
`v = 1589 px/s ÷ 240 子步/s = **6.62 px**` ↔ 实测 **6.37 px**（逐位吻合）；三次跑
`3.99 / 5.53 / 6.37` **随撞击速度单调**。⇒ 阈值 `8.0` 的余量**随发射速度缩小**。
★**若将来调高发射速度使 M4 变红，要改的是尺子口径（把 `v·sdt` 作为地板扣掉），不是阈值**
—— L044：该红的没红才立变异体，绝不放宽阈值。

### 40.13 注释回填（判据一字未改）

`_gm_q_meteor.py` docstring 原文写「★M4（不穿模）两代都绿 —— 它是**零回归守卫**…
不是区分项」，**本批已翻案**（M4 就是那个区分项），并补进：真因、修法、
**产品级不变量**（旋转源的采样密度必须 ≥ 碰撞点的采样密度，且这一跳不得发生在位置修正之后）、
地板、以及「M4 量的是**修正前**瞬时量 ≠ 末态」。

## 四十一、第二十七批 / v7i-3（需求⑬：接地填充组冻结 = 悬空沙方块）

### 41.1 用户原话（2026-10-09）

> 「新增一个功能，在用画笔进行批量填充时，如果圈选区域使有的填充物接触到地面的话，
>   则与该接触到地面的填充物相连的所有填充物的状态暂不更新，也就是如果悬空则保持悬空
>   状态，要倾倒则保持其状态，只有其他物体碰撞到了其或者发射物撞到了，才把此整体进行
>   状态更新，就好像我的世界游戏里面的悬空沙方块一样」

### 41.2 口径（★每条都挂在产品级语义上）

| 语义 | 落点 |
|---|---|
| **一组** = 同一次填充生成、且在**碰撞外延**上相邻的块 | 并查集 + `frzOv(...,FILL_FRZ_PAD=3)` |
| **接地** = 任一成员碰撞盒底边 ≥ `groundY − (一个块高 + 2px)` | `mb.bounds.max.y`（★余量口径见 §42.2 —— 首版只给 2px ⇒ 用户那片整片掉下来） |
| **冻结** = 整组 `Matter.Body.setStatic(mb,true)` | 与"右键固定体"同一机制，**但不写 `B.fixed`** |
| **唤醒①** = 别的 **W 体/发射物整颗体**撞到 | `collisionStart`（求解器**之前**） |
| **唤醒②** = **自由字符/碎块**（无 `mb`）撞到 | `frzTick()`（帧级，带帧内位移预测） |
| **出生即接触的邻居不算"撞到"** | `grace` 名单（按**接触**豁免、分离即摘掉） |
| **用户主动搬动** ⇒ 整组解冻 | 建造模式抓起填充块时 `frzOnGrab()` |

★**为什么"一组"按碰撞外延而不是网格下标**：三角密铺的 ▼ 行整体横移 `s/2`，且
`blockFitsIn`/`occHit` 会跳格 —— 下标算不准。块按 `s−FILL_GAP` 建、再被 `BND_INK` 各撑
2.325 ⇒ **相邻块碰撞外延净空恒 1.35px**（矩形/三角同口径，可推导）⇒ 容差 3px 既连得住
邻居、又分得开两片。

★**为什么唤醒①必须挂在求解器之前**：挂在之后的话，那一次撞击已经按「不动墙」解算完了
（冲量被无视）⇒ 用户看到的正是"撞不动"，与需求⑬的字面「发射物撞到了才把此整体进行
状态更新」直接冲突。挂 `collisionStart` ⇒ 解算按**修正后的质量**做 = 撞得动。

★**为什么不能拿速度当"还挨着"的判据**：本项目已有 R57 的教训 —— 静置的 Matter 体保留
幻影 `velocity`，拿速度判会误判。所以 `grace` 只认**碰撞外延**。

★**为什么必须"冻结"而不是"让它睡"**：睡着的东西重力还在拉，悬空必掉。需求⑬ 要的是
「悬空保持悬空」，只有 `setStatic`（或等价的"不积分"）能做到。

### 41.3 五处改动（`game_mode/index.html`）

| # | 位置 | 内容 |
|---|---|---|
| 1 | `fillPacked` 之前（≈L14949） | 新增整块功能：`FILL_FRZ_*` 常量、`frzBoxOf/frzOv/frzSpd/frzById/frzInGrace/frzGraceHold/frzMake/frzUnfreeze/freezeFillGroups/frzCollisionWake/frzObjOfMb/frzTick/frzOnGrab` |
| 2 | `fillPacked` 内 | `frzList.push(B)`；返回前 `freezeFillGroups(frzList)` |
| 3 | `ensureMatter`（`collisionStart` 那两行旁） | `Matter.Events.on(E,'collisionStart',frzCollisionWake)`（带 `E._frzHook` 防重挂） |
| 4 | `frame` 的帧钩子（`trackVel/patchFrict/installColHook` 之后） | `frzTick(dt)` |
| 5 | `grab={kind:'body',obj:hit,...}` 之后 | `frzOnGrab(hit)` |

### 41.4 尺子 `_gm_q_fillfrz.py`（三臂，全绿 `FILLFRZ_OK`）

★★**本节的夹具与数字已被 §42.2/§42.4 修订**：首版夹具把区域反解成"底边距地 1px"
（幸运的一侧），所以旧口径也能全绿；现在改成**真实几何**（区域越过地面线 ⇒ 最下排被整排
丢掉 ⇒ 离地 30.67px）并新增 A0 夹具前提。**以 §42.4 的表为准**，下面这版留作过程记录。

夹具全是**真实交互**：`#trow [data-tool="build"]` → `#bsub [data-build="brush"]` →
合成 PointerEvent 画**闭合矩形笔画** → 读 `__game.fillInfo()`；**不调产品任何内部函数**。
① 先画一片**接地**的（下片，4×3=12 块，最下排格底边落在 `groundY−1px`）；
② 再画一片**不接地**的同尺寸片（上片，整体抬高 320px）⇒ 它自由落体；
③ 它砸在下片上 ⇒ 下片整组解冻。
⇒ **同一个"漂移"读数在同一份载荷上经历 `0 → 非 0`，中间那次由物理接触触发** ——
这就是本支排除重言式的骨架（不需要另找负对照版本）。

| 臂 | 判据 | 实测 |
|---|---|---|
| A1 | 接地那批**全部**冻结 | 冻结 **12** == 新增 12 ✓ |
| A2 | 冻结 = 真不动 | `isStatic` **12/12** ✓ |
| A3 | ★零漂移（静置 1400ms / 85 帧） | 位移 **0.0000px** ｜ 转角 **0.000000rad** ✓ |
| B1 | 不接地那片**一块都不冻** | 冻结总数 12 不变 ✓ |
| B2 | ★不接地那片**真在掉** | 落距 **175.13px** ≥ 80 ✓ |
| C3 | ★时间序：接触前仍"全冻结 + 零漂移" | 0.0000px ｜ 12/12 ✓ |
| C1 | 被撞后**整组**解冻 | 接触后 **17ms** 内 `isStatic` 全 0 ✓ |
| C2 | ★被撞后**真的动了** | 最大位移 **8.48px** ≥ 2 ✓ |

时间线（★一眼看出因果，`gap` = 下片顶边 − 上片底边）：

    t=9434  nFrz=12 nStatic=12 aDrift=0       bCy=328.63 gap=175.36
    t=9567  nFrz=12 nStatic=12 aDrift=0       bCy=364.01 gap=138.53
    t=9701  nFrz=12 nStatic=12 aDrift=0       bCy=445.63 gap=55.47
    t=9834  nFrz=0  nStatic=0  aDrift=6.1033  bCy=512.33 gap=-1.00   ← 接触那一帧

★**负对照**：`--url <pre-fillfreeze 备份>`（`91e5c183…`）⇒ `VERDICT: FILLFRZ_BAD`
（冻结 0 块、`isStatic` 0/0、存活组 0 ⇒ A1/A2 双红）。

★**尺子必须能"早退判红"**：一块都没冻结时要报 `FILLFRZ_BAD` 而**不是** `INCONCLUSIVE`
—— 后者是"夹具坏了"的意思，而这里缺的是**产品语义**。首版就是掉进 INCONCLUSIVE，
判据本身没错，是**结论分类错了**。

### 41.5 ★本批尺子自己踩的两个坑（都是**符号约定**）

1. **净空方向**：首版写 `gap = 上片顶边 − 下片底边` ⇒ **恒为负** ⇒ 第 0 帧就判"已接触"
   ⇒ 自由落体段长度 0 ⇒ B2/C3 假红。正解 = `下片顶边 − 上片底边`（>0 还悬着）。
2. **落距方向**：首版写 `fall = 初 − 末`，而**y 轴向下为正** ⇒ 落距出来 **−176px** ⇒ B2 假红。
   正解 = `末 − 初`。
   ⇒ 教训：**凡是有方向的量，口径要写进探针注释里**（"谁减谁、y 向哪边为正"），
     否则下一次改读的还是这两处。

### 41.6 全量回归

`bash _tmp_v7sym_reg.sh _tmp_reg_v7i3`：**31 单元全 `rc=0`** + `_gm_probe.py` 末行
`GM_ALL_OK: True`，**全单元无 FAIL / Traceback / INCONCLUSIVE**。
（31 = `_gm_probe.py` + 30 支 `_gm_q_*.py`，本批新增 `_gm_q_fillfrz.py` ⇒ 从 30 → 31。）
★新支在回归环境里复现 `FILLFRZ_OK`；`_gm_q_meteor.py` `M4 6.34 ≤ 8.0`（地板口径见 §40.12）；
`_gm_q_orbitball.py` `ORBITBALL_OK`。

### 41.7 md5 链

    v7i-2 `91e5c183ea3ba3a77415ef3100f21ab7`  1263293 B  ← 备份 `..._pre-fillfreeze.html`
          ↓（41.3 的 5 处）
    v7i-3 `376f9309acfc9e1f34403f9a082a3e50`  1274641 B  ← **当前产品**

### 41.8 ★已知取舍与风险（都是**故意**的，写下来免得下次当成 bug）

1. **冻结 = 暂时变成"铁砧"**：`mb.isStatic` 会被既有的 `isStatic||B.fixed` 判定读到
   （弹簧/导轨/杆的"锚定端"那一族）。⇒ 附近若有弹簧/杆想去锚定填充块，行为会变。
   没有更干净的办法（`setStatic` 是本项目里"不动"的唯一机制）。**这是有意的**：
   "不动"就是这个功能的语义。
2. **爆炸不直接唤醒**：唤醒只认"碰撞外延"（用户原话就是"碰撞到/撞到"）。爆心如果只把
   冻结块**旁边**的东西炸开，那一组要等飞出去的东西**碰到它**才醒。
3. **建造模式拖动会解冻整组**：拖动是显式意图，且静态体会与"位姿归指针"的每帧摆放打架。
   ⇒ 用户想"搬走一块、其余保持冻结"是做不到的（会整组解冻后重新受物理）。
4. **`grace` 豁免的边界**：出生那一刻就贴着的物体，只要**不分离**就一直豁免。
   一片直接画在塔身正下方的填充，塔块压过来时若始终没分离，就要靠**别的**飞来的东西唤醒。
5. **分组是"每次填充一次"**：两笔画出的相邻两片是两个组（各自接地各自冻）。这是刻意的 ——
   用户说的是"圈选区域"内的连通，不是"几何上碰到的都算"。

### 41.9 ★本轮三项裁决（用户 2026-10-09）

1. **需求⑪「发射后」** —— 用户拍板 **(a) 保持现状**：⑪ 覆盖的是 `walls()` 那条屏幕边界，
   飞行期由自身落地线 `shotGroundLimit` 管（表达式永不低于地面）。§40.11 结案。
2. **bug② 的 0.2px 死角（垂直下拉时 `dx` 的符号）** —— 裁决 **不加 ±2px 死区**。理由：
   ① 唯一实测到的实例是**合成载荷**（探针把下拉写成 `dx≈0`），不是真实用户路径
   （已按「修载荷不修阈值」处理）；
   ② 加死区会**改变既有行为**（原本 `dx=−1` 能打出来、之后不能），属于未被要求的语义变更；
   ③ 真正的问题在载荷侧，已修。
   ★**触发条件**（满足才动）：用户报「垂直下拉有时发射有时不发射」⇒ 口径为
   `|dx| ≤ 2px` 与 `dx>0` 并进取消支路（同一条语义：打空枪 = 浪费弹药）。
3. **盘上 `_tmp_*` 清理档位** —— 裁决：**注册尺子/基础设施/被文档引用的证据一律保留**；
   一次性诊断件**移入 `_archived_tests/`（只增不减）**；只**删**纯机械中间产物
   （本轮为语法校验导出的 `_tmp_js_*.js`）与 0 字节日志。

## 四十二、第二十八批 / v7i-5（⑬ 的接地口径实锤修正 + 需求⑭ 地面摩擦不灌自转）

### 42.1 用户两条反馈（2026-10-09，含一份**录屏 JSON**）

> ①「还有一个问题，就是那个流星锤在和地面接触时不是会受到地面的摩擦力吗，新的需求是，
>    摩擦力只作用到轨道中心的整体运动上，并不作用到那个表达式的绕轨道中心的旋转运动」
> ②「还有我召唤的那些没有冻结状态啊，你看这都掉下来了，而且底下我画的区域能召唤的物体
>    也和地面相接」＋ 附件 `D:\111临时文件\rec_2026-10-09-11-32-52.json`

### 42.2 ★★需求⑬ 的口径修正（根因是**用他的录屏算出来的**，不是猜的）

用 `json.load` 解那份 `kind:"sandbox-rec"` 录屏，逐帧读出他那片填充的几何：

    meta.groundY = 601 ｜ bs 里 57 个 k:'W' 块 × hw=hh=21（= s−FILL_GAP = 42，格位步长 48）
    出生位置：x = 1433…2057（14 列）、y ∈ {259,307,355,403,451,499,547}（7 行）
    ⇒ **最低行底边 = 567.75 ⇒ 距地 33.25px**
    时间线：最低块 y `546.75 → 577.73`（**+30.98px**）⇒ 整片自由落体到贴地

而我的「接地」判据当时要求 **距地 ≤ 2px** ⇒ 判"不接地" ⇒ 不冻结 ⇒ 整片掉下来 ✓✓
**根因**：`fillPacked` 的约束是「`ty + s/2 > groundY` 的格位**跳过**」⇒ 最下排底边可以落在
离地 **0~s（一个块高）**的任意位置，落哪由**圈选区域的高度与居中取整**决定。

**修法**（产品级语义）：**「接地」= 底边距地 < 一个块高 + 2px** ⇒「圈选区域够到地面了」。
`frzGroundLine(B) = groundY − ((B._fillSize||48) + FILL_FRZ_GROUND)`。

★★**夹具教训（本批最贵的一条）**：`_gm_q_fillfrz.py` 首版把区域**反解**成"底边距地 1px"
⇒ 正好落在**幸运的一侧**，旧口径在探针里**全绿**、在用户手里整片掉下来。
⇒ 现在夹具改成**真实几何**：区域**越过地面线** `--clip 20px` ⇒ 最下排被产品整排丢掉
⇒ 活下来的底边离地 30.67px（对应用户那 33.25px），并新增 **A0 夹具前提**断言
（`2 < 离地净空 < 一个块高`）——**把"这一臂到底有没有量到用户那个情形"变成一条判据**。

### 42.3 ★★需求⑭（地面摩擦不得灌进自转）

**真因**（源码 + 实测双向钉死）：`stepBodyShot` 的子步循环末尾
`if(groundContact(...)){hit=true;break;}` —— 一贴地**立刻 break** ⇒ 这一帧的自转只走了
`1×sdt` 而不是 `dt` ⇒ 贴地段角速度 ≈ `ω/nsub`。
★`groundContact()` 自己只衰减 `P.gvx`（切向平动），**一个字都没碰 `orb.spin`**
⇒ 影响自转的唯一通道就是那个 `break`。实测签名：贴地段 `/ω` 的 p10 = **0.3333**（= 1/3 = 1/nsub）。

**修法**（外科式，只动 `_isMv2r`）：
1. `groundContact(P,sdt,yLimit,mute)` —— 新增 `mute`：只钳位置/反弹、**不施加切向摩擦**；
2. 地面分支：`_isMv2r` 时**不 break**（`groundContact(P,sdt,_glim,_gTouch)` + `_gTouch=true`），
   普通弹丸照旧 `hit=true; break;`（它们的 `hit` 是「这一发用掉了」= `armBomb`）。
   ⇒ ① 自转走满 `nsub` 个子步（保住 v7i-2 那条不变量：碰撞检查看到的姿态就是当时的姿态）；
     ② 切向摩擦**每帧只作用一次**（`_gTouch` 门）⇒ 平动摩擦因子与改前**逐位一致**。

**前 判定 = 新尺子 `_gm_q_groundspin.py`**（见 42.4）。

### 42.4 两把尺子

**① `_gm_q_fillfrz.py`（改夹具 + 新增 A0）**：`FILLFRZ_OK`，实测
A0 离地净空 **30.67px** ｜ A1 冻结 8/8 ｜ A2 `isStatic` 8/8 ｜ **A3 静置 1400ms 位移 0.0000px**
｜ B1 上片 0 块被冻 ｜ B2 落距 **191.47px** ｜ C3 接触前仍全冻结 ｜ C1 接触后 19ms 整组解冻 ｜
C2 被撞后最大位移 **34.02px**（≈ 它被冻结托住的那 30.67px ⇒ 额外交叉证据）。

**② `_gm_q_groundspin.py`（本批新注册，第 31 支 `_gm_q_*`）**：

| 臂 | 产品 | 贴地桶 `/ω` p10 | 截断帧 | 空中桶 p10 | 平动摩擦读数 | VERDICT |
|---|---|---|---|---|---|---|
| 正臂 | 当前 v7i-5 | **1.0000** | **0 / 220** | 1.0000 | 3.017 /s | `GSPIN_OK` ✓ |
| 负对照 | `91e5c183…`（无⑭） | **0.3333** | **52 / 222** | 1.0000 | 2.978 /s | `GSPIN_BAD` ✓ |

★判据：G1 空中段 `Δspin/Δt ÷ ω` 中位数 ∈ [0.95,1.05]；G2 贴地段 **p10 ≥ 0.95 且 `/ω<0.70`
的截断帧 = 0**。★贴地桶**净化**：用累计 `stats.impacts` 剔掉"本帧撞到东西"的帧（撞方块/字符
同样 `break`，那是撞击语义、与地面无关）——**这不是放宽阈值，是把桶量准**。

★★**这把尺子自己改了三版**（前两版都是**尺子自己的错**，值得单列）：
1. **中位数** ⇒ 改前也报 0.982 = **假绿**。因为截断只发生在 `nsub>1`（`sp>~480px/s`）的帧上，
   滑行慢下来后 `nsub=1` **不截断** ⇒ 中位数被稀释。
2. **绝对阈值 p10 ≥ 0.95** ⇒ 改后 0.928 仍报红，但那 0.928 是**测量本底**：分母原用 rAF
   采样间隔，而产品是 `dt = min(0.033, max(0.008, Δ))` ⇒ **掉一帧就不等**
   （同一支探针的"空中桶 p10"在两跑之间从 0.93 跳到 0.28，全是掉帧假低值）。
3. **定版**：分母换**产品自己的 `global lastDt`** ⇒ 仪器精确到 7 位（`/ω = 1.0000000`），
   分离度 **3×**。

### 42.5 变异体（L071）——证明 ⑬ 的新臂真能红

把 `frzGroundLine()` 退回旧的 2px 口径，做成**备份文件**（`_backups/_mutant_oldgrnd_a0c93d66.html`，
`diff` 复核**只有那一处 hunk**；★首版用 `io.open(p,"w")` 生成时被文本模式改成 CRLF ⇒ 整文件
每行都不同，改 `newline=""` 才是干净的控制件），用 `--url` 跑：
⇒ **A1/A2 双红 + `FILLFRZ_BAD`** ✓（A0 仍绿 —— 它是载荷属性，不是产品属性）。

### 42.6 全量回归

`bash _tmp_v7sym_reg.sh _tmp_reg_v7i5`：**32 单元全 `rc=0`** + `_gm_probe.py` 末行
`GM_ALL_OK: True`，全单元无 FAIL / Traceback / INCONCLUSIVE。
（32 = `_gm_probe.py` + **31 支** `_gm_q_*.py`，本批新增 `_gm_q_groundspin.py`。）

### 42.7 md5 链

    v7i-2 `91e5c183ea3ba3a77415ef3100f21ab7`  1263293 B  ← ⑭ 的基线（`..._pre-fillfreeze.html`）
          ↓（⑬ 接地口径 + ⑭）
    v7i-5 `875964fb19e2276a022d963390b4f8d6`  1278300 B  ← **当前产品**
          （快照 `_backups/index_20261009_v7i-4_875964fb.html`）

### 42.9 ★★M4 的尺子口径落地（`stats.maxPen ≤ 8.0` → 「地板 + 余量」）

**触发**：`_tmp_reg_v7i5` 全量回归 32/32 `rc=0`，但唯一红点是 `METEOR_BAD`（M4，`maxPen 9.38`）。
**先判"是不是本批改出来的"**（跑 A/B，同一条尺子同一条弹道）：

| 版本 | maxPen（跑 1 / 跑 2） | M4 |
|---|---|---|
| 无⑭ 的基线 `91e5c183…` | **9.23** / **11.82** | 红 |
| 当前（含⑭） | **9.24** / **9.92** | 红 |

⇒ **基线更差** ⇒ 与 ⑭/⑬ **无关**，是 M4 尺子自身的口径问题（§40.12 早已预告）。

**口径**（不是放宽阈值，是**把地板写成会跟着速度走的式子**）：
`stats.maxPen` = `shotVsBox()` 的 `C.pen` = **位置修正之前**的瞬时重叠 ⇒ 天然含地板 =
「碰撞点（= 那个**旋转**的表达式）在一个子步里走过的距离」= `v·sdt` ＋ `Rk·ω·sdt`。
而 `sdt` 不用猜：产品用 `nsub = ceil(sp·dt/8)` ⇒ `v·sdt ≈ 8`（**8px 就是产品的"每子步位移目标"**，
也正是老阈值 8.0 的来源）⇒ `sdt ≈ 8/v0` ⇒

    地板 = 8 + Rk·ω·(8/v0)      判据：每条命中与 maxPen 都 ≤ 地板 + --pen-resid(默认 3.0)

| 版本 | 地板 | 逐条 pen | 超地板 | M4 |
|---|---|---|---|---|
| 当前 v7i-5 | ≈13.1 | `[5.7, 9.5, 4.6, 8.9]` | −7.4…−3.6 | `OK` ✓ |
| 真缺陷 v7i 首版 `f34e2aea` | ≈13.0 | `[3.8, **22.3**, 19.4, 22.5]` | **+9.3** / +6.1 / +9.1 | `FAIL` ✓ |

分离带 **≥ 9.5px** ⇒ `--pen-resid 3.0` 落在带宽正中间 ✓。
★**为什么不直接把阈值抬到 12.4**：那样速度一变还得再抬（= 放宽阈值，L044 禁止）；
写成 `8 + Rk·ω·8/v0` 之后**速度项自动跟着走**，阈值不再随载荷漂移。
★**变异体验红**（L044 的"该红的必须红"）：真缺陷那一代（v7i 首版）仍被抓住 ✓。

### 42.8 ★本批四条教训

1. **★用户给的复现数据（录屏 JSON）要当场解，不能只看文字描述。** 他那句"和地面相接"是
   主观感受（33px 他当然觉得贴地了）；解出 `567.75 vs 601` 才拿到**可算的口径**。
2. **夹具不能落在"幸运的一侧"。** 我自己写的探针把区域反解成"离地 1px" ⇒ 旧口径全绿
   ≠ 功能可用。→ 现在把"这一臂有没有量到用户那个情形"升成**判据 A0**。
3. **判据的统计量选错 = 假绿/假红各一次。** 同一支尺子：中位数假绿一次、绝对阈值假红一次，
   最后靠"**分母换成产品自己的 dt**"把仪器做精确才定下来。
4. **过程失误（如实记）**：⑭ 改之前**忘了先 `cp` 备份**，改完才补的快照
   `index_20261009_v7i-4_875964fb.html`（含⑬口径+⑭）。⑭ 的基线改用
   `..._pre-fillfreeze.html`(v7i-2) 量 —— 因为 ⑭ 与 ⑬ 相互独立，这个基线**有效**，
   但流程上该先备份。★下次改产品第一步就是 `cp`。
5. **回归里的红点先做 A/B 归因，再动尺子。** 这轮 M4 红点的第一反应不应该是"改产品"或
   "抬阈值"——而是拿**无本批改动的基线**跑同一条尺子（实测基线 9.23/11.82 比当前 9.24/9.92
   更差 ⇒ 与本批无关）。★没有这一步就会把 ⑭ 白改一遍。

### 42.10 全量回归（第二跑：M4 口径落地后）

`bash _tmp_v7sym_reg.sh _tmp_reg_v7i6`：**32 单元全 `rc=0`** + `GM_ALL_OK: True`、零红点。




---

## 四十三、第二十九批 / v7i-6：需求⑮⑯ + ⑬的实锤反例（2026-10-09）

产品 md5 **`60bbdd1ca74fe5087039b00d5640a0b8`（1301877 B）**（★含 21:28 两条追加修正后的最终版），
上一代 v7i-5 = `875964fb…`。改前快照 `_backups/index_20261009_v7i-5_875964fb_pre-fxgate.html`
（md5 逐位核对一致）。★中间态 `2c55ee91…`(1294838) = 只含 ⑮⑯⑬-b、不含 21:28 更正。

### 43.1 需求⑮：碰撞特效（粒子+震屏）要**按撞击速度**触发

**用户原话**：这个发射体即使在那些方块上面**平移**也会**每隔 1 秒**就爆发一次粒子
（碰撞的那种粒子），屏幕也震动一次，所以现在修改一下，**只有发射体有一定速度撞在建筑物上，
才会有这些碰撞效果**（速度为撞击使这些方块散架的速度的一半，或者你来定一个合适的速度）。

**真因（回源 `impact()`）**：效果原来只判 `firstContact`
（`!(P._hitSet&&P._hitSet[B._gid])`），**完全不判速度**。而 `_hitSet` 是按**方块身份号**
（`_gid`）记的，方块又是**各自独立的刚体** ⇒ **"跨过一块"就算一次"首触"**。
发射体贴着方块**滑行/平移**时，每跨过一块就爆一次粒子 + 震一次屏，
节奏 = `块长 / 滑行速度` ≈ 64px ÷ ~64px·s⁻¹ ≈ **1 秒**（正是用户说的"每隔 1 秒"）。

> ★★★**用户 21:28 亲自更正了我第一版的说法**：「**我前面指的是 m 和 M 这种**在那些物体上
> 平移都会这样，不是指的这个」。我第一版把原因写成"mv²/r 那个**旋转的墨迹点**扫到新块"
> —— **是错的**（那只是一种表现）。且用户强调：「**这个是需求的一部分，你不要乱改**」
> ⇒ mv²/r 的**旋转碰撞箱（`shotCP()` / `orb.spin` / 半径 `Rk`）是需求⑧的既定设计，
> 本批一个字节都没碰** —— 已用 `diff` 逐条核过：`shotCP` 函数体、子步自转那一行、
> 挂载期公转那一行**逐位相同**（其余 14 处 hunk 全落在效果门 / 填充 / 物品栏上）。
> ⇒ 尺子随之**补了一支 C 臂**（用**弹弓旁的 `m` 自由字符**，不是 mv²/r）专门量用户那句话。

**修法**（两条，缺一不可）：

```js
var EFFECT_VMIN=V_SMASH*0.5;                       // = 散架速度的一半（用户口径）≈674.5
...
var fxHit=!(P._fxSet&&P._fxSet[B._gid])&&rel>=EFFECT_VMIN;
if(fxHit){ if(!P._fxSet)P._fxSet={}; P._fxSet[B._gid]=1; burstParticles(_px,_py,12,0.9); }
...
if(fxHit&&typeof shake==='function')shake(Math.min(10,3+sp/400),0.28);
```

① **门槛**用 `rel`（**相对**速度，与 `markDoom` 的 `V_SMASH` 同源同口径）；
② **效果层另立判重 `_fxSet`**，与物理判重层 `_hitSet` **分开**：慢速扫过一块时不写
`_fxSet` ⇒ 之后真撞上来**仍然出效果**。★这是关键：若共用 `_hitSet`，那次慢接触会把该块的
"效果额度"吃掉 ⇒ 真撞击反而没效果（把效果改小了的典型缺口）。
`firstContact` 本身**一字未动**（施力/反弹/力矩仍走它）；粒子与震屏**共用同一个 `fxHit`**
（同生同灭 —— 只改一处会得到"震了但没粒子"这种一眼假的组合）。

**三支新尺子之一 `_gm_q_fxgate.py`**（第 32 支）：**三臂**。

| 臂 | 载荷 | 几何 | 量什么 |
|---|---|---|---|
| A | mv²/r 整颗体 | 单块 @ `sl.x+230`（**只一块**） | 慢速平移 ⇒ 0 效果 |
| B | mv²/r 整颗体 | 同上（**同一座**） | 拉满 ⇒ ≥1 效果（`0→非0` 的右端） |
| **C** | **弹弓旁的 `m` 自由字符** | **一排 8 块方块地板** @ cx=560 | **跨 6 块 ⇒ 0 效果**（用户原话场景，21:28 追加） |

★A/B 的塔**只能放一块**：首版放了 5 层 ⇒ 被推倒 ⇒ **方块自由落体砸到体上**，
`rel` 是**相对**速度 ⇒ 被抬到 **1044 px/s**（低速臂当场失去意义）。单块只会被**推着走**。
★★C 的"地板"必须够长（`cols ≥ ~6`）：短了 `m` 会在**左壁**上被弹开（只 1 次接触、
F5 判 INCONCLUSIVE）；铺成地板后 `m` 落在方块顶上**滑行跨块**（实测跨 6 块 / 199 次接触）。
效果计数靠**包装 `window.burstParticles` / `window.shake` 按签名计数** ——
`burstParticles(_px,_py,12,0.9)` 与 `shake(…,0.28)` 在全文件**各自唯一**（已 grep 核实）。

**★★仪器坑（本批踩到、必须记）**：`stats.impLog` 是**环形缓冲（40 行）**
（`impact()` 里 `if(length>40)shift()`）⇒ 只看"末 40 行"会：① 漏掉早先那次达标命中
⇒ `效果次数 ≤ 达标命中数` **假红**（实测 `maxRel=769` 却 `qual=0`）；② **掩盖真相** ——
C 臂在"只看末 40 行"时读数"只跨 **1** 块"，把整段流水拼出来后是**跨 6 块**
（**用户那条现象其实早就复现了，是仪器把它藏起来了**）。
⇒ 定版 `poll_log()`：观察窗口内每 120ms 轮询一次，用「`prev` 的最长**后缀** == `cur` 的
**前缀**」求重叠来取新增段。★**不能**用"找上一轮最后一行、取它之后" —— 流水里有大量
**重复行**（贴着一个方块反复接触时 `rel/bx/by` 完全相同），那个定位法会把整段新行
当成旧行丢掉（实测 216 次命中只累积到 **33** 行）。

**实测（2026-10-09）**：

| 臂 | 拉力 | 命中 | 跨块 | `rel` 最大 | 效果 | 判定 |
|---|---|---|---|---|---|---|
| A 低速平移 | 32px | 51 | 1 | **434** | **0** | `F1-A`/`F2`/`F4-A` 全绿 ✓ |
| B 高速撞击 | 132px(夹逼) | 4 | 4 | 1489~1589 | **4** | `F3`/`F4-B` 绿 ✓ |
| C **m 平移** | 32px | 214 | **6** | **488** | **0** | `F1-C`/`F5`/`F4-C` 绿 ✓ |

**变异体**（把门退回 `firstContact`，单 hunk `_backups/_mutant_fxgate_f78a8ead.html`）：
**`F1-A` / `F1-C` / `F2` / `F5` 四处红 ⇒ `FXGATE_BAD`** ✓。
★其中 **`F5` 就是用户那条现象本身**：老代码下 `m` 跨过 6 块 ⇒ **爆 5 次效果**，
而新代码同一条夹具 ⇒ **0 次**。

### 43.2 需求⑯：屏幕下方中间的**物品栏**（无限拖出发射体）

**用户原话**：并且在**屏幕下方中间增加一排框**，就像我的世界的那种物品栏，里面**依次
排列那些发射体**，可以从里面**无限拖出**那些发射物，比如 m，M，mc² 等。

**实现口径**（代码在 `spawnAmmo()` 之后，`#gmitems`）：

- 四个**正方形槽**（`GM_ITEMS` = m / M / mc² / mv²/r，顺序与弹弓旁初始弹药堆同源），
  横排 `position:fixed; left:50%; translateX(-50%)`，实测矩形 `[562,810 276x74]`、
  排中心 x = 700.0 = 视口中心（**偏离 0.0px**）。
- 槽里那颗字是**纯标签**（`pointer-events:none`），**不进 `bodies`/`freeL`** ——
  实测"住在 `#gmitems` 里的物理体/字形 = 0"。否则每帧都要被同步/推挤。
- **无限**：槽位**不消耗**，每次按下现场新建；与弹弓旁那堆"一次性"初始弹药
  （`AMMO_SPAWNED` 门）完全独立。
- **拖出即接上现成链路**：按下时把 `grab` 设成与①主程序面板拖出 ②画布抓整颗体
  **完全相同的形状** ⇒ `shotCandidate()` 按 `grab.obj` 认出来，**没有第二套发射代码**。
- ★为此把"按 `ammoType` 造一颗整颗体"抽成**单一真源** `spawnWholeAt(ammoType,x,y)`，
  `spawnAmmoWhole` 退化成"摆在弹弓旁 + 打弹药堆标记"。
  ★并在 `spawnWholeAt` 里显式给 `B._ammoDX=0`：`tryLaunch` 的**取消发射**分支会拿它当
  "退回弹弓旁"的位置（`LB.x=sl.x+LB._ammoDX`）—— 不给就是 `sl.x+undefined=NaN`，
  一条把体扔到无穷远的隐形坑，物品栏拖出来的东西一取消就会踩到。
- ★**第一版加过"必须在 play 档才造"的门，是错的**：出生位按**当场读到的 `CAM.x`** 算，
  无论镜头在哪一档落点都对；而"能不能装填"那一侧本来就由 `tickLoad` 自己的
  `CAM.mode==='play'` 门管着。加那道门只会让镜头一动物品栏就**按不动**
  （实测：发射一发之后镜头转 follow/peek，整排槽位全部失灵）。

**尺子 `_gm_q_item.py`**（第 33 支）：I0a~I0e（槽位数/顺序/正方/居中/下方/不压垃圾桶/纯 DOM）、
I1（m 槽→弹弓→`shots` **峰值** +1）、I2（mc² 槽→弹弓→`shots` 峰值 +1）、
I3（同槽连拖 3 次全部成功 + 槽位不消耗）、I4（**跟手**）。实测全绿 `ITEM_OK`：

```
I1  loadKind=letter ｜ shots 峰值 0→1
I2  loadKind=whole   ｜ shots 峰值 0→1 ｜ 装填期 pull=36.4 px
I3  场上物体 16→17→18→19（3/3 成功），槽位仍 4 个
I4  指针屏幕 x=476.0 ⇒ 被拖体世界位 x=-54.0（期望 -54.0）｜ 偏差 (-0.00, 0.00)
```

★**I4 是本批最值钱的一条**：`spawnWhole` 吃**世界** x、字形吃**屏幕** x，
少补 `CAM.x` 会**恒差 530px** —— 而"只跟自己比增量"的判据（比如"动没动"）**看不出来**。
现在把"世界位必须服从 `屏幕 + CAM.x`"钉成判据，偏差 **0.00**。

**变异体**（删掉 `gameTick` 里那句 `buildItemBar();`，单 hunk
`_backups/_mutant_itembar_65121230.html`，★产品在 21:28 之后改过 ⇒ 变异体已**重造**）⇒ 无 `#gmitems`
⇒ **`ITEM_BAD`** ✓。★边界那条另有变异体 `_mutant_fieldoff_84151b71.html`（见 §43.2b）。

**⚠️ 本节的两个探针自身失误（如实记）**：

1. 首版 I0e 是"把整排 `remove()` 掉、比 `bodies/freeL` 前后差" —— 那会**把产品 UI 拆掉**
   （旧 `buildItemBar` 只看引用早退 ⇒ 后续所有拖动都没槽位可抓，I1/I2/I4 全废）。
   改成**不动产品、只断言包含关系**（槽内 0 个物理体）；并顺手让产品侧 `buildItemBar`
   的幂等判据带 `parentNode` 检查（+ 重建前摘掉同名残留节点）。
2. 首版 I3 数 `freeL` —— 但主程序会把落下来的孤立质量字符**提升成 W 体**（`L.body=nb`）
   ⇒ `freeL` 恒不变。改成数**场上物体总数**（`bodies + freeL`）。
   首版 I2 在松手后固定等 900ms 再读 `shots` —— 但 **mc² 是炸弹**（`armBomb`），
   撞上当场爆炸并退出 `shots` ⇒ 读到 0。改成**峰值轮询**。

### 43.2b 需求⑯-b：物品栏拖出来的东西的**「弹弓视角」边界**（用户 21:28 追加）

**用户原话**：「那个物品栏的那些东西**只能拖到弹弓周围的地方**，普通拖动和运动区域也只有
**视角停留在弹弓那里**，相当于是**普通模式下那个视角四周就都是他们的边界**，**只有作为
发射体发射出去后才能发射过去**；**拖到其他区域将直接消失**」。

**口径（`gmFieldRect()` / `gmFieldTick()`）**：

- **边界 = "弹弓视角"的世界矩形** `[sl.x − W/2, sl.x + W/2] × [0, H]`。
  依据：相机在 `play` 档停在弹弓处时 `CAM.x = sl.x − W·0.5`（= `camSlingTarget()`），
  而相机**只做横向平移**（`cvx.setTransform(dpr,0,0,dpr,−CAM.x·dpr,0)`，y 永不平移）
  ⇒ "屏幕上那四周"对应的世界矩形就是这个。
  ★★它**固定不动**（不跟"此刻镜头在哪"走）：跟着镜头走的话，镜头一飞向塔，
  所有东西都会被"扫"出界、集体消失 —— 那就不是边界而是随机删除器了。
  ★实测：`play` 档下这个矩形换算到**屏幕**恰好是**整个视口** `[0,1400]×[0,900]`。
- **只作用于物品栏拖出来的东西**（出生时打 `_gmField`）。弹弓旁那堆初始弹药
  （`AMMO_SPAWNED`）**保持原行为** —— 用户说的就是"**物品栏的**那些东西"。
- **发射后解禁**：成为弹丸那一刻（字符 `_shot` / 整颗体 `_shotBody`）起不再受约束
  ⇒ 这一条正是用户那句「只有作为发射体发射出去后才能发射过去」。
- **越界 ⇒ 直接消失**（不是钳回来），并**同时解开抓取**（`gmFieldRelease`）——
  否则指针还攥着一个已删对象，松手时主程序的释放逻辑会对它再跑一遍。
- **出生即夹进边界**：`play` 档下槽位本来就落在矩形内 ⇒ 这一夹**不生效**（既有行为逐位不变）；
  只有运镜期间槽位对应的世界位已经在矩形外时才起作用 —— 不夹的话那一件会
  **一出生就被越界规则删掉**（用户看到的是"按了没反应"）。
- ★★**"正被拖着的那一件"必须单独判一次**：字符在松手之前**根本不在 `freeL` 里**
  （`freeL.push` 发生在主程序 pointerup 的释放分支）⇒ 只遍历 `freeL`/`bodies` 的实现在
  这里会**静默失效**（实测：拖到视口外它照样跟着指针走）。这正是"**拖**到其他区域"字面
  指向的那个动作。
- 位置放在 `gameTick` 里 `tickLoad()` **之前**、`stepPhysics/stepShots/stepCam` **之后**：
  ① 用本帧最新的位置与相机；② 已被删的那一件不会在同一帧里又被当成"挂到弹弓上的候选"。

**实测（2026-10-09，`_gm_q_item.py` 的 I5~I9）**：

```
边界(世界) x[-530.0,870.0] y[0.0,900.0] ｜ 换算到屏幕 x[0.0,1400.0]   ← I5（独立复算逐项一致）
I6 界内(屏幕 1380 ⇒ 世界 850 ≤ 870)   ⇒ 保留、killed 恒 0            ✓
I7 拖出右界(屏幕 1500 ⇒ 世界 970)     ⇒ killed 0→1、抓取解开、freeL 不增 ✓
I8 拖出下界(屏幕 y=960 ⇒ 世界 y=960)  ⇒ killed 1→2、bodies 不增、抓取解开 ✓
I9 发射后弹丸世界 x=925 > 边界 870    ⇒ 仍在 shots 里、killed 恒 2    ✓
```

**变异体**（`gmFieldIn()` 直接 `return true`，单 hunk
`_backups/_mutant_fieldoff_84151b71.html`）⇒ **`I7`/`I8` 双红 ⇒ `ITEM_BAD`** ✓
（而 I5/I6/I9 仍绿 —— 说明这几条臂各自钉的是不同的事，不是同一条判据的重复）。

### 43.3 需求⑬-b（用户截图的实锤反例）：填充必须**从地面开始铺**

**用户原话**：现在虽然确实我画笔贴地的话它状态不更新了，但是**你这个填充也得从地面开始
填充啊**，你得保证**确实有物体连接着地面**并且和其他悬空的物体相连啊，而不是这样**全部
悬空**啊（附截图：整片填充悬空却被冻结）。

**真因**：`fillPacked` 的纵向定位原来是**居中反解** `oy = mny + (h − ny·step)/2`
⇒ 最下排底边 = `mxy − (h − ny·step)/2`，与圈选底边相差 `[0, step/2)`。
圈选正好画到地面时，填充底边仍可能**离地最多 `step/2 + FILL_GAP/2`**（s=48 ⇒ 27px）。
上一批（§41）为了兜住它，把「接地」余量放宽到"**一个块高** + 2px" ——
代价正是**真悬空的一片也被判接地**（就是用户截图里那个）。

**修法（三处）**：

1. **源头**（`fillPacked` 纵向）：圈选够到地面（`mxy ≥ groundY`）⇒ 纵向**夹到地面线**
   （`_yBot=min(mxy,groundY)`）、行数按夹后的高度算、取**底排贴地**
   （`oy = _yBot − ny·_rowStep`）。★没够到地面的圈选**逐位保持原口径**（仍居中反解）
   —— 悬空填充的既有行为一个字节不改。
2. **跳过线的浮点宽容**：`ty+半高 > groundY` → `> groundY+1e-6`。
   ★不是放宽语义：底排贴地时两者**数学上相等**，而 `s` 被上限保护乘过 1.08ⁿ 后是小数，
   浮点上可能差 1 ulp ⇒ 裸 `>` 会把**刚贴地那一排整排丢掉**。
3. **判据收回**：`frzGroundLine()` 从 `groundY−(块高+2)` 改成 `groundY−(FILL_GAP/2+2)`
   （≈5px）。★正好取 `FILL_GAP/2` 的理由：块按 `s−FILL_GAP` 建 ⇒ 贴地时**块的实际底边
   = `groundY − FILL_GAP/2`（离地 3px）**，再叠 `BND_INK` 外扩（`frzBoxOf` 读的 `mb.bounds`）
   ⇒ 碰撞盒底边更小。三角密铺的实际底边只比格位低 `FILL_GAP·√3/4 ≈ 2.6px` ⇒ 同一余量覆盖两种形状。

**尺子 `_gm_q_fillfrz.py`（既有，本批两处改）**：

- `cells_rect()`（尺子自己的规范实现）同步到新纵向口径 —— 它是"产品新增块数 == 独立重算
  块数"那条自检的右端，不同步会当场报 INCONCLUSIVE（这正是这条自检存在的意义）。
- **A0 从"夹具前提"升成正面判据**：圈选够到地面 ⇒ 填充**最下排碰撞盒底边离地 ≤ 6px**。
- 新增 **D 臂（真悬空片）**：区域底边离地 30px（落在"新余量 5px"与"旧余量 50px"之间）
  ⇒ **一块都不该被冻结**，且应**真的下落** ≥12px。D 是 A0 的**反面**，
  两条同时成立才排除「全冻」与「全不冻」两端退化。

**实测（2026-10-09）**：

| 版本 | A0 离地净空 | A1/A2/A3 | B1/B2/C1/C2 | D1 冻结 | D2 落距 | 判定 |
|---|---|---|---|---|---|---|
| 当前 v7i-6 | **0.67px** | 8/8 全绿 | 全绿 | **0** | 32.73px | `FILLFRZ_OK` ✓ |
| 改前 v7i-5 | **30.67px** | 全绿 | 全绿 | **4** | **0.00px** | `FILLFRZ_BAD` ✓ |

★用户录屏里那片是 **33.25px**，改前产品在**同一套夹具**上量到 **30.67px** ⇒ 夹具忠实地
复现了他的几何（这条对照就是"尺子量到了他那个情形"的证据）。

### 43.4 三支尺子的位置与形态

| 尺子 | 序号 | 形态 | 主判据 | 负对照 |
|---|---|---|---|---|
| `_gm_q_fxgate.py` | 第 32 支 | 一次会话**三臂**（A/B 同塔只换拉力；C 换**载荷**为 m + 地板） | F1 效果数 ≤ 合格命中数 ／ F2 慢 ⇒ 0 ／ F3 快 ⇒ ≥1 ／ **F5 m 跨块 ⇒ 0** | `_mutant_fxgate_f78a8ead` ⇒ `FXGATE_BAD`（4 红） |
| `_gm_q_item.py` | 第 33 支 | 单次会话**九组**（I0~I9） | I0a~I0e / I1 / I2 / I3a~b / I4 / **I5~I9 边界** | `_mutant_itembar_65121230` ⇒ `ITEM_BAD`；`_mutant_fieldoff_84151b71` ⇒ `ITEM_BAD` |
| `_gm_q_fillfrz.py` | 既有 | 单次会话**四臂**（A/B/C + 新 D） | A0 + A1~A3 + B1~B2 + C1~C3 + D1~D2 | v7i-5 备份 ⇒ `FILLFRZ_BAD` |

★三支的**共同设计**：都把「同一读数在同一载荷上 `0 → 非 0`」当骨架（⑮ 的 A/B 两臂、
⑯ 的 I3 连拖、⑬-b 的 A0/D1 正反），**且都有能见红的变异体**（L044）。

### 43.5 全量回归

`bash _tmp_v7sym_reg.sh _tmp_reg_v7i6b`（9m30s，**含 21:28 两条追加修正**）⇒ **34 单元**
（33 支 `_gm_q_*` + `_gm_probe.py`）**全 `rc=0` + `GM_ALL_OK: True`、零红点**。
（更早一跑 `_tmp_reg_v7i7` = 含 ⑮⑯⑬-b、不含 21:28 更正，同样 34 单元全绿。）
本批涉及的四支：

| 尺子 | 结果 |
|---|---|
| `_gm_q_fxgate.py`（新，第 32 支，**三臂**） | `FXGATE_OK` |
| `_gm_q_item.py`（新，第 33 支，**九组**） | `ITEM_OK` |
| `_gm_q_fillfrz.py`（改：A0 升级 + D 臂） | `FILLFRZ_OK` |
| `_gm_q_meteor.py`（v7i-5 落地的地板口径，本批未动） | `METEOR_OK`（M4 逐条 pen ≤ 地板 13.34~13.51 + 3.0，`maxPen 9.02`） |

★其余 30 支（`_gm_probe` ＋ aimdir/ammo/ammofree/bodyframe/build/camhandoff/camtower/dragcam/fill/
groundspin/jitter/launchrev/loadscreen/massimp/mc2/navhold/orbitball/orbitctr/panel/particles/restburst/
restshown/shotpos/smash/smashshot/spinhandoff/split/traj/trashdrag…）逐支 `*_OK`，无一处
`INCONCLUSIVE`/`FAIL`/页内异常。★**`../index.html` 一字节未碰**（md5 仍 `a2e91b2f…` = R140）。

### 43.6 ★本批八条教训

1. **★★"根因"别急着写成"某个特定机制的独特表现" —— 用户会当场纠正你。**
   我第一版把"平移也爆特效"归到 **mv²/r 的旋转碰撞点**上；用户 21:28 明确说
   「**我指的是 m 和 M 这种**……不是指的这个，**这个是需求的一部分，你不要乱改**」。
   正确做法：先用**最小反例**回答"哪些载荷都能复现"（⇒ 补 C 臂，用 `m`），
   再把根因写成**判重口径**这一层（`_hitSet` 按方块身份号 ⇒ 跨一块 = 一次首触），
   而不是某个载荷的几何细节。★**并且要能证明"没碰"**：`diff` 逐条核
   `shotCP` 函数体 / 子步自转 / 挂载期公转**逐位相同**。
2. **★★环形缓冲会"掩盖真相"，不只是"漏数据"。** `stats.impLog` 上限 40 行 ⇒
   "只看末 40 行"时 C 臂读数"只跨 **1** 块"（判 INCONCLUSIVE），拼出整段后是**跨 6 块**
   —— 用户那条现象**其实早就复现了，是仪器把它藏起来了**。
   ★教训：**判据说"夹具不成立"时，先怀疑仪器的窗口/切片，再怀疑夹具**（L042 再次生效）。
   ★而"轮询累积"本身也有坑：用"上一轮最后一行"定位新增段在**重复行**上会歧义
   （实测 216 次命中只累积到 33 行）⇒ 正解是「`prev` 最长**后缀** == `cur` **前缀**」求重叠。
3. **"平移也爆特效"的根因是"跨过一块 = 一次首触"** ⇒ 只加阈值不够，
   必须同时把**效果额度**（`_fxSet`）与**物理判重**（`_hitSet`）分开，
   否则一次慢接触会把该块的效果额度吃掉、之后真撞击反而没效果。
4. **`rel` 是相对速度 ⇒ 夹具里不能有自由落体**（落块把低速臂抬到 1044）。
5. **"屏幕上对不对"必须用绝对坐标量**（世界/屏幕差 `CAM.x`；"动没动"测不出 530px）。
6. **★探针自己也会改产品状态** —— `remove()` 掉 UI 会把后面几臂全废、还报得像产品问题。
7. **"等一会儿再读一个数"不是测量**：炸弹类取**峰值**、姿态类取**末态**。
8. **★"只作用于某一类东西"的规则，必须把"正在被操作的那一个"也覆盖到。**
   ⑯-b 的边界若只遍历 `freeL`/`bodies`，就管不到**正被拖着**的那一件
   （字符松手前不在 `freeL` 里）⇒ "拖出边界消失"这条会**静默失效**
   （实测：拖到视口外它照样跟着指针走）。

---

## 四十四、第三十批 / v7i-7：发射手感三条（2026-10-09）

> 全部改动只落在一个文件：`game_mode/index.html`。
> `../index.html`（主项目 R140）**一字节未碰**。
> 备份链：`_backups/index_20261009_v7i-6_60bbdd1c_pre-launchfeel.html`（改前基线）
> → **本批定稿 `_backups/index_20261009_v7i-7_4a0a4e2d_post-launchfeel.html`**
> （md5 `4a0a4e2d7a561fae2fdc3fc4b9d7a1c9`，1322672 B）。

### §44.0 用户原话（判据的唯一来源）

> ① 「给这些发射体拖动蓄力后松开时，**怎么是直接在原地就赋予速度的**？不应该一直是
>     **加速到弹弓平衡位置**然后在平衡位置处沿那个描的轨迹发射运动出去吗」
> ② 「这个蓄力时那个弹弓要有**绷紧的极限**，拉到一定状态就**拉不动了**，并且**拉到极限时的
>     发射状态应该能直接打到覆盖到建筑物视角时的最右边的边界处**」
> ③ 「这个弹弓的蓄力和这个拉伸的长度好像没有太多的关系啊，要符合真实规律啊，
>     **拉力应该满足 F=kx**」

### §44.1 改前实测（先量后判，`_tmp_launchmeas2.py` / `_tmp_range2.py`）

| 观测量 | 改前实测 |
|---|---|
| `m` / `mc²` 松手那一刻 | 被**瞬移到叉口**（首帧位置随拉力走 `rx + pull*0.95`）并**直接拿到满速** |
| `mv²/r` 松手那一刻 | **留在拉点**给速度（首帧 `(51.3,560.6)`） |
| `sl.pull` 的上限 | **没有上限** —— 实测能拖到 **340px** |
| 发射速度 | `v = min(pull,MAX_PULL)·LAUNCH_K` ⇒ **132px 就饱和**（拖到 300px 与 132px 打出**同一发**） |
| 满拉（清塔）第一落点 | ≈ **1971**（仰角 18.1°） |

⇒ 三条需求一一对上：**①没有加速段**（三种载荷各走各的"原地起跳"）；
**③拉伸与速度脱钩**（`F=kx` 里的 `x` 根本没有被限住）；**②拖得再远也只到 1971**。

### §44.2 需求⑲（③）：把 `sl.pull` 钉在 `MAX_PULL` —— **绷紧极限的唯一真源**

新增 `slingClampXY(x,y)`（**屏幕系**，以弹弓锚点为圆心、`MAX_PULL` 为半径做径向夹紧），
并让**四个消费点**全部走它（少一处就会分叉）：

1. `loadPos()` 出口 —— 皮筋终点 / 瞄准预览 / `tryLaunch` 的 pull 与方向，三处**同源**；
2. `tickLoad()` —— `sl.pdx/pdy/pull`（发射速度与 ω 共用的那个 `x`）；
3. 挂载支路的 mv²/r —— 轨道中心（= 拉点）；
4. `slingPinHeld()` —— 把**正在被拖的那一件**钉回极限位置。

★ 第 4 点是最容易被漏掉的一环：只夹 `sl.pull` 而不钉物件，画面会变成
**"皮筋停在 132px 处、弹药却还在手里跑到 300px"**（脱手感）。
`slingPinHeld` 的做法**不是**每帧硬写位置（那会和主程序的拖拽写入打架、下一帧被覆盖），
而是**反向补偿 `grab` 的抓取偏移**（`grab.gx = pointer.sx − 夹后x`）—— 主程序自己就会把
物件摆在夹后位置，本帧再立刻摆一次 ⇒ 既不抖也不脱手。

★ **ω 的口径必须跟着改**：`sl.pull` 封顶后，原斜率 `MV2R_PULL_OMEGA=0.07` 会让满拉 ω
从 20.97 掉到 **9.24**（砍一半）—— 那是需求⑦（"继续增加拉紧时旋转的速度"）的成果，
**不能回归**。⇒ 引入 `MV2R_OMEGA_FULL=20.97`（= 封顶前 300px 档的实测值），
斜率 = `MV2R_OMEGA_FULL / MAX_PULL`，**满拉 ω 仍是 20.97**（实测 20.98/21.03 ✓）。

### §44.3 需求⑰（①）：蓄能段 —— 「从拉点加速到平衡位置」

**物理就是简谐的一段**（这正是用户第③条要的 `F=kx`）：皮筋力 `F=kx`（`x` = 到平衡位置的距离），
令 `ω²=k/m`，则从静止在 `x₀` 出发走到平衡位置时 `v = ω·x₀`
⇒ **只要取 `ω = LAUNCH_K`，末速就逐位等于**改前的 `pull·LAUNCH_K`
—— "发射速度"与"弹簧刚度"从此是**同一个常数**。

实现（`chargeStep` + `chargeInit`，解析式**不是**数值积分 ⇒ 与 `dt` 抖动无关）：

```
x(t) = x₀·cos(ωt)     位置 = 平衡位置 + u·x(t)
v(t) = x₀·ω·sin(ωt)   速度 = −u·v(t)          u = (拉点 − 平衡位置)/pull
```

- `tryLaunch` 不再"瞬移到叉口 + 满速"：**起点 = 拉点**（字符路径 `freeLetter(L, 拉点)`、
  mc² 保持原位、mv²/r 仍按轨道中心口径），速度 0，打 `_charge` 标记；
- `stepShots` / `stepBodyShot` 在**最前面**接一段蓄能分支（三种载荷**同一条通道**，
  区别只在"位置写回哪"）：`stepShots` 里在"不动计时器"**之前**，`stepBodyShot` 里在
  `_isMv2r` 之后；
- 全程 `π/(2ω) ≈ 0.11s`（≈6~7 帧）—— 看得见的"弹出"，不拖沓；
- **蓄能段不施重力、不做碰撞**（语义 = "弹弓管内"）：这样"离开叉口那一刻"与
  瞄准预览的起点**逐位一致**（用户要的"沿那个描的轨迹"）。

**实测**（`_tmp_chargemeas.py`，pull=110）：

```
帧 0..6  _charge=true ｜ 到平衡位置的距离 128.31 → 19.83（单调递减）
                        ｜ 速率 440.34 → 1853.13（单调递增）
期望末速 = 110×14.2…（改 K 前为 110×12.86 = 1414.60）｜ 实测末速 1412.85 ✓
```

★ **必须同时做的两件事**（否则两处探针一起红，实测踩过）：
1. **蓄能段里 mv²/r 要继续公转**（`orb.spin += _spinOmega·dt`）—— 挂载期在转、飞行期在转，
   中间停转就是"松手瞬间 ω 掉一截"（bug⑥）的**翻版**。
   不做的话：`_gm_q_groundspin.py` 的贴地段出现 **6 帧 `/ω=0`**、
   `_gm_q_spinhandoff.py` 的交接比掉到 **0.6775**。
2. **蓄能段的位置要过"同一条落地线"**（`shotGroundLimit`）：`sl.ry=588` 是**叉口**高度，
   而 mv²/r 的中心到虚线圆最低点还有 `R=120` ⇒ 中心停在叉口时圆最低点已在 `708`（离地 12px）；
   玩家往**下**拉时拉点更低 ⇒ **虚线圆沉进地里**。改前不显形，是因为那时出生点当场被
   `if(_ocy>=_glim)` 钳过。字符侧同款（口径 = `groundY − P.m.bot`，与 `groundContact` 逐字同源）。

### §44.4 需求⑱（②）：拉到极限能打到"建筑物视角的最右边界" —— **实测已满足，K 未改**

边界 = `towerAnchorX() + W/2` = **2370**（世界 x）。

★ 一度把 `LAUNCH_K` 从 12.86 提到 **14.2**（离线复刻算出"20° 第一落点 = 2370"），
**随后回退** —— 原因两条，都实测：

1. **离线复刻的落点口径与浏览器实测系统性不符**（实测远得多）⇒ 照它改 K 属"照推算改
   一个已被满足的需求"；
2. **双版本同尺实测**（`_gm_q_launchfeel.py` 的 L3：满拉 + 20°、清塔，看"首次
   `gx ≥ x1`"那一帧是否仍在空中）：
   · 本版（K=12.86）：越过 x1 时 `y = 678.8`，落地线 692.0 ⇒ **余 13.2 px** ✓
   · 旧备份（v7i-6）同条件：`y = 649.8` ⇒ **余 42.2 px** ✓ —— **旧版也能打到**。
   实测 10°/15°/20° 三个仰角都能越过 2370（10° 时余 ~2px，是"擦着过去"）。
   ⇒ 而且抬高 K 会把整体射程拉远（最远 x 3676 → 4223），**改变游戏平衡** —— 用户没要求。

⇒ `LAUNCH_K` 保持 **12.86**，⑱ 用**实测尺子**（L3）守住。

### §44.5 顺带修掉的**既存缺陷**：物品栏拖出的 mv²/r 挂上后**体位置被冻结**

`spawnWholeAt()` 刻意不 push 进 `ammoWhole`（那是弹弓旁那一堆的专属数组），
而"挂载期绕拉点公转"那段同步逻辑**只遍历 `ammoWhole`** ⇒ 物品栏来源的那颗
**接不进这条链**；主程序 `grab.kind==='body'` 的早退分支又只清速度、**不写位置**。

**实测**（`_tmp_clampmeas.py` 改前）：从物品栏拖出的 mv²/r 挂上后，体到锚点的距离**恒
110.91px**（= 它进入 `LOAD_R=112` 那一刻的位置）—— 既不跟拉点、也不公转。

⇒ 把那段逻辑抽成 **`mv2rOrbitTick(_w,dt)`（唯一真源）**，**两处调用**：
① `ammoWhole` 循环里那颗；② `grab` 正拿着的**游离**那颗。
★ 判据必须是「**不在 `ammoWhole` 数组里**」而**不能**看 `_ammoWhole` 标志位 ——
上面循环的早退分支在"刚抓起、还没挂上"那一帧就会把标志位清成 `false`，
而它**仍在数组里** ⇒ 用标志位判会**同一帧调两次** ⇒ 自转翻倍。
**实测代价**：挂载末段 ω = **41.91 rad/s**（= 2×20.97）⇒ 交接比 0.5014、
发射后碰撞点每帧跳 `Rk·2ω·dt ≈ 84px` ⇒ 连带把 `_gm_probe.py` 的 `okNoTunnel` 打成红（maxPen=34）。

### §44.6 `stepBodyShot` 的子步数：把**自转的角步长**也算进去

既有设计意图是"子步把**单步位移**压到 ≤8px"，但 `nsub` 原来只看**平动**。
而 mv²/r 的**碰撞箱是那个旋转的表达式**（`shotCP` = 中心 + `Rk·(cos,sin)`），
它每帧至少走 `Rk·ω·dt`：

- 改前（`pull=132` ⇒ ω=9.24）：`120·9.24·0.0167 ≈ 18.5px/帧` ⇒ 单步 4.6px；
- 本批（满拉 ω 恢复成 20.97 ⇒ `Rk·ω·dt ≈ 42px/帧`）⇒ 单步 **10.5px > 8** ⇒ 碰撞箱会**跳过**方块。

⇒ `nsub = max(平动项, ceil(Rk·|ω|·dt / 8))`（上限 20）。
总转角仍是 `ω·dt`（`nsub·sdt = dt`）⇒ `v7i-2` 那条"自转与平移走同一套子步"的**不变量不变**。

### §44.7 尺子账（本批新增 1 支 ⇒ **35 单元**）

**新增 `_gm_q_launchfeel.py`**（第 35 支，四条判据 = 三条需求的正面判据）：

| 判据 | 内容 | 正臂实测 | 负对照（v7i-6） |
|---|---|---|---|
| L1 | 蓄能段存在且是"拉点 → 平衡位置"（帧数/单调性/首帧≈pull/末帧≤单帧位移） | 6 帧、单调 ✓ | 0 帧 ⇒ **红** |
| L2 | 末速 == `pull×LAUNCH_K`（±2%） | 1853.13 vs 1874.40 ✓ | 没发射 ⇒ **红** |
| L2b | 蓄能段后确实进弹道 | ✓ | — |
| L3 | 满拉 + 20° **打到**右边界（越过 x1 时仍在空中） | 余 13.2px ✓ | 余 42.2px ✓（两侧都绿，见 §44.4） |
| L4 | 绷紧极限：`sl.pull` 顶格 **且**被拖件观感拉伸也顶格 | 132.00 / 132.13 ✓ | 300.14 / 300.14 ⇒ **红** |

⇒ `LAUNCHFEEL_OK` vs `LAUNCHFEEL_BAD` ✓（L1/L2/L4 三条有区分力）

**四支既有尺子按新规格修缮**（都属"规格变更 ⇒ grep 找全旧尺子"，不是放宽阈值）：

| 尺子 | 改了什么 | 为什么 |
|---|---|---|
| `_gm_q_spinhandoff.py` | H0 从「拉距 ≥280」改成**「必须顶格在 `MAX_PULL`」**；夹具**清塔** | 旧 H0 建立在"`sl.pull` 无上限"这一**已作废**规格上；不清塔时飞行段撞块会 `break` 截断自转 ⇒ 交接比假红（实测 0.6775） |
| `_gm_q_orbitctr.py` | A\*-b 从「圆心 = 指针」改成「圆心 = **夹后**指针」 | ⑲ 之后圆心不再跟指针走到极限外（实测最大偏 168px ⇒ 假红）；夹后口径下偏差 **0.00px** |
| `_gm_q_groundspin.py` | 净化桶加第二条：`stats.brk` 非空 ⇒ 不算干净帧 | `stats.impacts` 只覆盖"撞方块"；**旋转碰撞点扫到弹药堆字符**（实测 `brk='letter@103,680_vs_74,704_chm_r57'`，距离 37.6 ≤ 57）也截断自转 ⇒ 假红 |
| `_gm_q_orbitball.py` | `i_land` / 机会帧窗口**排除蓄能段**（`_charge`），窗口从"离开蓄能段+2 帧"起 | 蓄能段里 `gvy` 从 0 变负 ⇒ 老判据（"`gvy` 减小 = 触地"）在**第 1 帧**命中 ⇒ 机会帧 0 ⇒ 假红；二阶差分也会引用到蓄能段帧 |
| `_gm_probe.py` | J 臂默认 `--dy` **48 → 60**（重标定工作点） | 见下 |

### §44.8 `_gm_probe.py` 的 `okNoTunnel`：一次完整的"先审量尺"过程

现象：J 臂 `maxPen` 从旧版的 **2.7px** 变成 **34px**。

1. **L071 双版本标定**：旧备份同参数 → 2.7px（绿）⇒ 确认是"本批引入"。
2. 逐臂 `maxPen` 轨迹 + 新加的 `stats.maxPenAt`（诊断出口）定位到**撞塔那几帧**：
   `{'pen':34, 'subK':0, 'subN':1, 'dt':0.0166, 'v':366, ...}` ⇒ **慢速帧**（`nsub=1`，单步 6px）
   ⇒ **不是单步穿透**，是"**同一块方块被连续接触**"。
3. 查 `impact()`：它**不做位置修正**（既有设计：靠保速打折让它下一帧自己出去）
   ⇒ 慢速弹丸会嵌住并累积 `pen`。
4. **对齐对照**：旧备份用**完全对齐的方向与速度**（`--dx -123.8 --dy 45.7`）→ **3.4px 绿**
   ⇒ 排除了"速度降低 -4.8%"这一个解释。
5. 轨迹对比（`_gm_q_traj.py`）显示新旧版**相位对齐后只差 7px**（蓄能段消耗 7 帧）
   ⇒ 蓄能段**无系统性副作用**，但 7px 足以让撞点从"掠过塔上部"变成"碎上层后撞下层"。
6. ⇒ 结论：**夹具工况随规格漂移**（该臂对撞点高度**极其敏感**：`--dy 52` 绿 / `56` 红 / `60` 绿）
   ⇒ **重标定工作点**（`--dy 60`：第一次接触 `v=1146` ⇒ 一撞即碎、随后飞走），
   并**用双版本验证阈值没动**：正臂 `maxPen=3.8` + 旧备份（对齐同速）3.4 ⇒ **两侧都绿**。

### §44.9 回归与账目

- **全量回归 `_tmp_v7sym_reg.sh _tmp_reg_v7i7c` ⇒ 35/35 单元 `rc=0`，零红点**；
- `_gm_syntax.py` ⇒ `ALL_OK: True`；
- `../index.html`（主项目 R140 `a2e91b2f…`）**一字节未碰**（本批 14 处 hunk 全落在
  `game_mode/index.html`）；
- 备份：`index_20261009_v7i-6_60bbdd1c_pre-launchfeel.html`（改前）→
  **`index_20261009_v7i-7_4a0a4e2d_post-launchfeel.html`（定稿）**；
- 变异体：`_backups/_mutant_nocharge_4a0a4e2d.html`（**实验设计有缺陷、未用于结论**：
  去掉蓄能段却没恢复满速 ⇒ 弹丸停在叉口 `maxPen=0`，无信息量；结论改用 §44.8 的轨迹对比）。

### §44.10 教训（本批八条）

1. **★★"绷紧极限"必须同时钉住"数"和"看得见的那一件"**：只夹 `sl.pull` 会脱手
   （皮筋停在 132px、弹药还在手里跑到 300px）；只钉物件会失去可测的 `x`。
   正解 = 唯一真源 `slingClampXY` + `slingPinHeld` 补偿 `grab` 偏移。
2. **★★改一个"上限"必须回查所有"由它派生"的量**：`sl.pull` 封顶会顺带砍掉 ω 的一半
   （需求⑦回归）⇒ 派生量的**满量程**要独立出来（`MV2R_OMEGA_FULL`），
   并用**同一把尺子**（`_gm_q_spinhandoff.py` 的 H3）证明没回归。
3. **★★新增一个"过程段"必须同时满足三件事**：① 中间态与两端**连续**（自转不能停）；
   ② 两端状态与改前**逐位相等**（末速 = `pull·LAUNCH_K`）；③ 中间态的**边界**与既有规则
   同源（落地线走 `shotGroundLimit`）。少一条就会在**两处以上**同时报红。
4. **★★"派生量"要有唯一真源，不能复制逻辑**：游离 mv²/r 那个坑（同一段逻辑只覆盖一半
   数据来源）⇒ 抽 `mv2rOrbitTick` 两处调用；**判据要用"数组归属"而不是"标志位"**
   （标志位会被早退分支清掉 ⇒ 双重调用 ⇒ 自转翻倍）。
5. **★★"夹具不成立"要先怀疑仪器的窗口/切片，再怀疑夹具**（L042 再次生效）：
   · `_gm_q_groundspin.py` 的桶漏了"撞自由字符"那一类（`stats.impacts` 不覆盖）
     ⇒ 正解是让**产品自报打断原因**（`stats.brk`），而不是让探针猜；
   · `_gm_q_orbitball.py` 的"机会帧"必须排除蓄能段（新规格新增的一段）——
     而且二阶差分要**多排除两帧**（它引用 `i-2`）。
6. **★★量尺的"分母"必须是产品自己的 `dt`**（`stats.tickDt`），不能用采样器的 `Δt`：
   主程序帧率会抖而 `dt` 有 `[1/240, 0.05]` 的夹取 ⇒ 两者不等时会出现**与产品无关的假红**
   （实测贴地段偶发 1 帧读出 `0.25ω`，而那一帧 `gvy` 的实际增量只有 ≈3.4 ⇒ 真实 `dt`≈2.9ms）。
7. **★★"离线复刻"必须用浏览器实测**自证到同一量级才能拿来标定参数。
   本批把 `K` 从 12.86 提到 14.2 就是照离线复刻做的决定，**实测后回退了** ——
   而回退的依据是**双版本同尺**（旧版也能打到 2370）。
   ★顺带记住：**"我推算它该改"不等于"用户看到它不对"**；先量现状，再决定改不改。
8. **★"单步位移 ≤8px"这条设计意图只覆盖平动**：旋转碰撞箱的角步长 `Rk·ω·dt`
   必须并进 `nsub`，否则"碰撞箱跳过方块"（`maxPen` 34px）—— 而它的表现与
   "单步穿透"一模一样，只能靠**子步数诊断**区分。

---

## 四十五、第三十一批 / v7i-8：绷紧极限×3 + 两个新发射体（2026-10-11）

> 定稿 `game_mode/index.html` = md5 **`072835c175d0a09f286053e8bf14d160`**（改前 `4a0a4e2d…`）。
> 备份：`_backups/index_20261011_v7i-7_4a0a4e2d_pre-pullx3.html`（改前）、
> `_backups/index_20261011_v7i-8_072835c1_post-pullx3.html`（定稿）。
> 变异体：`_backups/_mutant_noacc_47ca9299.html`（去掉 `_noAcc` 门）。`../index.html` 一字节未碰。

### 45.0 用户原话（逐字）

1. 「这个绷紧极限太短了，**增加3倍**」
2. 「新增一个可发射体 **ma** ，**删掉它现在的加速度**，碰撞效果和 m 一样，效果是发射后，
    用户点击屏幕，可以让其**速度加倍**」
3. 「新增一个可发射体 **mg**，发射后点击屏幕可以让其**瞬间将目前速度转换为 3 倍的
    竖直向下的速度**，碰撞效果和 m 一样」

**追问确认（AskUserQuestion）**：
- "增加3倍" ⇒ **变成 3 倍 = 396**（不是"增加 3 倍量"的 528）。
- 满拉强度 ⇒ **「速度随其增大，并且那个 mv²/r 的旋转速度也是」** ⇒ `LAUNCH_K` 不动、
  ω 的**满量程也 ×3**（⇒ 需求⑱ 的"刚好打到右边界"从此**不再是判据**）。

### 45.1 改动落点（一处一个数）

| # | 需求 | 落点 | 改前 → 改后 |
|---|---|---|---|
| A1 | 绷紧极限 ×3 | `var MAX_PULL` | 132 → **396** |
| A2 | 满拉速度自然变大 | `LAUNCH_K` | **不动**（12.86）⇒ 满拉 `v` 1698 → **5092 px/s** |
| A3 | 瞄准预测线不能截断 | `var V_MAX` | 2200 → **5600**（`drawSling` 的抛物线点串同一个钳位） |
| B1 | ω 斜率钉在历史满量程 | **新增 `MV2R_OMEGA_REF=132`**，`mv2rOmega` 的分母从 `MAX_PULL` 改成它 | 满拉 ω 20.97 → **62.91 rad/s** |
| B2 | 转速上限同倍率 | `MV2R_SPIN_MAX` | 60 → **180**（满拉 62.91 够不到 ⇒ 实际不触发） |
| C1 | 物品栏加两项 | `GM_ITEMS` | +`{id:'ma',whole:1,ammoType:'ma'}`、`+{id:'mg',…}`（**只加物品栏、不动 `AMMO_SPEC`**） |
| C2 | `ammoType → preset` 映射 | 新增 `_AMMO_NOTE`（原先是三目两支） | 支持 ma/mg；`mc2` 项**显式补 `ammoType:'mc2'`** |
| C3 | **接进"可发射体识别"** | `shotCandidate()` | 原先只认 mc²/mv²/r/孤立 m·M ⇒ **ma/mg 一个都不匹配**（装填不上！）⇒ 加一支 `if(B._ammoNoBomb)` |
| C4 | 删掉加速度 | `spawnWholeAt` 打 `B._noAcc`；`stepPhysics` 的 `if(B.hasA)` 加 `&&!B._noAcc` | 见 45.3 |
| C5 | 碰撞效果同 m（不爆炸） | `spawnWholeAt` 打 `B._ammoNoBomb`；`tryLaunch` 转成 `WP._noBomb/_flyOnly`；`stepBodyShot` 新增 `else if(P._noBomb)` 停演分支（用 `SHOT_REST_T=3.0`，**与 m 同口径**） | 原先整颗体一律 `armBomb`（撞到就膨胀爆炸） |
| C6 | 飞行期运动全权归 `stepBodyShot` | `stepPhysics` 的 `if(B._shotBody&&…)` 加 `||_flyOnly` | 与 mv²/r 同一道守卫 |
| D1 | 点屏技能分派表 | **新增 `boostMaFlying()` / `kickMgFlying()` / `tapFlyingSkills()`**；点屏 handler 由 `detonateFlying()` 改为 `tapFlyingSkills()`；`detonateFlying` 内加 `||P._noBomb` 跳过 | ma ⇒ `gv*=2`；mg ⇒ `gv=(0, 3|v|)`；mc² 引爆照旧；mv²/r 照旧不动 |
| E1 | 探针出口（只增） | `__game` 新增 `MV2R_OMEGA_REF` / `tapFlyingSkills` / `boostMaFlying` / `kickMgFlying` / **`spawnWholeAt`** | — |

### 45.2 尺子账（35 → **36 单元**）

- **新增第 36 支** `_gm_q_tapskill.py`（T0~T4，**T1 改口径五次**，见 45.4）。
- 受规格变更连带修缮（"找全旧尺子"）：
  `_gm_q_launchfeel.py`（`--pull/--over` 300/400 → **480**，并**新增规格守卫 L4b**）、
  `_gm_q_spinhandoff.py`（`--pull` 300 → **480**、方向 45°→**水平**（45° 拉 396 会穿地 148px）、
  `--omega-min` 18.5 → **55**）、`_gm_q_aimdir.py`（`--off` 240 → **480**，否则负对照会变绿）、
  `_gm_q_item.py`（槽位期望 4 → **6**）。
- `_gm_probe.py`：`--dy 60` 的注释已预言"改 MAX_PULL 必须重跑" ⇒ 实测 **`GM_ALL_OK: True`**、
  `okNoTunnel` **maxPen=4.6**（< 12）⇒ **不需要重标定**（D 臂拉距 ≈131 < 396 ⇒ 行为未变）。
- **全量回归**：`bash _tmp_v7sym_reg.sh _tmp_reg_v7i8` ⇒ **36/36 单元 `rc=0`、零红点**；
  `_gm_syntax.py` ⇒ `ALL_OK: True`。

### 45.3 ★★★本批最值钱的一条：**"删掉它现在的加速度"到底是哪条加速度**

**结论：是 `hasA` 的 a 通道（`AACC=1300`），不是重力。** 取证链（每一步都是实测）：

1. 改前诊断：`ma` = `{mem:['a']}` ⇒ `refresh` 算出 **`hasA:true`** ⇒ `stepPhysics` 里
   `if(B.hasA){ B.vx += -AACC·cos(th)·dt; … }` 每帧把它往 `-x` 推（默认 `th=0`）。
2. **造体诊断**（`__game.spawnWholeAt('ma',300,200)`，零初速 ⇒ 无拖拽甩出速度污染）：
   `{'hasA':True,'hasG':False,'mb':False,…}` ⇒ **整颗体 `mb:false`（没有 Matter 刚体）** ⇒
   Matter 重力对它**本来就不作用**（60 帧 y 净位移恒 `+0.0`）。
3. **变异体**（`_backups/_mutant_noacc_47ca9299.html`，只把 `&&!B._noAcc` 拿掉）：
   `ma` 的 x 净位移从 **`+0.0` 变成 `−1007.8 px`** ⇒ a 通道是**唯一**在动它的东西。
4. ⇒ 正臂 `+0.0` / 变异体 `−1007.8` ⇒ **L071 双版本标定成立**（该红的红了）。
5. 曾按"重力"解读、写过一个 `antiGravityNoAcc()`（等大反向力抵消 Matter 重力）——
   第 2 步证明它是**死代码**（`mb:false` ⇒ 永不进循环）⇒ **已删**，只在原位留一行说明。

### 45.4 ★★T1 的量尺被推翻五次（每一次都是"先审量尺"）

| 版 | 判据 | 实测 | 为什么错 |
|---|---|---|---|
| 1 | 拖到空地松手 ⇒ 60 帧位移 ≤5px | 976px | 拖拽带上**甩出速度**（峰值 6300px/s） |
| 2 | 末段"停下来" | 末段仍 3574px/s | 自由体阻尼只有 `0.9992/帧`，2.5s 只衰减 12% |
| 3 | 逐差速度的中位加速度 | **12288** px/s² | 弹跳帧 + rAF 抖动污染（既非阻尼 150、也非 1300） |
| 4 | 前 45/12 帧二次拟合 | `a_y` 在 −24000~+13000 乱跳 | 窗口里"先飞再落再弹"；短窗口 `t` 与 `t²` 共线（条件数差） |
| 5 | **造体零初速 + 判 x 净位移** | 正臂 +0.0 / 变异体 −1008 | ✓ **定版**（诊断先暴露 `mb:false`，才找到"该看 x"） |

★教训：**判据连续被推翻时，先怀疑"我量错了东西"，而不是"夹具不够稳"** —— 本批四次的
根因分别是"甩出速度""阻尼不放""弹跳+抖动""看错轴"，只有第 5 版才碰到真问题。

### 45.5 其余实测（正臂）

| 判据 | 读数 |
|---|---|
| L1 蓄能段 | 7 帧、距离 396→27.7 单调不增、速率 1079→5080 单调不减 |
| L2 末速 | **5080** vs 期望 5092（`pull×LAUNCH_K`，±2%） |
| L3 右边界 | 满拉 20° 越过 x1=2370 时仍在空中（余 **779.7px**，最远 x=11207） |
| L4/L4b | `sl.pull` 顶格 **396**、观感拉伸 396.14、`MAX_PULL ≥ 132×2.5` ✓ |
| H3 挂载 ω | **63.02** rad/s（≥55）⇒ "旋转速度也随拉距增大"成立 |
| T2a/T2b | ma 点屏 `|v|` **2573.85 → 5147.69**（精确 2 倍）/端到端 5150.25 |
| T3a/T3b | mg 点屏 `(0, 7719.54)`（精确 `3|v|` 竖直向下）/端到端 6822.63 |
| T4 | ma 撞塔 `impacts 0→2` 而 **`ex=False ba=False`**（不爆炸）✓ |
| A2b | 拉距 396 = `min(480, MAX_PULL)` ✓ |

### 45.6 八条教训

1. ★★★**"新增一件可发射体"不止是加一个槽**：它必须同时接进 `shotCandidate()` 的识别链，
   否则玩家看到的是"**拖到弹弓上没反应**"（本批 C3 就是漏了这一步，探针 T2~T4 全 INCONCLUSIVE 才暴露）。
2. ★★★**"加速度"要先定位到"哪一条通道"**：这个产品里至少有三条（`hasA` 的 `AACC`、
   `hasG` 的重力、Matter 引擎重力），而**整颗体 `mb:false`** ⇒ 只有第一条作用于它。
   不先做"造体诊断"就猜，会把死代码写进产品（`antiGravityNoAcc` 就是）。
3. ★★**"上限 ×N"必须回查每一处派生量**：`MAX_PULL` 一份数牵动 `slingClampXY` 半径、
   `mv2rOmega` 斜率（⇒ 新增 `MV2R_OMEGA_REF`）、`V_MAX`（瞄准预测线）、`stats.lastLaunch`。
4. ★★**判据连续为红时先怀疑"看错轴/看错量"**：T1 前四版都在"怎么把夹具弄稳"上打转，
   真问题是**该看 x 而不是 y**（诊断先给出 `mb:false` 才想到）。
5. ★★**"顶格类"判据在规格变更后会失去区分力**：`sl.pull == MAX_PULL` 在 132 与 396 两版
   **都成立** ⇒ 必须补一条**绝对值**守卫（`_gm_q_launchfeel.py` 的 L4b）。
6. ★★**夹具的几何会随规格穿地**：45° 拉 396 ⇒ 拉点 y 比地面低 148px ⇒ 改夹具方向（水平），
   而不是"让产品限制下拉"。
7. ★**探针夹具要避开"拖拽甩出速度"**：能从 API 造夹具就不要走拖动（`spawnWholeAt` 出口
   正是为此加的）。
8. ★**help 字符串里别用直引号内嵌直引号**（本批又一次 SyntaxError，上一批 §44 已记过）。

---

## 四十六、第三十二批 / v7i-9：两个"变化率"各减半（2026-10-12）

> 改前 = v7i-8 `072835c1…`；备份 `_backups/index_20261012_v7i-8_072835c1_pre-khalf.html`。

### 46.0 用户原话（逐字）

> 「那个**跟随弹弓拉长的那个初速度的变化率减小两倍**，那个旋转的也是」

### 46.1 口径

- **"变化率"** = 该量对**拉距**的斜率：
  · 初速度那条 = `LAUNCH_K` 本身（`v = pull · LAUNCH_K`）；
  · 旋转那条 = `MV2R_OMEGA_FULL / MV2R_OMEGA_REF`（`ω = pull · 斜率`）。
- **"减小两倍"** = **变成 1/2**（与上一轮"增加3倍 ⇒ 变成3倍"同一套口径，那次用户点选确认过）。

### 46.2 改动（两个数）

| 量 | 改前 | 改后 | 后果 |
|---|---|---|---|
| `LAUNCH_K` | 12.86 | **6.43** | 满拉初速 5092 → **2546 px/s**（`V_MAX=5600` 仍够用；**不必动**） |
| `MV2R_OMEGA_FULL` | 20.97 | **10.485** | 满拉 ω 62.91 → **31.46 rad/s**（`MV2R_OMEGA_REF=132` 不动 —— 拉距没变） |

★ `MV2R_SPIN_MAX=180` 不需要动（满拉 31.46 离上限更远）。
★ 顺手**修正一处注释漂移**：`MV2R_OMEGA_FULL` 上方那段仍是 v7i-7 的写法
（"斜率 = `MV2R_OMEGA_FULL/MAX_PULL`"），而 v7i-8 已把分母改成 `MV2R_OMEGA_REF` —— 已更正。

### 46.3 实测

| 判据 | 读数 |
|---|---|
| `_gm_q_launchfeel.py` L2 | 末速 **2539.92** vs 期望 **2546.28**（= 396×6.43）⇒ **正好减半** ✓ |
| 同上 L1 | 蓄能段 **14 帧**（v7i-8 是 7 帧）—— `ω=LAUNCH_K` 减半 ⇒ `π/(2ω)` 翻倍 ✓ 物理自洽 |
| 同上 L3 | 满拉 20° 越过 x1=2370 时仍在空中（余 **396.8px**；v7i-8 是 779.7px）⇒ **仍打得到右边界** ✓ |
| `_gm_q_spinhandoff.py` | 挂载末段 ω **31.4914**、飞行首段 **31.4712** ⇒ 交接比 **1.0018** ✓ |

### 46.4 ★★两条新规格守卫（本批的方法论要点）

"变化率减半"这类改动会让**原来的判据失去区分力**，因为那些判据是**自适应**的：
- `L2` 判 `末速 == pull×LAUNCH_K` —— `K` 从 `__game` 现读 ⇒ 12.86 与 6.43 **都能过**；
- `H3` 判 `ω ≥ 下限` —— 62.91 与 31.46 **都能过**。

⇒ 各补一条**绝对值守卫**：

| 守卫 | 判据 | 为什么能区分 |
|---|---|---|
| `_gm_q_launchfeel.py` **L2c** | `LAUNCH_K ≤ --k-max(9.0)` | v7i-8 的 12.86 ⇒ 红 |
| `_gm_q_spinhandoff.py` **H3b** | 挂载 ω `≤ --omega-max(45)` | v7i-8 的 62.91 ⇒ 红 |

★这是 §45.6-5（"顶格类判据在规格变更后会失去区分力"）的**第二次命中** —— 已升级为常规动作：
**凡"×N / ÷N"类规格变更，都要问一句"现有判据还区分得开前后两版吗"。**

### 46.5 教训

1. ★★★**"斜率/变化率"类需求要先把它翻译成"哪个常数"**：本批两个"变化率"分别落在
   `LAUNCH_K` 与 `MV2R_OMEGA_FULL/MV2R_OMEGA_REF`，翻译完就是**改两个数**。
2. ★★★**÷N 类改动必须配绝对值守卫**（见 46.4）。
3. ★★**参数改完要问"哪些量是它的派生量"**：`LAUNCH_K` 一变，蓄能段**帧数**（`π/(2ω)`）、
   满拉射程、`V_MAX` 余量都跟着变；本批只有帧数变了（7→14），其余仍在范围内。
4. ★**help/字符串里的引号**：本批又踩一次直引号内嵌直引号（第三次），已写进纪律。

### 46.6 ★★连带红点：两个尺子的夹具/口径随速度档失效

"速度减半"是**全局**的（`LAUNCH_K` 是所有弹丸的发射口径），所以凡"按旧速度标定过"的臂都要重看。

**① `_gm_q_tapskill.py`（已修，现全绿）**
- `--tap-delay 170ms` 落进**蓄能段**里了 —— `π/(2ω)`、`ω=LAUNCH_K` ⇒ 122ms **翻倍到 244ms**
  ⇒ 点屏被 `boostMaFlying` 的 `if(P._charge)continue` 挡掉（实测 T2a 读数 `1188.37 → 1188.37` 完全没变）。
  ⇒ 改 400ms。
- T4 撞塔臂**平射够不到塔**了：v=2546 时飞 1500px 需 0.59s、期间落 204px > 离地 132px
  ⇒ 必须**带仰角**。★但仰角不能大：>19.5° 时拉点的 y 分量超过离地 132px ⇒ **拉点穿地**（v7i-8 的坑）
  ⇒ 取 **18°**、拉距给满 396。

**② `_gm_q_meteor.py`（M1/M2 已修，M3 保留为红）**
- 逐条读数（改后）：`km = [None×4, 3, None×35]` ⇒ **40 次撞击只撞碎 1 次**（`km` 只在撞碎时记），
  `v1x` 45→1 单调减速，保速比只有末条 0.8571 掉出阈值。
- **M1 口径修正**（正当，非放宽）：由"每条都要有 km"改成"**凡撞碎则 km == MV2R_KM**"——
  原判据把"撞碎次数"（速度档的函数）绑进了"动量因子是否正确"。
- **M2 口径修正**（正当，非放宽）：只在 `v0 ≥ 50px/s` 的条上判保速比 —— 末条 `v0≈7px/s` 已接近
  `SHOT_REST_V=40` 的停演门，比值是数值噪声。
- **M3 保留为红（不修阈值）**：判据是"连撞多块后**末条 v1 ≥ 200px/s**"，
  新档下实测 **25px/s**。★这是**速度减半的必然结果**：弹丸能量减半后撞 40 块本来就该停下。
  ⇒ 按 L044 **不许放宽阈值**；正确出路是 **改夹具（减少撞击块数）** 或 **单独给 mv²/r 一个
  保速/穿透旋钮** —— 两者都要**用户先确认玩法意图**，本轮**如实上报、暂不改**。

---

## 四十七、第三十三批 / v7i-10：视角跟随的"卡一下" + 两条时长 + ω ×1.2（2026-10-12）

> 改前 = v7i-9 `e40c5eaf…`；备份 `_backups/index_20261012_v7i-9_e40c5eaf_post-khalf.html`。

### 47.0 用户原话（逐字，一段里三个主题）

> 「不对啊，感觉这个发射过程有问题，**视角跟随有问题**，感觉松手后是**卡一下**（就是立马变到
> 以发射体为中心的视角，但是应该是要有一个**视角跟随过渡**的，不能这么突兀啊），然后再跟随，
> 而且有的时候，它**干脆就不跟随**，一松手，视角直接跳到建筑物那里
> 还有就是这个**发射物击中物体后的不动的判定**和之后的**视角回去太慢**了吧，这发射体稳定了
> 好久了，他才消失，消失了又隔了很久，视角才回去
> 然后 **mv²/r 的极限旋转速度提升至 1.2 倍**」

### 47.1 现象 1 的根因（**读码即得，不需要探针**）

`stepCam` 的 `case 'follow'` 里写死 **`hard=true`** ⇒ 缓动系数 `k=1` ⇒
**进入跟随的第一帧就把 `CAM.x` 直接设成 `p.gx − W/2`**：

| 用户描述 | 机制 |
|---|---|
| "松手后卡一下" | 发射瞬间弹丸还在**拉点**（世界 ≈ −226）⇒ `target ≈ −926`，而 `play` 档 `CAM.x = slingT ≈ −530` ⇒ **一帧跳幅 ≈ 拉距**（v7i-9 下最大 396px） |
| "干脆就不跟随，一松手视角直接跳到建筑物那里" | 同一行：`CAM.target=Math.min(towerT,_fpx−W*0.5)` —— 弹丸飞远后 target 被 `towerT` **封顶**，配合 `hard=true` ⇒ **一帧到建筑**，看不到任何跟随过程 |

**修法**（一处）：`hard` 只在 **`|CAM.x − CAM.target| ≤ CAM_LOCK_EPS(24)`** 时为真。
- 刚进 follow（误差大）⇒ 走 τ=0.34 缓动 ⇒ **有过渡**（两个子现象一起解决）；
- 追近之后 ⇒ 硬跟随 ⇒ 弹丸**恒在屏中不滞后**（第三批的要求不回归）。
- ★为什么不能"全程硬跟随"：那就是现在的 bug；也不能"全程缓动"：τ 会让弹丸稳定滞后屏心
  （旧注释记过：τ 一改就得同步改 `W*0.45 → W*0.5` 那个补偿）。

### 47.2 现象 2：两条时长（用户没给数，按"明显更快"定）

| 旋钮 | 改前 → 改后 | 说明 |
|---|---|---|
| `SHOT_REST_T` | 3.0 → **1.5** | `m/M/ma/mg` 的"停演 ⇒ 爆开消失"。★**覆盖**更早"用户口径是几秒"的记录 |
| `MV2R_REST_T` | 2.0 → **1.0** | mv²/r 那一发。★**覆盖** v7h 的"稳定后 2 秒" |
| `PEEK_HOLD` | 0.95 → **0.4** | "消失后视角才回去"的那一段。★`PEEK_BLAST=2.0` **不动**（第十五批用户点名"炸完后等两秒看建筑"） |

★ `CAM_SETTLE_T=0.45` **不动**（它的注释记着"取太短会被两个方块相撞之间的间隙骗过去"）。
★ 三个数都在 `__game` 导出里 ⇒ `_gm_q_restshown.py` / `_gm_q_restreuse` 从读数现算，自动适配。

### 47.3 需求 3：ω ×1.2 的口径

「**极限旋转速度**提升至 1.2 倍」有**两种读法**，只有一种有可见效果：

| 读法 | 改动 | 可见效果 |
|---|---|---|
| `MV2R_SPIN_MAX`（防拉爆保护上限） | 180 → 216 | **无** —— 满拉 31.46 离它很远 |
| **满拉时的转速**（= 拉到绷紧极限 396px 时的 ω） | `MV2R_OMEGA_FULL` 10.485 → **12.582** | 满拉 ω **31.46 → 37.75 rad/s** ✓ |

⇒ 取后者。★斜率也随之 ×1.2（拉距没变，端点与斜率只能同倍率）。

### 47.4 新增第 37 支尺子 `_gm_q_camjump.py`（现象 1 的可观测判据）

- **J1** 前提：发射后确实进过 `follow`。
- **J2**（核心）进 follow 后 30 帧内的**单帧最大跳幅** ≤ `--jump-max(60px)`。
  ★60 的来历：弹丸 2546px/s 时**稳态硬跟随**每帧本来就要移动 ≈42px，60 = 42 + 余量。
- **J3** 过渡**确实存在**：进 follow 后首帧误差 > `CAM_LOCK_EPS(24)` 且随后**单调收缩**。

**实测（正臂）**：J1 ✓；J2 **首帧跳幅 18.8px / 全段最大 25.5px** ≤ 60 ✓；
J3 **375.0 → 150.7** 单调收缩 ✓ ⇒ `CAMJUMP_OK`。
（旧版 `hard=true` 时首帧跳幅 ≈ **375px** ⇒ J2 必红 ⇒ L071 成立。）

★**量尺坑（本批第一次）**：J3 首版取 `seg[0]` —— 那是"进 follow 的**前一帧**"（还在 play 档，
`target` 恒等于 `CAM.x` ⇒ 误差必然是 0）⇒ 判据自相矛盾、必红。改成从 `seg[1]` 起算即可。

### 47.5 教训

1. ★★★**"视角突兀/不跟随"这类口述要先去找"哪一档的 `k` 是硬切的"**：本批两个子现象
   （卡一下 / 直接跳建筑）是**同一行** `hard=true` 的两个后果 —— 找到一处就同时解决。
2. ★★**硬跟随 vs 缓动不是二选一**，而是**按误差分档**：误差大 ⇒ 缓动（有过渡）；
   误差小 ⇒ 硬跟（不滞后）。新增的 `CAM_LOCK_EPS` 就是那个分档门。
3. ★★**用户报"太慢"时，先把"慢在哪一段"拆开**：本条有两段（停演判定 / 视角回位），
   各自有独立旋钮（`*_REST_T` / `PEEK_HOLD`），别把它们当一件事调。
4. ★**改"用户先前点名过的旋钮"要在注释里写明覆盖关系**（本批 `*_REST_T` 覆盖 v7h 的 2.0s），
   否则下一个人会以为是误改。
5. ★**"极限/最大"这类词先分辨"玩家看得见的端点"与"内部保护上限"**：本批 `MV2R_SPIN_MAX`
   （180）改了没有可见效果，真正要动的是满拉 ω。

---

## 四十八、第三十四批 / v7i-11：蓄能段时长与新发射速度的"解耦"（2026-10-12）

> 改前 = v7i-10 `134366c8…`；备份 `_backups/index_20261012_v7i-11_cef424e9_post-chargeomega.html`。

### 48.0 用户原话

> 「那个发射还是有问题，为什么松手后那些物体总是**卡一下才发射出去**，不应该**刚松手就立马
>   被绳子回弹给拽出去**了吗」

### 48.1 ★★★根因：**两个独立的物理量被绑死在同一个常数上**

用户 v7i-7 的原话是「松手时**怎么是直接在原地就赋予速度的**？不应该一直是**加速到弹弓平衡
位置**然后再发射出去吗」—— **蓄能段是他点名要的**。所以本批不是"规格反转"，而是
**我的实现有耦合缺陷**：

```
chargeStep:  var w = LAUNCH_K;        // ← 蓄能段的角频率 = 发射速度的斜率
             x(t) = x₀·cos(ωt)        // ⇒ 加速段时长 π/(2ω) 被 ω 锁死
             v_end = x₀·ω             // ⇒ 末速也由 ω 定
```
当年这么写是为了"末速**逐位**等于 `pull·LAUNCH_K`"。但代价是：
**用户上一批要求"初速度的变化率减半"（`LAUNCH_K` 12.86→6.43）时，加速段
`π/(2ω)` 被**动地**从 0.122s 翻倍到 0.244s（≈14.6 帧）** ⇒ 肉眼明显的"卡一下"。

★这是一个**通用教训**：把"手感的一个维度"（加速多快）和"另一个维度"（出口多快）
挂到同一个常数上，用户以后动任何一个都会**连带**改掉另一个，而且**他不会知道**。

### 48.2 修法：解耦成两个常数

| 常数 | 管什么 | 值 |
|---|---|---|
| `CHARGE_OMEGA`（**新增**） | **加速多快**（弹簧刚度） | **20** ⇒ 加速段 `π/40` = **0.0785s ≈ 4.7 帧** |
| `LAUNCH_K`（不动） | **出口多快** | 6.43（满拉 2546 px/s） |

`chargeStep` 里：**相位用 `CHARGE_OMEGA`**、**速度幅值用 `LAUNCH_K`**：
```
w  = CHARGE_OMEGA
ph = w·t
x  = x₀·cos(ph)                    // 位置：仍是 F=kx 的轨迹形状（v7i-7 的要求不回归）
sp = x₀·LAUNCH_K·sin(ph)           // 速度幅值口径 = LAUNCH_K
末帧 gv = −u·x₀·LAUNCH_K           // ★末速仍逐位 = pull·LAUNCH_K
```
★物理上讲得通：**更硬的弹簧 + 不变的出口速度**（`k/m` 与出口速度本来就该是两个参数）。
★"距离单调不增、速率单调不减"两条既有判据仍然成立（`cos`/`sin` 在 `[0, π/2]` 上）。
★下限由 `_gm_q_launchfeel.py` 的 `--chg-min(3)` 约束 ⇒ 不要取到 15 以下。

### 48.3 两处**仪器窗口**修正（蓄能段变短后，尺子抓不到"结束那一帧"）

| 判据 | 旧口径 | 实测（蓄能段 4 帧） | 新口径 |
|---|---|---|---|
| L1 末帧 | `末速/60` 当作"本帧位移" | 末帧 92.9px vs 估的 41.25px ⇒ **假红** | 用**实际末两帧位移** `ds[-2]−ds[-1]`（实测 **120.29** ⇒ 92.9 ≤ 156 ✓） |
| L2 末速 | `vs[-1]`（最后一个 `_charge=true` 帧） | 读到 **2475** = `p0·K·sin(20×0.0667)` ⇒ 那是**蓄能中途**的速度 | 用**弹道首帧** `rec[len(seg)]`（实测 **2540.35** vs 期望 2546.28 ✓） |

★两处都不是放宽：语义分别是"再走一步就到位"与"离开叉口那一刻的速度"，只是不再用
"平均速率"去估"加速段的端点"。

### 48.4 实测

| 量 | 改前（v7i-10） | 改后（v7i-11） |
|---|---|---|
| 蓄能段帧数 | 14 帧（0.244s） | **4 帧（0.0785s）** |
| 末速 | 2546（逐位） | **2540.35**（弹道首帧，误差 0.23%） |
| 满拉射程（20°） | 到右边界 | 到右边界（余 **397.5px**）✓ |

### 48.5 教训

1. ★★★**别把两个手感维度挂到同一个常数上**：本批就是"弹簧刚度 == 发射速度斜率"这一个
   耦合，让用户的一次改动**连带**改掉了他没提的另一个量（他当然不知道）。
   ⇒ 设计常数时问一句："这个数被改时，还有谁会跟着动？"
2. ★★★**用户前后两条需求看似矛盾时，先找"能不能同时满足"的第三个解**：
   本批"要加速段"（v7i-7）与"要立刻弹出"（v7i-11）**不矛盾** —— 只要把"加速多快"
   独立出来，就能"既保留加速段、又短到看不出来"。
3. ★★**蓄能段/采样窗口这类"短过程"的判据，一定要用"相邻帧实测差"**，
   不要用"平均速率 × 时间"去估端点位移（本批 L1 假红就是这么来的）。
4. ★★**帧数变少会暴露尺子的粒度问题**：任何"抓住过程某一帧"的判据，都要问
   "过程缩短到 N 帧时它还能不能抓到"。本批 L1/L2 两条同时中招。

---

## 四十九、第三十五批 / v7i-12：四条（面板残留 / 反弹边界 / 视角滞后 / mg 反弹）（2026-10-12）

> 改前 = v7i-11 `cef424e9…`；备份 `_backups/index_20261012_v7i-12_feaccd8b_post-4fix.html`。

### 49.0 用户原话（四条）

> ① 「那个 **ma 表达式上面的旋转的按钮你没有删除**」
> ② 「这些发射体在**准备阶段**怎么还是能被**甩出视野范围**，要搞**反弹边界**，让他们不被甩出去，
>     **只有松手发射后边界才消失**」
> ③ 「这个视角好像**跟不上 ma** 一样，**在一开始视角就滞后**，mg 也是如此」
> ④ 「**mg 往下砸后，不再往上反弹**」

### 49.1 ① 面板残留（v7i-8 只做了行为、漏了 UI）

- `paramDefForLetter(B,d)` 里 `if(sid==='asize')return ['asize','aang'];` ⇒ `ma`（`mem:['a']`）的
  面板上有两行：**"赋予加速度 a" + "加速度方向 θ"** —— 就是用户说的"**上面的旋转的按钮**"。
- ★v7i-8 当时只加 `_noAcc` 关掉 a 通道的**行为**，**面板没动** ⇒ 玩家仍能拨一个不起作用的旋钮。
- **改**：`return B._noAcc?[]:['asize','aang'];`（只对 `_noAcc` 生效；普通字母 `a` 走 `acc`，不受影响）。

### 49.2 ② 越界：从"删除"改成"反弹"

- 原 `gmFieldTick()`：越界 ⇒ `gmFieldKillLetter/Body`（**直接消失**）。
- **改**：**位置钳回 + 该轴速度取反**（系数 **0.6**，与 `freeL` 既有那套 `d.wx<20` 分支**同源**）。
- ★★**两类对象坐标系不同，这是最容易写错的地方**：
  · 自由字符 `d.wx/d.wy` 是**屏幕系**（世界 x = `wx + CAM.x`）⇒ 边界要**减掉 `CAM.x`**；
  · 整颗体 `B.x/B.y` 是**世界系** ⇒ 直接用边界矩形。
- ★**正被指针拖着**的那一件只**钳位**、不反弹（与指针每帧打架会抖）；"被**甩**出去"发生在**松手之后**，
  那时它在 `freeL`/`bodies` 里，走上面两条反弹路径。
- 出口：`fieldInfo()` 新增 `bounce`（`GM_FIELDKILL` 保留但**恒 0**，因为既有尺子在读它）。

### 49.3 ③ 视角滞后：**速度前馈**（这是本批最"控制论"的一条）

- ★**先排除误判**（子代理静态定位）：`P0.gx` 与 ma/mg 的 `B.x` 是**逐位相等**的同一个数
  （`B.x` 就是由 `P.gx` 写出来的；它们没有 Matter 刚体、主循环积分被 `_flyOnly` 挡掉）
  ⇒ **不是目标点滞后**。
- ★真因 = **一阶指数缓动追匀速目标有恒定稳态误差 `τ·v`**（0.34 × 2546 ≈ **866px**）。
  v7i-10 加的 `CAM_LOCK_EPS(24)` 门让"弹丸全速时误差恒 > 24" ⇒ **永远走缓动** ⇒ 恒定滞后。
- ★**试过但错**的修法：`hard=(CAM.ft>=CAM_FOLLOW_GRACE)||…`（"过渡 0.35s 后硬切"）——
  切换那一帧从"误差还有一百多像素"直接跳到 0 ⇒ **单帧跳幅 539px**（尺子 J2 当场抓住）。
- ★**定版**：把目标**超前一个 `τ·v`**（`CAM.target += P0.gvx·CAM_TAU`）——
  稳态误差**精确归零**且**平滑性完全保留**；前馈后 `|误差|` 自然收敛到 ≤ 24 ⇒ 由原判据
  **自动**切硬跟随 ⇒ **既不瞬移、也不滞后**。
- ★**判据也要跟着改**（`_gm_q_camjump.py` 的 J3）：前馈之后"到 target 的误差"**恒定停在 τv**，
  可它**完全不代表画面**。⇒ J3 改成**产品级语义** `rel = CAM.x + W/2 − px`（**弹丸相对屏心的偏移**）。
  **实测**：`369.8 → 3.2`（单调收到屏心）✓✓ 这才真正证明"跟得上"。

### 49.4 ④ mg 反弹：**实测推翻了我的预判**

- 子代理静态分析说"撞**地面**会弹"⇒ 我本来准备改"撞方块"那一支。
- **实测**（临时探针 `_tmp_v7i12_mgdive.py`，mg 满拉 18° → 620ms 点屏）：
  ```
  点屏前一帧: gvy = +7333   （向下砸）
  点屏后一帧: gvy = -3080   （向上弹）     反弹比 3080/7333 = 0.42 = GROUND_REST
  之后 gy 从 701 升到 -2578（飞向天空）
  ```
  ⇒ **撞地面确实会弹**，弹起 3080px/s。
- ⇒ 用户说的"不再往上反弹"应是**砸到塔（方块）**：那里走
  `P.gvx*=SHOT_KEEP; P.gvy*=SHOT_KEEP`（**只衰减、方向不变**），连撞几层后能量耗尽。
- ★**这条口径正是用户自己此前要的"碰撞效果和 m 一样"** ⇒ **本轮不改，交用户定夺**。

### 49.5 连带红点（全是"判据钉死了旧行为"，做口径修正）

| 尺子 | 红点 | 处置 |
|---|---|---|
| `_gm_q_item.py` **I7/I8** | 判"越界 ⇒ **直接消失**"（`killed` +1） | 改判"**bounce 增加 + 物件仍在 + 抓取不解开**"；新增 **I7b/I8b** 验"松手甩出去也不被删"。★I8 的 `bodies` 期望 = `nb1+1`（**夹具自己新建的那一件没被删**，不是 0 增量） |
| `_gm_q_camjump.py` **J3** | 判"到 target 的误差单调收缩" | 改成"**弹丸相对屏心的偏移**减半过"（前馈让前者恒定） |
| 同上（自查） | `CJ_JS` 取弹丸用 `Q._wbody` ⇒ `m` 是自由字符**没有** `_wbody` ⇒ J3 变**空判据**（假绿） | 放宽成 `Q.gx!=null&&!Q._rest`（与产品 `flyingShot()` 同口径） |

### 49.6 教训

1. ★★★**"UI 上的残留"要跟"行为上的修复"一起做**：v7i-8 关了行为却没删面板控件，
   用户看到的是"一个能拨但不生效的旋钮"—— 比不做还糟。
   ⇒ 凡"删掉某功能"，要同时问：**行为**、**面板**、**出口/文档**三处都删了吗？
2. ★★★**"跟不上/滞后"先判定是"目标点滞后"还是"控制器滞后"**：本批是后者
   （一阶缓动的稳态误差 `τ·v`）⇒ 正确工具是**前馈**，不是"把门放大"或"到点硬切"。
3. ★★**"到目标的误差"不等于"用户看到的偏差"**：加了前馈之后两者差一个常量。
   ⇒ 判据要挂**产品级语义**（弹丸在不在屏心），不要挂中间量。
4. ★★**别用"时间到就切换"来结束过渡**：切换帧会积累一个大跳（实测 539px）。
5. ★★**口述现象与代码结论矛盾时，先做一次最小实测**：本批 ④ 我原打算改"撞方块"，
   实测却发现"撞地面会弹" —— 若不做这一步，就会去改一处**本来对**的逻辑。
6. ★**探针取对象时别假设"弹丸一定是整颗体"**：`m/M` 是自由字符（无 `_wbody`）——
   写窄了会让判据变成**空判据**（静默假绿）。

---

## 五十、第三十六批 / v7i-12（续）：mg 流星坠 + LaTeX + 方块固定样式（2026-10-12）

> 承接 §四十九（同日更晚）。定稿 md5 = **`54409bf0b92eb3a76229d551ba2a7133`**。

### 50.0 用户原话（四条）

> 「我的意思不是说 mg 往下砸没弹，这是**一条新的需求**，要求其就像**很重的流星坠**一样往下坠，
>   速度在**撞破一层一层的方块**时**逐渐减速**，最终到 0，**砸不破时就停下**，**砸到地面也停下**
>   **ma 的旋转按钮还是存在**
>   **下面的框里面的要按 latex 渲染显示，分母分子要换行**
>   然后增加一个功能，**建筑物体固定后，样式变化，里面用斜线填充**」

### 50.1 mg = 流星坠（`P._meteor`）

| 场景 | 行为 | 落点 |
|---|---|---|
| 撞**可碎**方块（`_fragile`，即塔块） | 竖直继续往下，速度 ×**`METEOR_KEEP=0.62`** ⇒ **逐层减速** | `stepBodyShot` 的 (a) 分支，`impact()` **之后**覆盖 |
| 撞**砸不破**的块 | `gvx=gvy=0` ⇒ **当场停下** | 同上 |
| 撞**地面** | **不反弹**（`groundContact` 照调以钳位，再把 `gvy` 覆盖回 0） | (b) 分支 |
| 速度归零后 | 走既有 `_noBomb` 停演计时（<40 持续 1.5s ⇒ 爆开消失） | 不动 |

★**为什么覆盖放在 `impact()` 之后**：`impact()` 负责施力/力矩/位置修正/粒子（少了它方块不会被砸飞、还会穿模），
但它的速度口径是"通用弹丸"的（反弹 + `SHOT_KEEP`）⇒ 调完再用流星坠口径盖回来，两者不打架。
★`METEOR_KEEP` **不复用** `TUNE.smashKeep`（≈0.995，"穿过且几乎不损失动能"）—— 这里要的是每层明显掉一截。

**实测**（`_tmp_v7i12_mgdive.py`，满拉 18° → 620ms 点屏）：

| | v7i-11（改前） | v7i-12（改后） |
|---|---|---|
| `gvy` 峰值（向下） | 7330 | **7330**（点屏那一下不变） |
| `gvy` 最小（向上） | **−3080**（会弹） | **0.0**（完全不反弹） |
| 末态 `gy` | 一路升到 −2578（飞走） | **停在 701 不动** ✓ |

### 50.2 ma 的旋转按钮"还是存在" —— **上轮改错了地方**

- `ma` 是**整颗体** ⇒ 它的面板行走"按 `mem` 推"那条路（`else if(t==='a')ids.push('acc')`）⇒
  得到的是 **`acc`（"加速度 a"）**，而我上轮改的是 `paramDefForLetter` 的 **`asize/aang`** 支 ⇒ 改了个用不上的分支。
- **本轮**：在 `mem` 那条路也加 `&&!B._noAcc`。★两处都改是**双保险**（前者管整颗体选中面板，后者管右键展开）。
- ★教训：**"删控件"要先确认那个体走的是哪条生成路径** —— 整颗体与自由字母是两条路。

### 50.3 「下面的框」= **物品栏里 `mv²/r` 那个格子**

- 子代理先把 `mthHTML()` 与 `#fmenu`（公式示例面板）、BOSS 平台都查了一遍（它们都已上下排）；
- **实测 DOM** 才定位到真凶：`GM_ITEMS` 里 `mv2r` 的 `html` 是 **`mv<sup>2</sup>/r`** —— 分式用**斜杠**写成**一行**。
- **改**：换成页面既有的 `.mfrac` 结构 ⇒「分子 `mv²` → 横线 → 分母 `r`」上下排（与 `mthHTML('\\frac{}{}')` 输出同构）。
- ★顺带**增强 `mthHTML`**：`\tfrac`/`\dfrac` 归一到 `\frac`、新增 `\div`，并让**裸斜杠 `a/b`** 也走分式渲染
  （否则别的 tex 一旦写成斜杠，还会是一行）。
  ★踩坑：斜杠分支第一版写在了 `if(c==='\\')` 块**内部** ⇒ `c==='/'` 时根本不进那个分支 ⇒ 永远执行不到（已改到块外）。

### 50.4 建筑方块"固定"后：斜线填充 + 描边加深

- 方块是**手写 Canvas** 画的（`drawBoundaries()`），且默认契约是"**只描边、内部不填充**"（重量在墨线上）
  ⇒ 新样式**只能加在固定分支里**，默认分支一个字节不动。
- 判定口径与全库同源（4813 的 `_stat`）：**`B.fixed` 或 `B.mb.isStatic`** ——
  两个来源都算（右键"固定" + 填充块冻结），只认一个会漏一半。
- 落点：path 建好之后、`stroke()` 之前 ⇒ `save()→clip()→画斜线→restore()→再描一次加粗加深`。
  ★此处 `save/translate/rotate` 已做好 ⇒ 斜线**跟着方块一起转**，不用重算几何。
- 斜线间距 `max(13, BND_HH*5)`，覆盖半径 = `B.rad` 或 `hypot(hw,hh)`（比 `max(hw,hh)` 大，角上才不会被裁掉）。

### 50.5 连带红点

| 尺子 | 红点 | 处置 |
|---|---|---|
| `_gm_q_tapskill.py` **T3b** | 读到 `(0.00, 0.00)` | `tap_frame()` 原本找"`\|v\|` 跳变**绝对值最大**"；流星坠点屏后 10686px/s **一帧就撞地归零**，归零帧的跳变更大 ⇒ 取错帧。改成只找 **`\|v\|` 变大** 的那一帧（点屏语义就是"提速"）⇒ 读到 `(0.00, 3522.90)` ✓ |

### 50.6 教训

1. ★★★**"删控件"先确认那个体走哪条生成路径**：整颗体（`mem` 推）与自由字母（`paramDefForLetter`）是**两条路**，
   只改一条 = 没改（本批 ma 按钮连改两轮才生效）。
2. ★★★**用户说"不是说 X"时，立刻重新读需求**：本批我按"没弹"去查，查完发现他要的是"**流星坠**"—— 完全不同的功能。
3. ★★**"渲染类"问题先 dump 真实 DOM，再读代码**：子代理静态读了代码说"两处都已上下排"，
   而真凶在第三处（物品栏的 `html` 字面量），**只有 DOM 能指出它**。
3. ★★**公共函数（`impact()`/`groundContact()`）的行为不要直接改**：新语义用"**先调它、再按新口径覆盖**"
   —— 既保住位置修正/粒子/施力，又拿到新行为。
4. ★**探针找"事件帧"要用语义特征**（点屏 = 提速），不要用"跳变最大"这种几何特征。
5. ★**`if(c==='\\')` 块里的代码只对反斜杠命令生效** —— 往里面加别的分支等于没加。

---

## 五十一、第三十七批 / v7i-13：**回退后重做**（三条 UI）（2026-10-12）

### 51.0 用户原话（要求回退）

> 「那个「下面的框」= 物品栏里 mv²/r 那个格子**你还是没有渲染对**，你要不**自己去看看**成什么样了
>  那个建筑方块固定后：斜线填充 + 描边加深**也没做好**，你自己**截图看看**什么样
>  旋转按钮也**没被删除掉**
>  **回退回上一轮重做**」

⇒ 已回退到 `_backups/index_20261012_v7i-12_feaccd8b_post-4fix.html`（回退前那版另存为
`index_20261012_v7i-12d_54409bf0_pre-revert.html`）。

### 51.1 ★★★本批最大的教训：**改 UI 没有"自己看画面"**

- §四十七 那批我自己写过"**改 UI 必须自己先看画面**"（主干时代的纪律 L0xx），
  但 §五十 这**三条 UI 全都只用代码/DOM 推断**就交付了 ⇒ 用户打红。
- ⇒ 本批**全程用截图**推进（`_shots/` 下留档：`A_full` / `B_itembar` / `D_tower_before` /
  `L_itembar_frac` …），每改一处**立刻截图复核**。

### 51.2 ① 物品栏 `mv²/r` 分式（**已验证** ✓）

- **改前**（截图 `_shots/B_itembar.png`）：与 `m`/`M`/`mc²` 并排的**一行** `mv²/r`（斜杠）。
- **§五十 我那版错在哪**：写成 `mv` + 分式(`2`/`r`) ⇒ **分子里漏了 `v`**（把 `v` 留在分式外）
  ⇒ 变成"`mv` 后面跟一个小分式 2/r"，与 `m·(v²/r)` 的语义不符。
- **定版**：`m` 在分式**外**、**分子 = `v²`**、分母 = `r`（页面既有 `.mfrac` 结构）。
- **复核**（截图 `_shots/L_itembar_frac.png`，3× 放大）：分子 `v²` / 横线 / 分母 `r` **上下排** ✓
  与 `mc²`/`ma`/`mg` 风格一致 ✓

### 51.3 ② 旋转手柄"还是存在"（★★ 真因是**两道门只改了一道**）

- 显示旋转手柄有**两道门**（`refreshHover` 里）：
  · 第一道（约 7234 行，管"要不要给驻留期"）**有** `!_hasA`；
  · **第二道**（约 7244 行，真正 `classList.add('on')` 的那道）**漏了** `!_hasA`。
- ⇒ 只要 `ma` 的 `hasA` 为真 ⇒ 第二道放行 ⇒ **手柄照样显示**；
  而 `pointerdown` 那边（约 5545 行）也有 `if(_hasA2)return;` ⇒ **按了不转**，
  于是现象正好是用户描述的"**按钮还在，但没作用**"。
- ★★**历史注释显示这个 bug 被反馈过三次**（R131-51 → R131-54f → R131-55b），
  每次都去改**判据**（`mem` 含 a → `accGive` → `glyphs`），而**真凶一直是漏了第二道门**。
  （实测 `ma` 的 `glyphs` = `["m","(","a","+","m",")"]` ⇒ `_hasA` 本来就是 true，判据从来没坏。）
- **定版**：把 `!_hasA` 补进第二道门。★**两道门必须用同一个条件**，否则就是"一半生效"。

### 51.4 ③ 建筑方块固定后斜线填充（**代码就位，但本轮无法出图验证**）

- ★**先量后判**：加临时诊断出口跑了一次 ⇒ **从未触发** ⇒ 证明**塔块既不 `fixed` 也不 `mb.isStatic`**
  （它们是自由刚体，能被打倒）⇒ **"固定"要靠玩家右键触发**，所以我在自动化里看不到效果。
- 判定口径：`B.fixed || (B.mb && B.mb.isStatic)`（右键固定 + 填充块冻结，两个来源都算）。
- ★**画法试了三版**（前两版都被截图否掉，留档 `_shots/F_tower_after.png` / `H_tower_v2.png`）：
  · v1 `clip()` + 手画斜线 ⇒ 只剩角上几个星点（`clip` 与 `traceWPath` 的路径配合不上）；
  · v2 `createPattern` + `fill()` ⇒ 内部仍空白（`fill()` 也没填出区域）；
  · **v3（定版）**：自己从顶点算**包围盒**、`cvx.rect()` 建**一定闭合**的矩形路径再 `clip()` 画斜线
    ⇒ 不依赖那个路径的形状。
  ★顶点 `B.pts` 在**局部坐标系**（外层已 `translate`）⇒ 直接用；塔块/多数方块是矩形，包围盒与本体一致。
- **描边**同时加粗加深（`BND_HH*1.9` + 更深色）⇒"样式变化"。
- ★**待用户右键固定一块方块后确认**。

### 51.5 教训

1. ★★★**改 UI 必须自己看画面**：截图比 DOM/代码推断可靠得多（本批三条全靠它才定位）。
2. ★★★**同一个条件出现在多处时，要一次全改**：本批旋转手柄的 bug 被反馈三次，
   源头就是"第一道门改了、第二道门没改" —— 判据换了三轮都是白换。
3. ★★**用户说"还是不对"时，先把"我的实现"和"用户看到的"对齐**：本批分式那次是
   **我自己写错了分子**（漏 `v`），与"页面没有 LaTeX 机制"完全无关。
4. ★★**canvas 的 `clip()`/`fill()` 别假设路径形状**：`traceWPath` 产出的路径不一定是你以为的闭合轮廓 ——
   自己建一个**确定闭合**的路径（`rect()`）最稳。
5. ★★**"看不到效果"先查"触发条件有没有满足"**（本批塔块压根没 fixed），不要急着改画法。

---

## 五十二、第三十八批 / v7i-14：分式再修 + 斜线定位 + ma 加速粒子（2026-10-12）

> 用户带**截图**反馈。定稿 md5 = **见 §52.4**。

### 52.0 用户原话

> 「你这个公式还是不对啊，**那个 m 应该也是和分母一起的**啊 `[截图]`
>  这个固定也不对，你看固定后成什么样了 `[截图]`
>  还有那个 **ma 加速的时候要往后突然喷出一些粒子**代表加速了」

★ 用户截图里的**固定效果**：斜线画在格子的**左上方外部**（格子内部是空的）——
这张图直接给出了真因，省掉了我上一轮所有的猜测。

### 52.1 ① 分式：`m` 要进**分子**（**已截图验证** ✓）

- §五十一 我按 `m·(v²/r)` 理解，把 `m` 放在分式**外**；
- 用户要的是 **`(mv²)/r`** ⇒ **分子 = `mv²`**、分母 = `r`。
- 复核（`_shots/N_itembar_frac2.png`）：第 4 格 = `mv²` / 横线 / `r` ✓ 与 `mc²`/`ma`/`mg` 风格一致。

### 52.2 ② 斜线填充：**包围盒偏了**（用户截图定位）

- **现象**（用户截图）：斜线整片画在格子**左上方外部**，格子内部空白。
- **真因**：`B.pts` 的**原点不在质心** —— `traceWPath` 直接用 `pts`，而外层已
  `translate(B.x,B.y)` ⇒ 说明 pts 是"相对某个点"的坐标。我按 pts 算出的包围盒**整体偏掉**，
  `clip()` 区域跟着偏 ⇒ 斜线跑到格子外面。
- **修法**：不去猜那个原点 —— 直接把包围盒**平移到自己中心落在局部原点**
  （`_mnx -= (_mnx+_mxx)/2`，y 同理）。★均匀矩形的质心 = 几何中心 ⇒ 一定对得上本体；
  `B.hw/hh` 那一支本来就是以质心为原点的，不需要再挪。
- ★**上一轮我"看不到效果"的原因**：塔块既不 `fixed` 也不 `isStatic`（自由刚体）⇒
  "固定"要玩家右键触发，而**右键菜单在自动化里打不开**（实测 `候选「固定」项：[]`）。
  ⇒ 这条只能靠用户验证。

### 52.3 ③ ma 加速 = 往后喷粒子（新增 `burstParticlesDir`）

- 用户：「ma **加速的时候要往后突然喷出一些粒子**代表加速了」。
- `burstParticles` 是**全向随机**的（给爆炸/消失用）⇒ 另写一支 `burstParticlesDir(cx,cy,n,sp,dx,dy,spread)`
  （`burstParticles` 一个字节没动）。
- 落点：`boostMaFlying()` 里 `P.gvx*=2; P.gvy*=2;` **之后** —— 方向取"**加速后**速度的反方向"
  （加速瞬间的速度方向才是"前"），数量 10、寿命 0.30~0.75s（要"**突然**喷出"，不是持续冒烟）。

### 52.4 回归

（待填）

### 52.5 教训

1. ★★★**用户带截图时，先看图再读代码**：这张图一眼就指出"斜线偏到左上方"，
   而我在上一轮用诊断出口只查到"分支没进"，方向完全不对。
2. ★★**"局部坐标系的谁"是个高频坑**：`translate(B.x,B.y)` + `B.pts` 的组合里，
   **pts 的原点是哪**必须确认；不确定时用"平移到自己中心"这种**不依赖原点**的写法。
3. ★★**几何类视觉 bug 的最短路径是截图** —— 代码推不出"偏到哪了"。

---

## 五十三、第三十九批 / v7i-15：斜线居中 + 粒子加大（2026-10-12）

### 53.0 用户原话

> 「这个固定后**还是没变化**，**你自己去固定截个图不就知道了**
>  这个加速的粒子效果**不明显，根本看不出什么来**」

### 53.1 ★★★斜线：**我做不到在自动化里复现"固定"**（试了 9 轮，如实记录）

按顺序试过并**全部失败**：
1. 右键点格子**内部** ⇒ 不弹菜单（`contextmenu` 里有 `nearInk` 门：**只在墨线上响应**，
   空心方块内部不算）；
2. 扫 6 个坐标 ⇒ 全落空（**坐标换算错**：截图是缩放后的显示尺寸，`×1.296` 才对上 CSS）；
3. 修正坐标后在 `y=500` 横扫 ⇒ 无命中（那一行没有墨线）；
4. 在 `y=560/600/650` 以 12px 步长扫 ⇒ **全落空**（塔的墨线**比 12px 还窄**，被步长跨过去了）；
5. 用已知命中的 `(635,560)` ⇒ 菜单弹出 ✓、点了"固定" ✓ ⇒ **但截出来的是弹弓**
   （`nearInk` 命中的是弹弓，不是塔）；
6. 查 `__game.towerCenterX` ⇒ `None`、`CAM.mode='back'` ⇒ **塔还没生成**；
7. 等进 `play` 档（3.5s）⇒ `towerCenterX` **仍然是 `None`**、截图里**没有塔**；
8. 临时加 `window.__hatchAll` 调试开关**强制**画斜线 ⇒ **画面毫无变化** ⇒
   **这个场景里根本没有走通用路径的 W 体**（地面走的是 `drawBeltBody`/`drawGroundBody` 那条支路）；
9. ⇒ **结论：当前默认场景里没有塔、也没有别的通用 W 体，我无法触发"固定"**。

★**正确的工作流其实是用户那张截图**（§五十二 就是靠它一眼定位的）——
我在第 2~9 步上花的 9 轮属于**过度消耗**，应当**早点把"请再截一张"作为验收手段**。

★ 本轮能做的、也是唯一该做的：**把"包围盒居中"这个修法留在代码里**（它直接对应"斜线偏到格子外"
那个现象），请用户固定后**再截一张**确认。

### 53.2 加速粒子：**已加大并拍图验证** ✓

用户说"看不出什么来" ⇒ 全面加大：

| 参数 | 改前 | 改后 |
|---|---|---|
| 数量 | 10 | **26** |
| 半径 | 1.2~3.2 | **2.2~5.4** |
| 寿命 | 0.30~0.75s | **0.50~1.20s** |
| 速度 | 180~560 | **250~790** |
| 起点抖动 | ±7 | **±4**（让尾焰更"成束"） |

**实测截图**（`_shots/Y_ma_particles.png`）：点屏后 90ms，屏幕中偏左一团约 25 颗的粒子、
成束向后散开；而 `ma` 已经飞到右方 382px 外（2546px/s × 150ms）——
★ 粒子**留在加速点往后喷**，方向与位置都对 ✓

### 53.3 教训

1. ★★★**"我自己截个图"有时做不到**：当触发条件依赖场景实体（塔）而该实体在默认场景里不存在时，
   **不要无限试** —— 试 2~3 次拿不到就**转成"请用户截图"**（用户就在现场，成本比我低得多）。
2. ★★**坐标换算要确认"截图尺寸 vs CSS 尺寸"**：`device_scale_factor` 与显示缩放会叠加，
   我前两次全错在这里。
3. ★★**调试开关（`window.__xxx`）也要能"真的看到效果"** —— 本轮加的 `__hatchAll` 因为
   **场景里没有对象**而毫无作用，等于没验证。
4. ★★**"效果不明显"类反馈 → 直接成倍加大**（数量/尺寸/寿命/速度一起动），比逐项微调快。

---

## 五十四、第四十批 / v7i-16：斜线**真因 = 调用顺序**（2026-10-12）

### 54.0 用户原话

> 「还是偏的，**为啥你不能自己固定后再截图**，那个的触发路径就是**右键那个物体，然后点击固定按钮**，
>  这是日志 `rec_2026-10-12-13-51-40.json`」

### 54.1 ★★★日志给了两条决定性信息

`kind='sandbox-rec'`、`v=2` 的**沙盒录制**格式，含 `meta / env / init / frames / events`：

1. **真实操作序列**（`events`）：
   ```
   t=1887ms  down btn=2 (683.5, 253.5)  CANVAS#cv.cv   ← 右键物体
   t=2573ms  down btn=0 (720.0, 288.5)  "固定"          ← 点固定
   ```
   视口 = **1432×751**、`groundY=601`（不是我用的 1400×900 / 720）。
2. **场景快照**（`init.bs`，10 个塔块）：
   ```
   k:'W', s:'rect', x:1635.73, hw:32, hh:32,
   pts:[[-32,-32],[32,-32],[32,32],[-32,32]]        ← ★关键证据
   ox:-1635.73, oy:-566.72                          ← 原点重定位补偿
   ```

★★★ **`pts` 就是"以质心为原点的局部坐标"**（`hw/hh=32` 与 `±32` 完全对上）
⇒ §五十三 我那版"把包围盒平移到自己中心"**平移量恒为 0，是彻头彻尾的空操作** ——
用户说"还是偏的"**完全正确**。（我当时是靠"推不出原点在哪"去猜，而证据就在一个 `pts` 里。）

### 54.2 ★★★真因：**调用顺序**（不是几何）

`drawBoundaries()` 里原来的顺序是：

```
cvx.beginPath(); traceWPath(...);   // ① 建"本体轮廓"路径
…填充块： cvx.beginPath(); cvx.rect(...); cvx.clip(); …斜线… ;
                                    // ② ★beginPath() 把①的轮廓路径**清掉了**
cvx.lineWidth=…; cvx.stroke();      // ③ ⇒ 描的是"最后一条斜线"，方块轮廓根本没被描
```

`beginPath()` 会清空当前路径 —— 我把它放在了描边**之前**，于是**斜线没有正确的裁剪边界、
方块轮廓也丢了**。这与"几何偏不偏"毫无关系。

### 54.3 定版顺序

```
① stroke()               ← 用原轮廓描边（固定时 width=BND_HH*1.9、色更深；这是唯一描边出口）
② clip()                 ← ★直接裁"刚描过的本体轮廓"，不再自己算包围盒
③ 画斜线                  ← 允许 beginPath()，此时它已经没有下游消费者
④ restore()
```

★ 因为**不再需要算包围盒**，"偏"从根上不可能发生（圆 / 多边形 / 复合轮廓一律正确）。
★ 开放笔画（非闭合）跳过填充，只描边。

### 54.4 ★★"为什么你不能自己固定后再截图" —— 我做不到，如实说明

我在自动化里试了 **15 轮**，逐条记录失败原因，供以后直接跳过：
1. 右键点格子**内部**不弹菜单 —— `contextmenu` 里有 **`nearInk`** 门（只在**墨线**上响应，
   `lim2=(BND_HH*1.55+INK_GRAB_PAD)²`，只有几像素）；
2. 坐标换算错（**截图显示尺寸 × 显示缩放**才是 CSS）；
3. 扫 `y=500` 那行没有墨线；`y=560/600/650` 以 12px 步长全落空（**墨线比 12px 还窄**）；
4. 用已知命中点 `(635,560)` ⇒ 菜单弹了也点了"固定" ⇒ **但命中的是弹弓**；
5. `__game.towerCenterX=None` + `CAM.mode='back'` ⇒ **塔没生成**；等进 `play` 仍是 `None`；
6. 临时 `window.__hatchAll` **强制**画斜线 ⇒ **画面毫无变化**（场景里**没有走通用路径的 W 体**）；
7. 读了 `nearInk` 源码确认坐标口径；确认 canvas **无偏移**（`l=0,t=0`）；
8. 按 `init.bs` 反推塔在世界 `x≈1635`、屏幕 `x≈2165`（**在视口外**），
   而截图里塔在最右侧 —— **我的场景与用户场景布局不同**；
9. 用用户的原始视口 `1432×751` + 原始坐标 `(683.5,253.5)` 右键 ⇒ **仍不弹**（布局仍不同）。

★★★ **教训**：**验证不了就早说**。我在第 2~3 轮就该把"请用户再截一张"作为验收手段 ——
§五十二 正是靠用户截图一眼定位的，而我后面十几轮全是**低效消耗**。
★ 本轮**有收获**（拿到 `pts` 与 `init` 快照），但时间成本远超收益。

### 54.5 教训

1. ★★★**证据常在一个你没想到的字段里**：`init.bs` 的 `pts` 一行就否掉了我"猜原点"的两版修法。
   ⇒ **能拿到快照/日志时，先看数据再改代码**。
2. ★★★**`beginPath()` 会清空当前路径** —— 任何"先画别的、再描边"的写法都必须确认路径没被吃掉。
3. ★★**"我复现不出来"要早讲**：超过 2~3 轮拿不到，就转"请用户截图/给日志"。
4. ★★**用户给的日志/录制文件价值极高**（真实坐标 + 视口 + 场景快照）——
   收到后应**先解析 `meta/init/events`**，再决定怎么改。

---

## 五十五、第四十一批 / v7i-17：发射体存活超时强杀（2026-10-13）

### 55.0 用户原话

> 「发射体增加一个判定，因为有的发射体可能**陷入一些死循环**导致**一直在动但是是在循环的动**，
>  所以**发射后 20 秒如果还在的话直接强制消失**」

### 55.1 实现（`SHOT_LIFE_MS=20000`）

- **落点**：`stepShots(dt)` 循环的**最前面**（`_wbody` 分流**之前**）⇒ **自由字符与整颗体都覆盖**；
  并且 `continue` 之后本帧再没人碰这一发 ⇒ 不会"半清理"（既算了弹道又删了对象）。
- **计时用墙钟** `performance.now()`，**不是累加 `dt`**：`dt` 会被暂停/`frozen` 吃掉，
  而死循环弹丸恰恰可能经历各种帧率异常 —— 只有墙钟才是"发射后 20 秒"的**字面口径**。
- `_bornAt` **懒初始化**：本批之前的存量弹丸第一帧补上，从补的那一刻起算（不当场判死）。
- `shotExpire(P,i)` 分两类走**既有的**退场路径：整颗体 = `_noBomb` 停演分支同款
  （`burstParticles + B._shotBody=null + splice + killBody`）；自由字符 = 滑停退场同款。
  **兜底**：无论中间哪步抛异常，最后都保证 `shots.splice(i,1)`（否则每帧重试）。
- 新增单调累计量 **`stats.shotExpired`**；★与 `restGone` **分开记**（那个按**速度**判、这个按**时长**判）。

### 55.2 尺子 `_gm_q_shotlife.py`（三条，含负对照）

| 判据 | 内容 |
|---|---|
| **L3a**（负对照） | **正常**发射后 `shotExpired` **不增** —— 防"一发射就杀掉"也能让 L1 变绿（假绿） |
| **L1** | 自由字符：把 `_bornAt` 前移 **19.95s** ⇒ **下一帧**触发 ⇒ `expired` +1 且 `shots` 归零 |
| **L2** | 整颗体 `mc²`：同上（★**退场极快**，要重试一次；两轮都拿不到就判 INCONCLUSIVE） |

### 55.3 ★★★量尺上的三个坑（每个都让我先假红了一轮）

1. ★★★**`ctx.add_init_script("localStorage['sandbox_ui_mode']='desktop'")` 必须加**：
   不加的话页面落在 **touch-ui 模式**（`body.class` 含 `touch-ui touch-panel-folded`），
   物品栏拖拽交互与桌面模式不同 ⇒ **发射完全不生效**（连"装填"都没发生，`shots` 恒 0）。
   ★这是**所有发射类尺子的前置条件**，以后新写尺子第一句就该抄上。
2. ★★**槽位要按 `data-gmitem` 属性找**（`[data-gmitem="m"]`），不要按 `#gmitems` 的子元素**索引**。
3. ★★★**"真等 20s"这种判据在物理世界里不成立**：弹丸 1~3s 就落地退场 ⇒ 永远观察不到强杀。
   ⇒ 正解是**不改产品常数**，而在页内把这一发的 `_bornAt` **往前挪到阈值前一瞬**
   （`-=19950`）⇒ **下一帧就触发** ⇒ 几帧内读到，且走的仍是**同一段产品代码**（不是桩）。

### 55.4 教训

1. ★★★**新写发射类尺子先抄三样**：`add_init_script(desktop)`、`wait_play`、按 `data-gmitem` 取槽位。
2. ★★**判据要能"在弹丸还活着的时候"下嘴**：任何"等 N 秒后看"的判据都要先问
   "那个对象能活到 N 秒吗"。
3. ★★**负对照（不早杀）与正判（到点杀）要成对**：只有正判的话，"一发射就杀"也是绿的。

---

## 五十六、第四十二批 / v7i-18：**维护批**——回归体系修复（2026-10-28，无产品改动）

> 本批 **`game_mode/index.html` 一个字节没动**（= v7i-17 `ff8d7b6f`）。全部改动在尺子/基建/文档。

### 56.0 背景（新 agent 接手盘点）

用户：「我现在换了一个 agent 来管理这个项目……看看有没有什么地方需要优化一下的」。
盘点发现回归体系三处系统性问题，本批一次修完。

### 56.1 ★38 支尺子全部裸跑崩溃（GBK）→ 已修

`_gm_q_*.py` 打印 `⇒/−` 等字符，在 PowerShell 裸跑（无 `PYTHONIOENCODING`）即
`UnicodeEncodeError` 崩溃（`_gm_q_meteor/_gm_q_tapskill/_gm_q_item` 实测），全量回归能活
只是因为 Git Bash 环境恰好带 UTF-8。新 agent 一上手就会踩。
**修**：38 支全部加 `sys.stdout.reconfigure(encoding="utf-8")`（AST 全过）；
`_tmp_v7sym_reg.sh` 加 `export PYTHONIOENCODING=utf-8`。

### 56.2 METEOR 尺子工况漂移（M1/M3 假红）→ 已修（改夹具不改阈值）

- **根因**：`--dx/-130` 是 v7h 按 `LAUNCH_K=12.86` 选的；v7i-10 K 减半后同拉距初速
  1782→890 ⇒ 弹丸到塔前落地慢滚：40 条命中 **0 撞碎**（km 全 None ⇒ M1 前提塌）、
  第 3 条 v1=37 ⇒ M1/M3 双红。**M2 保速比 0.98 一直绿** ⇒ 不是产品回归。
- **修**：夹具改满拉 `(dx,dy)=(-376,123)`（|d|=396 ⇒ 初速 2546，仰角 18°）。
  M3 判据从"末条 v1≥200"（末条序号随塔规模漂移）改为"**第 multi_min 条** v1≥200"
  （固定早期窗口）；M1 容差 1e-6→1e-3（浮点尾差）。
- **双臂验证**：正臂 4/4 绿（km=[3,3,3] 3/3 撞碎、第 3 条 v1=2393）；
  CAL 负对照（v7g `0083727e`）仍 3 项红（km=1.0 / keep 0.41 / 只 2 条命中）——**区分力在**。
- ★**收尾复跑时又抓到一处载体不稳**（二次修正 M3）：满拉 2546px/s 下弹丸**撞碎 2 块就
  打穿塔身飞走**，碎块散架后**不再记命中流水** ⇒ `len(log)` 在 2~3 之间随相位跳
  （三连跑 2/2/2 条），而 v1 稳定 2394~2406、`smashed=2` —— 物理语义完全满足，
  只是**载体漏记**。⇒ `multi_ok` 改成 `len(log) + stats.smashed ≥ multi_min`。
  复验：正臂三连跑全绿（3/4/6 条），CAL 仍 `METEOR_BAD`（M1/M2 红）。
  ⚠**代价如实记**：CAL 的 M3 单项已无区分力（2+1=3 达标、v1=312 vs 正臂 2404，
  差 7.7 倍但都在 200 阈值之上）；要恢复需把 `tail_min` 200→~800，那是**改阈值**，
  须先与用户确认，本批不动。

### 56.3 ★★probe 的"沉默红"考古（本批最大的发现）

- **`GM_ALL_OK: False` 从 v7i9 起持续 19 轮**，但历届收尾只 grep `BAD|FAIL` 字样 +
  数 `rc=0` 行数 ⇒ probe 的红被**并进"36/37"的笼统计数**，全部记在 METEOR 头上。
  本批 METEOR 修好后 probe 的红才浮出水面。
- **J（跟随居中）**：极差从 v7i12 起稳定 16~17px（九轮回归逐帧记录在案），阈值 12 是
  **前馈时代之前**标定的。v7i-12 加速度前馈（`target+=gvx·τ`，修"相机落后"）后，工作点
  本身就是"弹丸恒偏屏心 ~8px"（前馈的定义）。**A/B 实证**：旧产品 v7i-12 今天跑也是
  16.7px；负对照 v7i-11（前馈之前）极差 166px/均值 930 —— 分得非常开。
  ⇒ 极差阈值 12→**40** 重定标（≈当前 2.4 倍、负对照 1/4，两侧余量都在）。
- **E（撞碎）/G（碎片）**：与 METEOR 同根（K 减半后 m 弹丸 890 只推不碎），
  但**本批不改**：m 是自由字符（碰撞半径 ~20px），meteor 满拉口径**不能照抄**——
  实测 (dx,dy)=(-376,123/150/180/210) 四组全部 `hitPt=None`（从塔底/顶擦飞），
  且满拉把 J 的采样窗从 23 帧毁到 7 帧（极差 304 假红）。
  ⇒ **参数保持 (-130,60)，E/G 如实留红**；重标定需先量 m 弹丸满拉的真实轨迹
  （逐帧 x/y、命中层位），是下一批的活。★不是产品回归（同产品 mv²/r 满拉 3/3 碎）。

### 56.4 其它

- MEMORY.md 超预算 7544→压回（z 系列整块外移 OPS.md §T；§0 版本管理块与 §S 重复的压缩；
  BUGFIX 计数改"读文件别背数"）。
- **git 纪律入 MEMORY §一**：批次回归绿 ⇒ **当场 commit**（`backups/` 11-21 整体消失后
  commit 是唯一快照；game_mode v7i-13~16 中间态就是没赶上进 git 丢的字节级可复现）。
- 主干 `_reg_times.tsv` 挂着的未提交改动本批一并提交。

### 56.5 教训

1. ★★★**收尾 grep 不能只认 `BAD|FAIL` 字样**：`GM_ALL_OK: False`（rc=1）不含这些词，
   沉默红能一路漏 19 轮。数 `rc=0` 行数也数不出（都是"少 1"）。⇒ **按 `rc=` 分行数 + 名字点名**。
2. ★★★**改产品旋钮（LAUNCH_K/MAX_PULL）时，凡发射夹具都要重跑**——当年尺子里写了警示
   （"再动 LAUNCH_K 必须重跑本臂"），v7i-9/10 动 K 时没执行。同类旋钮改动 ⇒ grep 全部
   `_gm_*` 的 `--dx/--dy` 夹具。
3. ★★**满拉口径不能跨弹丸照抄**：mv²/r（半径 120 轨道弹）能碎的方向，m（~20px 字符）
   可能擦飞；新夹具必须实测 `hitPt`。
4. ★★**判据阈值是"工作点的函数"**：产品语义变更（前馈、K 减半）后旧阈值量的是旧工作点 ——
   重定标必须带负对照 A/B（本批 J 的 16 vs 166、METEOR 的 3/3 碎 vs 0.41 保速）。

---

## 五十七、第四十三批 / v7i-19：**待发字符的待机动画**（2026-11-19）

### 57.0 用户原话

> 「game_mode 弹弓待发的字符」
> 「就像**愤怒的小鸟**一样，字符在下面等待时会**随机跳动**，或者**翻个跟头**，动作要**灵动**」
> （参考站点 `jianjimi.cn/static/desktop-bounce/`「桌面蹦迪 by LXG」）

### 57.1 调研结论：**没有开源实现可抄**

- 「桌面蹦迪」是**闭源单文件 EXE**（无代码签名、无仓库链接），官网只有介绍文案；
- GitHub 上唯一沾边的是 `LocalInTheEngineer/IconRave`（图标物理+跟唱），**不是同一个项目**；
- 用户给的录屏 3.8s 只录到网页演示区（海浪模式：图标按蓝波起伏、各自缩放/倾斜/翻转）。
- ⇒ 按录屏**自己实现**。先做了独立实验页 `game_mode/_lab_bounce.html`
  （8 个 m 排队，影子/二次回弹/整圈翻跟头），调顺手后再并进产品。

### 57.2 实现：**只改渲染，物理零污染**

落点（三处 + 一个状态机）：

| 位置 | 改动 |
|---|---|
| `place()` | 加可选第 7 参 `scy` ⇒ `scale(sx,sy)` 双轴（不传时与改前**逐字等价**） |
| `placeLetter()` | 自由/grab 分支读 `d._idleOff`，有偏移就叠加 `dx/dy/th/sx/sy` |
| `sl.idle` | 新增动画状态（`who` 绑定字符，换人即复位） |
| `gmIdleTick(dt)` | 状态机 + 发布 `_idleOff`（紧跟 `tickLoad()`，用本帧的 `sl.pull`） |

动作：**小跳**（下蹲压扁→抛物线→落地回弹，30% 连跳）、**翻跟头**（52~88px 抛高，
整圈 360° 或半圈落地翻回）、**压扁回弹**、**左右张望**、常态**摇摆 + 呼吸**；
每轮 0.3~1.1s 随机触发 ⇒ 错峰、不像机器循环。

### 57.3 ★★★三个"改对了但看不见"的坑（都靠实测揪出来）

1. **`sl` 跨作用域** —— `placeLetter`（L4675）在外层，`sl`（L17001）在 IIFE 里
   ⇒ 直接读会抛 `sl is not defined`，**把页面初始化打断**（页面永远停在 `intro`、
   物品栏不建、`[data-gmitem]` 数 0）。⇒ 改成偏移**挂在字符自己身上**（`_idleOff`）。
   ★诊断方式：`pageerror` 监听 + 与 `git HEAD` 基线做 A/B。
2. ★★★ **状态跑了 ≠ 画面动了** —— `placeLetter` 只在**位置变化**时被主循环调用，
   待发字符站着不动 ⇒ 没人重画 ⇒ **DOM transform 冻结在装填那一刻**
   （铁证：`_idleOff.sx` 1.184→1.467，`transform` 十帧都是 `scale(1.01302,1.02008)`）。
   ⇒ 发布偏移后**主动 `placeLetter(A.who)` 请求重绘**。
3. ★★ **装填本身有 ~7px 固有偏差** —— `sl.pull` 装好后是 **7**（不是 0），
   而"拉弓即停"阈值原先定 8 ⇒ 两个分支每帧交替、`A.t` 被一路清零 ⇒ 动作**永不触发**
   （`t` 在 0~0.03 抖动）。⇒ 阈值提到 **26**（盖住装填偏差、远小于真拉弓的 ≥40px）。

### 57.4 视觉调参（第一次做出来"几乎看不出"）

字符装填后被 `upgrade()` 放大到 96px 并**埋在 60px 宽的叉口里**，木叉把两边挡掉。
⇒ 加"待发站位"：`IDLE_LIFT=13`、`IDLE_GROW=0.20`，用 `boost` 做 0→1 的平滑权重
（装填瞬间 `boost=1` 直接就位；拉弓时平滑退回，不会弹一下）。
并把幅度加大：小跳 34~68px、翻跟头 52~88px、压扁到 `sy=0.64`、呼吸 3%。

### 57.5 判据 `_gm_q_idleanim.py`（五条）

| 判据 | 内容 |
|---|---|
| **I1** | 44 帧内出现 ≥2 种非 idle 动作、≥3 帧有非零偏移 ⇒ 动画在跑 |
| **I5** | **DOM `transform` 出现 ≥3 种取值** ⇒ 渲染真的在更新（专防坑 2 的假绿） |
| **I2** | 采样全程 `wx/wy/gx/gy` 只有 1 种组合、`gv=(0,0)` ⇒ **物理零污染** |
| **I3** | 拉弓 40px 后 5 帧内偏移归零 ⇒ 不干扰瞄准 |
| **I4** | 松手后 `shots≥1` 且 `sl.idle.who` 清空 ⇒ 发射无残留 |

`VERDICT: IDLEANIM_OK` ✓（回归 39 单元）

### 57.6 教训

1. ★★★**判据必须量"产品真正用来画的那个量"**：I5 直接读 DOM，正是它把坑 2 钉住的。
2. ★★**新加全局引用前先确认作用域**：跨 IIFE 引用会以"初始化静默中断"的形式炸，
   症状（卡 intro）离原因（一个未定义变量）很远 —— 用 `pageerror` + 基线 A/B 最快。
3. ★★**"阈值"要留出**装填/落位这类**固有偏差**的余量**（本例 7px vs 阈值 8px）。
4. ★★**动画调参要看剪辑过的连拍**：单帧截图看不出"没动"，按状态抓图才看得清。
5. ★★★**过程文件不留在工作区外**：本轮把下载的源码副本放到 `D:\111临时文件` 被用户点名，
   已按规矩 `trash_move` 清掉；项目内的调试脚本用完同样清（见 §56.4 的归档约定）。

---

## 五十八、第四十四批 / v7i-20：**待发队列（愤怒的小鸟式）**（2026-11-19）

### 58.0 用户原话（纠正了 §57 的理解错误）

> 「这里**没有动画**啊，我指的是**这些字符在待在这底下时**有动画，鼠标抓握时和用弹弓发射后
>  动画就停止了，并且修改一下，鼠标现在**不能自由抓握**这些在地面上待发射的字符，
>  而且它们**一个一个排着队，跳到弹弓上**进入发射状态后**才能抓握拉弓发射**，就和愤怒的小鸟一样，
>  **一个发射完另外一个跳过来补位，依次排序**」

★★ §57 做的是"弹弓上那个字符"的待机动画 —— **做错了对象**。用户要的是**地面上那排待发字符**，
而且是"排队 + 自动跳上弹弓 + 补位"的整套流程。

### 58.1 实现

| 部件 | 做法 |
|---|---|
| `GMQ` | `list`（按屏幕 x 降序，队首离弹弓最近）+ `loaded`（站在皮兜上、**唯一可抓**的那个）+ `hop` |
| 建队 | 进 play 后扫 `freeL`，收「地面静止的自由字符」⇒ 实测开局是 `3×m + 1×M` |
| 跳上弹弓 | 队首走 **0.5s easeInOutQuad 弧线**（`GMQ_HOP_ARC=46`）到皮兜，到位后 `_qState='ready'` |
| 抓取闸门 | 外层抓取分支调 `GMQ.blocks(d)`：非 loaded 的队列成员**一律拒绝** |
| 补位 | `tryLaunch` 自由字符成功分支 ⇒ `gmQueueOnLaunched(L)`：出队 + 下一个自动跳 |
| 动画 | 队列 waiting 成员**各自**一套 `_idleA`（跳/翻/压扁/张望），loaded 继续用 `sl.idle`（带抬高放大） |
| 抓握即停 | 抓住的**那一帧**硬切偏移（不渐变，实测渐变 260ms 后判据仍读到"没停"） |

### 58.2 ★★★三个"改了不生效"的坑（全部靠实测揪出）

1. **`window.grab` 读不到** —— `grab` 没挂 window，探针读它恒 `None`，一度让我误判
   "抓不住"。⇒ 改用 `__game` 暴露的字段 + 位置变化判定。
2. ★★★ **位置被物理循环每帧抢回去** —— 自由字符的速度积分（`d.wx=d.wx+d.vx*dt`）
   每帧把队列设的位置覆盖掉：`tickLoad` 读到的 `wx` **恒为原始 604**，而队列刚设成 700
   ⇒ 拉距永远算出 150、发不出去。
   ⇒ 两条修：① 队列成员**跳过那段积分**（`if(d._q)continue;`）；
   ② 引入**权威位置 `_qLock`**，`tickLoad` 按它算拉距（被抓时改用 `wx/wy`，否则拉不动）。
3. ★★ **`blocks()` 放行 ≠ 能拖** —— 队列每帧还会把等待成员**吸回站位**，
   尺子照样拖不走。⇒ bypass 必须停掉**整个 `gmQueueTick`**。

### 58.3 ★★回归连坐与测试钩子

队列把"开局那批字符"锁死后，**6 支既有尺子从绿变红**（`_gm_probe` J 采样 0 帧、
`_gm_q_build` B7、`_gm_q_item` I1、`_gm_q_groundspin/launchrev/split` 直接抛异常 rc=3）。

★**这不是回归**：新规格下"地面字符不可抓"是正确行为；那些尺子测的是**别的功能**，
不该被队列连坐。⇒ 产品加**测试钩子** `window.__gmQueueBypass=true`：
`blocks()` 放行 + `gmQueueTick` 整条停摆；38 支尺子（`_gm_q_gmqueue.py` 除外）在
`add_init_script` 里设它。产品正常运行恒为 undefined。

### 58.4 判据 `_gm_q_gmqueue.py`（七条）

Q1 建队且队首在皮兜、其余在地面｜Q2 队首 `ready`｜**Q3 地面成员拖 60px 纹丝不动**｜
**Q4 队列成员 DOM transform ≥3 种**（动画真的在跑）｜**Q5 抓住即 `_idleOff=false`**｜
**Q6 发射后队列 -1 且下一个 `ready`**｜Q7 无残留。`GMQUEUE_OK` ✓

### 58.5 教训

1. ★★★**先确认"对象是谁"再动手**：§57 把动画做在弹弓上，用户要的是地面队列 ——
   一个"位置"理解错，整批白做。
2. ★★★**产品里有别的循环在和你的写入抢同一个字段**（`wx`）⇒ 先查"谁还会写它"，
   再决定用"跳过"还是"另立权威字段"。
3. ★★**新功能锁住既有资源时，必须提供测试隔离钩子**，否则一堆无关尺子连坐变红，
   分不清谁是真回归。
4. ★★**判据不能读私有变量**（`window.grab` 根本不存在）⇒ 读产品显式导出的面。

---

## 五十九、第四十五批 / v7i-21：**动画对齐录屏 + 补位跳过来**（2026-11-20）

### 59.0 用户三条反馈

> 「首先，这些字符的**摆动也太慢了，动作太僵硬**，**你有看我给你的那个视频吗**，
>  还有那个位于在**弹弓那儿的字符一直在那儿抽搐**。
>  还有一个**发射完另外一个过来补位的动画呢？他要跳过来啊**」

### 59.1 ★★★重新逐帧看了录屏（这次真的看了）

原先只抽了 4fps 拼图，看个大概。这次改 **8fps + 裁切放大**，看清了：
图标做的是**持续的大幅运动** —— 文件夹一直在歪 **20~30°**、大小和上下位置同时都在变，
**每一帧都不一样**；不是"静止 + 偶尔抽一下"。

对照旧实现：常态 `swayA≈0.05 rad`（**3°**）、呼吸 1.2%、`dy=0`，再叠每 0.3~1.1s 一次的小动作
⇒ 视觉上就是**高频小抖 = 抽搐**。★用户说的"抽搐"，正是"幅度太小 + 频率太高"的组合。

### 59.2 改法：常态改成**连续正弦**（三个轴不同相位）

```js
th = 0.28~0.40 · sin(ωt+φ)        // ±16~23°
sy = 1 + 0.13 · sin(ωt+φ+1.25)    // ±13%
sx = 1/sy                          // 保体积
dy = 10 · sin(ωt+φ+0.55)          // ±10px
ω  = 2.0~3.1 rad/s                // 周期 2.0~3.1s
```
大动作（跳/翻跟头）降频到 **2.2~4.5s 一次**，只作点缀。

### 59.3 ★★"弹弓那个抽搐"与"补位跳过来"

| 问题 | 根因 | 修法 |
|---|---|---|
| 弹弓上那个**停住/抽搐** | 它走的是全局单槽 `sl.idle`，换人/卸下时被反复重置 | 改成**字符自己的 `_idleA`**（与队列成员同一套），`sl.idle` 只作**指向当前队首**的别名 |
| **补位没有跳的动画** | `GMQ_HOP_T=0.5s` / 弧高 46px，太快太矮 | **0.85s + 弧高 92px**，并加**起跳压扁 / 空中拉长 / 落地回弹** |
| 补位期间位置打架 | hop 写 `wx/wy`，别的环节也会写 | hop 期间由 `_qLock` 权威 + 渲染偏移只走 `_idleOff` |

### 59.4 判据调整（诚实记录）

- `_gm_q_idleanim.py` 从"自己拖 `m` 到弹弓再观察"改成**纯观察**：v7i-20 起弹弓上那个由队列
  接管，自己拖的字符根本不在队列里 ⇒ 读它恒为"没动"（**假红**）。
  现在三条：队首 `th` ≥3 种取值｜排队成员 `th` ≥3 种｜队首 DOM transform ≥3 种。
- 物理零污染 / 抓握即停 / 发射补位由 `_gm_q_gmqueue.py` 的 Q3/Q5/Q6 覆盖，不重复计分。

实测：队首 th **25 种**、排队成员 **85 种**、transform **30 种** ⇒ `IDLEANIM_OK`。

### 59.5 教训

1. ★★★**用户说"你有看我给你的视频吗"，就是没看透** —— 4fps 拼图只能看轮廓，
   要看**幅度与节奏**必须 8fps 以上（甚至逐帧），并裁切放大。
2. ★★★**"抽搐"= 幅度小 × 频率高**；"僵硬"= 静止 + 稀疏大动作。
   灵动感靠的是**连续中等幅度的正弦**，不是"偶尔来一下大的"。
3. ★★**同一个状态别维护两套**（`sl.idle` 与 `d._idleA`）—— 换人即失步，症状是"停住"。

---

## 六十、第四十六批 / v7i-22：**动画回到"静止 + 偶尔跳一下"，修瞬移/抽搐**（2026-11-20）

### 60.0 用户原话

> 「问题 2 和 3 **没有解决**，3 仍然是**瞬移**过去的，2 仍然一直在那里**卡抽搐**。
>  还有那些字符还是**不要搞那样的跳舞的动画**了，你就搞成一个**隔几秒就其中一个**在地面上的字符
>  **跳一下**（跳的过程**翻滚一次**）大概跳 **3 个自己的高度**，要**灵动**，跳得**快**」

### 60.1 根因（两个都是"位置被覆盖"）

| 症状 | 根因 |
|---|---|
| **补位瞬移** | hop 每帧写 `wx/wy`，但产品里还有别的环节也在写 `wx` ⇒ 动画帧被覆盖回原位，0.85s 结束时 `d.wx=H.tx` 一次性赋值 ⇒ 看起来"啪"地瞬移 |
| **弹弓上抽搐** | 它仍在跑状态机（大动作 + 变换），且在皮兜上被每帧重设位置 ⇒ 幅度小、频率高的抖动 |

### 60.2 修法

1. **`placeLetter()` 开头统一校正**：队列成员一律 `d.wx/d.wy = d._qLock`（渲染入口兜底，
   不管中间被谁改过）。
   ★★但**正被抓住拖的那个必须跳过** —— 第一版没跳，结果拖不动 ⇒ 拉距恒 0 ⇒ 发不出去
   （实测 Q6 从绿变红、`shots=0`）。
2. **弹弓上的那个彻底静止**：不再跑状态机，只保留"待发站位"的抬高放大（`boost`）。
3. **地面成员改成"静止 + 偶尔跳"**：常态 `th=0/dy=0/sx=sy=1`；每 **2~5s** 随机挑一个跳一次：
   `jumpH = 3×自身高度`、`air 0.40~0.50s`、**整圈翻滚 360°**（起跳 0.09s 压扁、落地 0.16s 回弹）。

### 60.3 实测

- 地面成员：全 `idle / dy=0 / th=0`（静止）✓；偶发 `air / dy=-142px / th=3.11`（跳 3 身位 + 翻滚中）✓
- hop 轨迹（每 70ms 采样）：`x 345→352→366→386→407→436→462→477→491→498→501`，
  `y 488→470→436→393→360→339→344→355→369→377→380` —— **完整抛物线，0.85s** ✓ 不再瞬移
- `GMQUEUE_OK`；回归见下

### 60.4 教训

1. ★★★**"瞬移"的通用形态 = 动画帧被覆盖 + 终点一次性赋值**。修法是**在渲染入口兜底**
   （`placeLetter`），而不是在每一条写入路径上打补丁。
2. ★★**在渲染入口兜底时，必须放过"正被用户直接操控的那个对象"** —— 否则操控失效，
   而且症状（发不出去）离原因很远。

---

## 六十一、第四十七批 / v7i-23：**站位改世界坐标（修视角跟随 bug）+ 跳动间隔减半**（2026-11-20）

### 61.0 用户原话

> 「这个符号跳动的频率可以调小一些，**调低一倍**吧
>  然后现在出现 bug，就是**视角跟随发射体移动时，那几个待在地上的几个符号也跟着视角运动**」

### 61.1 频率

`nextAt` 从 **2~5s** 改为 **4~10s**（四处置一起改：`idleNewState` + land/squash/peek 收尾）。

### 61.2 ★★★Bug 根因：站位存了屏幕坐标

`gmQueueBuild` 里 `_qHome` 记的是**屏幕** `wx`，而每帧又把它硬钉回这个屏幕值
⇒ 镜头一移，字符就**粘在画面上不动** —— 观感正是"跟着视角运动"。

修法：`_qHome` 改存**世界坐标**（`wx + CAM.x`），每帧换算 `wx = _qHome.x − CAM.x`；
`gmQueueStartHop` 与 hop 的每帧插值也按**本帧**的 `CAM.x` / `slingScreenX()` 重算
（否则镜头正在跟飞时补位会在旧屏幕位和新弹弓位之间乱跳）。

实测（`wx` 必须等于 `世界 − camx`）：

| 时刻 | camx | 世界 | 屏幕 wx |
|---|---|---|---|
| 发射前 | −330 | 12 / −50 / −122 | 342 / 280 / 208 |
| 跟飞 0 | −161 | −50 / −122 | 111 / 39 |
| 跟飞 4 | 652 | −50 / −122 | −702 / −774 |

### 61.3 判据（这轮加了两条"有牙"的）

| 判据 | 内容 |
|---|---|
| **Q8（新）** | `wx` 必须等于 `世界 − camx` —— "粘屏幕"的实现下**必红** |
| **Q4（重写）** | **常态静止**的硬断言：`idle` 帧不得带 `_idleOff`（防"又在跳舞"） |
| **I1/I2/I3（重写）** | 真的跳了（`air/land/wind` 或 th 非零）｜峰值 `\|dy\|` ∈ [2.2h, 3.4h]｜DOM transform ≥2 种 |

实测：跳 **140.5px**（字高 48 ⇒ 2.93 倍）✓、`GMQUEUE_OK`、`IDLEANIM_OK`。

### 61.4 教训

1. ★★★**屏幕坐标 vs 世界坐标**：凡是要"钉住"的东西，钉的必须是**世界**坐标；
   钉屏幕坐标 = 画面粘死（本 bug 的最小复现就是"镜头一动它就跟着动"）。
2. ★★**判据写"关系式"比写"流程"稳**：Q8 不要求"镜头必须在采样窗口内移动 20px"
   （跟飞会停在落点，实测 camx 329→329 根本没动），只校验 `wx == 世界 − camx`。
3. ★★**别写空判据**：我这轮第一版 Q4 写成 `check("Q4", True if not FAILS else False, …)`，
   等于什么都没测；改成"idle 帧带偏移次数必须为 0"才有牙。

---

## 六十二、第四十八批 / v7i-24：**补位跳跃改成真物理抛体**（2026-11-20）

### 62.0 用户原话

> 「这个补位跳动的效果还是**不够真实**，要**像真正起跳**，然后**运动轨迹符合物理**」

### 62.1 从"美术曲线"改成"物理公式"

旧实现是 `easeInOutQuad` 插值 + `sin(π·e)` 弧线 —— 那是**画出来的弧**，不是抛体。

现在三段：

| 段 | 时长 | 内容 |
|---|---|---|
| 蓄力 | 0.12s | 压扁到 `sy=0.70`，人还没离地 |
| **飞行** | 0.72s | **水平匀速** `x = x0 + D·k`｜**竖直匀加速** `y = y0 + (y1−y0)·k + v₀t + ½gt²`｜**翻滚角速度恒定** `θ = 2π·k` |
| 落地 | 0.20s | 压扁 → 弹性回弹（指数衰减余弦 `e^{−6k}·cos(9.5k)`） |

参数：峰高 = `g·T²/8` = 3 个自身高度（144px）⇒ **g = 1330 px/s²**、`v₀ = −g·T/2 = −479 px/s`。
起跳瞬间 `sy=1.20` 指数收敛（伸展/收身）。

★**水平位移拆成"线性插值 + 抛物线拱"**：`y = fy + (ty−fy)·k + (v₀t + ½gt²)`。
否则纯抛物线会在 `t=T` 时回到起点高度、落地瞬间"啪"地跳到皮兜。

### 62.2 ★★两个"改了不显示"的坑

1. **翻滚完全不显示**（`th` 恒 0）—— `gmIdleTick` 末尾的"清理偏移"循环
   把**正在跳的那个**（`_qState==='hop'`）当成"不该有偏移"每帧清掉。
   ⇒ 清理条件要放过 `hop`（和 `wait` 一样）。
2. **判据量错了东西**：第一版用"等间隔二阶差分恒定"，但 playwright 采样间隔本身
   有 40~60ms 抖动 ⇒ 明明是抛物线也判红（变异系数 2.02）；换成手写二次最小二乘
   又因数值问题给出 19857px 的荒唐残差。
   ⇒ 最终改成**直接对公式**：从产品读出 `fy/ty/vy0/g`，算出理论位置逐点比对。

### 62.3 判据

| 判据 | 内容 | 实测 |
|---|---|---|
| **Q9** | 实测位置 == 抛物线公式，偏差 < 2px | **0.25px** ✓ |
| **Q9b** | 全程翻滚（`th` 峰值 > 4.0 rad） | **5.93**（≈ 一整圈）✓ |

轨迹实测：`y 495.5 → 342.1（峰）→ 380`，峰高 **153px ≈ 3.2 身位**。

### 62.4 教训

1. ★★★**判据不要假设"等间隔采样"**：真实测试里 `evaluate + wait` 的间隔是不稳的，
   依赖等间隔的数学检验（二阶差分）会假红。要么用实际时间戳做数值微分，
   要么**直接对公式**（最稳）。
2. ★★**"清理类"逻辑最容易误伤新状态**：给对象加了 `hop` 这样的中间态后，
   所有"只保留 wait/ready"的清理条件都要同步补上它。
3. ★★**拟合出荒唐数值（19857px）先怀疑自己的线性代数，别改产品**。

---

## 六十三、第四十九批 / v7i-25：**地面跳改用与补位跳相同重力**（2026-11-20）

### 63.0 用户原话

> 「那些字符随机跳动的**重力加速度**大小还是**降低到和那个补位跳的一样**吧」

### 63.1 旧实现的等效重力是 5689

地面跳原来用 `dy = −H·4k(1−k)`（顶点在中间的美术曲线）。
把它展开成 `y(t)` 形式：加速度 = **8H/T²**；取 `H=144`、`T=0.45` ⇒ **5689 px/s²**，
而补位跳是 **1330 px/s²** —— 大了 4 倍多，观感就是"啪"地弹一下。

### 63.2 改法：与补位跳共用同一套物理

```js
A.g   = GMQ_G;                        // 1330，与补位跳同一个常量
A.vy0 = -Math.sqrt(2*A.g*A.jumpH);    // ≈ -618.9 px/s
A.dur.air = 2*Math.abs(A.vy0)/A.g;    // ≈ 0.93s（由物理反推，不再随手写 0.45）
// air 段：A.dy = A.vy0*t + 0.5*A.g*t*t（竖直匀加速）
//          th = flipDir*2π*k（匀速翻滚一圈）
```

实测：`g=1330`、`v₀=−618.9`、滞空 **0.93s**、峰高 **143.8px ≈ 3 身位**。

### 63.3 判据

**I4（新）**：地面跳的 `g` 必须存在且 **≤1500**（旧的 5689 必红），实测 `[1330]`。

`IDLEANIM_OK`（I1 跳了 / I2 峰高 143.8px / I3 渲染在更新 / I4 g=1330）。

### 63.4 教训

★**"同一套物理"要共用常量**（`GMQ_G`），不要在两处各写一个数 ——
否则调了一处、另一处还是老值，用户一眼就看出来"两边不一样"。

---

## 六十四、第五十批 / v7i-26：**两处跳的重力提到 1.5 倍**（2026-11-20）

### 64.0 用户原话

> 「把那个字符跳动和补位的**重力加速度提到 1.5 倍**」

### 64.1 改动

`GMQ_G`：**1330 → 1995**（×1.5）。地面跳与补位跳**共用这一个常量**，所以改一处两边同时生效。

派生量（全部由物理公式自动跟随，无需手调）：

| 量 | 改前 (g=1330) | 改后 (g=1995) |
|---|---|---|
| 地面跳 `v₀` | −618.9 | **−758**（`= −√(2gh)`） |
| 地面跳滞空 | 0.93s | **0.76s**（`= 2\|v₀\|/g`） |
| 地面跳峰高 | 144px | **143.1px**（不变：`v₀` 由峰高反推） |
| 补位跳 `v₀` | −478.8 | **−718.2**（`= −g·T/2`，T 固定 0.72） |

★观感：重力变大 ⇒ **跳得更急、落得更快**（同样 3 身位，但滞空短了 18%）。

### 64.2 判据

- `IDLEANIM` I4 上限从 ≤1500 放宽到 **≤2100**（实测 `[1995]`）。
- `GMQUEUE` Q9：与物理公式偏差 **0.31px**（<2）✓、Q9b 翻滚 **6.08 rad** ✓。

### 64.3 教训

★**"提重力"不等于"提高度"**：地面跳的 `v₀` 是从峰高反推的（`√(2gh)`），
所以 g 变大只会让**滞空变短**、峰高不变；补位跳的 `v₀` 是从飞行时长反推的（`gT/2`），
所以 g 变大**峰高变小**。两种口径不同，看效果时要分清是哪一个在变。

---

## 六十五、第五十一批 / v7i-27：**接入音效层**（2026-11-20）

### 65.0 用户原话

> 「/sound 使用声音技能，给这里面配上合适的音效」

### 65.1 选材（`sound` 技能，Mixkit 源）

| 键 | 音效 | Mixkit id | 用途 |
|---|---|---|---|
| `launch` | Arrow whoosh | mx:1491 | 弹弓发射破空 |
| `jump` | Video game spin jump | mx:2648 | 字符翻滚跳 / 补位跳 |
| `click` | Select click | mx:1109 | 物品栏点击 |
| `hit` | Wood hard hit | mx:2182 | 弹丸撞方块（木质） |
| `land` | Hammer bounce | mx:836 | 弹丸落地 |
| `smash` | Glass break with hammer thud | mx:759 | 方块碎裂 |

★全部 **Mixkit free（免署名）**，适合随单文件分发。
wav 源 1.46MB → 转 **96kbps mono mp3** 共 **86KB**（`-vn` 必加：源 wav 内嵌了
mjpeg 封面流，不加会让 mp3 变成 1.3Mbps）。

### 65.2 ★★★关键决定：用 `<audio>` 池，不用 Web Audio 解码

本项目是**单文件 HTML 双击打开（`file://`）**。`decodeAudioData` 需要 `fetch`/`ArrayBuffer`，
在 `file://` 下会被 CORS 拦死；而 `<audio src="sounds/x.mp3">` **能直接播相对路径**。
⇒ 音频层做成 `<audio>` 元素池（每音效 ≤5 个，取空闲的复用），不用起 http 服务、也不用
把音频 base64 内嵌进 HTML（能省 100KB+ 并保持单文件可读）。

### 65.3 绑定（7 处）

发射（`L._shot=true` 后）｜地面随机跳（`idlePick`）｜补位跳（`gmQueueStartHop`）｜
方块碎裂（`stats.smashed++`）｜弹丸撞方块（`impact(bestB…)` 后）｜弹丸落地（`groundContact`）｜
物品栏点击（`#gmitems` 冒泡委托）。

音量都按**事件强度**给：撞击/落地按速度、碎裂按随机抖动、跳跃按随机音高（±12%），
避免同一采样反复响的机械感。总音量 0.30~0.55，是点缀不是主角。

### 65.4 判据 `_gm_q_sfx.py`（四条）

S1 六个文件都能 `canplaythrough`（duration>0）｜S2 六个都能真播放（`currentTime` 前进）｜
**S3 事件真的绑上**（随机跳/物品栏点击/发射各 +1）｜S4 静音开关生效。`SFX_OK`。

### 65.5 教训

1. ★★★**`file://` 与 `http://` 的差异要先想清楚**：音频解码这条链在 `file://` 下是断的，
   `<audio>` 元素才是通的 —— 选型错了会做出"本地测试全绿、用户双击没声音"的东西。
2. ★★**Mixkit 的 wav 里可能带 mjpeg 封面流**：转 mp3 必须 `-vn`，否则码率参数被忽略
   （实测 96k 参数出来 1.3Mbps / 229KB）。
3. ★★**判据要按"真实使用路径"验**：S2 用 `<audio>.play()` 而不是 AudioContext 解码，
   与用户双击打开时走的是同一条路。

---

## 六十六、第五十二批 / v7i-28：**音效调整（删跳跃 / 换撞击落地 / 加飞行风声）**（2026-11-20）

### 66.0 用户原话

> 「把跳跃的音效**删除**，**撞击和落地**的声音**换一种**，**发射飞行过程**能否采用**愤怒的小鸟**的那种音效」

### 66.1 改了什么

| 键 | 改前 | 改后 | 说明 |
|---|---|---|---|
| `jump` | Video game spin jump | **删除** | 用户明确不要跳跃音 |
| `hit` | Wood hard hit（木头） | **Soft quick punch** | 更短促有冲击，不像木头那么闷 |
| `land` | Hammer bounce（锤） | **Golem stomp**（裁前 0.65s） | 沉闷落地 |
| `launch` | Arrow whoosh | **Cartoon spring** | 弹弓"嘣"的弹射感（愤怒小鸟那味） |
| `flight` | — | **Transition windy swoosh**（3.2s，**loop**） | 发射时起、落地即停 |

### 66.2 飞行风声的实现

新增 `sfxLoopStart/sfxLoopStop`：`<audio loop>` 直接循环（不用 Web Audio 的 BufferSource）。
发射成功 → `sfxLoopStart('flight', 0.22)`；`groundContact` 里 → `sfxLoopStop('flight')`。

### 66.3 ★★踩到的坑：落地音每帧响

第一版把 `sfxPlay('land')` 直接放在 `groundContact` 的 `if(P.gvy>0)` 里 —— 而弹丸落地后
会**来回弹跳**，这个函数每帧都命中 ⇒ 实测 1.6s 里响了 **39 次**（像机关枪）。
⇒ 按墙钟 **180ms 节流**，实测降到 5 次。

### 66.4 判据调整

`_gm_q_sfx.py` 的 S3 从"等随机跳"改成 **"发射 → 飞行风声起；落地 → 停"**
（`__sfx.loops()` 读 `<audio>.paused`）。`SFX_OK`，事件计数 `click=1, launch=1, land=5`。

### 66.5 教训

★★**"每帧调用"的钩子不能直接放音效**：物理接触类函数在一帧里会被反复调用（贴合/弹跳/修正），
凡是"事件感"的音效都必须**去重或节流**，否则音频层会瞬间打爆并发池。

---

## 六十七、第五十三批 / v7i-29：**拉弓声 + 飞行时机 + 组合体入队**（2026-11-20）

### 67.0 用户五点

> 「还要有**拉弹弓时的紧绷的声音**，那个**弹簧的声音不好，删了**，还有那个**飞行的风声可以大一些**，
>  **在脱离弹弓就放飞行风声**；还有那个**弹药逐个到弹弓上的效果**；还有**那些组合体你没有搞**，
>  那些组合体就**直接跳上去**，**没必要翻跟头**；而且那些组合体**怎么在排队时我也能鼠标拖动**，
>  不应该不能拖动吗」

### 67.1 音效（三条）

| 项 | 改法 |
|---|---|
| 拉弓紧绷 | 新增 `draw` = Freesound **Bow Drawn**（↓3143 ★4.6，CC0）；`tickLoad` 里拉距 >18px 起 loop、松手/取消立即停 |
| 弹簧音 | **删除**，`launch` 换成 Freesound **Slingshot 1**（真正的弹弓释放声） |
| 飞行风声 | 音量 **0.22 → 0.45**；时机从"松手瞬间"移到 **`chargeStep` 蓄能段结束**（= 真正脱离弹弓那一刻） |

### 67.2 组合体（两条）

- **入队**：`gmQueueBuild` 除了 `freeL` 字符，还收 `bodies` 里带 `_ammoWhole` 的**整颗体**。
  位置口径分两套：字符用屏幕 `wx/wy`（`_qHome` 存世界），整颗体用世界 `x/y`。
- **不翻跟头**：hop 里按 `_qBody` 分流 —— 整颗体只移动位置（并 `Matter.Body.setPosition` 同步、
  清零速度），`th` 恒 0；压扁/拉长也只给字符。
- **排队时不可拖**：新增 `GMQ.blocksBody(B)`（`_ammoWhole` 的体一律拒绝），
  接在体抓取入口（`d.body.glyphs` 那条）上。

### 67.3 判据

| 判据 | 内容 | 实测 |
|---|---|---|
| **Q10（新）** | 排队中的组合体 `blocksBody` 必须全为 true | 2 个全拦 ✓ |
| Q8 | 组合体也要满足 `wx = 世界 − camx` | ✓ |
| Q6 | 发射后队列 6→5、下一个 ready | ✓ |

### 67.4 ★★教训：判据要同时适配"两种成员"

产品把组合体并进队列后，**判据全线崩了**：`SNAP` 里 `Math.round(d.wx)` 对组合体是
`Math.round(undefined)` = **NaN**，JSON 序列化直接炸（`Unexpected token 'N'`）；
`Q1` 的"其余留在地面"用 `y > slingY+60` 判，而组合体就停在弹弓旁边的地上（差 4px）⇒ 假红。

⇒ 凡是"一个队列装多种类型"的改动，**判据里每一处取值都要按类型分流**，
并且"地面/就位"这类几何判断要选**对两种类型都成立的那个轴**（这里用水平距离，不用高度）。

---

## 六十八、第五十四批 / v7i-30：**音效三 bug + mv²/r 误入队 + 补位卡住**（2026-12-07）

### 68.0 用户报的五个问题

> 「怎么我**绷紧弹弓不动时**还有崩紧的声音，不应该**根据长度变化**来选择播放吗」
> 「飞行的时候怎么有**好多个声音一起叠加**，还重复播放，而且都**撞完了还一直播放**」
> 「那个 **mc² 爆炸**时怎么**没有声音**」
> 「那个 **mv²/r** 也出现问题，**自动上弹弓后**，就**一直位于弹弓正中央**，弹弓的绳子**跟随鼠标动**，
>  好像是**一上来就进入发射状态**」
> 「每个发射体的**过渡动画**也有问题……下一个**消失了**，等了一会儿**直接瞬移**到了弹弓上」

### 68.1 修法

| # | 根因 | 修法 |
|---|---|---|
| 1 拉弓声不停 | 条件只有 `pull>18`，拉紧后**不动也一直 loop** | 改成**只在拉距变化时响**（`|Δpull|>0.6`），停住 8 帧自动停；★**松手后把基准清零**（否则第二次拉弓前半段不响） |
| 2 飞行风声叠加/不停 | ① `sfxLoopStart` 无条件 `currentTime=0; play()` ⇒ 重复调用反复重启<br>② 只在 `groundContact` 停，**撞碎/超时/引爆/停演**都不经过那里 | ① 已在播就直接 return（只更新音量）<br>② 新增 `sfxFlightGuard()`：每个主循环检查，**场上没有"还在飞"的弹丸就停** |
| 3 mc² 爆炸没声 | 只挂在"点屏引爆"那条路径 | 音效移到 `explodeBody()` **函数内部**（落地引信 / 点屏引爆 / 连锁都在这里汇合） |
| 4 mv²/r 一直像在装填 | 它有自己的"**轨道中心 = 拉点 = 指针**"公转机制（`mv2rOrbitTick`），**本来就跟着指针走**，塞进队列后变成"永远装填中" | `gmQueueBuild` **跳过带 `mv2r` 标记的体** |
| 5 补位没有动画、卡住后瞬移 | hop 启动条件只认 `_qState==='wait'` ⇒ **残留 `ready`** 的成员永远轮不到 hop，`loaded` 一直空，直到被别处硬放上去 | 放宽成 **"只要不在 hop 中就启动"**（`h._qState!=='hop'`） |

### 68.2 判据（`_gm_q_sfx.py` 扩到六条）

| 判据 | 内容 | 实测 |
|---|---|---|
| **S5（新）** | 拉弓声跟着拉距：拉动中响、**停住 0.8s 自动停** | 拉动=True / 停住=False ✓ |
| **S6（新）** | 飞行风声**不残留**（退出后循环必须已停） | ✓ |

### 68.3 ★★教训：判据之间的状态污染

S5 和 S3 都要"干净队首"：先跑 S3 时 S5 红（队首已发射、补位未就位），
把 S5 挪到前面后 S3 又红（S5 刚发射、还进 1s 发射冷却 `disarm`）。
⇒ 最终 **S5 测完 `pg.reload()`** 给 S3 一个干净页面。

★**判据不是越排越顺就行**：一个用例改变了产品状态（发射/冷却/队列），
后续用例必须**显式复位**（重载或等状态回到初值），否则红绿取决于顺序。

---

## 六十九、第五十五批 / v7i-31：**补位时机 + mv²/r 补位 + 爆炸后继续运动**（2026-12-07）

### 69.0 用户三点

> 「补位动画……**不应该在上一个一发射就补位**，而是要**等视角回来停住后**再补位」
> 「怎么**最后的 mv²/r 不补位**，一直卡在那里」
> 「mc² 撞到东西后爆炸确实没错，但怎么能**一碰到东西就粘在那里**了，哪怕开始爆炸动画了
>  也要像之前一样有**运动和碰撞**效果啊」

### 69.1 三处根因与修法

| # | 根因 | 修法 |
|---|---|---|
| 1 补位太早 | 发射后 `CAM.mode` 立刻进 `'follow'`（跟飞），补位发生在镜头外，玩家看不到 | `gmQueueTick` 的补位条件加 **`CAM.mode==='play'`**（等视角回来停住） |
| 2 mv²/r 不补位 | 两个原因叠加：①v7i-30 把它**整个排除**出队列；②队列**只建一次**，而 mv²/r 是玩家**从物品栏拖出来的**（带 `_wholeCtl` 不带 `_ammoWhole`）⇒ 永远进不来 | ①恢复入队；②新增**动态入队**：每帧把新的可发射体（`_ammoWhole` 或 `_wholeCtl`）补进队尾，正在被拖的除外 |
| 3 mc² 爆炸即粘住 | `stepBodyShot` 里 `if(B.exploding){ B.vx=0; P.gvx=0; return; }` —— **点火即冻结**，连撞击都不再判 | **删掉**这段：不清速度也不 return，爆炸动画期间继续走正常弹道与碰撞；重复点火由 `armBomb` 的 `if(B.exploding)return false` 兜住 |

★配套：mv²/r 入队后，`mv2rOrbitTick` 的调用条件加 **`grab.obj===_w`** ——
只有玩家**抓住它**时才绕拉点公转；否则它就静静站在弹弓上。这同时解决了 v7i-29 那条
「mv²/r 一上来就好像进入发射状态」。

### 69.2 教训

★★**"队列只在建立时收一次"是错的假设**：玩家随时会从物品栏拖新弹药进来。
凡是"管理场上实体"的结构，都要有**动态补收**的路径，否则新来的永远不被管理
（症状：卡在原地、不排队、不响应任何队列规则）。

---

## 七十、第五十六批 / v7i-32：**删飞行风声与拉弓声**（2026-12-07）

### 70.0 用户原话

> 「把**物体飞行的声音都删了**，我听到**两三个声音一起响**，还有那个**弹弓拉伸的声音也删了**」

### 70.1 改动

| 项 | 处理 |
|---|---|
| `flight`（飞行风声） | **删除**：`SFX_FILES` 去掉、`chargeStep` 里的 `sfxLoopStart('flight')` 去掉、文件移入回收区 |
| `draw`（拉弓紧绷） | **删除**：`SFX_FILES` 去掉、`tickLoad` 里整段拉距判定去掉、文件移入回收区 |

剩下 **5 个**：`launch`（弹弓释放）/ `click`（物品栏）/ `hit`（撞击）/ `land`（落地）/ `smash`（碎裂+爆炸）。

### 70.2 判据（重写为四条）

S1 五个文件都能加载 ｜ S2 五个都能真播放 ｜ S3 事件绑定（点击/发射）｜ S4 静音开关。`SFX_OK`。

### 70.3 教训

★★**循环音最容易叠**：`<audio loop>` 一旦同时存在两三条（风声 + 拉弓 + 弹射），
听感就是"两三个声音一起响"。**能用一次性音效就别用循环音**；
真要循环，必须有唯一的启停者 + 兜底守卫（v7i-30 的 `sfxFlightGuard` 就是补这个）。

---

## 七十一、第五十七批 / v7i-33：**音效全删 + 补位期间皮筋错乱**（2026-12-07）

### 71.0 用户原话

> 「算了，你还是把**所有音效都删了**吧，怪难听的」
> 「那个 **mv²/r 还是有问题**，它一跳上来，那个弹弓的**绳子就跟着我鼠标跑**，
>  不应该是我**按下拖动**才吗」
> 「**所有那些物体跳到弹弓上的那一瞬间，弹弓都会自己消失几秒再出现**」

### 71.1 音效全删

`SFX_FILES` 清空（`sfxPlay` 第一句 `!SFX_FILES[name]` 直接 return ⇒ 全线静音）、
`sounds/` 整个目录移入回收区。保留音效层空壳（调用点太多，逐个删更容易出错）。
判据 `_gm_q_sfx.py` 改成**反向断言**：N1 音效表必须为空 ｜ N2 无正在播放的 `<audio>` ｜
N3 调任何音效名计数都不增 ⇒ `NOSFX_OK`。

### 71.2 ★★★补位期间"绳子跟鼠标 / 弹弓消失"——同一个根因

两个症状都是 `tickLoad()` 在 **hop 期间退回了原逻辑**：

| 症状 | 机制 |
|---|---|
| 绳子跟鼠标 | hop 期间 `GMQ.loaded` 还是 **null**（要到落地才设）⇒ `tickLoad` 走原分支 ⇒ 拿**指针位置**算 `sl.pull` |
| 弹弓"消失几秒" | 同理把 `sl.pdx/pdy` 算成离谱值；且**退出 play 时只清 `pull`、不清 `pdx/pdy`** ⇒ 皮筋按**上一次的拉点**画 |

修法两道：
1. `tickLoad()` 开头：**`GMQ.born && GMQ.hop` ⇒ `pull/pdx/pdy` 全钉 0 并 return**；
2. 退出 play（跟飞/回位）那条分支：**连 `pdx/pdy` 一起清**。

实测：发射后逐帧 `pull=0 / pdx=0 / pdy=0` 恒定 ✓、无页内错误。

### 71.3 教训

★★**"某个中间态没进主状态机"是这类 bug 的通病**：hop 期间对象既不是 `loaded` 也不是普通弹药，
所有 `if(loaded)` 的守卫都会漏掉它，于是退回到"用鼠标算"的旧逻辑。
凡是引入**过渡状态**（hop / charging / dragging），都要在**所有读取入口**显式处理它。

---

## 七十二、第五十八批 / v7i-34：**组合体就位后皮筋拉满（=弹弓"消失"）**（2026-12-07）

### 72.0 用户：「这两个问题一个都没解决，全都还在」

上一批（v7i-33）我只堵了 **hop 期间**的拉距，但用户看到的时机是**物体已经站到弹弓上之后**。

### 72.1 ★★★实测复现（这次是先复现再改）

写了完整链路探针：把队列里的字符**逐个发射掉**，直到轮到组合体（mc²）。

```
第3发后: loaded=M       n=3 pull=0
第4发后: loaded=body:mc2 n=2 pull=396   ← 铁证
落地后移动鼠标: pull=396 恒定不变
```

**`pull=396` 正是 `MAX_PULL`** ⇒ 皮筋被拉到满屏 ⇒ 视觉上"弹弓消失几秒"；
而且这个 396 是从**体位置**算出来的固定值（`pdx=-379 pdy=114`），与鼠标无关 ——
但玩家一移动鼠标再抓取，拉点又会跳，观感就是"绳子跟着鼠标跑"。

### 72.2 根因与修法

`tickLoad` 的 GMQ 整颗体分支：

```js
var _lbx=((_L.x||0)-(CAM.x||0)), _lby=(_L.y||0);
var _clB=slingClampXY(_lbx,_lby);        // ← 无条件按体位置算
sl.pull=_clB.d;
```

体的 `x` 与当前相机之间可能差一截（hop 落地那帧 `CAM.x` 还在变），算出来的距离被
`slingClampXY` 夹到 `MAX_PULL`。⇒ **不抓着就一律 `pull/pdx/pdy = 0`**，只有
`grab.obj===_L` 时才用它的位置算。

修后实测：`pull=0 / pdx=0 / pdy=0` 恒定，移动鼠标不变，弹弓区像素稳定。

### 72.3 教训

★★★**先复现再改**：上一批我按"hop 期间"改，但用户看到的是"就位之后"。
**没有复现就没有根因**，改的都是猜的地方。这次靠"逐发发射直到轮到体"的完整链路探针
一眼看到 `pull=396`，才定位到真正的赋值点。

---

## 七十三、第五十九批 / v7i-40~43：**游戏化外壳**（2026-12-08）

### 73.0 用户原话

> 「现在做的这个是一个**游戏的主体玩法**，但是游戏的**全貌还没做**，比如**开始界面**，
>  **关卡选择界面**，还有什么**分数计算**，等等，你先做一个计划吧」
> 「关卡暂时没必要放东西进去，到时我**手动来搭建**，具体放到那边**需要被打掉的东西就是字符 ϕ**，
>  他就相当于是**捣蛋猪**一样」

计划经批准后按 P1→P6 分阶段落地。

### 73.1 六个阶段

| 阶段 | 产出 | 实测 |
|---|---|---|
| **P1** | `LEVELS` 关卡数组 + `gmLevelLoad` 唯一入口 + `gmQueueReset` + 按关跳过建塔 | levels=['L1','L2']、切 L1 成功 |
| **P2** | `GAME.screen`（title/levels/playing/result）+ 三个覆盖层 + `gmScreen` + `gmBoot` | 标题→选关→游玩 全走通 |
| **P3** | ϕ 目标 + 消灭计数 + 通关/判负 | 放 2 个 ϕ 全灭 → result |
| **P4** | 计分公式 + 星级 + `gm_save` 存档 | 零发通关 = 450 分三星、刷新仍在 |
| **P5** | 结算界面 + 选关星数显示 | L1「★★★」、L2 解锁 |
| **P6** | `_gm_q_gameflow.py`（F1~F6） | 6/6 `GAMEFLOW_OK` |

### 73.2 关键设计决定

1. **`GAME.screen` 不塞进 `CAM.mode`** —— `CAM.mode` 是**镜头**状态机，和"在哪个界面"
   是正交维度；混进去会让既有 38 个探针的 `CAM.mode==='play'` 门全部失真。
2. **ϕ 是自由字符（`GD()`），不是整颗体** —— 它要能被"打碎"，字符本来就有被撞飞/炸掉的链路。
   `_target=true` 标记，**不进** `GM_ITEMS`、**不进** GMQ 队列、**不算**弹药。
3. **`LEVEL.tower===null` ⇒ 不建塔** —— 正好满足用户"关卡先留空、他手动搭"。
4. **探针钩子 `window.__gmSkipTitle=true`** —— 40 个旧探针统一注入，
   不改它们的逻辑就能跳过开始界面（旧口径完整保留）。

### 73.3 计分公式

```
得分 = ϕ 消灭 ×100
     + max(0, par − 已发射) × 50     ← 省弹奖励
     + 200（通关且还有剩余弹药）
星级 = 已发射 ≤ par ⇒ 3 星；≤ par+2 ⇒ 2 星；通关 ⇒ 1 星
```

实测（L1、par=3、零发通关）：100 + 150 + 200 = **450** ✓

### 73.4 ★★★踩到的四个 bug（都是"看起来对、实际不动"）

| # | 症状 | 根因 |
|---|---|---|
| 1 | **开始界面根本不出、物品栏也 missing** | `gameTick` 里"非 playing 就 return"放在了建 UI/建世界**之前** ⇒ 死锁 |
| 2 | **全灭 ϕ 不通关** | `gmAfterTarget()` 在 `TARGETS.splice()` **之前**调用 ⇒ `length` 还是 1，判据永不成立 |
| 3 | **`shotsUsed` 恒为 0** | 只在 `gmLevelLoad` 里清零，**从来没有自增过** |
| 4 | **F6 存档判据必红** | 判据脚本自己在 `add_init_script` 里 `removeItem('gm_save')` ⇒ 每次 reload 都清档 |

★教训：**"改了字段"不等于"改了行为"** —— #2 是顺序，#3 是漏写自增，
两者都能让代码"看着完整"却毫无效果；#4 说明**判据自身的副作用**也会造出假红。

### 73.5 回归

- 全量 **41/42**（唯一红仍是 `_gm_probe` 的 E/G 已知项）；新增的 `_gm_q_gameflow.py` 已自动纳入。
- 给 40 个旧探针注入 `__gmSkipTitle` 后，因新流程受害的 20 个单元**全部恢复**。

### 73.6 后续（用户手动搭关卡时要用的东西）

- 加一关只改 `LEVELS`：`{id,name,ammo,targets,par,tower}`。
- `tower` 给 `null` = 空关；给对象 = 走现有 `buildTower(opt)`。
- 摆 ϕ 用 `window.__gmSpawnTarget(x, y)`（世界坐标）；查存活用 `window.__gmTargetCount()`。

---

## 七十四、第六十批 / v7i-44：**视觉与动效打磨**（2026-12-08）

### 74.0 用户原话

> 「你有更多的时间，很多细节你都没考虑到，**做精美一些**，还有**动画交互**等等之类的」

### 74.1 设计语言（先定规矩，再写代码）

沙盒本体是"手写公式 + 纸面"的气质，所以外壳**不做游戏味的艳色**：

| 元素 | 取值 | 理由 |
|---|---|---|
| 背景 | `radial-gradient(#fcfaf4 → #e8e1d1)` | 像摊开的手稿纸，中心亮边缘沉 |
| 字体 | Georgia / Songti SC | 跟画布上的公式同一气质 |
| 墨色 | `#2a251e` / 次级 `#6d6355` | 不用纯黑，避免生硬 |
| 金色 | `#b8912f` / `#d8ae43` | **只用于星和分隔线**，少而准 |
| 缓动 | `cubic-bezier(.22,1,.36,1)` | 快出慢停，时长 .18~.58s |

★**CSS 一次性注入** `<style id="gm-ui-css">`：之前每个界面各写一套内联样式，
"改一处颜色要改四处"；现在变量 + 类名，一处改全局生效。

### 74.2 逐屏动效

| 界面 | 做了什么 |
|---|---|
| **开始** | 16 个漂浮公式符号（17~37s 慢速漂移、清墨色）；标题/副标题/金线/进度行/按钮**递减延迟**分层入场（.05→.42s）；按钮 hover 上浮 2px + 边框转金、active 回弹；一行进度「★ 5/6 · 已解锁 2 关」 |
| **选关** | 卡片 152px、hover 上浮 5px + 阴影加深；**按索引错开**入场（.08+i×.07s）；星逐个弹出；锁定卡灰化 + 🔒；新增「最高 N 分」 |
| **游玩** | 顶部 HUD 细条「关卡 / 得分 / ϕ / 弹药」，毛玻璃底；数值变化时**金色 bump**（.19s）；只在文本真变时写 DOM |
| **结算** | 三颗星按 .18+i×.14s **逐个弹出**（金色实心 = 得到、淡灰空心 = 未得）；分数从 0 用 **easeOutCubic 滚动**到实际值（780ms）；「下一关」在最后一关自动隐藏 |
| **切换** | `.gm-ov.gm-on` 淡入 .34s；同屏二次进入会**重播**入场动画（强制回流重置） |
| **ϕ 目标** | 暗红 `#a63b2f` + **光晕呼吸**（textShadow 半径 2~9px 正弦，按索引错相位） |

### 74.3 ★★一个刻意的取舍

ϕ 的呼吸动效**没有用 `transform`**，而是走 `textShadow` —— 因为 `place()` 用 `transform`
做缩放/旋转和定位，覆盖它会把字形摆错位。**动效要选"不跟既有渲染打架"的那个属性**。

### 74.4 回归

全量 **41/42**（唯一红仍是 `_gm_probe` 的 E/G 已知项）；
`_gm_q_gameflow.py` 六条判据在视觉改造后**全部仍绿**（F1~F6 `GAMEFLOW_OK`）。

---

## 七十五、第六十一批 / v7i-45：**游戏基础功能**（2026-12-08）

### 75.0 用户原话

> 「一款游戏是包含很多**基础功能**的，你是不是得好好想想，并且加上」

### 75.1 补的六件事（此前全都缺）

| # | 功能 | 关键实现 |
|---|---|---|
| ① | **暂停** | `Esc` 或 HUD「❚❚」。★**真暂停**：把 `TIME_SCALE` 压到 **0**（产品自带的 frozen 通道），物理一起停；恢复时还原原值 |
| ② | **设置** | 控制方式分段按钮（调既有 `setUIMode`，鼠标/触屏）；重置进度（红字 + 二次确认） |
| ③ | **确认框** | `gmConfirm(title,msg,onYes)` 通用件，供重置/退出复用；Esc 也能关 |
| ④ | **首次引导** | 进关卡底部金边提示「拉弓 → 松手发射 → 打碎全部 ϕ」；7.5s 自动收，`gm_guide_seen` 只出现一次 |
| ⑤ | **快捷键** | `Esc` 分级（确认框→设置→暂停→结算回选关→选关回标题）、`R` 重玩本关、`Enter` 标题页开始；输入框内放行 |
| ⑥ | **错误兜底** | `window.error` + `unhandledrejection` → 右下角红底提示 6s，**不白屏** |
| ⑦ | 窗口标题 | 跟着界面变（`第一关 · 物理沙盒` / `结算 · 物理沙盒`） |

### 75.2 判据 `_gm_q_basics.py`（八条，全绿 `BASICS_OK`）

B1 Esc 暂停（`paused=true` 且 `TIME_SCALE=0`）｜B2 Esc 继续（还原 `TIME_SCALE=1`）｜
B3 HUD 按钮等效｜B4 设置可开 + 控制方式切换（`UI_MODE` 跟着变）｜B5 重置弹框、取消不改存档｜
B6/B6b 引导显示 + 关闭后写 `gm_guide_seen=1`｜B7 未捕获异常弹出提示。

### 75.3 ★踩到的一个坑

`TIME_SCALE=0` 是**全局副作用**：如果从游玩界面直接跳走（结算/选关）而没恢复，
整个世界会永久冻住。⇒ `gmScreen()` 开头统一兜一道：
**离开 playing 就强制 `gmPause(false)`**（恢复原倍率）。

### 75.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）；新增 `_gm_q_basics.py` 已自动纳入。

---

## 七十六、第六十二批 / v7i-46：**按既有样式重排入口 + 关卡编辑**（2026-12-09）

### 76.0 用户五点

> 「**清除进度**的按钮删掉，不要这个」
> 「开始界面也要有那个**设置**按钮，设置面板我不是已经有一个了吗，**你怎么又重写了一个**？」
> 「增加**关卡编辑**的功能，在关卡选择界面添加那个按钮」
> 「一般游玩关卡就不要有**左上角的建造模式按钮**了，那个在**关卡编辑模式中自动打开**」
> 「游玩时的**暂停按钮放到左上角那个原来是建造模式按钮的地方**，那里才是一般按钮放置区，
>  你要**结合我原有的样式**啊」

### 76.1 改动

| 项 | 做法 |
|---|---|
| 清除进度 | **整个删掉**（按钮 + 那条 `gm-title-clear` 绑定） |
| 设置面板 | ★**删掉我自建的 `#gm-settings`**，三处入口（标题页 / 暂停菜单 / 快捷键）全部改为调产品原有的 `openSettings()`（`#smenu`，它自带「交互模式 自动/电脑/触屏」+ Bug 记录） |
| 标题页设置 | 新增 `#gm-title-settings` → `openSettings()` |
| 选关「关卡编辑」 | 新增按钮 → 进入**选取状态**（卡片改为"选它来编"）→ 点卡片进编辑态 |
| 建造按钮可见性 | **只在编辑态显示**；游玩态隐藏。测试上下文（`__gmSkipTitle`）保留可见，否则 4 支既有判据点不到按钮 |
| 暂停按钮位置 | **占用建造按钮那一格**：同一套 `.tbtn` / 22×22 SVG / 2.1 线宽 / 圆头，图形换成两竖杠；HUD 里那颗暂停按钮删除 |
| 编辑态 | 自动 `setBuildMode(true)`；右下角编辑条「放 ϕ / 保存 / 退出」 |

### 76.2 关卡编辑的实现口径

- **ϕ**：`gmEditPhiToggle()` 打开"放 ϕ"后点画布即落一颗；**点 UI 不算**（见坑②）。
- **保存**：`gmSerializeLevel()` 导出
  · ϕ 的 `{x,y}`；
  · 手搭 `_fill` 方块的**边界多边形**（读 Matter `part.vertices` 世界坐标，`shape/rad` 一并存）。
  写进 `localStorage['gm_levels_custom']`，形如 `{L1:{phi:[...],blocks:[{pts,shape,rad}]}}`。
- **加载**：`gmLevelLoad` 先看有没有自定义布局，有就 `gmApplyCustom()`（ϕ + `mkBoundary(pts)` 重建方块），
  没有才按 `targets` 自动铺。
- **编辑态不跑装填**：`tickLoad/gmQueueTick/gmIdleTick` 全部 `if(_inPlay)` 门住，
  物理照跑（要能拖物件）；胜负判定同样只在 playing 跑。

### 76.3 ★★三个坑

| # | 症状 | 根因 |
|---|---|---|
| ① | **Esc 关不掉设置面板** | `gmModalOn()` 我漏了一个 `!`：`!(el&&...&&contains('gm-on'))` 在元素**没有** `gm-on` 时返回 **true** ⇒ "任何浮层都算开着"，Esc 永远走第一个分支 |
| ② | 点「放 ϕ」那一瞬间**多出一颗幽灵 ϕ** | 按钮的 `pointerdown` 冒泡到 document 时 `phiPlace` 刚被打开 ⇒ 在按钮位置也放了一颗（存档里出现 x=2039 的幽灵）。修：事件目标在 UI 内就跳过 |
| ③ | 隐藏建造按钮后 **4 支判据变红** | `B10_build / B11_tower / B10_fill / FILLFRZ` 都是"点真按钮进建造"，`display:none` 就点不到 ⇒ 测试上下文保留可见 |

★教训：**"移除一个入口"必须同时检查谁在依赖它** —— 这一次是三处（设置面板重复实现、
HUD 暂停按钮、旧判据依赖建造按钮）。

---

## 七十七、第六十三批 / v7i-47：**入口归位 + 出场顺序**（2026-12-09）

### 77.0 用户六点

> 「在首页点击**设置按钮无反应**」
> 「点击**关卡编辑也没反应**，点击后应**直接跳转到编辑界面**，然后可以在**右上角选择编辑的关卡**」
> 「**进入后不需要有左右视角切换的按钮**了」
> 「下面的符号展示栏右边增加一个**出场顺序**的按钮，点击后打开调节面板，可以用**拖动**的方式在下面
>  拖出放到面板上进行排序，**最多可放 5 个**，**可重复放一种发射物**」
> 「这些按钮**不要放在这里，太难看了**，放到**左上角的按钮栏**里面，在里面增加**保存和退出**的按钮」
> 「那个**建造模式的按钮，进入建造模式后要自动一直保持开启状态**」
> 「进入建造模式后**这个（HUD）就不要显示了**，这么多细节你怎么老要我来考虑，你自己也要多想想，
>  每次改好一个界面后**截图查看**，自己看看里面有什么不合理的地方，然后再改」

### 77.1 修复与新增

| 项 | 做法 |
|---|---|
| 首页设置无反应 | ★真因：`#smenu` 是 **z-index 16**，被标题层（z 60）盖住。修：打开时给 `#smenu/#smask` 挂 `.gm-front`（`z-index:86`），并**兜底直接加 `on` 类**（不依赖 `openSettings()` 是否可见） |
| 关卡编辑没反应 | 两件事：① 删掉"先选关再进"的两步流程，**点它直接进编辑**；② 同一类名冲突（见坑①）让按钮点不动 |
| 右上角选关卡 | 新增 `#gm-editlvl` chips（L1/L2…），编辑态显示在右上角，点一下换关 |
| 视角箭头 | `navTick()` 在编辑态直接 `return`（两支都 `opacity:0 / pointer-events:none`） |
| 编辑按钮归位 | 底部编辑条**整个删掉**；工具栏新增三颗 `.tbtn`：**ϕ / 保存 / 退出**（沿用 22×22 SVG、2.1 线宽、圆头的既有口径） |
| 建造常开 | 编辑态每帧检查 `TOOL.build`，被关掉就立刻 `setBuildMode(true)` |
| 编辑态 HUD | 只给 `playing` 显示（`gmScreen` 里改成 `name==='playing'`） |
| 出场顺序 | 物品栏右侧一颗按钮 → 5 格面板（右侧，不挡场区）；**从物品栏拖进格子**（捕获阶段拦截，不触发"拖出弹药"）；**可重复放同一种**；点已填格子清空；待发队列按这个顺序排（队首不动，只排后面的） |

### 77.2 ★★★三个坑（都是自查/截图才发现的）

| # | 症状 | 根因 |
|---|---|---|
| ① | **所有 ghost 按钮点不动**（首页设置、关卡编辑、返回…） | 我给"拖动幽灵"起名 `.gm-ghost`，**与按钮的 ghost 变体撞名** → 按钮被套上 `position:fixed; z-index:95; pointer-events:none` ⇒ 整块点不到。改名 `.gm-dragghost` |
| ② | 「出场顺序」按钮文字看不见 | `--gm-ink` 等变量只定义在 `#gm-title/#gm-levels/#gm-result/#gm-hud` 上；新元素不在列表里 ⇒ `var(--gm-ink)` 失效，深底白字丢色。修：把 `#gm-orderbtn/#gm-orderpanel/#gm-editlvl` 加进变量作用域 |
| ③ | 进编辑后画面**一片空白** | 建造模式把镜头滑到建筑区，而空关卡那里什么都没有。修：进编辑后把 `CAM.mode` 设回 `play`，视角留在弹弓侧（地面/弹药/ϕ 都在视野里） |

★自查还改掉两处："编辑关卡"四字被挤成两行（去掉文字只留 chips）；顺序面板原本压在弹弓和场上物件上（挪到右侧）。

### 77.3 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）；`BASICS_OK` 八条仍绿。

---

## 七十八、第六十四批 / v7i-48：**按钮归位 + ϕ 物理 + 关卡增删 + 图标**（2026-12-09）

### 78.0 用户六点

> 「交付前要**自己测试**一下相关功能啊，现在一点进关卡编辑界面，初始界面是那个弹弓的视角，
>  **不应该直接就到那边放置区吗**」
> 「调整左上角按钮，**退出按钮放最左边**，那个**放置 phi 的按钮不要放在这里**，该按钮放到
>  **下面那一级菜单的最右边**，而且这个**符号改成黑色的，中间那一竖改成竖直的**，不要斜着的」
> 「他是**受重力**的，就和那些 m 字符一样，放置后在原地要有一些动画，不是跳跃动画，
>  而是比如**摇晃、或者摇摆**之类的，灵动一些」
> 「右上角的选择关卡要有**增加和删除**啊，不然就 2 个关卡吗」
> 「外面的很多按钮不能只放文字啊，也要有**相应图标**，那个审美的技能你是放那儿干看着的吗」

### 78.1 改动

| 项 | 做法 |
|---|---|
| 编辑态视角 | 撤掉上一版"拉回弹弓侧"的处理，**保持建造模式给的放置区视角** |
| 主行顺序 | `退出 → 保存 → 建造 → 设置 → 全屏`（暂停在游玩态占这一格） |
| ϕ 按钮 | 从主行**移到子行 `#bsub` 最右**；符号改正体（`font-style:normal`）、纯黑 `#26221C` |
| ϕ 受重力 | ★**自带一套重力积分**（见 78.2），落到地面线停住 |
| ϕ 待机 | 落地后**摇摆**：`th = sin(1.55t+φ)·0.085 + sin(2.35t+1.7φ)·0.03`，叠加出灵动感，走 `_idleOff`（只改渲染） |
| 关卡增删 | 右上角 chips 尾部 `＋`（新增 L(n+1)）/ `−`（删除，走确认框）；**关卡定义本身也持久化**到 `localStorage['gm_levels_defs']` |
| 按钮图标 | 新增 9 枚内联 SVG（play / gear / pencil / back / next / retry / list / home / pause），统一 24 视口 + 1.9 线宽 + 圆头；11 颗按钮已带图标 |

### 78.2 ★★★关键发现：自由字符**全局无重力**是有意设计

`freeL` 的积分段里有一行注释写得很清楚：

> 「这里**不加重力** —— 符号是浮空标签，给重力会让每个字母一松手就掉走、拼不成公式
>  （实测 24 套回归全挂，GMm / mv²r 这类多字母组装全部失败）」

所以**不能**给自由字符加全局重力。ϕ 的做法是：**只对 `_target` 的那几颗**在 `gmTargetTick`
里自己积分重力，落地后转摇摆。实测：放 ϕ 后 y 从 267 → 614 后停住 ✓。

### 78.3 自查（这次先测后交）

自测脚本一次跑通六项：编辑态视角/主行顺序/子行 ϕ/重力生效/摇摆变化/关卡增删/图标数，
全绿且无页内错误。**上一批就是因为没自测才把"编辑态空白"交出去**。

### 78.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。

---

## 九十三、第七十九批 / v7i-64：**ϕ 单次转头 + 拖方块按抓取点翻转**（2026-12-14）

### 93.0 用户

> 「ϕ 的翻转你**不要一下子翻个五六回**啊，普通看应该是**左看一下、等一会儿再右看一下**，
>  180 度就相当于从左看到右了」
> 「这些方块怎么**没有提的时候根据抓取的位置重心**的计算而翻转的效果，你去看一下主文件是怎么做的」

### 93.1 ϕ：一次只看一侧

`sin(2πp)` 那种来回摆一次会经过 0 点两次，看着像连续翻好几下。改成三段式：

| 阶段 | 占比 | 动作 |
|---|---|---|
| 0 ~ 31% | 0.42s | smoothstep 转到**一侧** ±90° |
| 31 ~ 69% | 0.50s | **停住看** |
| 69 ~ 100% | 0.42s | smoothstep 回正 |

方向**左右交替**（`d._lookDir = -(d._lastDir||1)`），两次之间歇 2~5s。±90° 两方向合起来正好 180°。

实测 14s 采样：4 次转头，符号 `[-1, +1, -1, +1]`，峰值全部 `1.57 rad`，同一集内不出现正负来回。

### 93.2 拖方块：力的叉积是 0，必须换成「抓取点贴住指针」

★第一版写成 `torque = gx*pvy − gy*pvx`（力臂 × 指针速度），实测**永远不转**：
抓左边缘水平拖时，力臂是水平的 `(-55,0)`、速度也是水平的 `(v,0)` ⇒ 叉积恒为 0。

正确模型：把方块当成"被抓着一点拎起来"的刚体——

```
抓取点世界偏移 r = R(θ)·(gx,gy)
偏差 e = 指针 − (中心 + r)
Δθ = clamp(cross(r, e)·k)        // 偏差在力臂方向上的分量 → 转身
中心 = 指针 − R(θ+Δθ)·(gx,gy)    // 转完把抓取点重新钉回指针
```

实测：抓左边缘横拖 **Δθ=0.77 rad（≈44°）**；抓中心附近 **Δθ=0.00**。
（另发现：正中心按下有时命中不到体，需点在形状内部偏一点；这与旋转无关。）

### 93.3 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**ϕ 绕竖直轴翻转 + 保存彻底修复**（2026-12-13）

### 92.0 用户

> 「ϕ 的**翻转动画**呢，就是**绕轴旋转**啊，轴是**屏幕面竖直向下**，绕这个翻转才是**左顾右盼**啊」
> 「用鼠标拖动画布时，根本就**移动不了视野**，怎么下面的地面不动，但是里面摆放的建筑物还是在跟着拖动在移动，
>  但是又**不断的再被拉回原位**」
> 「点击左上角的**保存按钮没反应**，关卡的**建筑也没有被保存**，下次打开还是**空白**的」

### 92.1 ϕ：从「平面旋转」改成「绕竖直轴 3D 翻转」

- `place()` 新增可选通道：元素带 `_ry` 时拼上 `perspective(700px) rotateY(θ)`（其他字符不带 `_ry` ⇒ 行为逐位不变）
- 顾盼动画里 `d._ry = sin(2πp)·dir·2.6·envelope` ⇒ 峰值 **±1.99 rad（≈114°）**，真的翻过 90° 看到背面
- 起身/落地时清零 `_ry`，避免残留

### 92.2 保存「没反应 / 下次还是空白」：两个独立的 bug

| # | 症状 | 根因 |
|---|---|---|
| ① | 建筑根本没进存档 | `gmSerializeLevel()` 只收集 `B._fill`（**画笔填充**），而「预设物体」画出来的建筑标的是 `_fragile` ⇒ 一件都没存 |
| ② | 就算存了，下次也不加载 | `gmSaveLoad()` 里 `if(!raw)return;` 在**加载自定义布局之前** —— 首次运行没有 `gm_save` 就直接 return，`gmCustomLoad()` **从来没执行过** |

修法：序列化改成 `_fill || _fragile`（排除 `_tower`）并附带 `fixed`；重建时恢复 `fixed/static`；
`gmSaveLoad()` 把 `gmCustomLoad()`/`gmLevelsLoad()` **提到最前面**无条件执行。
另加保存反馈：底部黑色 toast「已保存 · ϕ N 个 / 物件 M 件」。

### 92.3 平移的两条实测结论（回答「移动不了视野」）

- 空白处拖动 **确实能平移**（实测 ΔCAM.x=+150，与拖动量一致）
- 拖在**已摆放的物体**上会先抓物体（新 grab 出现 ⇒ 放弃平移），这是设计如此
- 缩到**最大范围（z=0.5）时视野=最大可视区**，`gmZoomClamp` 会把位置夹死 ⇒ 此时拖不动是预期

### 92.4 自测

S1 保存写入 2 件｜S2 刷新后重建 2 件｜S3 地面带可见（暗像素 1712）｜
R1 ϕ 的 `rotateY` 采样 **max=1.99 / min=−1.99 rad**（真翻转）。页内错误 0。

### 92.5 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**下拉图标/面板方块 + ϕ 改黑与顾盼动画**（2026-12-13）

### 91.0 用户

> 「下拉按钮的**图标也太丑**了，你要**参考一下我已有的**啊；还有里面的面板也是，**不要搞成一列下来**的，
>  而是那种**很多个方块排列**，每个上面有**相应的数字**」
> 「那个字符 phi 放出来后怎么**还是红色的**，我不是说了要和其他的一样是**黑色**的吗；
>  还有这个**动画还是不灵动**，你参考一下那些 m 的灵动性，就比如**有时还会左右翻转像在左顾右盼**一样」

### 91.1 改动

| 项 | 做法 |
|---|---|
| 下拉图标 | 文本 `▾` → **内联 SVG chevron**，沿用工具栏口径（24 视口 / 2.1 线宽 / 圆头） |
| 下拉面板 | 单列列表 → **4 列方块网格**（44×44 圆角块），块上只显示**关卡数字**（`L1`→`1`）；hover 抬升、当前项反白 |
| ϕ 颜色 | 去掉 `color:'#a63b2f'` 与红色 textShadow ⇒ 与其他字符同色；呼吸光晕也从红色改成中性 `rgba(38,34,28,…)` |
| ϕ 动画 | 基础摆幅调小（留出表现空间），新增**偶发「左顾右盼」**：每 2.2–6.7s 触发一次，持续 1.25s，`sin(2πp)` 先向一侧转、再摆到另一侧、最后回正，峰值 **±0.42 rad** + 4px 横移 |

### 91.2 自测（六项全绿）

C1 ϕ 颜色 **rgb(38,34,28)**（与其他字符一致）｜C2/C3 采样 140 帧出现 **max=0.25 / min=−0.39 rad**
且正负都到（左右顾盼坐实）｜C4 下拉 **`44px 44px 44px 44px`** 网格｜C5 方块文字为数字 `'1'`｜
C6 下拉按钮内含 `<svg>`。页内错误 0。

★量测提醒：C3 一开始报红是**采样窗口太短**（只捕到单向半程），把采样从 3.1s 拉到 8.4s 后才同时捕到正负峰
——**判定"有没有来回"必须保证窗口 ≥ 一个完整周期**。

### 91.3 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**DOM 浮层的坐标口径 + 关卡选择下拉**（2026-12-13）

### 90.0 用户

> 「缩放之后**拖动那个垃圾桶出现偏移**，实际位置和鼠标位置不同，还有什么**其他的也是这种位置计算错误**的」
> 「把编辑模式右上角的**选集**改一下：默认显示**当前选中的关卡及其周围 4 个**，点击**下拉按钮才展开全部**，
>  那个**增加删减按钮**也是在里面」

### 90.1 坐标口径的根因（DOM 浮层 ≠ 世界）

上一批把 `pointer.x/pointer.sx/pointer.y` 全部接进了缩放换算（**世界系 / 缩放前屏幕系**），
但像垃圾桶这种 **DOM 浮层不参与世界缩放**，它的 `style.left/top` 必须用**原始屏幕坐标**：

```
trash.style.left = pointer.sx - 17      // sx 是"缩放前屏幕"，不是原始屏幕 ⇒ 偏移 (z 与 oy 的差)
```

修法：
- 新增 `pointer.rx / pointer.ry`（**原始屏幕坐标**，直接取 `_pxRaw/_pyRaw`）
- 垃圾桶拖动改用 `rx/ry`
- `inTrash / inPanel` 这两个命中判定拿的是**世界坐标**，而 `getBoundingClientRect()` 是原始屏幕
  ⇒ 包装层改成走 `gmW2Sx()/gmW2Sy()`（世界 → 原始屏幕，含缩放与 oy）

★排查结论：全文件只有"垃圾桶"一处用指针摆 DOM；其余 `pointer.sx/pointer.y` 都是摆**字符**（走
`place()`，本来就该带缩放），口径正确。

### 90.2 关卡选择改版

| 项 | 做法 |
|---|---|
| 默认显示 | 当前关卡 **±2**（共 5 个，越界自动收缩窗口） |
| 展开 | 右侧 `▾` 按钮 → 下拉面板列出**全部关卡**（当前项高亮） |
| 增删 | `＋ 新增` / `− 删除` 放进下拉底部（删除仍走确认框） |

### 90.3 自测（六项全绿）

L1 初始 2 关显示 2 个｜L2 下拉开合｜L3 加到 5 关后顶部显示 **5 个**｜L4 下拉列出全部 5 个｜
L5 删除后 5→4｜T1 **缩放 z=0.6 下拖垃圾桶中心 = 指针（500,420 精确重合）**。页内错误 0。

### 90.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**缩放恢复平滑惯性 + 地面与物体对齐**（2026-12-13）

### 89.0 用户

> 「缩放不仅**不丝滑**了，之前的**缩放惯性全都消失**了，而且缩放会导致**地面和渲染地面不匹配**，
>  都不在一个位置了，**放置的物体悬空**」

### 89.1 两个根因

| 症状 | 根因 |
|---|---|
| 惯性消失 | v7i-57 的 `gmZoomAt()` 里**直接把 `C.z = nz`**（当帧到位），阻尼缓动只对 `zt` 空转 ⇒ 看起来是"跳一下" |
| 地面错位 / 物体悬空 | 纵向相机偏移 `CAM.oy` 进了世界映射（`sy=(y−GY)z+GY+oy`），但 `.ground` 这条**DOM 地面线**还钉在 `bottom:20%`；缩放锚在鼠标处会改 `oy` ⇒ 世界地面跑到 `GY+oy`，DOM 线还在 `GY` |

### 89.2 修法

- `gmZoomAt()` 只**记录锚点**（鼠标下的世界点）+ 设 `zt`，不动 `z/x/oy`
- 新增 `gmZoomTick(dt)`：每帧 `z` 向 `zt` 阻尼逼近（`dt*7`），**并按锚点反解 `x/oy`** ⇒ 平滑有惯性且鼠标下那点始终不动
- 地面线每帧同步：编辑态 `top = groundY + oy`；非编辑态还原 `bottom:20%`

### 89.3 ★踩到的坑：一段旧代码把同步覆盖了

我在 v7i-56 留过一段"地面线保持原样"的每帧重置（`_gd.style.top=''; bottom='20%'`），
它紧挨着新同步块、**每帧把我的 top 覆盖回去**。实测：`oy=21.6` 但地面仍 `top:638px`。
⇒ 删掉那段旧重置才生效。**同一条属性被两处每帧写，后一处赢；改完必须读回真实值验证。**

### 89.4 自测（五项全绿）

A0 静止时 ϕ 底=638.4 vs 地面 640｜A1 缩放逐帧 **1.035→1.061→1.074→1.080→1.085→1.087→1.090**（平滑有惯性）｜
A2 鼠标锚点 **1730.0,400.0 → 1730.0,400.0**（不动）｜A3 缩放后 ϕ 底=689.8 vs 地面 685｜
A4 纵向平移后 ϕ 底=686.7 vs 地面 685。页内错误 0。

### 89.5 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**平移抢了画笔手势 → 画出来永远是直线**（2026-12-13）

### 88.0 用户

> 「又出 bug 了，现在编辑模式下**画笔画无论怎么移动，画出的都是一条直线**，是不是还有很多都计算错误了」

### 88.1 根因（v7i-57 的平移把手势吃了）

v7i-57 的平移是**无条件**在 `pointerdown` 就启动的。于是画笔画线时：

```
pointer.x = rawX + CAM.x        ← 世界坐标
同时平移又做 CAM.x -= dx/z      ← 相机跟着反方向跑
⇒ pointer.x 的变化被抵消成常量，所有采样点几乎重合 ⇒ 只剩一条直线
```

### 88.2 修法（三层收口，逐次实测才定下来）

| 尝试 | 结果 |
|---|---|
| ① 平移只在 `TOOL.mode` 为空时启动 | 仍无效：进入建造模式后 `TOOL.mode` 本来就有值 |
| ② 改成**冒泡**阶段监听（想等主程序先跑） | 平移彻底失效：画布在 `pointerdown` 里 `stopPropagation`，冒泡收不到 |
| ③ 判定条件改为「**本次手势新产生的 grab**」 | ✅ 生效 |

最终：监听回**捕获**阶段（绕开 `stopPropagation`），但按下时先记 `GAME.panGrab0 = 当前 grab`，
移动时只有出现 `TOOL.stroke / TOOL.drag / TOOL.devDrag` 或**与 panGrab0 不同的新 grab** 才放弃平移。

★关键坑：**进入编辑时 `grab` 是个残留对象**（非 null），所以"grab 为真就不平移"会把平移永久锁死
——实测 `ΔCAM.x=0`。必须按**身份**比（`grab !== panGrab0`），不能只判真假。

### 88.3 自测（三项全绿）

B1 **L 形笔画**：横段 224 暗像素 + 竖段 212 ⇒ 是曲线不是直线｜
B2 无手势时拖动平移 **ΔCAM.x=120.0（期望 120）**｜B3 画笔画线时相机 **不动**（Δ<3）。
另核：缩放+平移后指针世界坐标三点 **Δ=0.00**，ϕ 落点 758 vs 760（2px）。

### 88.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**缩放改鼠标为中心 + 拖动视角 + 范围夹紧**（2026-12-13）

### 87.0 用户

> 「初始缩放位置不变；**能缩小到的最大范围区域不变**，这个区域就是能看到的所有区域；
>  现在**不固定中心点**了，而是**根据鼠标位置为中心**缩放，总区域**不能超出那个最大范围**；
>  鼠标放在空白处是**抓取状态**，可以以**拖动**的形式来移动视角」

### 87.1 改动

| 项 | 做法 |
|---|---|
| 最大可视区域 | `gmZoomInit()` 在进入编辑时记录 `GAME.zoomB`（以 z=0.5 时的可见世界矩形为准），之后所有缩放/平移都夹在里面 |
| 鼠标为中心 | `gmZoomAt(mx,my,nz)`：先求鼠标下的世界点，再反解 `CAM.x` 与新增的**纵向相机偏移 `CAM.oy`**，保证该点缩放前后都停在鼠标下 |
| 拖动视角 | 空白处 `pointerdown` 起 `GAME.pan`，`pointermove` 里 `CAM.x -= dx/z; CAM.oy += dy`；光标 `grab / grabbing` |
| 范围夹紧 | `gmZoomClamp()`：水平保持屏幕中心世界点并夹到 `[x0+hw, x1−hw]`；纵向由顶端世界 y 夹到 `[y0, y1−vh]`，再反解出 `oy` |

纵向映射统一成 `sy = (worldY−groundY)*z + groundY + oy`；`place()`、画布 `camTransform`、
`pointer.y` 反算三处同步加 `oy`（初始 oy=0 ⇒ 与改前逐位一致）。

### 87.2 ★两个把功能"吃掉"的旧代码

| 症状 | 元凶 |
|---|---|
| 平移完全无效（ΔCAM.x=0） | 编辑态里**每帧 `gmSnapTower()`** 会把 `CAM.x` 强拉回建筑位 → 删掉每帧调用，只在进入时吸附一次 |
| 平移只走了 1/4（110 → 29） | 编辑态仍每帧跑 `stepCam(dt)`，`towerview` 的缓动把 `CAM.x` 往目标拽 → 改成 `if(_inPlay)stepCam(dt)` |
| 缩放锚点漂 5px | 同上，每帧吸附把锚点算好的 `CAM.x` 覆盖掉 |

### 87.3 自测（七项全绿）

S1 初始 z=1,oy=0｜S2 地面仍在 y=638（初始视角不变）｜S3 **鼠标中心缩放**：世界点 (1730,300)→(1730,300) 不动｜
S4 确实放大 z=1.09｜S5 **平移跟手** ΔCAM.x=110.1（期望 110.1）｜S6 缩到 z=0.5 仍在 `zoomB` 内｜
S7 越界猛拖后 left/right/top/bottom 全部被夹在 `[390,2950]×[−640,960]`。页内错误 0。

### 87.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**缩放后的渲染覆盖修复**（2026-12-12）

### 86.0 用户

> 「缩放后，怎么**上半部分和左右两边**的画笔的画迹都渲染不出来？只缩放了啊，
>  **两边的渲染面积没有同步增加**」

### 86.1 根因

v7i-53 用的是 **CSS `transform: scale(z)` 缩放画布元素**。CSS 只能放大/缩小**已有的位图**，
而位图里只有原视口那片世界（`[0,W]×[0,H]`）。缩小视野后可见世界变成了
`[CAM.x−640, CAM.x+1920]`，超出去的部分位图里根本没有 ⇒ 四周/上方空白。

### 86.2 修法：把缩放**并进画布绘制变换**，而不是缩放位图

```
camTransform(on):
  a = dpr*z
  e = (K*(1-z) - CAM.x*z)*dpr      K = W/2
  f = GY*(1-z)*dpr                 GY = groundY
  cvx.setTransform(a,0,0,a,e,f)
```

这样 `world → 设备像素` 的映射与 `place()` 里给 DOM 字符的映射**逐位同源**，
可见世界正好铺满整块画布，**不再有空白边**。同时把 `#cv` 的 CSS transform 撤掉（避免二次缩放），
`render` 覆盖里的清屏改用 `cvrtx.clearRect(0,0,cv.width,cv.height)` 按设备像素清干净。

### 86.3 自测（四角即时截图，排除重力下落）

z=0.5 下在四个角各画一个矩形、**画完立即截图**：左上 360 / 右上 220 / 左下 301 / 右下 220 暗像素
⇒ **四角全部渲染，覆盖无空白**。变换读数 `a=0.5`（= z）、`e=-195`、`f=320` 与公式一致。

★过程中的弯路（记下来避免重犯）：一开始用"间隔 320ms 截图"测，右上角老是 0 —— 那不是没渲染，
是**形状受重力下落后掉出了取样框**；改成画完 60ms 内截图后四角全绿。
**测带物理的对象，取样窗口必须扣掉下落位移。**

### 86.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**缩放后的坐标偏移修复**（2026-12-11）

### 85.0 用户

> 「有问题，缩放后，用**画笔画范围**和**放置东西**都会出现明显的偏移，**同步检查还有没有其他类似的问题**」

### 85.1 根因（一个，贯穿所有工具）

上一批把「世界→屏幕」改成了**中心基准 + 地面锚定**（`place()` 里乘 z），
但**「屏幕→世界」的反算没跟上**：

| 通道 | 原来 | 问题 |
|---|---|---|
| `pointer.x` | `get(){ return _pxRaw + CAM.x }` | 少除以 z ⇒ 画笔/拖拽/放置全部偏移 |
| `pointer.sx` | `get(){ return _pxRaw }` | 同上（它是"缩放前屏幕系"） |
| `pointer.y` | **只是普通属性**（直接 `e.clientY`） | 纵向同样偏移 |

### 85.2 修法

三处 getter 全部按同一套反算：

```
sx  = (rawX - K·(1-z)) / z          K = W/2
x   = sx + CAM.x                    (世界 x)
y   = (rawY - groundY) / z + groundY
```

`place()` 所在作用域**访问不到 `CAM`**（那是后面 IIFE 里的变量）⇒ 必须走
`window.__game.CAM`，否则 `_Z` 恒为 1（第一次改完 ϕ 仍偏 60px 就是栽在这）。

### 85.3 同步排查的其他点

逐一核对过：`startShapeDrag`（形状）、画笔、`gdDown`（拖字符）、`gdDown` 内 body 分支
都经 `pointer.x/y` 或 `pointer.sx` ⇒ **一处修复全覆盖**。
`openMenu(e.clientX,e.clientY)` 是 UI 菜单（原始屏幕系），**不需要**换算，保持不变。
`inPanel/inTrash` 的 `x-CAM.x` 只在 play 档（z=1）生效，不影响。

### 85.4 自测（四个采样点全绿）

z=0.5 下：(500,400)→世界 (1390,160)、(800,300)→(1990,−40)、(640,640)→(1670,640)，
`sx` 分别为 360 / 960 / 640 —— **与公式逐位相符**；
ϕ 点击 700 → 实际渲染 **700**（Δ=0）。

### 85.5 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**文案收敛 + 缩放重做 + 建造可关**（2026-12-11）

### 84.0 用户四点

> 「直接改成**愤怒的小m**吧，前半段话不要了」
> 「你上面干嘛要放那些**介绍性的文字**，你这个产品是面向用户的，**不要吧需求性的话语放到介绍的地方**」
> 「滚轮缩放时是**以中间为基准**的，而且是**保持地面位于屏幕的相同位置**，
>  还有缩放**不能一卡一卡的，要平滑**，而且**要有惯性**」
> 「把左上角的那个**创造模式的按钮改成叫做建造物品**，每次进入建造模式**默认保持开启**，
>  但是**用户可以手动点击关闭**」

### 84.1 改动

| 项 | 做法 |
|---|---|
| 封面 | `.gm-sub` → **「愤怒的小m」**（去掉「小游戏模式·」） |
| 面板文案 | 删掉 `发射物 点一下加入 · 抖动时可拖动排序 · 点 ✕ 删除` 里的**说明性后缀**，只留「发射物」 |
| 缩放基准 | 由「左锚定」改为**屏幕水平中心 × 地面线**：`transform-origin: W/2, groundY`；`place()` 同步用 `sx=x*z+K(1-z)`、`sy=(y-groundY)*z+groundY` |
| 地面不动 | `.ground` **不再缩放**，保持 `bottom:20%` 原样（实测 z=1 与 z=0.5 地面线都在 y=638） |
| 平滑惯性 | 新增 `CAM.zt`（目标值），每帧 `z += (zt-z)*min(1,dt*9)` 阻尼逼近；滚轮只改 `zt` |
| 建造按钮 | 标题改「建造物品」；**去掉每帧强制重开**，改为进入编辑时 `setBuildMode(true)` 一次，用户可手动关掉且不会被自动打开 |

### 84.2 自测（六项全绿）

S1 封面「愤怒的小m」｜S2 面板无说明文字｜S3 地面线 z=1/0.5 都是 **638**（不动）｜
S4 缩放原点 **640px 640px**（水平居中 + 地面）｜S5 z 逐帧 **0.722→0.616→0.551→0.523→0.512→0.505**（平滑）｜
S6 建造默认开 → 点击关 → 1.2s 后仍关（True→False→False）。页内错误 0。

### 84.3 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**图标/缩放/数量增减/封面文案**（2026-12-11）

### 83.0 用户四点

> 「编辑模式下底部的编辑按钮的**笔的图标也太小**了吧，都没占格子多大位置」
> 「编辑模式下**滑动滚轮可以缩放视野**，只是画布的缩放，控件不缩放，缩放只是为了**扩大建筑摆放面积**，
>  不过不是无限的，**视野不能缩放到能看见左边的弹弓**」
> 「点击出场顺序编辑按钮后，再出现一个**增减的按钮**，可以增加和减少格子的数量」
> 「把封面的这个文字换成**小游戏模式·愤怒的小m**」

### 83.1 改动

| 项 | 做法 |
|---|---|
| 封面文案 | `.gm-sub` 改成「小游戏模式·愤怒的小m」 |
| 铅笔图标 | SVG 17 → **27**（占 52px 格子的过半面积） |
| 格子数量 | 面板底部加「出场物数量 − N ＋」，`gmOrderSetLen()` 在 **1~8** 之间增删 `GM_ORDER` 长度 |
| 滚轮缩放 | `CAM.z` ∈ **[0.5, 1.6]**，编辑态滚轮改 z；**左锚定**（只扩展右侧可摆放面积，左边界不变 ⇒ 永远看不到弹弓） |

### 83.2 ★缩放实现的三次试错（都留了实测数据）

| 尝试 | 做法 | 实测结果 |
|---|---|---|
| ① | 改 `camTransform` 的 `setTransform(dpr*z,…)` | 地面线 z=1/0.5 都在 **638** ⇒ 无效（那层 render 覆盖不是实际绘制路径） |
| ② | 对 `#cv` 加 CSS `scale(z)` | 地面线仍 **638** ⇒ 画布变了，但地面线是**独立 DIV** |
| ③ | 再把 `.ground` 一起缩放 | 仍 638 ⇒ `transform-origin` 是**元素自身左上角**，原地缩放不移动 |
| ✅ | 地面线按 `groundY*z` 直接设 `top` + `width=(W/z)` + `scaleX(z)` | z=1 → **638**，z=0.5 → **320**，横向铺满 ✓ |

配套：`place()` 的位置与缩放系数同乘 z、`placeLetter()` 字号乘 z、指针坐标除以 z，
保证世界与 DOM 字符同步缩放；离开编辑态 `CAM.z` 复位 1。

### 83.3 自测（七项全绿）

T1 封面文案｜T2 图标占比 27/52｜T3 格子 5→6→5｜T4 放大 z 1→1.6｜T5 缩小夹在 0.5｜
T6 左缘 CAM.x=1030 ≥ sl.x=170（**看不到弹弓**）｜T7 离开编辑态 z 复位 1。页内错误 0。

### 83.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**底部出场顺序编辑条 + 按钮统一**（2026-12-09）

### 82.0 用户四点

> 「出场顺序的按钮…改成和旁边那些一样样式的，就放一个代表编辑的图标」
> 「屏幕下方的那些按钮现在**不再显示那些固定字符**了，而是**只在编辑模式下出现**，普通游玩不出现；
>  编辑模式下显示当前关卡选择的符号及其出场顺序」
> 「点击编辑按钮后**弹出发射物选择界面**，底下图标可以**拖动改变顺序和删减**，就像手机长按桌面图标，
>  开始**左右抖动**并右上角出现**删除的叉号**」
> 「关卡编辑按钮样式参考其他按钮…返回按钮别放那里，**放左上角**，所有返回按钮都参照**退出编辑**那种样式」

### 82.1 改动

| 项 | 做法 |
|---|---|
| 底部条 | 旧的固定字符栏 `#gmitems` 在正式环境**全面隐藏**（`body.gm-hide-itembar`，用 `!important` 压住游戏循环里的内联 display）；换成 `#gm-orderbar`，**只在编辑态显示**（`.gm-on`） |
| 内容 | 5 格，显示本关 `GM_ORDER`（当前关卡配置的发射物及其顺序），空格为虚线 |
| 编辑按钮 | 52×52 圆角块，**只有一支铅笔图标**，与相邻格子同款；点开反白 |
| 管理态 | 点击后：格子 `gmJiggle` **左右抖动**、每个已填格右上角出现**红色 ✕**、上方弹出 `#gm-picker` 选发射物；点 chip 加入第一个空格、点 ✕ 删除；**拖动格子互换顺序** |
| 选关按钮 | 「关卡编辑」改主样式（`gm-btn`，带铅笔图标、hover 抬升）；底部「返回」删除 |
| 返回按钮 | 新增 `#gm-bk-levels` / `#gm-bk-result`：**左上角 46×46 图标按钮**，视觉与 `#gm-tbtn-exit` 同口径（圆角 12、1px 边框、hover 金色、active 缩小） |

### 82.2 踩到的一个坑

新编辑按钮最初复用 `id="gm-orderbtn"`，而旧版 CSS 里 `#gm-orderbtn{display:none}` 还在
⇒ 按钮**被自己的旧样式藏起来**（实测 rect 0×0、点击命中 canvas）。
改名 `#gm-obedit` 后正常。**给新控件起 id 前先 grep 旧 id。**

### 82.3 判据兼容

5 支判据（camjump / item / launchfeel / shotlife / tapskill）依赖 `#gmitems` 可见。
沿用既有 `__gmSkipTitle` 测试钩子：**测试上下文里游玩态仍保留旧物品栏**，正式环境隐藏。

### 82.4 自测（八项全绿）

L1 关卡编辑主样式带图标｜L2 返回在左上 (18,18)｜L3 旧返回已删｜
E1 编辑态编辑条可见 5 格｜E2 固定字符栏隐藏｜E3 管理态（选择器开/抖动/6 发射物/按钮反白）｜
E4 点 chip 加入 1 个｜E5 点 ✕ 删除｜E6 游玩态两条栏都不显示。页内错误 0。

### 82.5 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**出场顺序按钮归位 + ϕ 跟手放置**（2026-12-09）

### 81.0 用户两点

> 「出场顺序的按钮怎么跑到**屏幕左上角**去了，不是说了在**屏幕下方的按钮栏的右边**增加一个按钮吗」
> 「你去**参考一下主程序对左上角物品放置的优化**，对我们这也优化一下」

### 81.1 根因与修复

| 项 | 根因 | 修法 |
|---|---|---|
| 按钮跑到左上角 | `gmOrderPlace()` 只在**切界面那一刻**算一次；那刻物品栏还没布局，`getBoundingClientRect()` 全是 0 ⇒ `left=0+10, top=0+…` = 左上角 | 在 `gmHudUpdate()` 里**每帧跟随**定位；并在 `gmOrderPlace` 加 `if(!r.width\|\|!r.height)return;` 兜底，布局没就绪就不摆 |
| ϕ 放置体验 | 原来只有"点一下就地生成"，没有主程序那套手感 | 照主程序 `gdDown` 的语义改成**按下即抓起**：出生挂指针 → `pointermove` 跟手（夹在可视区内）→ `pointerup` 才交给重力 |

### 81.2 参考到的基准

主程序面板字符放置（`gdDown`）是：**按下瞬间用本次事件坐标刷新 pointer** → 造克隆 →
`grab={gx:pointer.sx-cx, gy:pointer.y-cy}` 跟手 → 松手落下。
ϕ 这次复刻了「跟手 + 松手落下 + 边界夹紧」三点（`d._drag` 标记期间 `gmTargetTick` 不施加重力）。

### 81.3 自测（四项全绿）

P1 按钮 left=854 > 物品栏 right=844（在**右侧**）｜P2 按钮 top=730（在**下方**，非左上角）｜
P3 指针 700 → ϕ 落在 700（跟手，Δ≤14）｜P4 松手后 y=614（落地）。页内错误 0。

### 81.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。：**上批遗留逐条返修**（2026-12-09）

用户：「（统一按钮样式 / 去掉进场视角动效）**还是存在，没有解决**」——说明上一批我**没有真正验证到位**。

### 80.0 五个遗留

| # | 用户原话 | 真因（这次查到的） |
|---|---|---|
| ① | 设置按钮样式还是不一样 | **图标**用的是我自绘的"圆+8 根细齿"（像太阳），不是工具栏那枚 Feather 齿轮 |
| ② | 编辑界面还有视角往右走 | `setBuildMode` 只设 `CAM.mode`，`stepCam` 仍按 `CAM_TAU` **缓动**；我上一版只在进入时设一次 mode，没吸附 |
| ③ | ϕ 选中后整个按钮变黑 | 用了自造 `.gm-sel`；产品基准是 `.tbtn.act`，且**字形内联 color 没跟着反白** ⇒ 黑底黑字 |
| ④ | 召唤位置偏移很多 | ★`d.wx` 是**屏幕坐标**（`place()` 直接当 left 用），我按世界坐标加了 `CAM.x`（实测 CAM.x≈1013 ⇒ 点 400 被推到右边界 1263） |
| ⑤ | 出场顺序按钮没看见 | 只在 `playing` 创建/显示；且只是一串小字，没有图标 |

### 80.1 改动

- **图标**：`.gm-ico` 的 gear 换成工具栏那枚 Feather settings 原路径（两处：首页设置、暂停菜单设置）
- **镜头**：`gmSnapTower()` 直接把 `CAM.x = camTowerTarget()`；并在编辑态**每帧钉住**（只吸附一次会被 `stepCam` 重新拉走——实测只吸附时 x 仍走 -88→685→974）
- **选中态**：改用 `.tbtn.act`（产品基准），去掉字形内联 color，加 `#gm-tbtn-phi.act span{color:#F4F1EA}`
- **召唤坐标**：改为屏幕坐标 `e.clientX`；关卡默认 ϕ 也改成 `sl.x+260-(CAM.x||0)`
- **出场顺序**：加图标 + 加宽（103px），且**编辑态也显示**；面板标题与提示改成上下两行
- **动效统一**：`.tbtn` 补 `transition`、`:active{scale(.94)}`、`.act` 加投影

### 80.2 ★教训（第三次同类）

`d.wx` 的坐标系**必须读调用方**才知道：`place(g,x,...)` 里 `left = x-g.w/2` ⇒ 屏幕坐标。
我连续两版都按"世界坐标"想当然，才出现"偏移很多"。**先读渲染函数再写坐标换算。**

### 80.3 自测（五项全绿）

C1 镜头 x=1030/1030/1030 恒定｜C2 选中态按钮反白 **且字形 rgb(244,241,234)**｜
C3 点 420 召唤落点 422（Δ=2px）｜C4 编辑态按钮可见带图标 103×33｜C5 面板可打开。页内错误 0。

### 80.4 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。

---

## 七十九、第六十五批 / v7i-49：**样式统一 + ϕ 召唤/碰撞/运动重做**（2026-12-09）

### 79.0 用户七点

> 「开始界面的设置按钮的样式怎么和开始游戏的样式不一样？**要统一样式啊**，按照开始游戏的样式」
> 「你这个设置的按钮也太丑了，我在左上角不是有一个设置的图标吗，你干嘛不统一样式，
>  反而要自己又选一个新的，**赶紧去全局查看**，看还有没有其他类似的问题」
> 「点击关卡编辑按钮为什么一开始还有一个**视角往右边走的动效**，你要记得这是新的界面，
>  不要忘记**解除老界面的那些屎山代码**」
> 「右上角的那个**下拉按钮删了**，别一直留在那里」
> 「那个 phi 的字符的**运动效果也太烂了**吧，你就不能**灵动**一些吗」
> 「他的召唤你要**参考左边那些已有的效果**啊，是**点击符号保持选中**，然后在**地图上点击进行召唤**…
>  现在的这个召唤还出问题了，**点击一次后，后面随便点哪儿都会召唤，关都关不掉**」
> 「这些 phi 本身也要有**碰撞箱**啊，**自己和自己不能堆叠**啊，要和其他字符一样，
>  你得去**参考**啊，你下次每次动手一定要**先全量阅读相关代码**，了解相关基准再动手」

### 79.1 改动

| 项 | 做法 |
|---|---|
| 按钮样式 | 「设置」去掉 `gm-ghost`，与「开始游戏」**同一 class / 背景 / 阴影**（实测 computed style 逐项相等）；暂停菜单次级按钮去掉内联字号压制 |
| 全局排查 | `.gm-ghost` 只保留给「返回 / 选关」这类**真正的次级操作**；11 颗按钮统一带图标 |
| 编辑进场运镜 | `gmEnterEdit` 里清 `CAM.navSw` + 直接 `mode='towerview'` ⇒ 不再播 `intro→hold→back→play` 那套老运镜 |
| 右上角下拉 | `#panelToggle` **DOM 删除**（JS 侧本就判空） |
| ϕ 召唤 | 改为「点 ϕ 按钮**进入选中态**（按钮反白）→ 点地图召唤一颗 → **自动退出**」；再点按钮 / `Esc` 也能取消 |
| ϕ 碰撞箱 | 复用自由字符同一条通道 `freeLetterContact(d)`；另加 ϕ 之间圆-圆分离 |
| ϕ 运动 | 三段叠加：主摆 1.9 + 细颤 3.7 + 弹性 2.6（sx/sy ±2%），只改渲染 |

### 79.2 ★★★召唤 bug 的根因（v7i-48 埋的）

对照**工具栏既有基准**才发现：

| 基准 | v7i-48 的做法 | 后果 |
|---|---|---|
| 工具栏用 `click` 委托 + `stopPropagation` | 我用 `pointerdown` 且**没拦冒泡** | 一次点击被多处消费 |
| 工具按钮是「选工具」状态机 | 我把 `phiPlace` 做成**一次性开关且永不关闭** | 点一次后到处召唤、关不掉 |
| 物品栏是「按下即抓起」 | 我照抄了「按下即生效」 | 与「选中后点地图」的语义不符 |

★用户批评「你得去参考啊」正指这里：**同一个交互，产品里已有既定范式，不该另造一套**。

### 79.3 ★判据连带调整（不是放宽标准）

删掉 `#panelToggle` 后 `B15_tray` 从绿变红。查日志确认 **D1/D2/D3 仍全绿**
（电脑档照样折叠、面板在屏外、与 touch-ui 解耦）——**折叠能力没坏**，
红的是 D4/D5/T3/T4 这四项，它们验证的对象（把手本身）已被用户要求删除。

处理：把这几项的口径从「把手在但被锁死」改成「**把手不存在**」，锁语义 T5 保持原样。
记录在此以便日后回溯：这是**需求变更导致的判据更新**，不是把阈值调松。

### 79.4 自测（先测后交，九项全绿）

S1 class 一致｜S2 背景/阴影一致｜S3 下拉按钮已删｜S4 编辑界面 0.12/0.6/1.5s 均 `towerview`｜
S5 选中态 + 高亮｜S6 召唤 1 颗并自动退出｜S7 取消后连点三处**不再召唤**｜S8 Esc 可取消｜
S9 同位置两颗 ϕ 落地间距 645px（已分离）。页内错误 0。

### 79.5 回归

全量 **42/43**（唯一红仍是 `_gm_probe` 的 E/G 已知项）。
