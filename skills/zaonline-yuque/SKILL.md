---
name: zaonline-yuque
description: 语雀私有化部署知识库操作技能。支持列出知识库目录、读取文档内容、新建/更新文档、搜索文档。登录态通过浏览器 CDP 自动提取，无需 playwright-cli。
description_zh: "语雀私有化部署 Wiki 知识库原子操作：列目录、读文档、写文档、搜索（CDP 免登录）"
description_en: "Yuque private deployment wiki operations: list/read/create/update docs, search. Auth via browser CDP cookie extraction, no playwright-cli needed."
version: 0.5.0
allowed-tools: Bash(node:*)
---

# 语雀私有化部署 Wiki Skill

> 适配目标：任意私有化部署的语雀 Wiki（标准语雀云版也可使用）
> 认证方式：浏览器手动登录 + CDP cookie 提取，无需 Token

---

## ⚠️ 使用前必读

### 授权方式选择

| 方式 | 适用场景 | 脚本 |
|------|---------|------|
| **手动粘贴 cookie**（推荐） | Claude Code CLI、无 CDP 环境 | `yuque-auth-manual.sh` |
| CDP 自动提取 | OpenClaw 管理的浏览器环境 | `yuque-auth-refresh.sh` |

### 每天第一次使用需要重新授权

语雀私有部署使用公司 SSO 登录，**SSO 会话每天会过期**。每次过期后需要重新完成授权。

**推荐方式（手动粘贴 cookie）：**

1. 浏览器打开语雀并登录
2. 按 F12 → Application → Cookies → 点击语雀域名
3. 在 Console 里执行 `document.cookie`，复制输出
4. 运行脚本并粘贴：
   ```bash
   bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-manual.sh
   ```

**CDP 自动提取方式（需要 Chrome 开启调试端口）：**

1. 在浏览器中打开语雀，完成登录
2. 打开一次要操作的**知识库页面**
3. 运行刷新脚本：
   ```bash
   bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-refresh.sh
   ```

### 遇到问题不要自己乱试

执行此 skill 时遇到任何报错（尤其是 401 Unauthorized），**直接找用户/负责人协助**，不要反复重试、换参数、或尝试绕过。

---

## 触发词

当用户说以下任意内容时激活此 skill：
- "保存到语雀" / "写入语雀" / "上传到语雀" / "记录到 wiki"
- "从语雀读取" / "查一下语雀" / "语雀上有没有"
- "新建语雀文档" / "在知识库里创建"
- "公司 wiki" / "内部 wiki" / "内部知识库"
- "保存到知识库" / "放到知识库里"

---

## 首次配置（一次性）

### 第一步：配置目标地址

编辑 `~/claw-workspace/skills/zaonline-yuque/config.json`，填入目标语雀的访问地址：

```json
{
  "host": "https://your-yuque.example.com"
}
```

- **私有化部署**：填入公司语雀的 URL
- **标准语雀云版**：填入 `https://www.yuque.com`

### 第二步：完成首次授权

**方式 A：手动粘贴 cookie（Claude Code 推荐）**

1. 浏览器打开语雀并登录
2. F12 → Console，执行 `document.cookie`，复制输出
3. 运行：
   ```bash
   bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-manual.sh
   ```
4. 粘贴 cookie 字符串，回车

**方式 B：CDP 自动提取**

1. Chrome 以 `--remote-debugging-port=9222` 启动并登录语雀
2. 运行：
   ```bash
   bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-refresh.sh
   ```

**验证：**
```bash
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js whoami
```

---

## 文件结构

```
~/claw-workspace/skills/zaonline-yuque/
├── SKILL.md                   # 本文件
├── config.json                # 配置文件（host 地址）
├── yuque-auth.json            # 登录态缓存（自动生成，勿提交）
└── scripts/
    ├── yuque-cli.js           # 核心 CLI（所有读写操作）
    ├── yuque-auth-refresh.sh  # 登录态刷新脚本（CDP 自动提取，需调试端口）
    └── yuque-auth-manual.sh   # 登录态刷新脚本（手动粘贴 cookie，Claude Code 用）
```

---

## 配置文件

`~/claw-workspace/skills/zaonline-yuque/config.json`：

```json
{
  "host": "https://your-yuque.example.com"
}
```

| 字段 | 说明 | 必填 |
|------|------|------|
| `host` | 语雀部署的完整 HTTPS 地址 | 是 |

