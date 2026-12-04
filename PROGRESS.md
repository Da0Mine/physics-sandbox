# PROGRESS

## 恢复块
- **目标**：修 `index.html`（单文件物理沙盒，~2.05 MB）里用户反馈的 bug，每条都要"真修 + 判据 + 回归"。
- **当前阶段**：z57 已提交并推送（`fc423b7`，修 `settleNewBoundary` 把环内物体扔到环外）；bug 回收站第八批 12 条已拉取，11 条录屏全部渲染进 `bug_videos/`。
- **已完成（本轮）**：见下 `## 已完成`。
- **下一步**：等用户验收第八批视频（`bug_videos/<13位>.mp4`）。若要同步进产品内「Bug 修复列表」再跑 `_gen_bugfix.py`。
- **决策**：不拆分 HTML（保留"源码拆分 + 构建合并"这个 B 选项，以后要做再谈）。
- **未决风险**：`_probe_r72.py` G3 / `_diag_r109.py` G2 是**既有 flaky**（原版也会红，已用 `git show HEAD` 对照证实）。
- **关键文件**：`index.html` / `_gen_bugfix.py` / `_safe_edit.py` / `_fastcheck.sh`。
- **验证**：`bash _fastcheck.sh`（29 秒，7 项）→ `bash _reg_all.sh quick`（35 分钟，约 120 项）。

## 当前目标
按用户逐条反馈修产品 bug；每次改动都要有判据脚本 + 全量回归，且**只本地提交、不推送**。

## 已完成（最近 5 条）
- z58（12-01）bug 回收站「纯建议」单独立账：新建 `bug_videos/建议清单.md`，首次收录历史全部建议 2 条（`1795781819999` 电学元件 / `1795852185750` 传送带串联），规则写死「以后只追加新增、不改旧行」。
- z57（12-01）**「在圆轨道里面放置物品会被瞬移到环外」真因**：`settleNewBoundary` 的 `free()` 用 AABB 判重叠，环的 `hw/hh` 是整个外接矩形 ⇒ 腔内物体被判「压在环上」⇒ 168 个方向全失败 ⇒ 兜底 `put(B.x,groundY-hh-2)` 扔到地面。修：对 `wshape==='ring'` 改用径向判据（球心距+球半径 ≤ 内腔半径 ⇒ 在腔内不算重叠）。真实鼠标验证 5 个位置全部 `inside:true`；新增判据 A8；回归 123 pass / 0 fail。
- z44（11-27 晚）复制组合体出 `m(m+c)`：`copyBody` 照抄 `src.mem`，而手工拼的体 `mem` 已含 `massG` ⇒ 副本两个 m。修：跳过与 `src.massG` 同对象的项 —— 10 个预设 + 手工 mg/GMm/mc² 全部 glyphs 一致。
- z44（11-27 晚）长度输入框仍能输负号：**上次改错对象**（改的是 `mkSizeNum` 尺寸框）。真身是参数面板的 `nu`：补 `min/max`（÷siK 换算成米）、`keydown` 吞 `-`、`applyParam` 对 4 个长度 key 按 spec 钳制（原来 `-4` 会让杆长变 **1px**）、blur 从真值回读。
- z43（11-27 下午）「c 覆盖在界面上方」：存在「三不管」字形（`body=null` + 不在 `freeL` + 非面板）没人摆位，停在初始位置形成 42×48 透明命中区。修：`syncGlyphs` 每帧隐藏（排除正在拖/面板/属体/自由字母）。

## 进行中
- （空）本轮 z57 与第八批渲染均已完成。

## 下一步
等用户验收第八批的 11 个视频（`bug_videos/<13位>.mp4`，索引 `bug_videos/_index.json` 共 166 条）。若要同步进产品内「Bug 修复列表」：把第八批并入 `_gen_bugfix.py` 的 ROWS → 生成 `_bugfix_list.js.txt` → 替换 `index.html` 的 `var BUGFIX_LIST=[…]` → 跑 `_verify_r132_10o_fixlist.py`。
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