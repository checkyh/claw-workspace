#!/bin/bash
# yuque-auth-refresh.sh — 从浏览器自动提取语雀登录态
#
# 原理：通过 Chrome DevTools Protocol (CDP) 连接本机浏览器，
#       提取语雀站点域名的完整 cookies（含 HttpOnly）。
#
# 前提：
#   1. 本机 Chrome/Chromium 已以 --remote-debugging-port=9222 启动（OpenClaw 默认开启）
#   2. 浏览器中已打开并登录语雀（且访问过一次目标知识库页面）
#
# 用法：
#   bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-refresh.sh [output_path]
#
# 输出路径默认为 ~/claw-workspace/skills/zaonline-yuque/yuque-auth.json

set -e

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG_PATH="${SKILL_DIR}/config.json"
OUTPUT="${1:-${SKILL_DIR}/yuque-auth.json}"

# ── 读取配置文件中的 host ───────────────────────────────────────────────────
if [ -f "$CONFIG_PATH" ]; then
  YUQUE_HOST=$(node -e "
    const c = JSON.parse(require('fs').readFileSync('$CONFIG_PATH','utf8'));
    const host = (c.host || '').replace(/^https?:\/\//,'').replace(/\/$/,'');
    if (!host) { process.stderr.write('config.json 中 host 字段为空，请先配置\n'); process.exit(1); }
    process.stdout.write(host);
  " 2>&1)
else
  echo "❌ 未找到配置文件: $CONFIG_PATH"
  echo ""
  echo "请先创建配置文件："
  echo '  { "host": "https://your-yuque.example.com" }'
  exit 1
fi

CDP_HOST="127.0.0.1"
CDP_PORT="9222"

echo "🔍 正在连接浏览器 CDP (${CDP_HOST}:${CDP_PORT})..."

# 检查 CDP 端口是否可达
if ! curl -s --connect-timeout 3 "http://${CDP_HOST}:${CDP_PORT}/json/version" > /dev/null 2>&1; then
  echo "❌ 无法连接浏览器调试端口 ${CDP_PORT}"
  echo "   请确认 Chrome/Chromium 已以 --remote-debugging-port=9222 启动。"
  exit 1
fi

# 查找语雀 tab（任意包含 YUQUE_HOST 的页面 tab 即可）
YUQUE_TAB=$(curl -s "http://${CDP_HOST}:${CDP_PORT}/json" | \
  node -e "
    const d = require('fs').readFileSync('/dev/stdin','utf8');
    const tabs = JSON.parse(d);
    const t = tabs.find(t => t.url && t.url.includes('${YUQUE_HOST}') && t.type === 'page');
    if (!t) { process.stderr.write('no_yuque_tab\n'); process.exit(1); }
    process.stdout.write(t.webSocketDebuggerUrl + '\n');
  " 2>/dev/null)

if [ $? -ne 0 ] || [ -z "$YUQUE_TAB" ]; then
  echo "❌ 未找到语雀标签页"
  echo ""
  echo "请先在浏览器中打开 https://${YUQUE_HOST}/ 并完成登录，"
  echo "然后再打开一次要操作的知识库页面，最后重新运行此脚本。"
  exit 1
fi

TAB_URL=$(curl -s "http://${CDP_HOST}:${CDP_PORT}/json" | node -e "
  const tabs = JSON.parse(require('fs').readFileSync('/dev/stdin','utf8'));
  const t = tabs.find(t => t.url && t.url.includes('${YUQUE_HOST}') && t.type === 'page');
  process.stdout.write(t ? t.url : '');
" 2>/dev/null)
echo "✅ 找到语雀 tab: $TAB_URL"
echo "🍪 正在提取 cookies..."

# ── 通过 CDP WebSocket 提取 cookies ────────────────────────────────────────
node << NODEEOF
const http = require('http');
const net  = require('net');
const crypto = require('crypto');
const fs   = require('fs');

const CDP_PORT = ${CDP_PORT};
const YUQUE_HOST = '${YUQUE_HOST}';
const OUTPUT = '${OUTPUT}';

http.get('http://${CDP_HOST}:${CDP_PORT}/json', (res) => {
  let data = '';
  res.on('data', d => data += d);
  res.on('end', () => {
    const tabs = JSON.parse(data);
    const tab = tabs.find(t => t.url && t.url.includes(YUQUE_HOST) && t.type === 'page');
    if (!tab) {
      process.stderr.write('❌ 未找到语雀 tab\n');
      process.exit(1);
    }

    const wsPath = tab.webSocketDebuggerUrl.replace('ws://${CDP_HOST}:${CDP_PORT}', '');
    const key = crypto.randomBytes(16).toString('base64');
    const client = net.connect(CDP_PORT, '${CDP_HOST}', () => {
      client.write([
        'GET ' + wsPath + ' HTTP/1.1',
        'Host: ${CDP_HOST}:${CDP_PORT}',
        'Upgrade: websocket',
        'Connection: Upgrade',
        'Sec-WebSocket-Key: ' + key,
        'Sec-WebSocket-Version: 13',
        '', ''
      ].join('\r\n'));
    });

    let upgraded = false;
    let rawBuf = Buffer.alloc(0);

    function sendMsg(obj) {
      const msg = Buffer.from(JSON.stringify(obj));
      const len = msg.length;
      let header;
      if (len < 126) {
        header = Buffer.from([0x81, 0x80 | len, 0, 0, 0, 0]);
      } else if (len < 65536) {
        header = Buffer.from([0x81, 0xFE, len >> 8, len & 0xFF, 0, 0, 0, 0]);
      } else {
        header = Buffer.from([0x81, 0xFF, 0,0,0,0, len>>24,(len>>16)&0xFF,(len>>8)&0xFF,len&0xFF,0,0,0,0]);
      }
      client.write(Buffer.concat([header, msg]));
    }

    function parseFrame(buf) {
      if (buf.length < 2) return null;
      let payloadLen = buf[1] & 0x7F;
      let offset = 2;
      if (payloadLen === 126) {
        if (buf.length < 4) return null;
        payloadLen = (buf[2] << 8) | buf[3];
        offset = 4;
      } else if (payloadLen === 127) {
        if (buf.length < 10) return null;
        payloadLen = buf.readUInt32BE(6);
        offset = 10;
      }
      if (buf.length < offset + payloadLen) return null;
      return { consumed: offset + payloadLen, payload: buf.slice(offset, offset + payloadLen) };
    }

    client.on('data', chunk => {
      rawBuf = Buffer.concat([rawBuf, chunk]);
      if (!upgraded) {
        const str = rawBuf.toString('ascii');
        const idx = str.indexOf('\r\n\r\n');
        if (idx === -1) return;
        upgraded = true;
        rawBuf = rawBuf.slice(idx + 4);
        sendMsg({ id: 1, method: 'Network.getAllCookies' });
        return;
      }
      const result = parseFrame(rawBuf);
      if (!result) return;
      rawBuf = rawBuf.slice(result.consumed);
      try {
        const resp = JSON.parse(result.payload.toString());
        if (resp.id === 1 && resp.result) {
          const allCookies = resp.result.cookies || [];
          // 提取所有与语雀及其 SSO 认证相关的 cookie
          // 典型私有化部署：语雀主站 + SSO 认证站（如 alipay / zhongan / 企业 SSO）
          const yuque = allCookies.filter(
            c => c.domain && (
              c.domain.includes(YUQUE_HOST) ||
              c.domain.includes('yuque.com') ||
              c.domain.includes('alipay') ||
              c.domain.includes('zhongan') ||
              c.domain.includes('sso')
            )
          );
          const authState = { cookies: yuque, origins: [] };
          const dir = require('path').dirname(OUTPUT);
          if (!require('fs').existsSync(dir)) require('fs').mkdirSync(dir, { recursive: true });
          fs.writeFileSync(OUTPUT, JSON.stringify(authState, null, 2));
          process.stdout.write('✅ 已保存 ' + yuque.length + ' 个语雀 cookies 到 ' + OUTPUT + '\n');
          yuque.forEach(c => process.stdout.write(
            '   ' + (c.httpOnly ? '[HttpOnly]' : '[  JS   ]') + ' ' + c.name + '\n'
          ));
          client.destroy();
          process.exit(0);
        }
      } catch(e) { /* 忽略非 JSON 消息 */ }
    });

    client.on('error', e => {
      process.stderr.write('❌ CDP 连接错误: ' + e.message + '\n');
      process.exit(1);
    });

    setTimeout(() => {
      process.stderr.write('❌ 超时：未收到 cookies 响应\n');
      client.destroy();
      process.exit(1);
    }, 8000);
  });
}).on('error', e => {
  process.stderr.write('❌ 无法连接浏览器: ' + e.message + '\n');
  process.exit(1);
});
NODEEOF

EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
  echo ""
  echo "✅ 授权完成！"
  echo ""
  echo "验证登录状态："
  echo "  node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js whoami"
  echo ""
  echo "⚠️  如需操作特定知识库，请确保浏览器中已打开该知识库页面，"
  echo "   再运行上述验证命令。如遇 401，重新完成登录授权即可。"
fi

exit $EXIT_CODE