---

## 行为规则（重要）

### 访问地址记忆规则

- **每次操作语雀时，优先让用户提供目标文档或知识库的完整 URL**
- 如果用户只说了模糊的意图（如"帮我看看ZAClaw知识库"），先通过 `list-books` 列出当前有权限的知识库，**让用户确认是哪一个**，拿到具体 URL 或 book_id 后再继续
- 不擅自猜测或缓存"用户可能想访问哪个知识库"，每次都明确问清楚

### 授权失效处理规则

- 出现 401 Unauthorized 报错 → **立即告知用户需要重新授权**，不要自己重试刷新脚本
- 告知内容：「语雀登录态已过期，请打开浏览器完成扫码登录，然后重新运行授权脚本」
- 如果 cookie 提取后 `list-docs` 仍然 401，先确认浏览器里知识库页面是否已加载成功，再重试

### 遇到报错不要自己乱搞

- 不要换参数重试、不要换 API 路径、不要改 cookie 拼接方式
- 直接告诉用户遇到了什么报错，请用户协助处理

---

## 原子命令参考

所有命令通过以下方式调用：
```bash
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js <command> [args]
```

### 1. 验证登录状态
```bash
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js whoami
```

### 2. 列出知识库
```bash
# 当前用户有权限的所有知识库
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js list-books

# 特定团队（传 group_id 数字）
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js list-books <group_id>
```

### 3. 列出知识库内的文档
```bash
# book_id 从 list-books 获取（数字 ID）
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js list-docs <book_id>
```

### 4. 读取文档内容

```bash
# 方式一：直接传 book_id（数字，最可靠）
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js read-doc <book_id> <doc_slug>

# 方式二：传 book_slug（知识库的 slug）
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js read-doc <book_slug> <doc_slug>

# 方式三：传 group/book 路径
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js read-doc <group>/<book_slug> <doc_slug>

# 示例
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js read-doc 79238441 sl39it097g0g2w5g
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js read-doc kzt1gt sl39it097g0g2w5g
```

> 注意：`doc_slug` 从 list-docs 返回中获取。若不知道 doc_slug，可直接用 `list-docs` 拿到文档 slug 列表，再调用 read-doc。

### 5. 新建文档
```bash
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js create-doc <book_id> "<标题>" "<内容>"

# 内容较长时：
CONTENT=$(cat /tmp/doc-content.md)
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js create-doc <book_id> "标题" "$CONTENT"
```

### 6. 更新文档
```bash
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js update-doc <book_id> <doc_id> "<新标题>" "<新内容>"
```

### 7. 搜索文档
```bash
# 全局搜索
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js search "<关键词>"

# 在指定知识库内搜索
node ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-cli.js search "<关键词>" <book_id>
```

---

## 典型工作流

### 流程一：读取已知文档
```
1. 用户提供文档 URL 或 doc_slug
2. list-docs <book_id>     → 确认文档在列表中
3. read-doc <book_id> <doc_slug>  → 获取内容
```

### 流程二：查找文档（不知道具体位置）
```
1. list-books               → 列出所有知识库
2. 用户确认目标知识库        → 获取 book_id
3. list-docs <book_id>      → 列出该知识库文档
4. read-doc <book_id> <doc_slug>  → 获取内容
```

### 流程三：新建文档
```
1. list-books               → 确认目标知识库 book_id
2. create-doc <book_id> "标题" "内容"
```

### 流程四：授权失效
```
1. 收到 401 报错
2. 告知用户：「语雀登录已过期，请重新完成授权」
3. 用户在浏览器打开语雀并登录
4. 选择授权方式：
   - Claude Code / 无 CDP：bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-manual.sh
   - OpenClaw 有 CDP：bash ~/claw-workspace/skills/zaonline-yuque/scripts/yuque-auth-refresh.sh
5. 重试原操作
```

---

## 技术说明

- **认证方式**：浏览器 CDP cookie 提取，不需要 Token，不需要账号密码
- **CDP 端口**：默认 `127.0.0.1:9222`，由 OpenClaw 启动的 Chrome 自动开启
- **Cookie 有效期**：通常与公司 SSO 会话一致，通常每天需要重新授权一次
- **API 限制**：私有化部署使用内部 `/api/` 接口，标准语雀云版使用 `/api/v1/` 或 `/api/v2/` 接口
