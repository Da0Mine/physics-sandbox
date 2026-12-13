# PROGRESS

## 恢复块
- **目标**：修 `index.html`（单文件物理沙盒，~2.05 MB）里用户反馈的 bug，每条都要"真修 + 判据 + 回归"。
- **当前阶段**：z64 已提交——① 小圆内字符抽搐（bug 1794703661735）真因=绑体的自由字母被两套位置来源抢占 ② 公式跟随改「虚影」，落地实影 ③ 三条 bug 状态改判。全量回归 128 pass / 1 flaky / 0 真 fail。
- **已完成（本轮）**：见下 `## 已完成`。
- **下一步**：等用户真机验收 z66（铰链不能再吸附到杆上；旧场景加载后抽搐应自行消失）（黑洞吸附是否不再一卡一卡；**左上角公式**是否「跟随指针→点击画布落地」）。**已本地提交未推送** —— 用户说「提交/推送」再 push。
- **决策**：不拆分 HTML（保留"源码拆分 + 构建合并"这个 B 选项，以后要做再谈）。
- **★★发布纪律（2026-12-14 用户明确要求）**：改完代码**默认只做本地 git commit**，
  **绝不自行 push 到远程**。云端（Cloudflare Pages 跟 `main`）**只有用户明确说
  「发布 / 推送 / 提交上去」时才推**。推 `main` 就等于发布上线，同样要等用户开口。
- **未决风险**：`_probe_r72.py` G3 / `_diag_r109.py` G2 是**既有 flaky**（原版也会红，已用 `git show HEAD` 对照证实）。
- **关键文件**：`index.html` / `_gen_bugfix.py` / `_safe_edit.py` / `_fastcheck.sh`。
- **验证**：`bash _fastcheck.sh`（29 秒，7 项）→ `bash _reg_all.sh quick`（35 分钟，约 120 项）。

## 当前目标
按用户逐条反馈修产品 bug；每次改动都要有判据脚本 + 全量回归，且**只本地提交、不推送**。

## 已完成（最近 5 条）
- z66（12-14）**铰链抽搐**（bug `1794064645097`）：真因是**守卫漏了一支** —— `rodTryAnchor`（杆主动）拦住了铰链，但 `springTryAnchor` / `springTryAnchorByHost` 的守卫写成 `_pcB=(B.kind==='S'&&!B.hinge&&!B.rope)` **把铰链排除在外** ⇒ 「铰链主动拖到杆上」能连上。连上后 `conSide/conMov` 对 `kind==='S'` 返回 null/0（器件推不动）⇒ 求解器逐帧硬拉刚体端（`conPull` 100% 顶在 48px 上限）⇒ 抽搐。修：①两个入口补「铰链/绳不连器件族」②`springSyncEnds` 每帧清理存量非法锚（旧存档自愈）。实测 vmax **11512→458**（降 96%）、铰链累计位移 3818→0。判据 `_probe_r_hinge_no_rod.py` L1–L4 全绿、`_probe_r_hinge_jitter.py` R2/R3 全绿。
- z65（12-14）**M+g 可拼成 Mg**（bug 1794117393831 / 1794117382334）：量后确认**小写 m+g 本来就能合**，合不了的是**大写 M+g** —— 真因 `WHOLE_PRESETS` 只有 `{name:'mg', mass:'m', mem:['g']}`，「M+g」不在任何合法多重集 ⇒ `mergeStaysInExpr` 拒。修：新增 `{name:'Mg', mass:'M', mem:['g']}`。判据 `_probe_r_mg_merge_both.py` 四组合全绿（gm/m 与 Mg/M 双向）。★坑：Windows 不区分大小写，`_probe_r_mg_drag.py` 与 `_probe_r_Mg_drag.py` 是同一个文件，曾互相覆盖。
- z65（12-14）**12 条 bug 状态改判**：10 条→已修复；1794317138614 / 1794115409162→待提交+备注「未发现明显异常」。三处同步（bug_list.md / index.html BUGFIX_LIST / _gen_bugfix.py ROWS）+ 守卫 B7_FIX/B7_PEND，`_verify_r132_10o_fixlist.py` 33/0。
- z64（12-13）**小圆内字符抽搐**（bug `1794703661735`）：录屏 424 帧里自由字母 m 的 y 每帧在 1312.1/1318.0 之间来回跳 5.9px（x 完全不动），快照 `bd:1` = `L.body` 非空 ⇒ 它**仍留在 freeL 里**：`syncGlyphs()` 按体摆它、`stepPhysics` 的自由字母积分又按 `wx/wy+vx/vy` 推它 ⇒ 两套位置来源逐帧对拉。修：`stepPhysics` 的 freeL 段加 `if(d.body)continue;`。判据 `_probe_r_smallcircle_jitter.py`：修复后 200 帧跨度 0.00px/翻转 0，落点 398.73/1312.11 与录屏 398.7/1312.1 吻合。
- z64（12-13）**公式跟随改虚影**：`syncGlyphs` 每帧重写 opacity（之前外层设的 0.55 被冲掉）⇒ 改为由 `B._follow` 决定：跟随中 `opacity=0.32 + filter:blur(0.6px)`，落地恢复 `opacity=1`、无 blur。判据 `_probe_formula_ghost.py` K1–K3 全绿。

