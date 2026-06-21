#!/usr/bin/env node
/**
 * yuque-cli.js  —  语雀私有化部署原子操作 CLI
 *
 * 适配目标: 任意私有化部署的语雀（标准语雀云版也可使用）
 * 首次使用请先配置 config.json 中的 host 地址。
 *
 * 依赖:
 *   - Node.js（内置模块，无需 npm install）
 *   - config.json（配置文件）
 *   - yuque-auth.json（登录态，由 yuque-auth-refresh.sh 自动生成）
 *
 * Auth / Config 搜索路径（优先级从高到低）：
 *   ~/claw-workspace/skills/zaonline-yuque/config.json
 *   ~/claw-workspace/skills/zaonline-yuque/yuque-auth.json
 *   {cwd}/config.json
 *   {cwd}/yuque-auth.json
 *
 * 用法:
 *   node yuque-cli.js <command> [args...]
 *
 * Commands:
 *   whoami                                        验证登录状态
 *   list-books [group_slug_or_id]                 列出知识库
 *   list-docs  <book_id>                          列出某知识库的所有文档
 *   read-doc   <group/book_slug> <doc_slug>       读取文档内容
 *   create-doc <book_id> <title> [content]        新建文档
 *   update-doc <book_id> <doc_id> [title] [content]  更新文档
 *   search     <query> [book_id]                  搜索文档
 */

'use strict';

const https   = require('https');
const fs      = require('fs');
const path    = require('path');
const os      = require('os');

// ── 配置 ──────────────────────────────────────────────────────────────────────

const SKILL_DIR = path.join(os.homedir(), 'claw-workspace', 'skills', 'zaonline-yuque');

const CONFIG_PATHS = [
  path.join(SKILL_DIR, 'config.json'),
  path.join(process.cwd(), 'config.json'),
];

function loadConfig() {
  for (const p of CONFIG_PATHS) {
    if (fs.existsSync(p)) {
      return JSON.parse(fs.readFileSync(p, 'utf8'));
    }
  }
  throw new Error(
    '❌ 未找到配置文件\n\n' +
    '请先创建 ~/claw-workspace/skills/zaonline-yuque/config.json，内容示例：\n' +
    '  { "host": "https://your-yuque.example.com" }\n'
  );
}

const config = loadConfig();
const BASE_HOST = config.host.replace(/^https?:\/\//, '').replace(/\/$/, '');

// ── Auth ──────────────────────────────────────────────────────────────────────

const AUTH_PATHS = [
  path.join(SKILL_DIR, 'yuque-auth.json'),
  path.join(process.cwd(), 'yuque-auth.json'),
];

function loadAuth() {
  for (const p of AUTH_PATHS) {
    if (fs.existsSync(p)) {
      const state = JSON.parse(fs.readFileSync(p, 'utf8'));
      const cookies = state.cookies || [];
      const cookieStr = cookies.map(c => `${c.name}=${c.value}`).join('; ');
      const ctoken = (cookies.find(c => c.name === 'yuque_ctoken') || {}).value || '';
      return { cookieStr, ctoken, authFile: p };
    }
  }
  throw new Error(
    '❌ 未找到登录态文件\n\n' +
    '请先完成浏览器登录授权（参考 SKILL.md）：\n' +
    '  bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-refresh.sh\n'
  );
}

// ── HTTP helpers ──────────────────────────────────────────────────────────────

function request(method, urlPath, body, auth) {
  return new Promise((resolve, reject) => {
    const bodyStr = body ? JSON.stringify(body) : null;
    const options = {
      hostname: BASE_HOST,
      path: urlPath,
      method,
      headers: {
        'Cookie': auth.cookieStr,
        'x-csrf-token': auth.ctoken,
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Referer': `https://${BASE_HOST}/dashboard`,
        ...(bodyStr ? {
          'Content-Type': 'application/json',
          'Content-Length': Buffer.byteLength(bodyStr)
        } : {})
      }
    };
    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', d => data += d);
      res.on('end', () => {
        if (res.statusCode === 401) {
          reject(new Error(
            '❌ Unauthorized (401) — 登录态无效或已过期\n\n' +
            '请重新完成浏览器登录授权：\n' +
            '  1. 在浏览器中打开 ' + BASE_HOST + ' 并登录\n' +
            '  2. 打开一次要操作的知识库页面\n' +
            '  3. 运行：bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-refresh.sh\n'
          ));
          return;
        }
        try {
          resolve({ status: res.statusCode, data: JSON.parse(data) });
        } catch {
          resolve({ status: res.statusCode, data });
        }
      });
    });
    req.on('error', reject);
    if (bodyStr) req.write(bodyStr);
    req.end();
  });
}

