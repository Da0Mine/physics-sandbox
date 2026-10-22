# 版本管理约定（game_mode 支线）

> 2026-10-22 建立。**给任何接手这个支线的人 / agent 看**。
> 支线隔离铁律不变：**只改 `game_mode/`，绝不碰 `../index.html`；不合回主干**（见 `FORK.md`）。

## 一、仓库在哪

不是独立仓库，而是**工作区根目录那个 git 仓库**的一部分：

```
D:\Workbuddy 工作文件\2026-09-03-15-20-58\
├── .git/              ← 唯一仓库（主干 + 支线共用）
├── index.html         ← 主干产品
└── game_mode/         ← 本支线（有自己的 .gitignore）
    ├── index.html
    ├── FORK.md        ← 支线的权威说明（版本沿革都在这里）
    └── ...
```

好处：一条 `git log` 看全项目；支线改动和主干改动在同一次提交里能对上时间。

## 二、哪些文件进 git

**进**（82 个 = 66 个 `*.py` 探针 + 13 个 `*.md` + 1 个 `*.sh` + 1 个 `index.html`，另含 `.gitignore` 本身）。

**不进**（都在 `game_mode/.gitignore` 里）：

| 排除项 | 大小 | 原因 |
|---|---|---|
| `_backups/` | 102 MB / 70 个 | 历史备份，git 里不需要（且 md5 名字已带版本）。★其中 70 个里有相当一部分被 `FORK.md` 点名为**校准臂**，删前必须先 grep |
| `_archived_tests/` | 22 MB | 归档测试 |
| `__pycache__/` | 1.8 MB | 编译产物 |
| `_shots/` `_asset_research/` | 2.3 MB | 截图 / 素材调研 |
| `OUT_*/` `_tmp_reg_*/` | 少量 | 回归输出 |
| `*.png *.txt *.log` | — | 截图 / 诊断输出 / 日志 |

## 三、怎么用

```bash
# 改完产品，在工作区根目录提交（不要在 game_mode 里单独 init）
cd "D:/Workbuddy 工作文件/2026-09-03-15-20-58"
git add game_mode && git commit -m "v7i-18: 一句话说清这批改了什么"

# 看这批改了什么
git diff -- game_mode/index.html

# 只想看某个旧版本的内容（不动工作区，最安全）
git show <commit>:game_mode/index.html > /tmp/old.html

# 想撤掉某一批的改动 ⇒ 用 revert（生成一个反向提交，历史不丢）
git revert --no-edit <commit>

# 想整份回到某个旧版本 ⇒ 先确认没有别人的未提交改动，再 checkout
git status --porcelain          # 必须为空
git checkout <commit> -- game_mode/index.html
```

> ★★★**`git checkout <rev> -- 文件` 是唯一会吞掉别人改动的命令**：它整份重写工作区，
> 另一会话**未提交**的内容直接蒸发（`reflog` 都找不回）。见 §六。

## 四、三条必须知道的坑

1. **换行：全程不做转换**。根目录 `.gitattributes` 写的是 `* -text`。
   为什么：本项目拿**文件 md5 当版本身份**（`FORK.md` 第 14 行那格「当前 md5」就是这种前缀，
   现为 `ff8d7b6f`），一旦 git 把 CRLF 归一成 LF，`git show` 出来的文件 md5 就变了，和文档对不上。
   已验证：`git show HEAD:game_mode/index.html | md5sum` == 磁盘 md5（当前 `ff8d7b6f`）。
2. **别把 `_backups/` 加进来**。166 MB，而且 git 存二进制/大文件很吃亏。
   备份继续按老规矩命名 `_backups/index_<日期>_<版本>_<md5前8>_<备注>.html`。
3. **提交信息带上版本号**（`v7i-18:` 开头），方便和 `FORK.md` 的章节对齐。

## 五、备份策略

已拍板（2026-10-22）：**删一半 + 15 天后整体删除**，和主干同口径。

- 已删：43 个 / 67 MB（**只删没被任何文档或探针引用的**），清单留档 `_backups_deleted_manifest.txt`。
- 现存：70 个 / 102 MB（最新 2026-10-13）。
- 定时任务：`f3825ead`「删除 game_mode 支线 _backups（15 天后）」。
  ★它的 prompt 里内置了**校准臂保护筛选**：删之前先 grep `FORK.md` 与全部 `*.py`，
  凡是文件名或 md5 前缀被点名的**一律跳过** —— 删了会让 `_gm_q_filljit.py`、
  `_gm_q_restreuse_cal.py` 这类判据的 `CAL` 臂无法复现（等于把尺子自己打断）。

## 六、★并发安全（两个会话同时改这个仓库时）

同仓库并行**提交**是安全的；出事的是「一个会话整份回退，冲掉另一个会话未提交的改动」。

| 操作 | 风险 | 说明 |
|---|---|---|
| 两会话各自 `git commit` | 安全 | commit = 当时工作区快照，后提交者不会覆盖前者已入库的内容 |
| `git checkout <rev> -- 文件` | **危险** | 整份重写工作区，另一会话**未提交**的改动直接消失，reflog 也找不回 |
| `git revert <commit>` | 安全 | 生成反向提交，历史完整、别人看得见 |
| `git stash` / 分支切换 | 中等 | 会改动工作区，和另一会话抢同一份文件时容易丢 |

**三条硬规则**：

1. **改完立刻 commit，不攒改动。** 攒着 = 把整个并行期的未提交内容暴露在同一个工作区里。
2. **撤销批次用 `revert`，别用 `checkout --`。** 真要整份还原，先 `git status --porcelain` 确认为空。
3. **确实要并行 ⇒ 用独立工作目录**（同一个 `.git`，两套工作区，互不写对方）：
   ```bash
   git worktree add ../wt-b -b sess-b     # 给第二个会话
   git worktree remove ../wt-b            # 用完删掉
   ```

已提交的永远找得回：`git reflog` → `git fsck --lost-found`。
会永久丢失的只有「没 commit 就被 checkout 冲掉」那部分。
