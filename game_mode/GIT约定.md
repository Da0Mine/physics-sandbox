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

**进**（81 个）：`index.html`、`*.py` 探针、`*.md` 文档、`*.sh`。

**不进**（都在 `game_mode/.gitignore` 里）：

| 排除项 | 大小 | 原因 |
|---|---|---|
| `_backups/` | 166 MB | 历史备份，git 里不需要（且 md5 名字已带版本） |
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

# 回滚到某个版本（整份还原）
git checkout <commit> -- game_mode/index.html

# 只想看某个旧版本的内容（不动工作区）
git show <commit>:game_mode/index.html > /tmp/old.html
```

## 四、三条必须知道的坑

1. **换行：全程不做转换**。根目录 `.gitattributes` 写的是 `* -text`。
   为什么：本项目拿**文件 md5 当版本身份**（`FORK.md` 里写的 `134366c8…` 就是 md5 前缀），
   一旦 git 把 CRLF 归一成 LF，`git show` 出来的文件 md5 就变了，和文档对不上。
   已验证：`git show HEAD:game_mode/index.html | md5sum` == 磁盘 md5（当前 `ff8d7b6f`）。
2. **别把 `_backups/` 加进来**。166 MB，而且 git 存二进制/大文件很吃亏。
   备份继续按老规矩命名 `_backups/index_<日期>_<版本>_<md5前8>_<备注>.html`。
3. **提交信息带上版本号**（`v7i-18:` 开头），方便和 `FORK.md` 的章节对齐。

## 五、备份策略

支线 `_backups/` **目前没做自动清理**（166 MB，最新在 2026-10-13）。
主干那边已经：删了一半 + 建了 30 天后整体删除的自动化。
支线要不要同样处理，等拍板，别自作主张删。
