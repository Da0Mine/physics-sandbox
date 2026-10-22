/**
 * Bug 回收 Worker —— 接收物理沙盒（index.html）提交的录制 JSON + 文字说明。
 *
 * 存储：**Cloudflare KV 单存储**（免费版，无需开通 R2）
 *   · key      = `bug:<13位时间戳>_<uuid>`（字典序 = 时间序）
 *   · value    = 完整提交体 JSON（`{desc, rec}`，≤ 20 MB；KV 单值上限 25 MiB）
 *   · metadata = `{d, t, tbj, b, ua}`（说明摘要 / 毫秒时间戳 / **北京时间串** / 字节数）
 *                ⇒ 列列表不必读 value
 *     ★★R139（2026-10-09）：新增 `tbj` —— 用户问「回收站的 utc 时间是正确时间吗，是北京时间吗」，
 *       查证结果：**原实现显示的是 UTC**（`toISOString()+' UTC'`，比北京时间早 8 小时），
 *       而产品内 `bugFixTime()` 是北京时间 ⇒ 同一个 id 两处相差 8 小时。现已统一为北京时间：
 *       ① 提交时把 `tbj` 一起写进 metadata；② 列表优先显示 `tbj`，老记录回落 `fmtTime(t)`。
 *       `t`（毫秒 epoch）**保留**：它是排序真源，id 前 13 位就是它 —— 只改**显示**，不改存储。
 *
 * 路由：
 *   POST /submit              接收 {desc, rec}（可带 shots）→ 写 KV → 返回 {ok, id, quota}
 *                             ★按 IP 限速：1 小时最多 20 次，超出 429 + Retry-After
 *   GET  /?k=<TOKEN>          管理页（列表，点编号看原文）
 *   GET  /item/<id>?k=<TOKEN> 返回该条完整提交体 JSON
 *   DEL  /item/<id>?k=<TOKEN> 删除一条（★R137D 新增；返回 {ok,id,existed}）
 *                             `existed=false` = 该 id 本来就没有（幂等，重删不报错）
 *
 * 安全：
 *   · `/submit` 对任意来源开放（客户端可能跑在 `file://`，Origin 为 null）
 *     ⇒ 只能靠「体积上限 + 按 IP 限速 + 文字截断」防滥用，不能靠 Origin 鉴权。
 *   · 读取接口用 ADMIN_TOKEN（`wrangler secret put ADMIN_TOKEN`）保护，
 *     否则任何拿到 workers.dev 地址的人都能读走别人的数据。
 *
 * ★为什么不用 R2 + D1：本账号的 R2 还需要在后台手动开通；而 KV 的 metadata
 *   已能承载「列表页所需全部字段」，再加 D1 只是多一处要同步的状态
 *   （写两处就得处理「一个成功一个失败」）。若日后要按字段检索，再引入 D1 做索引不迟。
 */

const MAX_BYTES = 20 * 1024 * 1024; // 20 MB/条（KV 单值上限 25 MiB）
const DESC_META = 700;              // 说明摘要截断（存进 metadata，KV 上限 1024 B）
                                    // ★正文不截断：value 原样存请求体（无损），
                                    //   列表页只用 metadata 摘要 ⇒ 不必为了省字节破坏原文。
const PREFIX = 'bug:';

/* ---------------------------------------------------------------------------
 * ★★R137D（用户 2026-10-08：「限制一下单个用户的提交速率，一小时内只允许提交20次最多」）
 *
 * 口径：**按客户端 IP 的固定窗口**（不是滑动窗口 —— KV 做滑动窗口要存时间戳数组，
 *   每次读改写会把值撑大且并发下会丢更新；固定窗口只需一个 {n, resetAt}）。
 *
 * ★计数点放在「JSON 解析 + `rec` 校验通过之后、写 KV 之前」，三点理由：
 *   ① 只惩罚**真的会消耗 KV 写**的请求（KV 写才是稀缺资源：免费额度 1000 次/天）；
 *   ② 客户端偶发 bug 导致的畸形请求**不**吃掉用户自己的配额（否则他会把自己锁死）；
 *   ③ 畸形请求本来就在 400 处被廉价拒掉，不需要再叠一层限速。
 *
 * ★已知边界：KV 是**最终一致**的 —— 不同边缘节点可能各自读到稍旧的计数，
 *   所以这是「防手滑连点/防脚本刷」的软闸，不是安全边界。真要硬限得用 Durable Objects。
 * ★取不到 IP 时（理论上 Pages 一定会给 `CF-Connecting-IP`）退回 `XFF` 首段，
 *   再取不到就归到 `unknown` 这一个桶里 —— 宁可误伤也不能无限放行。
 * ------------------------------------------------------------------------- */
