# Minimal host-security baseline

Use this reference for a fresh full flow, a combined audit-and-harden request, or a read-only host-baseline audit. It reduces common exposure on a small standalone VPS; it is not a comprehensive security audit or compromise-recovery procedure.

## Support and authorization

- Automatically mutate this baseline only on Debian or Ubuntu with APT, systemd, OpenSSH, and an unambiguous host firewall owner. On another distribution, report the gap and ask whether to continue Xray-only.
- Fresh full-flow mode includes this baseline unless the user explicitly excludes it.
- A combined audit-and-harden request for an existing supported node authorizes the SSH, Fail2ban, update, and time-sync changes below. If an existing server has any unclassified public listener, or enabling default-deny could affect another service, present the exact service/port allowlist and obtain confirmation before changing firewall reachability.
- Xray-only hardening and audit-only modes do not mutate host security.
- Never read, copy, replace, or print private SSH keys, `authorized_keys` contents, passwords, banned addresses, unrelated public addresses, or raw authentication logs.

## Read-only discovery

1. Require the exact preconfigured SSH host or alias and ordinary host-key verification. Prove a second connection can authenticate noninteractively by forcing public-key authentication and disabling password, keyboard-interactive, host-based, GSSAPI, and SSH connection sharing in the client options. If that probe fails, do not change SSH authentication or firewall policy.
2. Identify the distribution/support state, privilege path, OpenSSH binary/unit and any socket unit, effective configuration from `sshd -T`, active include/drop-in and `Match` behavior, actual SSH listener, and `sshd -t` result. Reconcile configured ports with socket-activated and observed listeners. When supported, evaluate the effective configuration for the real connection context without printing its username or address. Do not print usernames, addresses, keys, or unrelated ports.
3. Inspect Fail2ban package/service state, loaded jail names, the `sshd` jail's effective retry/time values, configuration test result, and firewall action compatibility. Never print banned-IP lists or matching log lines.
4. Resolve the one active firewall controller from UFW, nftables, firewalld, or another manager. Record base policies, stateful/loopback handling, IPv4/IPv6 support, and map each public listener to its owning service without exposing unrelated addresses in commentary.
5. Check `unattended-upgrades`, APT periodic settings, enabled timers, automatic-reboot policy, time synchronization, and whether the OS release still receives security support. Use current distribution documentation for lifecycle claims.
6. Classify each component as equivalent, supported but missing, conflicting/ambiguous, or unsupported before mutation.

## OpenSSH baseline

When the public-key-only probe passed, prefer a dedicated drop-in and preserve any stricter compatible setting. OpenSSH generally uses the first obtained value for a keyword: inspect the real include order and `Match` scope, and place the drop-in where its settings actually take effect rather than assuming a high numeric filename overrides earlier values. Do not edit a vendor file when a working include directory exists. On an existing host, if another interactive account or an authentication-related `Match` block could depend on password or keyboard-interactive login, obtain confirmation before disabling those methods globally. The intended effective minimum is:

```text
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitEmptyPasswords no
PermitRootLogin prohibit-password
MaxAuthTries 3
LoginGraceTime 30
```

`PermitRootLogin prohibit-password` still permits a root public key; do not change it to `no` unless a separate non-root sudo key login has already been verified and the user explicitly requested that change. Do not change SSH ports, users, host keys, authorized keys, `AuthenticationMethods`, forwarding, ciphers, MACs, or key-exchange policy in this baseline.

Before reload, create a unique backup, or record that the dedicated file did not previously exist, then validate the complete effective configuration with `sshd -t` and keep the original SSH control session open. Reload rather than restart OpenSSH. Verify the intended values with `sshd -T` for the real connection context and open a second independent key-only SSH connection with connection sharing disabled. On failure, restore the backup or remove only the newly created dedicated file through the original session, reload, and prove recovery.

## Fail2ban for SSH

