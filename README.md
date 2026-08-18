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
| `kimi-for-coding-highspeed` | K2.7 Coding 高速版 | 262144 |
| `k3` | Kimi K3 | 262144 |
| `k3-256k` | Kimi K3 长上下文版 | 262144 |

## 安装

1. 下载 Release 中的 `kimi-code.difypkg`
2. Dify → **插件 → 安装插件 → 本地安装包** → 上传
3. **设置 → 模型供应商 → Kimi Code** → 填入 API Key（`sk-kimi-...`，在 [kimi.com/code](https://www.kimi.com/code) 获取）
4. 保存后选择模型即可使用

> 自托管 Dify 安装本插件需将 `.env` 中 `FORCE_VERIFYING_SIGNATURE` 设为 `false`（本地插件未签名）。

## 开发

插件基于 Dify 官方 Moonshot 插件改造，核心逻辑在 `models/llm/llm.py`：

- 固定 endpoint 到 Kimi Code 网关
- `_clean_messages()` 中剔除空 system 消息
- 凭证校验直接对 coding 网关发起测试请求

重新打包：

```bash
cd kimi-code && zip -r -D ../kimi-code.difypkg . -x "*.pyc" -x "*__pycache__*"
```

## 许可

与 Dify 官方插件一致的 Apache-2.0 风格开源协议，仅供学习交流。
