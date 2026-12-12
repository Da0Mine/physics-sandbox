# PROGRESS

## 恢复块
- **目标**：修 `index.html`（单文件物理沙盒，~2.05 MB）里用户反馈的 bug，每条都要"真修 + 判据 + 回归"。
- **当前阶段**：z62 已提交并推送——公式跟随预览的**全部提前变化通道**都封住（`stepPhysics` / `stepBlackHole` / `stepExplode` / `stepGravity` 四路都按 `B._follow` 跳过），全部 10 个预设公式逐一验证；放下后才正常变化。全量回归 127 pass / 1 flaky / 1 fail（r72 单跑两次 27/0，确认时序 flaky）。
- **已完成（本轮）**：见下 `## 已完成`。
- **下一步**：等用户真机验收 z62（黑洞吸附是否不再一卡一卡；**左上角公式**是否「跟随指针→点击画布落地」）。**已本地提交未推送** —— 用户说「提交/推送」再 push。
- **决策**：不拆分 HTML（保留"源码拆分 + 构建合并"这个 B 选项，以后要做再谈）。
- **未决风险**：`_probe_r72.py` G3 / `_diag_r109.py` G2 是**既有 flaky**（原版也会红，已用 `git show HEAD` 对照证实）。
- **关键文件**：`index.html` / `_gen_bugfix.py` / `_safe_edit.py` / `_fastcheck.sh`。
- **验证**：`bash _fastcheck.sh`（29 秒，7 项）→ `bash _reg_all.sh quick`（35 分钟，约 120 项）。

## 当前目标
按用户逐条反馈修产品 bug；每次改动都要有判据脚本 + 全量回归，且**只本地提交、不推送**。

## 已完成（最近 5 条）
- z63（12-13）**发布链路打通**：Cloudflare Pages（`physics-sandbox-881.pages.dev`）的 production branch = **`main`**，而这几天的修复全在 `master`（两条历史独立）⇒ **之前推 master 一行都没上线**（线上还是 `R145-z47·1127-2220`）。做法：建 `main` 的临时 worktree，把 `master:index.html` 写入并提交（`e3bb29b`）推 `main`，线上轮询验证 `FORMULA_FOLLOW` / `FM_PTYPE` / `_follow` 全部出现、文件 2048497→2076780 字节。已确认 `origin/main` 与 `master` 的 `index.html` **逐字节一致**（`git diff --stat` 为空）；`main` 有、`master` 没有的函数 = **0 个**（master 是严格超集，多 `isSelfRing`/`ringGateApply`/`ringGateSnap`）。
- z62（12-05）**其他公式同样提前「变化」**（用户：「还有其他的公式也是一样的啊，你就修了一个吗」）：`_follow` 的跳过只加在了 `stepPhysics` / `stepBlackHole`，漏了另外两条通道 —— **`stepExplode`**（`mc²` 在 `spawnWhole` 时就 `exploding=true`，0.9s 后 `explodeBody` 把字母打散）与 **`stepGravity`**（公式体 `kind` 为空，会被引力积分/掉落）。补上后**全部 10 个预设公式**跟随 1.5s：字母数不变、`infl=1`、`transform=matrix(1,…)`；放下后 `mc²` 仍正常爆炸（n→0、infl→1.7）。判据 `_probe_formula_all_follow.py` A1–A4 全绿。
- z61（12-05）**公式跟随在真机不生效的真因**：z60 用 `uiTouch()` 分流，而它判的是**设备**（`isTouchDevice()` = `maxTouchPoints>0`）——带触摸屏的笔记本恒为 true ⇒ 用户用鼠标点公式却被当成手指，走「只选中、不显示预览」那条。修：`#fmgrid` 的 `pointerdown` 记录本次 `pointerType`（`FM_PTYPE`），鼠标=跟随、手指=两步。判据改成 **`has_touch=True` 真实设备模拟 + 鼠标与 `touchscreen.tap` 两路**：G1–G5 全绿（跟随 0px、鼠标落点 2.2px、触摸 7.2px）。
- z60（12-05）**左上角「公式示例」整体公式放置**（★修正 z59 的误解：z59 改的是**右上角单符号面板**，用户要的是**左上角整个公式**）：旧行为 = 点公式项直接 `spawnWhole(ps, W/2, H/2)` 扔到画布正中央。改为：鼠标端生成 fixed 半透明预览体**跟随指针**、点击画布才落地并恢复物理；触摸端只记 `FORMULA_PENDING`、下一次点画布才生成。判据 `_probe_formula_follow_place.py` G1–G5 全绿（跟随 0px、落点 4.3px、触摸 10.8px）。
- z59（12-05）**黑洞吸附大型形状「一卡一卡」**：`stepBlackHole` 对 W 体用 `setVelocity` 每帧写回、并从 Matter 回写真实速度 ⇒ 两套速度口径打架；且默认 `sleepThreshold=60` 让**低速段被 Matter 判睡**（录屏分档：0~50px/s 段 0 位移 38%，≥50px/s 段 0%）。修：施力前同步真实速度、黑洞作用中的体 `sleepThreshold=0` 永不休眠（离开 reach 恢复 60）、唤醒改按需。判据 `_probe_bh_stutter.py`/`_probe_bh_low_speed.py` 全绿。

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

- **发布必须推 `main`**：Cloudflare Pages 只部署 `main`。日常开发在 `master`，发布时要把 `master:index.html` 写到 `main` 再推（见 z63）。只推 master 线上不会有任何变化。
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