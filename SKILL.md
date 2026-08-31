---
name: xray-reality-deploy
description: Deploy a fresh standalone Xray VLESS RAW REALITY Vision node with a conservative Debian/Ubuntu host-security baseline, or audit and harden an existing standalone node, through a preconfigured SSH host. Includes exact-SNI fallback protection, key-only SSH safeguards, Fail2ban, minimum firewall policy, unattended security updates, rollback, and end-to-end validation. Not for panels, containers, multi-config/confdir installations, client-app setup, comprehensive host audits, or compromise recovery.
---

# Xray REALITY Deploy

Handle one ordinary server reached through SSH in one of two mutation modes: complete fresh deployment with a minimal host-security baseline, or read-only discovery followed by Xray and host-baseline hardening of an existing standalone REALITY node. Also support a read-only audit mode.

## Interpret the request

Accept the exact SSH host or alias supplied by the user. SSH is assumed to be configured locally already. Do not edit SSH configuration, bypass host-key checking, accept a changed host key, collect passwords, enumerate other hosts, or touch another SSH target. If noninteractive SSH does not work, stop and ask the user to fix it outside this skill.

Choose one mode:

- **Fresh deploy / full flow:** The user explicitly asks to deploy a node on a new server or run the complete fresh flow. Read [references/fresh-deploy.md](references/fresh-deploy.md) and [references/host-security.md](references/host-security.md). This mode includes the supported host baseline unless the user explicitly requests Xray only.
- **Audit and harden:** The user explicitly asks to harden, or asks to inspect/audit/review an existing node and harden it. Read [references/harden-existing.md](references/harden-existing.md) and [references/host-security.md](references/host-security.md). Treat a combined request as authorization for the changes defined in both references, subject to the existing-host firewall confirmation gate. Do not upgrade Xray, replace the protocol, change its public port, or change target/SNI in this mode.
- **Xray-only hardening:** When the user explicitly limits the request to REALITY fallback protection, use [references/harden-existing.md](references/harden-existing.md) and leave SSH, Fail2ban, automatic updates, and firewall policy unchanged.
- **Audit only:** The user asks to inspect, diagnose, or assess without asking for a change. Use only the discovery portions of [references/harden-existing.md](references/harden-existing.md) and [references/host-security.md](references/host-security.md), remain read-only, and report findings; do not infer permission to deploy or harden.

If the mode is not explicit, perform read-only discovery and ask which of the two mutation modes the user wants.

Supported Xray mutation target: an ordinary Linux host using systemd and either no Xray installation (fresh mode) or one directly managed Xray service loading one explicit config file (existing mode). Automated host-baseline mutation additionally requires a supported Debian or Ubuntu host using APT, systemd, and OpenSSH. On another distribution, report the gap and ask whether the user accepts an Xray-only workflow; do not silently omit the host baseline.

If a panel, container, orchestration layer, `-confdir`, multiple `-config` files, or generated configuration owns the runtime, stop after a read-only report. Do not improvise compatibility or apply host firewall changes around an unsupported controller.

A third-party or one-click installer is background context, not by itself evidence that the node is supported, compromised, or safe. Discover the actual runtime owner and configuration shape. Do not infer official provenance from familiar paths or version strings.

Always read [references/target-selection.md](references/target-selection.md) before selecting or changing a REALITY target/SNI. Consult current official XTLS documentation when syntax or version support may have changed.

## Target confirmation

`www.intel.com:443` is the default for fresh deployment, not a hard-coded requirement.

- In fresh full-flow mode, if the user does not name a target, probe `www.intel.com`. Treat the documented default as selected and continue without another question only when every mandatory check passes.
- If the default fails, do not silently substitute another domain. Present bounded candidates and obtain confirmation.
- If the user explicitly asks to scan or compare targets, present results and obtain confirmation before installation or configuration mutation.
- If the user names a target/SNI, treat it as selected but still reject it when mandatory checks fail.
- In harden-only mode, validate and retain the existing external target and `serverNames`; never scan for a replacement or change client-facing SNI.
- A scan result is evidence, not proof of censorship resistance or freedom from CDN abuse. State the remaining uncertainty.

Use `scripts/probe_reality_targets.py` when it is practical to run from the server location. It is read-only and defaults to `www.intel.com` when no candidates are supplied.

## Safety invariants

