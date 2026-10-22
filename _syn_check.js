// _syn_check.js —— 内嵌 JS 逐段语法体检（<script> 块逐个 new Function）。
// 用法： node _syn_check.js index.html
// 输出： blocks=<块数> fail=<失败块数>；失败时打印块号与错误，exit 1。
const fs = require('fs');
const html = fs.readFileSync(process.argv[2] || 'index.html', 'utf8');
const re = /<script[^>]*>([\s\S]*?)<\/script>/gi;
let m, i = 0, fail = 0, blocks = 0;
while ((m = re.exec(html))) {
  const code = m[1];
  if (!code.trim()) continue;
  blocks++;
  i++;
  try { new Function(code); } catch (e) {
    fail++;
    console.log('块#' + i + ' 语法错误: ' + e.message);
  }
}
console.log('blocks=' + blocks + ' fail=' + fail);
process.exit(fail ? 1 : 0);
