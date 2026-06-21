#!/bin/bash
# yuque-auth-manual.sh — 手动粘贴 cookie 完成语雀授权
#
# 适用场景：本地没有开启 CDP 调试端口，或在 Claude Code CLI 环境中使用。
#
# 步骤：
#   1. 浏览器打开语雀并登录
#   2. 打开 DevTools (F12) → Application → Cookies → 找到语雀域名
#   3. 复制所有 cookie（见下方说明）
#   4. 运行本脚本，粘贴后回车

set -e

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG_PATH="${SKILL_DIR}/config.json"
OUTPUT="${1:-${SKILL_DIR}/yuque-auth.json}"

# ── 读取 host ──────────────────────────────────────────────────────────────
if [ ! -f "$CONFIG_PATH" ]; then
  echo "❌ 未找到配置文件: $CONFIG_PATH"
  echo ""
  echo "请先创建配置文件，例如："
  echo '  echo '"'"'{"host":"https://your-yuque.example.com"}'"'"' > '"${SKILL_DIR}/config.json"
  exit 1
fi

YUQUE_HOST=$(node -e "
  const c = JSON.parse(require('fs').readFileSync('$CONFIG_PATH','utf8'));
  process.stdout.write((c.host||'').replace(/^https?:\/\//,'').replace(/\/$/,''));
")

if [ -z "$YUQUE_HOST" ]; then
  echo "❌ config.json 中 host 字段为空，请先填写语雀地址"
  exit 1
fi

echo "=========================================="
echo " 语雀手动授权 — ${YUQUE_HOST}"
echo "=========================================="
echo ""
echo "📋 操作步骤："
echo ""
echo "  1. 浏览器打开 https://${YUQUE_HOST} 并完成登录"
echo "  2. 打开 DevTools（F12 或右键→检查）"
echo "  3. 切到 Application 标签 → 左侧 Storage → Cookies"
echo "  4. 点击 https://${YUQUE_HOST} 这一行"
echo "  5. 在右侧找到以下关键 cookie（复制 Name=Value 格式）："
echo ""
echo "     必须有：  _yuque_session   或   yuque_ctoken"
echo "     可选加上：ctoken、_ga、yuque_login_confirmed"
echo ""
echo "  6. 把所有 cookie 拼成一行，格式如下："
echo "     name1=value1; name2=value2; name3=value3"
echo ""
echo "  💡 快捷方式：DevTools Console 里执行 document.cookie"
echo "     复制输出结果直接粘贴（不含引号）"
echo ""
echo "------------------------------------------"
echo -n "粘贴 cookie 字符串（然后回车）："
echo ""
IFS= read -r COOKIE_STR

if [ -z "$COOKIE_STR" ]; then
  echo "❌ 未输入内容，已取消"
  exit 1
fi

# ── 解析 cookie 字符串并写入 yuque-auth.json ──────────────────────────────
node << NODEEOF
const fs   = require('fs');
const path = require('path');

const raw    = ${COOKIE_STR@Q};
const host   = '${YUQUE_HOST}';
const output = '${OUTPUT}';

// 解析 "name=value; name2=value2" 格式
const cookies = raw.split(/;\s*/).map(pair => {
  const eqIdx = pair.indexOf('=');
  if (eqIdx === -1) return null;
  return {
    name:     pair.slice(0, eqIdx).trim(),
    value:    pair.slice(eqIdx + 1).trim(),
    domain:   host,
    path:     '/',
    httpOnly: false,
    secure:   true
  };
}).filter(Boolean);

if (cookies.length === 0) {
  console.error('❌ 解析失败：未找到有效的 cookie 键值对');
  process.exit(1);
}

// 检查关键 cookie
const names = cookies.map(c => c.name);
const hasSession = names.some(n => n.includes('session') || n.includes('ctoken') || n.includes('login'));
if (!hasSession) {
  console.warn('⚠️  警告：未发现 session/ctoken 类 cookie，可能认证不完整');
  console.warn('   已找到的 cookie：' + names.join(', '));
}

const authState = { cookies, origins: [], manual: true, saved_at: new Date().toISOString() };
const dir = path.dirname(output);
if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(output, JSON.stringify(authState, null, 2));

console.log('');
console.log('✅ 已保存 ' + cookies.length + ' 个 cookie 到 ' + output);
console.log('');
console.log('已保存的 cookie：');
cookies.forEach(c => console.log('   ' + c.name));
NODEEOF

EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
  echo ""
  echo "验证登录状态："
  echo "  node ${SKILL_DIR}/scripts/yuque-cli.js whoami"
  echo ""
  echo "⚠️  cookie 有效期通常为 1 天，过期后重新运行本脚本即可"
fi

exit $EXIT_CODE
