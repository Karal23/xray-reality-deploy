# xray-reality-deploy

一个用于 Codex 的 Xray REALITY 节点部署、防盗与最小主机安全加固 Skill。

它面向两种常见场景：

- 新买了一台 VPS，希望通过已经配置好的 SSH 主机或别名，一条龙部署独立的 VLESS + RAW + REALITY + Vision 节点，并完成最小主机安全基线。
- 已经用其他脚本搭建了 Xray REALITY 节点，希望先只读审查运行结构和主机防护，再在确认受支持时进行加固。

这个 Skill 会在变更前检查环境，并通过配置测试、独立 SSH 重连、服务状态、监听端口、正确/错误 SNI 请求和临时认证客户端完成验证。失败时按组件回滚，而不是只看配置能否解析。

全新部署不会使用固定模板凭据：每台服务器都会独立生成新的 UUID、X25519 REALITY 密钥对和非空 short ID，不在不同节点之间复用。

## 能做什么

- 使用 XTLS 官方稳定版安装器部署独立 Xray 服务。
- 从服务器所在地检测 REALITY target/SNI 的 DNS、TLS 1.3、HTTP/2、跳转和延迟表现。
- 为认证失败的 REALITY 回落流量增加精确 SNI 白名单和兜底黑洞路由。
- 验证公钥登录可用后，配置禁止密码登录、限制认证尝试次数等最小 OpenSSH 基线。
- 使用发行版软件包启用 Fail2ban 的 `sshd` jail，降低 SSH 暴力尝试风险。
- 保留已有等效防火墙；在能够确认放行范围时，只开放 SSH 和 Xray 所需入站端口。
- 启用发行版安全更新且禁止自动重启，并检查系统时钟同步。
- 在修改现有节点前创建私密、唯一的配置备份，并在启动或健康检查失败时恢复。
- 保留已有节点的端口、客户端、UUID、密钥、short ID、target/SNI 和无关路由。
- 支持纯只读审查，不因“检查”请求自动推断修改权限。

## 凭据与配置安全

- 全新部署调用已安装的 Xray，并使用密码学安全随机源生成新的 UUID、X25519 密钥对和 short ID。
- 生成的秘密不会写入 shell 跟踪、共享临时目录或过程性诊断输出；能够避免时也不会放进进程参数。
- 服务端配置采用仅 root 和实际 Xray 服务身份可读取的权限，生成的客户端参数只在最终私密交付中提供。
- 客户端配置绝不包含服务端私钥。
- 已有节点加固默认保留原凭据，不会假装解决有效凭据已经泄露的问题；怀疑泄露时应另行执行凭据轮换或重建。

## 最小主机安全基线

完整部署或“审查并加固”会同时处理以下项目；如果只想修改 REALITY 防盗结构，可以明确要求“仅加固 Xray”。

- **OpenSSH：**先用禁用连接复用的第二个独立连接证明公钥登录成功，再禁用密码和键盘交互认证；默认仍允许 root 使用公钥，不会擅自改 SSH 端口、用户、密钥、转发或算法。已有其他交互账号或特殊认证规则时会先确认。
- **Fail2ban：**只保护实际 SSH 端口，优先保留已有有效配置；缺失时使用发行版自带的 `sshd` 过滤器和防火墙动作。它不负责拦截 REALITY 回落流量。
- **主机防火墙：**识别并沿用现有控制器，不混用 UFW、nftables 等工具，也不清空原规则。启用默认拒绝前会先放行 SSH 和 Xray，并保留当前 SSH 会话和回滚路径；已有节点存在未识别公开服务时，必须先让用户确认放行清单。
- **更新与时间：**启用 Debian/Ubuntu 的无人值守安全更新，但明确禁用自动重启；不执行全量升级、发行版升级或内核调优，并要求系统时间已同步。

每个组件都单独备份、测试和回滚。Skill 不会读取或输出 SSH 私钥、`authorized_keys` 内容、密码、封禁地址、原始认证日志或无关公网地址。

## 适用条件

- Xray 流程需要普通 Linux VPS 和 systemd；自动修改主机安全基线还要求 Debian 或 Ubuntu、APT 和 OpenSSH。
- 本地 SSH 主机或别名已经配置完成，并能正常执行非交互 SSH。
- 远端登录用户是 root，或已经具备无需输入密码的 sudo 权限。
- 全新部署时服务器上没有现成 Xray；已有节点加固时，由一个 systemd 服务直接加载一个明确的配置文件。

以下结构只会得到只读报告，不会被自动修改：

- 面板管理的节点；
- Docker、Podman、LXC 或其他编排环境；
- `-confdir`、多个 `-config` 或自动生成配置；
- 无法安全保留 JSONC 注释的配置；
- 非 REALITY、多个未明确指定的 REALITY 入站，或已有复杂回落链。

其他 Linux 发行版不会被悄悄跳过主机加固：Skill 会报告不支持的部分，并询问是否只继续 Xray 流程。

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
使用 $xray-reality-deploy，通过 SSH new-vps 全流程部署一个带防盗保护和最小主机安全基线的自建节点。
```

审查其他脚本搭建的已有节点，并在受支持时加固：

```text
使用 $xray-reality-deploy，通过 SSH old-vps 先只读审查已有节点和主机安全；如果属于支持的独立 Xray REALITY 部署，就备份、加固并验证，否则不要修改，只报告问题。
```

只读审查：

```text
使用 $xray-reality-deploy，通过 SSH old-vps 只读审查 REALITY 配置、认证失败回落风险和主机安全基线，不修改任何内容。
```

`new-vps` 和 `old-vps` 都只是示例，必须替换成用户本地已经配置好的准确 SSH 主机或别名。

## 安全边界

这里的“防盗”专指限制未通过 REALITY 认证的回落流量，避免节点成为任意 SNI 转发器。主机基线只降低常见暴露面，两者都不能：

- 阻止持有有效客户端凭据的人使用节点；
- 证明第三方一键脚本或 Xray 二进制可信；
- 检测历史凭据泄露、恶意程序或服务器入侵；
- 替代完整的操作系统、账号、供应链、云厂商账号或网络防火墙审计；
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
│   ├── host-security.md
│   └── target-selection.md
└── scripts/probe_reality_targets.py
```

## 上游资料

- [Xray REALITY 配置文档](https://xtls.github.io/config/transports/reality.html)
- [XTLS/Xray-install](https://github.com/XTLS/Xray-install)
- [VLESS-TCP-REALITY without being stolen](https://github.com/XTLS/Xray-examples/tree/main/VLESS-TCP-REALITY%20(without%20being%20stolen))
- [XTLS/RealiTLScanner](https://github.com/XTLS/RealiTLScanner)
- [OpenSSH `sshd_config` 手册](https://man.openbsd.org/sshd_config)
- [Fail2ban jail 配置手册](https://github.com/fail2ban/fail2ban/blob/master/man/jail.conf.5)
- [Fail2ban 客户端手册](https://github.com/fail2ban/fail2ban/blob/master/man/fail2ban-client.1)
- [Ubuntu 防火墙文档](https://documentation.ubuntu.com/server/how-to/security/firewalls/)
- [Ubuntu 安全更新文档](https://documentation.ubuntu.com/security/security-updates/)
- [Debian unattended-upgrades 手册](https://manpages.debian.org/bookworm/unattended-upgrades/unattended-upgrades.8.en.html)
