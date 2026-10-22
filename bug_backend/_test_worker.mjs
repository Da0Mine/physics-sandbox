/**
 * worker.js 的本地逻辑自测 —— 用内存 mock 顶替 KV，不需要 Cloudflare 账号。
 * 运行： node bug_backend/_test_worker.mjs   （或 ./bug_backend/_run_test.sh）
 */
import worker from './worker.js';

// ---- 内存版 KV ----
const store = new Map(); // key -> { body, metadata }

const KV = {
  async put(key, body, opts) {
    store.set(key, { body, metadata: (opts && opts.metadata) || {} });
  },
  /* ★R137D：必须支持 `type==='json'` —— 真实 KV 有这条，而**限速计数器**正是靠它读回
     `{n, resetAt}` 对象。旧 mock 忽略第二参数返回裸字符串 ⇒ 计数器永远被判成「不是对象」
     ⇒ 窗口每次重置 ⇒ **限速永不触发**（尺子把产品 bug 藏起来了）。 */
  async get(key, type) {
    const v = store.get(key);
    if (!v) return null;
    if (type === 'json') { try { return JSON.parse(v.body); } catch (e) { return null; } }
    return v.body;
  },
  /* ★R137D：真实 KV 有 delete —— 缺了它删除路由整条不可测（mock 一报
     `env.KV.delete is not a function`，测出来的是 mock 的洞，不是产品的行为）。 */
  async delete(key) { store.delete(key); },
  async list(opts) {
    const prefix = (opts && opts.prefix) || '';
    const keys = [...store.keys()]
      .filter((k) => k.startsWith(prefix))
      .sort() // KV list 是字典序
      .map((name) => ({ name, metadata: store.get(name).metadata }));
    return { keys, list_complete: true };
  },
};

const env = { KV, ADMIN_TOKEN: 'secret123' };
const OK = [], F = [];
function chk(name, cond, info) {
  console.log((cond ? '  OK   ' : '  FAIL ') + name + (info ? '  ' + info : ''));
  (cond ? OK : F).push(name);
}

const B = 'https://bug.example.com';
/* ★R137D：默认给每次调用一个**不同**的 IP —— 否则 C1/C11 等用例会共用 `unknown` 这个
   限速桶，跑到第 21 次就会被 429 拦住（那是限速在正常工作，但会把无关用例带红）。
   限速用例自己显式传 `CF-Connecting-IP`。 */
let ipSeq = 0;
const post = (path, body, headers) =>
  worker.fetch(new Request(B + path, {
    method: 'POST',
    headers: Object.assign({
      'Content-Type': 'application/json',
      'CF-Connecting-IP': '10.0.0.' + (++ipSeq),
    }, headers || {}),
    body,
  }), env);
const get = (path, headers) =>
  worker.fetch(new Request(B + path, { headers: headers || {} }), env);
const del = (path, headers) =>
  worker.fetch(new Request(B + path, { method: 'DELETE', headers: headers || {} }), env);

/* 只数 `bug:` 对象（限速计数器是 `rl:` 前缀，不算数据）。 */
const dataKeys = () => [...store.keys()].filter((k) => k.startsWith('bug:'));

// C1 正常提交
const rec = { v: 1, kind: 'sandbox-rec', frames: [{ t: 0, bs: [{ i: 0, k: 'W', x: 1, y: 2 }] }], events: [] };
let res = await post('/submit', JSON.stringify({ desc: '方块的摩擦不对劲', rec }));
let j = await res.json();
const goodId = j.id;
chk('C1 POST /submit ⇒ ok + id（格式 `时间戳_uuid`）',
  res.status === 200 && j.ok === true && /^\d{13}_[0-9a-f-]{36}$/.test(goodId || ''), JSON.stringify(j));

// C2 KV 里落了对象，且 key 带前缀（★R137D：只数数据对象，限速计数器 rl:* 不算）
chk('C2 KV 里落了对象（key = bug:<id>）', dataKeys().length === 1 && store.has('bug:' + goodId),
  'data=' + dataKeys().length + ' key=' + [...dataKeys()][0]);