- Start with read-only discovery: OS/support state, privilege path, init/runtime owner, Xray binary/version, effective systemd `ExecStart`, actual config path, listeners, effective OpenSSH settings, Fail2ban state, firewall controller and policy, automatic-security-update state, clock/DNS health, and existing REALITY inbounds.
- Detect unsupported ownership before mutation: panels, Docker/Podman/LXC-managed Xray, generated configs, `-confdir`, and multiple config inputs. Stop rather than editing underneath their controller.
- Never print or persist unredacted UUIDs, private keys, REALITY client passwords/public keys, short IDs, SSH credentials, authorized keys, subscription URLs, banned addresses, unrelated public addresses, or raw authentication logs. Deliver newly generated client credentials only in the final private handoff.
- Limit host changes to [references/host-security.md](references/host-security.md). Do not change the SSH port, users, authorized keys, host keys, forwarding behavior, unrelated services, sysctls, kernel settings, or provider firewall.
- Never enable a default-deny firewall until the effective SSH and Xray ports are allowed and a rollback path is active. Never mix firewall managers, flush an existing ruleset, delete unrelated rules, or expose a previously loopback-only service.
- Install only distribution packages required by the supported baseline. Do not perform a full package upgrade, distribution/release upgrade, automatic reboot, or kernel tuning.
- Do not overwrite a listening public port or an occupied loopback filter port. Resolve the owner first; choose another free loopback port only when that preserves the requested behavior.
- Use the current stable Xray release for a fresh install through the official XTLS installer. Do not install beta/prerelease builds unless requested, and never upgrade Xray in harden-only mode.
- Preserve unrelated config, clients, routes, logs, ownership, and service settings. On an existing node, make the smallest structural change.
- Create a unique, timestamped backup immediately before replacing an active config. Never reuse or overwrite an older backup.
- Never place a staging `.json` directly beside files loaded by `-confdir`. In the supported single-file mode, stage `config.json` inside a private temporary subdirectory on the same filesystem, test that explicit file, then replace only the active explicit config.
- Restart only after validation passes. If restart or health validation fails, restore the backup, restart the previous config, verify recovery, and report the failure.
- Never claim completion from syntax validation alone. Exercise the real connection paths.

## Security boundary

The host baseline reduces common exposure by requiring a verified public-key SSH path, protecting SSH with Fail2ban, minimizing inbound firewall access, enabling distribution security updates without automatic reboot, and requiring time synchronization. It is not a comprehensive host audit. It does not prevent use of valid client credentials, prove that a third-party installer or binary is trustworthy, detect past credential disclosure or host compromise, remove malware, rotate credentials, or secure the provider account and network firewall. Report such concerns as unresolved and do not describe the whole server as secure merely because these checks passed.

## Required anti-abuse shape

For the one protected REALITY inbound, send authentication-failed fallback traffic to a loopback `dokodemo-door` filter, use REALITY `xver: 0`, sniff TLS SNI with `routeOnly: true`, allow exact intended SNI values using `full:<name>`, and blackhole all remaining traffic from that filter inbound.

The implementation must preserve this order:

1. exact allowed SNI from the filter inbound to the original target through the normal direct outbound;
2. catch-all traffic from that filter inbound to blackhole.

Do not use substring or wildcard matching. Do not automatically allow an empty SNI. Do not enable fallback rate limits by default: official Xray documentation warns that rate limiting is itself a fingerprint. Add it only when the user explicitly accepts that tradeoff.

## Completion gate

Before reporting success, verify all applicable items:

- the effective SSH configuration passes `sshd -t`, has the intended key-only settings, and a second independent public-key SSH connection succeeds;
- Fail2ban configuration passes its built-in test, the service responds, and the `sshd` jail is active on the effective SSH port;
- the recognized host firewall has the intended policy, and both a new SSH connection and the authenticated Xray path still work through it;
- distribution security updates are enabled, automatic reboot is disabled, and the clock is synchronized;
- active config passes the installed Xray configuration test;
- service is active, stable, and has no new warnings after restart;
- exactly the intended public listener and loopback-only filter listener exist;
- an unauthenticated TLS request with the exact allowed SNI reaches the camouflage target;
- an unauthenticated request with a different SNI is rejected;
- a temporary authenticated REALITY client reaches an external HTTPS endpoint through the node;
- temporary client processes and files are removed;
- unrelated services and routes remain unchanged.

Do not configure or troubleshoot the user's GUI/mobile client application. A temporary Xray client may be used only for end-to-end validation. Hand off generic connection fields and, when practical, a standard VLESS URI.

Report the selected target and why, SSH/Fail2ban/firewall/update outcomes, changed files, backup locations, listener state, validation results, resource impact, and remaining limitations. Exact-SNI HTTPS paths still cannot be distinguished without TLS termination, and Fail2ban protects SSH rather than REALITY fallback traffic.
