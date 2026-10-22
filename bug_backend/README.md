# Bug 回收后端（Cloudflare Pages Functions + KV）

接收物理沙盒提交的**录制 JSON + 文字说明**，并提供一个可读的列表页。全部在 Cloudflare 免费版额度内。

**当前已部署并验证可用**（2026-10-03）：

| 项 | 值 |
|---|---|
| 提交端点 | `https://sandbox-bug-api.pages.dev/submit` |
| 管理页 | `https://sandbox-bug-api.pages.dev/?k=<ADMIN_TOKEN>` |
| Pages 项目 | `sandbox-bug-api` |
| KV 命名空间 | `sandbox-bug-recs`（id `76049cf3f21a4d44a4be97fa81758951`） |
| 前端站点 | `https://physics-sandbox-881.pages.dev/`（Git: `Da0Mine/physics-sandbox`） |

## 为什么是 Pages 而不是 Workers（重要）

本机 DNS 对 **`*.workers.dev` 有污染**：实测解析到 Facebook / Twitter 的 IP，HTTPS 直连 21 秒超时（`curl` HTTP 000）；
而 **`*.pages.dev` 正常**（HTTP 200 / 1.4s）。

⇒ 部署到 `workers.dev` 的版本浏览器**连不上**。因此后端跑在 Pages Functions 上，域名可达。

（该 Workers 部署 `sandbox-bug-report` 已于 2026-10-03 **删除** —— 它从这台机器不可达，
留着只会造成「到底该填哪个地址」的混淆。`worker.js` 本身保留，它是 Pages Function 实际调用的逻辑。）

## 它做什么

```
index.html ──POST /submit {"desc":"…","rec":{…},"shots":[…]?}──▶ Pages Function ──▶ KV
                                                       (key=bug:<ts>_<uuid>,
                                                        value=完整提交体,
                                                        metadata={d,t,b})
你打开 https://sandbox-bug-api.pages.dev/?k=<TOKEN> ──▶ 列表页（点编号看原文）
```

| 路由 | 方法 | 说明 |
|---|---|---|
| `/submit` | POST | 接收 `{desc, rec}`（R137C 起可再带 `shots`）→ 写 KV → 返回 `{"ok":true,"id":"…"}` |
| `/?k=<TOKEN>` | GET | 管理页：最近 1000 条，点编号看原文 |
| `/item/<id>?k=<TOKEN>` | GET | 返回该条完整提交体 JSON（`{desc, rec}` / `{desc, rec, shots}`） |

> KV 里存的是**完整提交体**（`desc` 与 `rec` 在同一个值里），不重新序列化 —— 下载下来是自描述的。
> 列表页所需字段全部来自 KV **metadata**（摘要 700 字 / 时间戳 / 字节数），所以列出 1000 条**不需要读 value**。

## 免费额度（够个人用）

| 项目 | 免费额度 | 说明 |
|---|---|---|
| Pages 请求 | 不限次 | 静态 + Functions |
| KV 读 | 10 万次/天 | 列表/读原文才计 |
| KV 写 | **1000 次/天** | 提交才会写，够 |
| KV 存储 | 1 GB | 200 KB/条 ≈ 5000 条 |
| KV 单值上限 | 25 MiB | Worker 侧 `MAX_BYTES` 设 20 MB |

## 部署（已做过一次，这里是复现步骤）

前置：`cf` 包装器（`C:/Users/28024/.workbuddy/binaries/node/workspace/cf`，带 DNS 补丁，见 `cloudflare-deploy` 技能）。

```bash
cd bug_backend/pages

# 1) 建 KV（已建，id 写在 wrangler.toml 里；重建才需要）
cf kv namespace create sandbox-bug-recs

# 2) 建 Pages 项目（已建）
cf pages project create sandbox-bug-api --production-branch=main

# 3) 设管理口令
printf '%s' "<你的长随机串>" | cf pages secret put ADMIN_TOKEN --project-name=sandbox-bug-api

# 4) 部署
cf pages deploy public --project-name=sandbox-bug-api
```

> ★**顺序坑**：先部署后设 secret，线上那版读不到 `ADMIN_TOKEN`（列表页一律 401）。
> 设完 secret 必须**再部署一次**，绑定才生效。

## 目录结构

```
bug_backend/
  worker.js                核心逻辑（default.fetch）—— Pages Function 实际调用的就是它
  pages/
    wrangler.toml          Pages 项目配置 + KV 绑定
    public/index.html      占位页（catch-all 函数会接管所有路由，一般看不到）
    functions/[[path]].js  入口：import worker from '../../worker.js'
  _test_worker.mjs         本地自测（内存 mock KV），14 条
  .admin_token.txt         管理口令（★勿提交到任何仓库）
```

> 原 `bug_backend/wrangler.toml`（Workers 专用配置）已随那个 Workers 部署一并删除 —— 见下方「变更记录」。

## 前端接入

`index.html` 里：

```js
var BUG_ENDPOINT='https://sandbox-bug-api.pages.dev/submit';
```

之后在设置里点「停止记录」→ 弹框写说明 → 「提交」。

## 查看提交

```
https://sandbox-bug-api.pages.dev/?k=<ADMIN_TOKEN>
```

- 列表：编号 / 时间 / 说明 / 大小
- 点编号 → 折叠看原文；点「原始 JSON」→ 拿完整记录
- 口令存在 `bug_backend/.admin_token.txt`；忘记可 `cf pages secret put ADMIN_TOKEN` 重设

## 本地自测

```bash
"C:/Users/28024/.workbuddy/binaries/node/versions/22.22.2-5/node.exe" bug_backend/_test_worker.mjs
```

## 说明与限制

- **`/submit` 对任意 Origin 开放**：客户端可能跑在 `file://`（Origin: null），不能靠 Origin 鉴权。
  防护手段是「体积上限 + 字段校验（必须含 rec）」。要更严可加 Turnstile 或限流。
- **读取接口靠 `ADMIN_TOKEN`**：未设 token 时 `tokenOk()` 一律 false（避免裸奔）。
- **正文无损**：只截 metadata 摘要；value 原样存请求体。
- **`shots` 不需要改后端**（2026-10-08 核查）：`worker.js` 只校验 `parsed.rec` 存在，
  其余请求体**原样写进 KV** ⇒ 前端把截图数组 `shots:[{w,h,d}]`（`d` = JPEG dataURL）
  内联进同一个 JSON 即可，后端零改动。代价是计入 `MAX_BYTES=20 MB` 单条上限，
  故前端限 4 张 + 长边 1400 + JPEG q0.82，并在提交前做 19 MB 预检。
- 想加大单条上限，改 `worker.js` 的 `MAX_BYTES`（别超 KV 的 25 MiB）。

## 变更记录

| 日期 | 变更 |
|---|---|
| 2026-10-03 | 初版按 Workers + R2 + D1 设计；实测本账号 **R2 未开通**、且 **`*.workers.dev` 被 DNS 污染**（浏览器不可达）⇒ 改为 **Pages Functions + KV 单存储**，逻辑收敛到一份 `worker.js` |
| 2026-10-03 | 删除 Workers 部署 `sandbox-bug-report` 及 `bug_backend/wrangler.toml`（仅保留 Pages 一条链路，避免"填哪个地址"的歧义） |
| 2026-10-08 | 核对「能否收截图」：**无需改动 worker.js** —— 只校验 `rec`，其余原样入 KV。前端提交体新增可选 `shots`（JPEG dataURL 数组），占同一条 20 MB 配额 |
