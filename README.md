# xray-reality-deploy

一个用于 Codex 的 Xray REALITY 服务器部署与防盗加固 Skill。

它面向两种常见场景：

- 新买了一台 VPS，希望通过已经配置好的 SSH 主机或别名，一条龙部署独立的 VLESS + RAW + REALITY + Vision 节点。
- 已经用其他脚本搭建了 Xray REALITY 节点，希望先只读审查运行结构，再在确认受支持时加入精确 SNI 回落过滤。

这个 Skill 会在变更前检查环境，并通过配置测试、服务状态、监听端口、正确/错误 SNI 请求和临时认证客户端完成验证。失败时按流程回滚，而不是只看配置能否解析。

全新部署不会使用固定模板凭据：每台服务器都会独立生成新的 UUID、X25519 REALITY 密钥对和非空 short ID，不在不同节点之间复用。

## 能做什么

- 使用 XTLS 官方稳定版安装器部署独立 Xray 服务。
- 从服务器所在地检测 REALITY target/SNI 的 DNS、TLS 1.3、HTTP/2、跳转和延迟表现。
- 为认证失败的 REALITY 回落流量增加精确 SNI 白名单和兜底黑洞路由。
- 在修改现有节点前创建私密、唯一的配置备份，并在启动或健康检查失败时恢复。
- 保留已有节点的端口、客户端、UUID、密钥、short ID、target/SNI 和无关路由。
- 支持纯只读审查，不因“检查”请求自动推断修改权限。

## 凭据与配置安全

- 全新部署调用已安装的 Xray，并使用密码学安全随机源生成新的 UUID、X25519 密钥对和 short ID。
- 生成的秘密不会写入 shell 跟踪、共享临时目录或过程性诊断输出；能够避免时也不会放进进程参数。
- 服务端配置采用仅 root 和实际 Xray 服务身份可读取的权限，生成的客户端参数只在最终私密交付中提供。
- 客户端配置绝不包含服务端私钥。
- 已有节点加固默认保留原凭据，不会假装解决有效凭据已经泄露的问题；怀疑泄露时应另行执行凭据轮换或重建。

## 适用条件

- 普通 Linux VPS，使用 systemd。
- 本地 SSH 主机或别名已经配置完成，并能正常执行非交互 SSH。
- 远端登录用户是 root，或已经具备无需输入密码的 sudo 权限。
- 全新部署时服务器上没有现成 Xray；已有节点加固时，由一个 systemd 服务直接加载一个明确的配置文件。

以下结构只会得到只读报告，不会被自动修改：

- 面板管理的节点；
- Docker、Podman、LXC 或其他编排环境；
- `-confdir`、多个 `-config` 或自动生成配置；
- 无法安全保留 JSONC 注释的配置；
- 非 REALITY、多个未明确指定的 REALITY 入站，或已有复杂回落链。

## 防盗原理

REALITY 认证失败的连接不会直接转发到外部伪装目标，而是先进入仅监听回环地址的 `dokodemo-door` 过滤入站：

1. 嗅探 TLS SNI，但不改写目标地址；
2. 只有与配置中 `serverNames` 完全匹配的 `full:<hostname>` 才能访问原始 target；
3. 来自过滤入站的其他流量全部进入 blackhole。

这样可以阻止未认证访问者利用节点转发任意 SNI 流量。不过，TLS 终止仍然发生在伪装站点，因此完全匹配的 SNI 下所有 HTTPS 路径依然可以访问。

## 安装

本地 Codex 使用默认 Skill 目录时：

```bash
git clone https://github.com/Karal23/xray-reality-deploy.git ~/.codex/skills/xray-reality-deploy
```

如果使用自定义 `CODEX_HOME`，将仓库克隆到对应的 `skills/xray-reality-deploy` 目录。通过 API 管理 Skill 的环境也可以上传整个目录或 zip；OpenAI Skills API 支持这两种文件形式，参见[官方接口说明](https://developers.openai.com/api/reference/python/resources/skills/methods/create)。

安装后重新开始一个 Codex 会话，确保 Skill 被重新发现。

## 使用示例

全新 VPS 一条龙部署：

```text
使用 $xray-reality-deploy，通过 SSH new-vps 全流程部署一个带防盗保护的自建节点。
```

审查其他脚本搭建的已有节点，并在受支持时加固：

```text
使用 $xray-reality-deploy，通过 SSH old-vps 先只读审查已有节点；如果属于支持的独立 Xray REALITY 部署，就备份、加固并验证，否则不要修改，只报告问题。
```

只读审查：

```text
使用 $xray-reality-deploy，通过 SSH old-vps 只读审查 REALITY 配置和认证失败回落风险，不修改任何内容。
```

`new-vps` 和 `old-vps` 都只是示例，必须替换成用户本地已经配置好的准确 SSH 主机或别名。

## 安全边界

这里的“防盗”专指限制未通过 REALITY 认证的回落流量，避免节点成为任意 SNI 转发器。它不能：

- 阻止持有有效客户端凭据的人使用节点；
- 证明第三方一键脚本或 Xray 二进制可信；
- 检测历史凭据泄露、恶意程序或服务器入侵；
- 替代 SSH、操作系统、账号、补丁或主机防火墙的完整安全审计；
- 配置 v2rayN、Shadowrocket、sing-box、Mihomo 等客户端应用。

如果怀疑凭据已经泄露或服务器已经被入侵，应另行执行凭据轮换、重装或事件响应，不能把精确 SNI 过滤当作完整修复。

## 仓库结构

```text
.
├── SKILL.md
├── agents/openai.yaml
├── references/
│   ├── fresh-deploy.md
│   ├── harden-existing.md
│   └── target-selection.md
└── scripts/probe_reality_targets.py
```

## 上游资料

- [Xray REALITY 配置文档](https://xtls.github.io/config/transports/reality.html)
- [XTLS/Xray-install](https://github.com/XTLS/Xray-install)
- [VLESS-TCP-REALITY without being stolen](https://github.com/XTLS/Xray-examples/tree/main/VLESS-TCP-REALITY%20(without%20being%20stolen))
- [XTLS/RealiTLScanner](https://github.com/XTLS/RealiTLScanner)
