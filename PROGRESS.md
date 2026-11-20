# PROGRESS

## 当前目标
把 bug 回收站新反馈的 bug 渲染成视频、剔除无效提交、同步更新 bug 列表（全部按「待修复」），
并**同步进产品内的「Bug 修复列表」**（设置 → Bug 记录 → Bug 修复列表）。

## 已完成
- 拉取在线回收站（走代理 **7890**）：213 条；本地原 181 个 ⇒ **新增 81 条**。
- 剔除无效信息 **9 条**（`？`×2 / `。` / `bug` / `嗯嗯`×2 / `不知道` / `2222` / `快回来更新啊`）。
- 下载 **72 条**录屏 JSON（108.7 MB）→ `bug_reports/json/`，0 失败；合计 253 个 / 442 MB。
- **视频 72/72 全部渲染**：`bug_videos/<编号前13位>.mp4`（总 135 = 历史 63 + 本轮 72）。
- `bug_reports/bug_list.md`：163 → **235** 条，新增第七批（72 条 · 全待修复）+ 剔除清单。
- **产品内 Bug 修复列表已同步**：`_gen_bugfix.py` 的 ROWS 并入 72 条（状态全「待修复」），
  重新生成 `_bugfix_list.js.txt` → 替换 `index.html` 的 `var BUGFIX_LIST=[…]`；
  守卫 `_verify_r132_10o_fixlist.py` **pass=33 fail=0（ALL_OK）**。
  表规模 146 → **218** 条；状态分布 未判定 21 / **待修复 161** / 已修复 32 / 待提交 4。

## 进行中
- `bash _reg_all.sh quick` 全量回归（确认改数据块无副作用）。

## 下一步
回归绿后 `git commit`：`index.html` + `_gen_bugfix.py` + `_verify_r132_10o_fixlist.py` + `PROGRESS.md`。
（`bug_reports/`、`bug_videos/` 被 .gitignore 排除，不入库，属既有口径。）

## 坑与未决
- ★★**下载必须走 127.0.0.1:7890**（7899 对 `/item/` 大 body 会卡死在中途，直连完全不通）。
- ★★**id 清单文件必须 LF**：CRLF 会让 bash 数组元素带 `\r` ⇒ `load_rec` 找不到而静默跳过，
  表现为「每批瞬间 VIDEO_DONE 却零产出」。
- ★`_mk_bug_video.py` 的 CDP 无超时，需外层 `timeout` 分批（每批 3 条 / 1200s）。
- ★守卫的行号偏移用「切片」解决：判完总数与第七批后 `rows = rows[OFF7:]`，
  后续各批判据一行都不用改；U10 判重要用切片前的 `ALL_ROWS`。
- 9 条被剔除提交的录屏仍在回收站未删（只不入档、不产视频）。
- 13 组同内容重复提交：名称里不带后缀，重复次数放**备注**「重复提交×N」。
- ⚠`game_mode/` 由**另一个会话**维护（用户 2026-11-20 确认双会话分工），本会话不碰。

## 关键文件
- `index.html` —— 产品；「Bug 修复列表」数据块在 `var BUGFIX_LIST=[` 起（约 22395 行）
- `_gen_bugfix.py` —— 数据块生成器（真源 ROWS；与 bug_list.md 交叉校验编号+顺序+时间戳）
- `_verify_r132_10o_fixlist.py` —— 该列表的守卫（33 条）
- `bug_reports/bug_list.md` / `json/` —— 档案与录屏（不在 git）
- `bug_videos/` —— 视频产出 + `_index.json`（不在 git）
- `_tmp_render_batch.sh` —— 分批渲染调度（超时保护）
