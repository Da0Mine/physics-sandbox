/**
 * Pages Function —— 全部路由都交给 bug_backend/worker.js 处理（同一份代码，两种承载）。
 *
 * 路由保持原样，不经前缀改写：
 *   POST /submit             提交
 *   GET  /?k=<TOKEN>         管理页
 *   GET  /item/<id>?k=<TOKEN> 原始 JSON
 *
 * ★为什么复用而不是重写：worker.js 已经过 14 条本地自测（_test_worker.mjs），
 *   两份实现会各自漂移；这里只做「把 Pages 的 context 适配成 Workers 的 (request, env)」。
 */
import worker from '../../worker.js';

export const onRequest = async (context) => worker.fetch(context.request, context.env);