Use the distribution package, not a source or pip installation. If an active `sshd` jail already passes validation and protects every effective SSH port, preserve it. Otherwise create a narrowly scoped `.local` file under `jail.d` rather than editing distributed `.conf` files.

Derive every SSH port by reconciling effective `sshd` configuration, systemd socket activation, and observed listeners; never assume port 22. Stop on an unresolved mismatch. Select the log backend from the actual distribution log source. Use the packaged `sshd` filter and firewall action, with these conservative defaults only when the user has no existing values:

```text
enabled = true
maxretry = 5
findtime = 10m
bantime = 1h
```

Do not add the current client address to a permanent allowlist. Do not create an Xray/REALITY jail or trigger deliberate failed logins: Fail2ban protects SSH, while exact-SNI routing protects REALITY fallback traffic.

Back up any replaced local file, or record that the dedicated file was newly created, and record the prior service enabled/active state. Run `fail2ban-client -t` before activation, then enable or reload the service and require `fail2ban-client ping` plus a healthy `sshd` jail with the intended effective values. If activation fails, restore the local configuration or remove only the newly created dedicated file, and restore the previous service state. Do not uninstall a newly installed package automatically.

## Minimum host firewall

Never mix firewall managers. Preserve an equivalent active policy. On a clean fresh host, use the distribution-appropriate supported manager: UFW on Ubuntu, or nftables on Debian when no other controller owns Netfilter. The outcome must:

- allow loopback and established/related traffic;
- reject or drop invalid traffic;
- preserve necessary IPv4 ICMP and IPv6 ICMP behavior;
- preserve DHCPv4/DHCPv6 and other provider-required control traffic when the host uses it to retain its addresses or routes;
- allow every effective SSH TCP port before activation;
- allow only the selected Xray TCP port in addition to confirmed management services;
- default-deny unsolicited inbound and forwarded traffic while allowing ordinary outbound traffic;
- cover every enabled public address family.

On an existing server, an active equivalent firewall is validation-only. If it is absent or permissive, apply a default-deny policy without another question only when the only confirmed public listeners are SSH and the selected standalone Xray inbound. Otherwise present the exact allowlist and wait for confirmation. Provider security groups remain outside this skill.

Back up persistent configuration and record the prior enabled/active state. Use the manager's dry-run or syntax test before activation. Never flush an existing ruleset or delete unrelated rules. Keep the original SSH session alive and arrange a bounded rollback path before a reachability-changing action. After activation, require a second key-only SSH connection and the authenticated Xray end-to-end test; restore the prior policy if either fails.

## Automatic security updates and time

On Debian or Ubuntu, use the distribution `unattended-upgrades` package and vendor origin policy. Preserve an equivalent working setup. Otherwise use a later APT drop-in rather than editing the vendor configuration, enable periodic package-list refresh and unattended security upgrades, and explicitly keep automatic reboot disabled. Do not add third-party repositories, run a full upgrade, perform a release upgrade, or reboot.

Validate effective APT settings and run `unattended-upgrade --dry-run` when supported. Require an enabled periodic timer. Preserve a recognized working time service; if none is installed, use the distribution-provided systemd time-synchronization service without adding a third-party source. Never replace or run two time daemons concurrently, and require a synchronized clock before completion.

## Completion and reporting

Validate each component independently and retain separate backups so one failure does not require guessing which change caused it. Report effective security outcomes, package/service state, exact files changed, backup paths, second-connection results, Xray end-to-end results, and any provider-side or unsupported gaps. Do not report raw logs, addresses, keys, or ban lists.

Official references:

- <https://github.com/fail2ban/fail2ban/blob/master/man/jail.conf.5>
- <https://github.com/fail2ban/fail2ban/blob/master/man/fail2ban-client.1>
- <https://man.openbsd.org/sshd_config>
- <https://documentation.ubuntu.com/server/how-to/security/firewalls/>
- <https://documentation.ubuntu.com/security/security-updates/>
- <https://manpages.debian.org/bookworm/unattended-upgrades/unattended-upgrades.8.en.html>