## 进行中

- （空）1794064645097 已修完（z66）。

## 下一步
等用户真机验收 z59（黑洞吸附是否不再一卡一卡；鼠标点面板符号是否「跟随→点击落地」）。**已本地提交未推送** —— 用户说「提交/推送」再 push。
（`bug_reports/`、`bug_videos/` 被 .gitignore 排除；`game_mode/` 由另一会话维护，不碰。）

## 坑与未决
- ★★**编辑这个 2 MB 单文件**：一律走 `_safe_edit.py`（写 `.tmp` → 语法检查 → 原子替换），**永不直接开 `w` 写目标文件**（曾把它截成 0 字节，7 项改动重做）。
- ★★**别用行号当锚点**：按行号插入多次插进外层 `for` 的闭合 `}` 之后，函数变局部（`typeof === 'undefined'`）。用唯一多行锚点 + `assert s.count(old)==1`；缩进不匹配时再退回行号，但要先打印真实片段。
- ★★**判据红先确认是不是自己改的**：`git show HEAD:index.html` 换回上一版跑同一判据对照。已证实 `_probe_r72.py`（原版 4/5）、`_diag_r109.py`（原版 1/5 红）是既有 flaky。
- ★**`B.open` 属性不存在**（闭合看 `B.closed`）。用 `B.open` 写守卫会静默失效。
- ★**`paramV(B, id)` 第二参是 id 字符串**，传 spec 对象会抛（且常被 `try/catch` 吞掉，表现为"改了没效果"）。
- ★**`copyBody` 没有 `return`**：要拿副本得从 `bodies` 里取最后一个。
- ⚠**爆炸会把附近的体打散成自由字母**（`blastAt` 的设计，字母可复用）。用户若要求"炸完什么都不剩"需另行拍板。

- **发布必须推 `main`**：Cloudflare Pages 只部署 `main`。日常开发在 `master`，发布时要把 `master:index.html` 写到 `main` 再推（见 z63）。只推 master 线上不会有任何变化。
- **新判据的输出标记必须含 `ALL_OK:`**：`_reg_all.sh` 的 `verdict()` 只认 `grep -E 'ALL_OK:' | tail -1 | grep -q True`，写成 `XXX_OK: True` 会被误判成 FAIL（z64 踩过）。
- **不要自作主张发布**：用户 2026-12-14 明确纠正过一次（我把 z65/z66 推到了 main 触发上线）。日常只 commit；push 必须等用户点名。
## 关键文件
- `index.html` —— 产品；`var BUGFIX_LIST=[` 起是数据块（由 `_gen_bugfix.py` 生成，勿手改）
- `_safe_edit.py` —— 原子安全编辑（唯一锚点 + 语法检查 + 自动备份/回滚）
- `_fastcheck.sh` —— 只跑相关判据（~30 秒）
- `_reg_all.sh` —— 全量回归（`quick` 模式 ~35 分钟）
- `_probe_r143z4{0,2,3,4}_*.py` —— 最近几轮的判据
- `_gen_bugfix.py` / `_verify_r132_10o_fixlist.py` —— bug 列表生成器与守卫（33 条）
- `PROGRESS-ARCHIVE-2026-11.md` —— 更早的批次（拉取回收站 + 批量渲染）
- `_mk_bug_video.py` —— **唯一**正确的录屏渲染器（产品页 + `SB.buildFrame` 逐帧重建再截图）；输出 `bug_videos/<13位>.mp4`，索引 `bug_videos/_index.json`
- `bug_videos/建议清单.md` —— 建议类提交台账（首次全量、以后只追加）