const RATE_MAX = 20;                 // 每窗口最多提交次数
const RATE_WIN_MS = 60 * 60 * 1000;  // 窗口长度：1 小时
const RATE_WIN_S = 3600;             // 同上（KV expirationTtl 用秒）
const RL_PREFIX = 'rl:';

function clientIp(request) {
  const h = request.headers;
  const cf = h.get('CF-Connecting-IP');
  if (cf) return cf;
  const xff = h.get('X-Forwarded-For');
  if (xff) return String(xff).split(',')[0].trim() || 'unknown';
  return h.get('X-Real-IP') || 'unknown';
}

/* 读计数 → 判是否放行 → **放行时自增并写回**。返回 {ok, n, remaining, resetAt, retryAfter}。 */
async function rateTake(env, ip, now) {
  const key = RL_PREFIX + ip;
  let st = null;
  try { st = await env.KV.get(key, 'json'); } catch (e) { st = null; }
  if (!st || typeof st !== 'object' || typeof st.resetAt !== 'number' || typeof st.n !== 'number'
      || now >= st.resetAt) {
    st = { n: 0, resetAt: now + RATE_WIN_MS };
  }
  if (st.n >= RATE_MAX) {
    return { ok: false, n: st.n, remaining: 0, resetAt: st.resetAt,
             retryAfter: Math.max(1, Math.ceil((st.resetAt - now) / 1000)) };
  }
  st.n += 1;
  try {
    await env.KV.put(key, JSON.stringify(st), { expirationTtl: RATE_WIN_S });
  } catch (e) {
    /* ★计数写失败不能连带把用户的提交也搞挂 —— 放行，只少记一次。
       （宁可漏记也不误拦；写失败的时候 KV 本身也快挂了，拦住也没意义。） */
  }
  return { ok: true, n: st.n, remaining: Math.max(0, RATE_MAX - st.n), resetAt: st.resetAt };
}

function cors() {
  return {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Access-Control-Max-Age': '86400',
  };
}

function json(obj, status, extra) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: Object.assign({ 'Content-Type': 'application/json; charset=utf-8' }, cors(), extra || {}),
  });
}