const apiGet  = (p, auth)    => request('GET',  p, null, auth);
const apiPost = (p, body, a) => request('POST', p, body, a);
const apiPut  = (p, body, a) => request('PUT',  p, body, a);

// ── Commands ──────────────────────────────────────────────────────────────────

async function whoami(auth) {
  const r = await apiGet('/api/mine/user_books?user_type=Group&offset=0&limit=1', auth);
  if (r.status === 200) {
    const sample = (r.data.data || [])[0] || {};
    console.log(JSON.stringify({
      status: 'ok',
      auth_file: auth.authFile,
      note: 'Auth is working ✅',
      sample_book: sample.name || '(none found)'
    }, null, 2));
  } else {
    console.log(JSON.stringify({ status: r.status, data: r.data }, null, 2));
  }
}

async function listBooks(auth, groupSlugOrId) {
  if (groupSlugOrId) {
    // 如果传入的是纯数字，当作 group_id 直接使用
    const groupId = isNaN(groupSlugOrId) ? null : parseInt(groupSlugOrId);
    if (!groupId) {
      throw new Error(
        `未找到团队 "${groupSlugOrId}" 的 group_id。\n` +
        '请直接传数字 group_id（在浏览器 Network 面板中从 /api/groups/<id>/ 请求获取）。'
      );
    }
    const r = await apiGet(`/api/groups/${groupId}/bookstacks`, auth);
    if (r.status !== 200) throw new Error(`API error ${r.status}: ${JSON.stringify(r.data)}`);
    const stacks = r.data.data || [];
    const result = [];
    for (const stack of stacks) {
      for (const book of (stack.books || [])) {
        result.push({
          id: book.id,
          name: book.name,
          slug: book.slug,
          stack: stack.name,
          items_count: book.items_count,
          updated_at: book.updated_at,
          url: `https://${BASE_HOST}/${groupSlugOrId}/${book.slug}`
        });
      }
    }
    console.log(JSON.stringify(result, null, 2));
  } else {
    const r = await apiGet('/api/mine/user_books?offset=0&limit=50&query=&user_type=Group', auth);
    if (r.status !== 200) throw new Error(`API error ${r.status}: ${JSON.stringify(r.data)}`);
    const books = (r.data.data || []).map(b => ({
      id: b.id,
      name: b.name,
      slug: b.slug,
      namespace: b.namespace,
      items_count: b.items_count,
      updated_at: b.updated_at,
      url: `https://${BASE_HOST}/${b.namespace}`
    }));
    console.log(JSON.stringify(books, null, 2));
  }
}

async function listDocs(auth, bookId) {
  if (!bookId) throw new Error('Usage: list-docs <book_id>');
  const r = await apiGet(`/api/docs?book_id=${bookId}`, auth);
  if (r.status !== 200) throw new Error(`API error ${r.status}: ${JSON.stringify(r.data)}`);
  const docs = (r.data.data || []).map(d => ({
    id: d.id,
    title: d.title,
    slug: d.slug,
    status: d.status === 1 ? 'published' : 'draft',
    updated_at: d.updated_at,
    word_count: d.word_count
  }));
  console.log(JSON.stringify(docs, null, 2));
}

async function readDoc(auth, bookNamespace, docSlug, bookId) {
  if (!bookNamespace || !docSlug) throw new Error('Usage: read-doc <group/book_slug> <doc_slug> [book_id]');

  // book_id 优先：命令行第三个参数 > bookNamespace 本身是数字ID > list-books 查找
  if (!bookId) {
    if (!isNaN(bookNamespace)) {
      // bookNamespace 本身就是数字 book_id
      bookId = parseInt(bookNamespace);
    } else {
      // 尝试从 group/book 格式中提取 book_slug 来匹配 list-books
      const parts = bookNamespace.split('/');
      const bookSlug = parts[parts.length - 1]; // 取最后一段
      const rBooks = await apiGet('/api/mine/user_books?offset=0&limit=100&query=&user_type=Group', auth);
      const books = rBooks.data.data || [];
      const matched = books.find(b => b.slug === bookSlug);
      if (matched) bookId = matched.id;
    }
  }

  const params = bookId ? `?book_id=${bookId}` : '';
  const r = await apiGet(`/api/docs/${docSlug}${params}`, auth);
  const doc = r.data.data || r.data;
  const content = doc && (doc.content || doc.body);
  if (content) {
    console.log(content);
    return;
  }

  console.error('❌ 无法获取文档内容，原始响应：');
  console.log(JSON.stringify(r.data, null, 2));
}