// C3 metadata 承载列表所需字段
const meta = store.get('bug:' + goodId).metadata;
chk('C3 metadata 含 摘要/时间/字节数',
  meta && meta.d === '方块的摩擦不对劲' && typeof meta.t === 'number' && meta.b > 0,
  JSON.stringify(meta));

// C4 CORS 预检
res = await worker.fetch(new Request(B + '/submit', { method: 'OPTIONS' }), env);
chk('C4 OPTIONS 预检 ⇒ 204 + CORS 头',
  res.status === 204 && res.headers.get('Access-Control-Allow-Origin') === '*',
  'status=' + res.status + ' allow=' + res.headers.get('Access-Control-Allow-Origin'));

// C5 非法 JSON
res = await post('/submit', '{not json');
chk('C5 非 JSON body ⇒ 400', res.status === 400, 'status=' + res.status);

// C6 无 token 读列表
res = await get('/');
chk('C6 无 token 读列表 ⇒ 401', res.status === 401, 'status=' + res.status);

// C7 带 token 读列表
res = await get('/?k=secret123');
let html = await res.text();
chk('C7 带 token ⇒ 200 列表页含说明', res.status === 200 && html.includes('方块的摩擦不对劲'),
  'status=' + res.status);

// C8 带 token 读原文（完整提交体：desc + rec 都在）
res = await get('/item/' + goodId + '?k=secret123');
let txt = await res.text();
let back = null;
try { back = JSON.parse(txt); } catch (e) {}
chk('C8 GET /item/:id ⇒ 完整提交体可读回（desc + rec 都在）',
  res.status === 200 && back && back.desc === '方块的摩擦不对劲'
  && back.rec && back.rec.kind === 'sandbox-rec' && back.rec.frames.length === 1,
  'status=' + res.status + ' keys=' + (back ? Object.keys(back).join(',') : 'null'));

// C9 不存在的 id
res = await get('/item/0000000000000_00000000-0000-0000-0000-000000000000?k=secret123');
chk('C9 不存在的 id ⇒ 404', res.status === 404, 'status=' + res.status);

// C10 超限体积（伪造 Content-Length）
res = await worker.fetch(new Request(B + '/submit', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', 'Content-Length': String(21 * 1024 * 1024) },
  body: '{}',
}), env);
chk('C10 超过 MAX_BYTES ⇒ 413', res.status === 413, 'status=' + res.status);

// C11 说明超长：metadata 摘要截断到 700，正文**原样保留**（无损）
const longDesc = 'x'.repeat(9000);
res = await post('/submit', JSON.stringify({ desc: longDesc, rec }));
j = await res.json();
const lastKey = 'bug:' + j.id;
const lastMeta = store.get(lastKey).metadata;
const lastBody = JSON.parse(store.get(lastKey).body);
chk('C11 metadata 摘要截断 700 / 正文无损保留',
  lastMeta.d.length === 700 && lastBody.desc.length === 9000,
  'meta=' + lastMeta.d.length + ' body=' + lastBody.desc.length);

// C11b 缺 rec 的载荷被拒
res = await post('/submit', JSON.stringify({ desc: '只有说明没有录制' }));
chk('C11b 缺 rec ⇒ 400', res.status === 400, 'status=' + res.status);

// C12 列表按时间倒序（最新的在最前）
res = await get('/?k=secret123');
html = await res.text();
const newestId = j.id;
chk('C12 列表最新在前', html.indexOf(newestId.slice(0, 14)) >= 0
  && html.indexOf(newestId.slice(0, 14)) < html.indexOf(goodId.slice(0, 14)),
  'newest=' + newestId.slice(0, 14) + ' older=' + goodId.slice(0, 14));

// C13 未知路由
res = await get('/nope?k=secret123');
chk('C13 未知路由 ⇒ 404', res.status === 404, 'status=' + res.status);

/* ===========================================================================
 * R1~R6 ★R137D 限速（用户 2026-10-08：「一小时内只允许提交20次最多」）
 * ========================================================================= */
const RL_IP = '203.0.113.7';
const rlBody = JSON.stringify({ desc: '限速用例', rec });
const OTHER_IP = '203.0.113.8';

