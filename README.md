# Dify 插件：Kimi Code

将 **Kimi Code**（kimi.com/code 编程助手会员）的模型接入 [Dify](https://github.com/langgenius/dify)，通过 Kimi Code 官方 OpenAI 兼容接口 `https://api.kimi.com/coding/v1` 调用。

> Kimi Code 的 API Key 与 Moonshot 开放平台（platform.moonshot.cn）的 Key **不通用**，本插件专门对接 Kimi Code 的 coding 网关。

## 特性

- 🔌 **内置接口地址**：固定 `https://api.kimi.com/coding/v1`，只需填 API Key
- 🛡️ **自动过滤空 system 消息**：Kimi Code 网关会拒绝空 system 消息（返回 400 `the message with role 'system' must not be empty`），本插件在发送前自动剔除，Agent 应用不填系统指令也能正常运行
- 📋 **预置 4 个模型**，保存凭证后下拉直接选：

| 模型 | 说明 | 上下文 |
|---|---|---|
| `kimi-for-coding` | K2.7 Coding | 262144 |
| `kimi-for-coding-highspeed` | Kimi For Coding Highspeed | 262144 |
| `k3` | Kimi K3 | 262144 |
| `k3-256k` | Kimi K3 长上下文版 | 262144 |

## 安装

1. 下载 Release 中的 `kimi-code.difypkg`（**已用第三方密钥签名**，对应的公钥在 [`keys/kimi_code.public.pem`](keys/kimi_code.public.pem)）
2. Dify → **插件 → 安装插件 → 本地安装包** → 上传
3. **设置 → 模型供应商 → Kimi Code** → 填入 API Key（`sk-kimi-...`，在 [kimi.com/code](https://www.kimi.com/code) 获取）
4. 保存后选择模型即可使用

### 关于插件签名校验

自托管 Dify 默认开启 `FORCE_VERIFYING_SIGNATURE=true`，未签名或签名不受信任的 `.difypkg` 会被拒绝（提示"第三方签名无效 / bad signature"）。两种方式二选一：

**方式 A（推荐）：信任本插件的签名公钥**

1. 把 [`keys/kimi_code.public.pem`](keys/kimi_code.public.pem) 复制到 `docker/volumes/plugin_daemon/public_keys/` 目录（不存在则创建）
2. 在 `docker/.env` 中设置：

   ```env
   FORCE_VERIFYING_SIGNATURE=true
   THIRD_PARTY_SIGNATURE_VERIFICATION_ENABLED=true
   THIRD_PARTY_SIGNATURE_VERIFICATION_PUBLIC_KEYS=/app/storage/public_keys/kimi_code.public.pem
   ```

3. `docker compose restart plugin_daemon`

**方式 B（简单）：关闭强制签名校验**

在 `docker/.env` 中设置 `FORCE_VERIFYING_SIGNATURE=false`，然后 `docker compose restart plugin_daemon`。

## 开发

插件基于 Dify 官方 Moonshot 插件改造，核心逻辑在 `models/llm/llm.py`：

- 固定 endpoint 到 Kimi Code 网关
- `_clean_messages()` 中剔除空 system 消息
- 凭证校验直接对 coding 网关发起测试请求

重新打包并签名：

```bash
# 打包（生成未签名的 kimi-code.difypkg）
cd kimi-code && zip -r -D ../kimi-code.difypkg . -x "*.pyc" -x "*__pycache__*" -x "scripts/*" -x "keys/*"

# 签名（需要私钥，公钥已随仓库发布在 keys/ 下）
python3 scripts/sign.py sign ../kimi-code.difypkg -k /path/to/kimi_code.private.pem -c community

# 验签
python3 scripts/sign.py verify ../kimi-code.signed.difypkg -k keys/kimi_code.public.pem
```

> 签名算法与 dify-plugin-daemon 官方完全一致（逐文件 SHA-256 拼接 + 时间戳，RSA-4096 PKCS#1 v1.5 签名写入 zip comment，`.verification.dify.json` 作为最后一个条目打入包内），也可使用官方 CLI `dify-plugin-daemon signature sign -p <私钥> -c community <包路径>` 完成同样的签名。

## 许可

与 Dify 官方插件一致的 Apache-2.0 风格开源协议，仅供学习交流。
