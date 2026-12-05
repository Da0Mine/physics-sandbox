# PROGRESS

## 恢复块
- **目标**：修 `index.html`（单文件物理沙盒，~2.05 MB）里用户反馈的 bug，每条都要"真修 + 判据 + 回归"。
- **当前阶段**：z60 本地已提交（未推送）——① 黑洞吸附 W 体卡顿（速度口径同步 + sleepThreshold=0 禁睡 + 按需唤醒）② **左上角「公式示例」整体公式**的放置改为「鼠标跟随→点击落地 / 触摸两步点选」。全量回归 124 pass / 3 flaky / 1 fail（r72 单跑 27/0 两次，确认时序 flaky）。
- **已完成（本轮）**：见下 `## 已完成`。
- **下一步**：等用户真机验收 z60（黑洞吸附是否不再一卡一卡；**左上角公式**是否「跟随指针→点击画布落地」）。**已本地提交未推送** —— 用户说「提交/推送」再 push。
- **决策**：不拆分 HTML（保留"源码拆分 + 构建合并"这个 B 选项，以后要做再谈）。
- **未决风险**：`_probe_r72.py` G3 / `_diag_r109.py` G2 是**既有 flaky**（原版也会红，已用 `git show HEAD` 对照证实）。
- **关键文件**：`index.html` / `_gen_bugfix.py` / `_safe_edit.py` / `_fastcheck.sh`。
- **验证**：`bash _fastcheck.sh`（29 秒，7 项）→ `bash _reg_all.sh quick`（35 分钟，约 120 项）。

## 当前目标
按用户逐条反馈修产品 bug；每次改动都要有判据脚本 + 全量回归，且**只本地提交、不推送**。

## 已完成（最近 5 条）
- z60（12-05）**左上角「公式示例」整体公式放置**（★修正 z59 的误解：z59 改的是**右上角单符号面板**，用户要的是**左上角整个公式**）：旧行为 = 点公式项直接 `spawnWhole(ps, W/2, H/2)` 扔到画布正中央。改为：鼠标端生成 fixed 半透明预览体**跟随指针**、点击画布才落地并恢复物理；触摸端只记 `FORMULA_PENDING`、下一次点画布才生成。判据 `_probe_formula_follow_place.py` G1–G5 全绿（跟随 0px、落点 4.3px、触摸 10.8px）。
- z59（12-05）**黑洞吸附大型形状「一卡一卡」**：`stepBlackHole` 对 W 体用 `setVelocity` 每帧写回、并从 Matter 回写真实速度 ⇒ 两套速度口径打架；且默认 `sleepThreshold=60` 让**低速段被 Matter 判睡**（录屏分档：0~50px/s 段 0 位移 38%，≥50px/s 段 0%）。修：施力前同步真实速度、黑洞作用中的体 `sleepThreshold=0` 永不休眠（离开 reach 恢复 60）、唤醒改按需。判据 `_probe_bh_stutter.py`/`_probe_bh_low_speed.py` 全绿。
- z59（12-05）**公式放置交互**：鼠标点面板符号改为「选中→跟随指针→点击画布落地」三态（`MOUSE_FOLLOW` + `MOUSE_PENDING` 待定分流：移动>12px 仍是原「拖出合并」，轻点才跟随）；触摸端沿用 `TOUCH_PENDING` 两步点选。判据 `_probe_glyph_follow_place.py` F1–F4 全绿；`_verify_r57.py`（vt→杆/kx→弹簧）33/0 未被破坏。
- z58（12-01）bug 回收站「纯建议」单独立账：新建 `bug_videos/建议清单.md`，首次收录历史全部建议 2 条（`1795781819999` 电学元件 / `1795852185750` 传送带串联），规则写死「以后只追加新增、不改旧行」。
- z57（12-01）**「在圆轨道里面放置物品会被瞬移到环外」真因**：`settleNewBoundary` 的 `free()` 用 AABB 判重叠，环的 `hw/hh` 是整个外接矩形 ⇒ 腔内物体被判「压在环上」⇒ 168 个方向全失败 ⇒ 兜底 `put(B.x,groundY-hh-2)` 扔到地面。修：对 `wshape==='ring'` 改用径向判据（球心距+球半径 ≤ 内腔半径 ⇒ 在腔内不算重叠）。真实鼠标验证 5 个位置全部 `inside:true`；新增判据 A8；回归 123 pass / 0 fail。

## 进行中
- （空）z59 已完成并本地提交；全量回归 126 pass / 2 flaky / 0 fail。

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