async function createDoc(auth, bookId, title, content) {
  if (!bookId || !title) throw new Error('Usage: create-doc <book_id> <title> [markdown_content]');
  const body = {
    book_id: parseInt(bookId),
    title,
    body: content || '',
    status: 1,
    format: 'markdown'
  };
  const r = await apiPost('/api/docs', body, auth);
  if (r.status !== 200 && r.status !== 201) {
    throw new Error(`API error ${r.status}: ${JSON.stringify(r.data)}`);
  }
  const doc = r.data.data || r.data;
  console.log(JSON.stringify({
    id: doc.id,
    title: doc.title,
    slug: doc.slug,
    book_id: doc.book_id,
    url: doc.book ? `https://${BASE_HOST}/${doc.book.namespace}/${doc.slug}` : undefined,
    created_at: doc.created_at
  }, null, 2));
}

async function updateDoc(auth, bookId, docId, title, content) {
  if (!bookId || !docId) throw new Error('Usage: update-doc <book_id> <doc_id> [new_title] [new_content]');
  const body = { book_id: parseInt(bookId) };
  if (title)              body.title = title;
  if (content !== undefined) { body.body = content; body.content = content; }
  const r = await apiPut(`/api/docs/${docId}`, body, auth);
  if (r.status !== 200) throw new Error(`API error ${r.status}: ${JSON.stringify(r.data)}`);
  const doc = r.data.data || r.data;
  console.log(JSON.stringify({
    id: doc.id,
    title: doc.title,
    slug: doc.slug,
    updated_at: doc.updated_at
  }, null, 2));
}

async function searchDocs(auth, query, bookId) {
  if (!query) throw new Error('Usage: search <query> [book_id]');
  // 私有化部署搜索端点（标准语雀用 /api/search，私有化用 /api/zsearch）
  let url = `/api/zsearch?q=${encodeURIComponent(query)}&type=doc&tab=public`;
  if (bookId) url += `&book_id=${bookId}`;
  const r = await apiGet(url, auth);
  if (r.status !== 200) throw new Error(`API error ${r.status}: ${JSON.stringify(r.data)}`);
  const hits = (r.data.data && r.data.data.hits) || r.data.hits || r.data.data || [];
  const results = (Array.isArray(hits) ? hits : []).slice(0, 20).map(d => ({
    id: d.id,
    title: d.title || d.highlight_title,
    slug: d.slug,
    book_name: d.book && d.book.name,
    url: d.target_url || (d.namespace ? `https://${BASE_HOST}/${d.namespace}` : undefined)
  }));
  console.log(JSON.stringify(results, null, 2));
}

// ── Main ──────────────────────────────────────────────────────────────────────

async function main() {
  const args = process.argv.slice(2);
  const cmd  = args[0];

  if (!cmd || cmd === '--help' || cmd === 'help') {
    console.log(`
yuque-cli.js — 语雀私有化部署原子操作 CLI (${BASE_HOST})

Usage: node yuque-cli.js <command> [args]

Commands:
  whoami                                          验证登录状态
  list-books [group_slug_or_id]                   列出知识库
  list-docs  <book_id>                            列出文档（数字 ID）
  read-doc   <group/book_slug> <doc_slug> [book_id] 读取文档内容（book_id 可选）
  create-doc <book_id> <title> [content]          新建文档
  update-doc <book_id> <doc_id> [title] [content] 更新文档
  search     <query> [book_id]                    搜索文档

Auth / Config 搜索路径 (first found is used):
  ~/claw-workspace/skills/zaonline-yuque/config.json
  ~/claw-workspace/skills/zaonline-yuque/yuque-auth.json
  ./config.json
  ./yuque-auth.json

浏览器登录授权（401 时执行）：
  bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-refresh.sh
`);
    return;
  }

  const auth = loadAuth();

  try {
    switch (cmd) {
      case 'whoami':     await whoami(auth); break;
      case 'list-books': await listBooks(auth, args[1]); break;
      case 'list-docs':  await listDocs(auth, args[1]); break;
      case 'read-doc':   await readDoc(auth, args[1], args[2], args[3]); break;
      case 'create-doc': await createDoc(auth, args[1], args[2], args[3]); break;
      case 'update-doc': await updateDoc(auth, args[1], args[2], args[3], args[4]); break;
      case 'search':     await searchDocs(auth, args[1], args[2]); break;
      default:
        console.error(`未知命令: ${cmd}\n运行 --help 查看用法。`);
        process.exit(1);
    }
  } catch (e) {
    console.error(e.message);
    process.exit(1);
  }
}

main();