function esc(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function fmtSize(n) {
  n = Number(n) || 0;
  if (n < 1024) return n + ' B';
  if (n < 1024 * 1024) return (n / 1024).toFixed(1) + ' KB';
  return (n / 1024 / 1024).toFixed(2) + ' MB';
}

/* ★★R139（用户 2026-10-09：「那个 bug 列表里面的 utc 时间是正确时间吗，是北京时间吗，
   怎么感觉怪怪的……我感觉这个时间有问题绝对」）—— **用户是对的，这里确实不对**：
   原实现 `new Date(ms).toISOString().replace('T',' ').slice(0,19) + ' UTC'` 显示的是 **UTC**
   （比北京时间早 8 小时），而**产品内**的 `bugFixTime()` 用的是「先 +8h 再读 UTC 字段」
   = **北京时间** ⇒ 两处口径不一致，同一个 id 在回收站和产品列表里相差 8 小时。
   改成与产品**同一算法**（`ms + 8h` 后读 `getUTC*`）：任何时区的机器算出来都是北京时间，
   不依赖服务器/浏览器的本地时区，也不需要引入时区库。 */
function fmtTime(ms) {
  try {
    const d = new Date(Number(ms) + 8 * 3600 * 1000);
    const p = (n) => (n < 10 ? '0' : '') + n;
    return d.getUTCFullYear() + '-' + p(d.getUTCMonth() + 1) + '-' + p(d.getUTCDate())
      + ' ' + p(d.getUTCHours()) + ':' + p(d.getUTCMinutes()) + ':' + p(d.getUTCSeconds());
  } catch (e) { return String(ms); }
}

/** id = `<13位时间戳>_<uuid>`；KV list 字典序 ⇒ 天然按时间排 */
function newId() {
  return String(Date.now()).padStart(13, '0') + '_' + crypto.randomUUID();
}

const PAGE_CSS = `
 body{margin:0;padding:24px;background:#F4F1EA;color:#26221C;
   font:14px/1.6 Georgia,'Times New Roman',serif}
 h1{font-size:18px;margin:0 0 4px;color:#C9A86A;letter-spacing:1px}
 p.sub{margin:0 0 18px;color:rgba(38,34,28,.55);font-size:13px}
 table{border-collapse:collapse;width:100%;background:rgba(255,255,255,.7);
   border-radius:12px;overflow:hidden;box-shadow:0 6px 24px rgba(38,34,28,.10)}
 th,td{text-align:left;padding:9px 12px;border-bottom:1px solid rgba(38,34,28,.10);vertical-align:top}
 th{font-size:12px;color:rgba(38,34,28,.6);letter-spacing:.6px;font-weight:600}
 td.id{font-family:ui-monospace,Consolas,monospace;font-size:12px;white-space:nowrap}
 td.t,td.s{white-space:nowrap;font-size:12.5px;color:rgba(38,34,28,.7)}
 td.d{max-width:520px;white-space:pre-wrap;word-break:break-word}
 tr:last-child td{border-bottom:none}
 a{color:#B23A2E}
 pre{background:rgba(38,34,28,.06);border-radius:10px;padding:12px;overflow:auto;
   max-height:74vh;font:12px/1.5 ui-monospace,Consolas,monospace;white-space:pre-wrap;word-break:break-all}
 .empty{padding:40px;text-align:center;color:rgba(38,34,28,.5)}`;

function adminPage(items) {
  const rows = items.map(function (it) {
    const m = it.metadata || {};
    const short = it.name.slice(PREFIX.length);
    return '<tr>'
      + '<td class="id"><a href="?k=' + encodeURIComponent(it.token) + '&id='
      + encodeURIComponent(short) + '">' + esc(short.slice(0, 14)) + '</a></td>'
      /* ★R139：优先用提交时就写好的 `tbj`（北京时间可读串）；老记录没有它 ⇒ 回落到 `fmtTime(t)`。 */
      + '<td class="t">' + esc(m.tbj || fmtTime(m.t)) + '</td>'
      + '<td class="d">' + esc(String(m.d || '').slice(0, 300)) + '</td>'
      + '<td class="s">' + esc(fmtSize(m.b)) + '</td>'
      + '<td><a href="/item/' + encodeURIComponent(short) + '?k='
      + encodeURIComponent(it.token) + '">原始 JSON</a></td>'
      + '</tr>';
  }).join('');

  return `<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bug 回收站</title><style>${PAGE_CSS}</style></head><body>
<h1>Bug 回收站</h1>
<p class="sub">共 ${items.length} 条（最多显示最近 1000 条）</p>
${items.length
  ? '<table><thead><tr><th>编号</th><th>提交时间（北京）</th><th>说明</th><th>大小</th><th>文件</th></tr></thead><tbody>'
    + rows + '</tbody></table>'
  : '<div class="empty">还没有提交。</div>'}
</body></html>`;
}

function itemPage(id, text) {
  const body = text && text.length > 400000
    ? esc(text.slice(0, 400000)) + '\n\n…（内容过长，已截断预览；点上方「原始 JSON 接口」取全文）'
    : esc(text || '');
  return `<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(id)}</title><style>${PAGE_CSS}</style></head><body>
<h1>${esc(id)}</h1>
<p><a href="/">← 返回列表</a></p>
<pre>${body}</pre>
</body></html>`;
}

function tokenOk(url, env) {
  const want = env.ADMIN_TOKEN;
  if (!want) return false; // 没设置 token 一律拒（避免裸奔）
  const got = url.searchParams.get('k');
  return !!got && got === want;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: cors() });
    }

    // ---------- 提交 ----------
    if (url.pathname === '/submit') {
      if (request.method !== 'POST') return json({ ok: false, err: 'method not allowed' }, 405);

      const len = Number(request.headers.get('Content-Length') || 0);
      if (len && len > MAX_BYTES) return json({ ok: false, err: 'too large' }, 413);

      let body;
      try { body = await request.text(); }
      catch (e) { return json({ ok: false, err: 'read failed' }, 400); }

      if (!body || body.length > MAX_BYTES) return json({ ok: false, err: 'too large' }, 413);

      let parsed = null;
      try { parsed = JSON.parse(body); } catch (e) { return json({ ok: false, err: 'bad json' }, 400); }
      if (!parsed || typeof parsed !== 'object') return json({ ok: false, err: 'bad payload' }, 400);
      // ★必须带录制体 —— 否则这份提交对排查无用，直接拒（比事后筛掉更早暴露问题）
      if (!parsed.rec || typeof parsed.rec !== 'object') {
        return json({ ok: false, err: 'missing rec' }, 400);
      }

      const desc = String(parsed.desc == null ? '' : parsed.desc);
      const id = newId();
      /* ★R139：**提交时**就把北京时间写进 metadata（`tbj`）——
         用户要求「以后的网页提交也要提交为正确的时间格式」。
         `t`（毫秒 epoch）**保留**：它是排序/换算的真源，且 id 前 13 位就是它，不能动。 */
      const nowMs = Date.now();

      /* ★R137D：限速闸门（详见文件头的 RATE_* 说明）。放在校验之后、写 KV 之前。 */
      const quota = await rateTake(env, clientIp(request), Date.now());
      if (!quota.ok) {
        return json({
          ok: false, err: 'rate_limited', limit: RATE_MAX, retryAfter: quota.retryAfter,
        }, 429, { 'Retry-After': String(quota.retryAfter) });
      }

      try {
        await env.KV.put(PREFIX + id, body, {
          metadata: {
            d: desc.slice(0, DESC_META),
            t: nowMs,
            tbj: fmtTime(nowMs),
            b: body.length,
            ua: String(request.headers.get('User-Agent') || '').slice(0, 160),
          },
        });
      } catch (e) {
        return json({ ok: false, err: 'storage failed: ' + (e && e.message ? e.message : e) }, 500);
      }

      return json({ ok: true, id: id,
                    quota: { limit: RATE_MAX, remaining: quota.remaining, resetAt: quota.resetAt } });
    }

    // ---------- 读取（需 token）----------
    if (url.pathname === '/' || url.pathname === '/admin') {
      if (!tokenOk(url, env)) return json({ ok: false, err: 'unauthorized' }, 401);

      const one = url.searchParams.get('id');
      if (one) {
        const text = await env.KV.get(PREFIX + one);
        if (text == null) return new Response('not found', { status: 404 });
        return new Response(itemPage(one, text), {
          headers: { 'Content-Type': 'text/html; charset=utf-8' },
        });
      }

      const list = await env.KV.list({ prefix: PREFIX, limit: 1000 });
      const token = url.searchParams.get('k') || '';
      const items = ((list && list.keys) || []).slice().reverse() // 字典序=时间升序 ⇒ 反转为最新在前
        .map(function (k) { return { name: k.name, metadata: k.metadata, token: token }; });

      return new Response(adminPage(items), {
        headers: { 'Content-Type': 'text/html; charset=utf-8' },
      });
    }

    // ---------- 删除一条（需 token）----------
    /* ★R137D（用户 2026-10-08：「把那些只有无效信息的bug记录直接清除从列表里面」）：
       清理「无有效信息」的提交。**必须带 ADMIN_TOKEN** —— 否则任何人都能删别人的记录。
       先 get 再 delete 只为了回报 `existed`（KV.delete 不返回是否命中）；
       ★幂等：删不存在的 id 也返回 ok，方便重跑脚本而不用先查状态。
       ★注意：删除**不可逆**，调用方（脚本）必须先自行导出备份。 */
    if (url.pathname.startsWith('/item/') && request.method === 'DELETE') {
      if (!tokenOk(url, env)) return json({ ok: false, err: 'unauthorized' }, 401);
      const id = decodeURIComponent(url.pathname.slice('/item/'.length));
      if (!id || id.indexOf('/') >= 0) return json({ ok: false, err: 'bad id' }, 400);
      let existed = false;
      try {
        const cur = await env.KV.get(PREFIX + id);
        existed = cur != null;
        await env.KV.delete(PREFIX + id);
      } catch (e) {
        return json({ ok: false, err: 'delete failed: ' + (e && e.message ? e.message : e) }, 500);
      }
      return json({ ok: true, id: id, existed: existed });
    }

    if (url.pathname.startsWith('/item/')) {
      if (!tokenOk(url, env)) return json({ ok: false, err: 'unauthorized' }, 401);
      const id = decodeURIComponent(url.pathname.slice('/item/'.length));
      const text = await env.KV.get(PREFIX + id);
      if (text == null) return json({ ok: false, err: 'not found' }, 404);
      return new Response(text, {
        headers: Object.assign({
          'Content-Type': 'application/json; charset=utf-8',
          'Content-Disposition': 'inline; filename="' + id + '.json"',
        }, cors()),
      });
    }

    return json({ ok: false, err: 'not found' }, 404);
  },
};