// R1 同 IP 前 20 次放行、第 21 次 429
let ok20 = 0, hit429 = null, lastQuota = null;
for (let i = 0; i < 21; i++) {
  const r = await post('/submit', rlBody, { 'CF-Connecting-IP': RL_IP });
  if (r.status === 200) { ok20++; lastQuota = (await r.json()).quota; }
  else if (!hit429) hit429 = { st: r.status, ra: r.headers.get('Retry-After'), j: await r.json() };
}
chk('R1 同 IP 第 21 次 ⇒ 429 + Retry-After + rate_limited',
  ok20 === 20 && hit429 && hit429.st === 429 && Number(hit429.ra) > 0
  && hit429.j && hit429.j.err === 'rate_limited' && hit429.j.limit === 20,
  'ok=' + ok20 + ' st=' + (hit429 && hit429.st) + ' ra=' + (hit429 && hit429.ra)
  + ' body=' + JSON.stringify(hit429 && hit429.j));

// R2 第 20 次时的 quota 回执（remaining 应已到 0，resetAt 在 1 小时内）
chk('R2 第 20 次成功时 quota.remaining === 0 且 resetAt 落在未来 1 小时内',
  lastQuota && lastQuota.limit === 20 && lastQuota.remaining === 0
  && lastQuota.resetAt > Date.now() && lastQuota.resetAt <= Date.now() + 3600 * 1000 + 5000,
  JSON.stringify(lastQuota));

// R3 另一个 IP 不受影响（「单个用户」而非全局限流）
const rOther = await post('/submit', rlBody, { 'CF-Connecting-IP': OTHER_IP });
chk('R3 换一个 IP ⇒ 仍然放行（按 IP 隔离）', rOther.status === 200,
  'status=' + rOther.status);

// R4 被限期间**不写数据**（否则限速形同虚设）
const dataBefore = dataKeys().length;
await post('/submit', rlBody, { 'CF-Connecting-IP': RL_IP });
chk('R4 被限期间不落库', dataKeys().length === dataBefore,
  'data ' + dataBefore + ' → ' + dataKeys().length);

// R5 畸形请求（缺 rec）不吃配额 —— 客户端 bug 不该把用户自己锁死
const probeIp = '203.0.113.9';
const dataBeforeBad = dataKeys().length;
await post('/submit', JSON.stringify({ desc: '没有 rec' }), { 'CF-Connecting-IP': probeIp });
/* ★这里断言「计数器**根本不存在**」而不是「n === 0」：畸形请求在 `rateTake` 之前就被
   400 拒掉，所以压根不会建桶。写成 `n===0` 会先因 key 不存在而崩（正是本次踩到的）。
   顺带证明计数点确实在校验之后 —— 这是设计选择，不是巧合。 */
chk('R5 畸形请求（缺 rec）不消耗配额（连桶都不建、也不落库）',
  store.has('rl:' + probeIp) === false && dataKeys().length === dataBeforeBad,
  'rl 桶存在=' + store.has('rl:' + probeIp)
  + ' data ' + dataBeforeBad + ' → ' + dataKeys().length);

// R6 窗口过期后恢复（把时钟推 1 小时零 1 秒）
const realNow = Date.now;
Date.now = () => realNow() + 3601 * 1000;
const rAfter = await post('/submit', rlBody, { 'CF-Connecting-IP': RL_IP });
const jAfter = await rAfter.json();
Date.now = realNow;
chk('R6 窗口过期（+1h1s）⇒ 恢复放行且剩余额度回到 19',
  rAfter.status === 200 && jAfter.quota && jAfter.quota.remaining === 19,
  'status=' + rAfter.status + ' quota=' + JSON.stringify(jAfter.quota));

/* ===========================================================================
 * D1~D6 ★R137D 删除路由（用户 2026-10-08：「把那些只有无效信息的bug记录直接清除从列表里面」）
 * ========================================================================= */
const dRec = { v: 1, kind: 'sandbox-rec', frames: [{ t: 0, bs: [] }], events: [] };
res = await post('/submit', JSON.stringify({ desc: '待删除的一条', rec: dRec }));
j = await res.json();
const delId = j.id;
const nBefore = dataKeys().length;

// D1 无 token ⇒ 401，且**没删掉**（否则等于裸奔）
res = await del('/item/' + delId);
chk('D1 无 token 删 ⇒ 401 且记录仍在',
  res.status === 401 && store.has('bug:' + delId) === true,
  'status=' + res.status + ' still=' + store.has('bug:' + delId));

// D2 带 token 删存在的 id
res = await del('/item/' + delId + '?k=secret123');
let d2 = await res.json();
chk('D2 带 token 删存在的 id ⇒ ok/existed=true，KV 中消失且总数 -1',
  res.status === 200 && d2.ok === true && d2.id === delId && d2.existed === true
  && store.has('bug:' + delId) === false && dataKeys().length === nBefore - 1,
  'status=' + res.status + ' body=' + JSON.stringify(d2) + ' data=' + dataKeys().length);

// D3 幂等：再删同一条不报 404（脚本可以无脑重跑）
res = await del('/item/' + delId + '?k=secret123');
let d3 = await res.json();
chk('D3 重复删同一条 ⇒ ok/existed=false（幂等）',
  res.status === 200 && d3.ok === true && d3.existed === false, JSON.stringify(d3));

// D4 删本来就不存在的 id
res = await del('/item/0000000000000_00000000-0000-0000-0000-000000000000?k=secret123');
let d4 = await res.json();
chk('D4 删不存在的 id ⇒ ok/existed=false',
  res.status === 200 && d4.ok === true && d4.existed === false, JSON.stringify(d4));

// D5 畸形 id（含 `/\`）⇒ 400 —— 挡住 `/item/a/b` 这类越界路径
res = await del('/item/a/b?k=secret123');
chk('D5 畸形 id（含斜杠）⇒ 400', res.status === 400, 'status=' + res.status);

// D6 删除只命中目标，不误伤别的记录
chk('D6 删除不影响其它记录（C1 那条仍在）', store.has('bug:' + goodId) === true, 'keep=' + goodId);

// ============ E. R139 时间口径（回收站显示 + 提交时写入）============
/* ★★R139（用户 2026-10-09：「那个 bug 列表里面的 utc 时间是正确时间吗，是北京时间吗」）：
   原 `fmtTime` 返回 `... UTC`（比北京时间早 8 小时），与产品内 `bugFixTime()`（北京时间）不一致。
   这两条钉住「回收站显示 = 北京时间」与「提交时写入 tbj = 北京时间」，防止再退回去。 */
const tKnown = 1791470490935;   // = 2026-10-08 14:41:30 UTC = **22:41:30 北京**（= R138 那条聊天登记的编号）
store.set('bug:' + tKnown + '_00000000-0000-0000-0000-000000000001', {
  body: '{}',
  metadata: { d: '时间口径测试', t: tKnown, b: 2 },
});
res = await get('/admin?k=secret123');
const htmlE = await res.text();
chk('E1 回收站时间列 = 北京时间（1791470490935 ⇒ 2026-10-08 22:41:30），且行内不再带 UTC 字样',
  htmlE.includes('2026-10-08 22:41:30') && !/\d\s*UTC/.test(htmlE),
  'hasBJ=' + htmlE.includes('2026-10-08 22:41:30') + ' hasUTC=' + /\d\s*UTC/.test(htmlE));

res = await post('/submit', JSON.stringify({ desc: 'tbj 测试', rec: { ok: 1 } }),
  { 'CF-Connecting-IP': '10.9.9.9' });
let e2 = await res.json();
const meta2 = store.get('bug:' + e2.id).metadata;
const idMs = Number(String(e2.id).slice(0, 13));
const wantBJ = new Date(idMs + 8 * 3600 * 1000).toISOString().replace('T', ' ').slice(0, 19);
chk('E2 新提交写入的 metadata.tbj = 北京时间（= t + 8h 格式化；t 与 id 前 13 位同源）',
  typeof meta2.tbj === 'string' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(meta2.tbj)
  && meta2.t === idMs && meta2.tbj === wantBJ,
  'tbj=' + meta2.tbj + ' want=' + wantBJ + ' t=' + meta2.t + ' idMs=' + idMs);

console.log('-'.repeat(60));
console.log('TOTAL pass=%d fail=%d', OK.length, F.length);
console.log('_WORKER_ALL_OK: %s', F.length === 0);
process.exit(F.length === 0 ? 0 : 1);
