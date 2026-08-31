# Existing REALITY hardening runbook

Use this when the user requested hardening, or a read-only audit followed by hardening, for an existing standalone Xray REALITY node. This file controls the Xray transformation; also read `host-security.md` unless the user explicitly requested Xray-only hardening.

A combined audit-and-harden request authorizes the changes in this runbook and the low-risk baseline changes in `host-security.md`. Keep discovery read-only. The host firewall still requires confirmation when an existing server has unclassified public listeners or enabling default-deny would change reachability. Mention of a third-party or one-click installer is not by itself a reason to mutate or stop: classify the runtime from evidence.

## Discover and assess

1. Use only the exact preconfigured SSH host or alias supplied by the user. Require noninteractive SSH with normal host-key verification. If it fails, stop; do not repair or weaken SSH.
2. Resolve the actual Xray unit including drop-ins, binary, version, effective `ExecStart`, config input, service user, listeners, and log source. Inspect referenced environment-file locations without printing their values.
3. Require one host-managed systemd Xray service loading one explicit config file. Stop after a read-only report if a panel, Docker/Podman/LXC, generated config, `-confdir`, or multiple `-config` inputs own the runtime. Do not edit the controller's output.
4. Parse the active JSON or JSONC structurally with a compatible parser. Do not use filename guesses or regex replacement. If comments cannot be preserved safely, stop before mutation.
5. Identify inbounds whose `streamSettings.security` is `reality`. Require exactly one unless the user explicitly identifies one; otherwise stop.
6. Record a sanitized structural summary: inbound tag, listen address, public port, network, target/dest, server-name count, `xver`, filter status, outbound tags, routing-rule order, permissions, and service health. Never print credential values.
7. If the REALITY target is already loopback, trace its referenced inbound and routing rules first. When they form an equivalent exact-SNI filter, make no change and proceed to validation. When they are partial, conflicting, or owned by another fallback chain, stop and report the structure.
8. For an unprotected inbound, require a normal external hostname-and-port target, nonempty hostname `serverNames`, and `xver` absent or `0`. A local/Unix target, IP/no-SNI mode, nonzero `xver`, or another fallback chain is outside this hardening profile; stop rather than silently changing its semantics.
9. Probe the existing external target from the server and validate it with installed `xray tls ping`. Keep the existing target and SNI. Do not propose or scan for a replacement in harden-only mode.

Before mutation, classify the node as already protected, supported and unprotected, or unsupported, and separately report unresolved provenance or credential-exposure concerns. Familiar paths and version output do not prove that a third-party installer or binary is trustworthy. This runbook cannot detect past secret disclosure or host compromise and does not evict anyone holding valid client credentials. Apply the exact-SNI control when supported and authorized, but never present it as remediation for those separate risks.

## Apply the smallest structural change

For the selected REALITY inbound:

1. Preserve the original external target host and port.
2. Allocate a free loopback-only filter port.
3. Add one uniquely tagged `dokodemo-door` inbound bound to `127.0.0.1`, targeting the original host and port over TCP, with TLS sniffing and `routeOnly: true`.
4. Change only the REALITY `target`/`dest` value to the loopback filter address, using the field convention already present, and ensure REALITY `xver` remains `0`.
5. Prepend routing rules that:
   - match the filter inbound and each nonempty intended server name using `full:<name>`, then use the existing direct outbound;
   - match all remaining traffic from the filter inbound, then use the existing blackhole outbound.
6. Reuse existing direct and blackhole outbounds when their semantics are correct. Add only a missing outbound needed for these rules.

An empty `serverNames` entry is outside this hardening profile because exact-SNI filtering rejects no-SNI fallback and could break clients. Stop without changing it.

If an equivalent filter already exists, validate it and make no duplicate change. If a partial or conflicting filter exists, explain the exact conflict before replacement.

During the Xray transformation, preserve clients, UUIDs, private keys, short IDs, flow, public port, target/SNI, logging, authenticated-traffic sniffing, DNS, unrelated inbounds/outbounds/routes, file ownership, firewall, and service-unit settings. Do not install or upgrade Xray in existing-node mode. Host-baseline changes are separate, explicitly bounded by `host-security.md`, and must not be mixed into the Xray config transaction.

## Stage, activate, and roll back

1. Create a private staging subdirectory on the same filesystem as the active explicit config. Put the transformed file inside it as `config.json`; do not place an extra loadable `.json` beside the active config.
2. Run the installed Xray's config-test command against that explicit staged file.
3. Create a unique timestamped backup outside any loadable config set immediately before replacement, and retain secret-safe permissions.
4. Set the original owner and mode on the staged file, atomically replace only the active explicit config, and restart only Xray.
5. Check service state, restart count, process count, public and loopback listeners, and journal entries since restart.
6. On any activation or health failure, restore the backup, restart the prior config, verify recovery, and stop.
7. Remove the staging directory and all non-backup temporary artifacts.

## Behavioral validation

From a path that reaches the public listener:

- connect without REALITY authentication using the exact allowed SNI; require a valid TLS response from the original target;
- repeat with a different SNI and require handshake/connection failure;
- verify structurally that the exact-SNI allow rule precedes a catch-all blackhole rule scoped to the filter inbound. Do not claim the wrong-SNI test proved cross-CDN blocking unless the same alternate SNI was first confirmed to work directly against the original target endpoint;
- create a temporary authenticated REALITY client from the existing server credentials without printing them, connect to the public listener, and fetch a neutral HTTPS `204` endpoint. Keep temporary directories at `0700`, configs at `0600`, put secrets only in the config, and install cleanup before starting the process;
- ensure temporary processes and files are removed.

Finally rerun the active config test and health checks. Report what changed and the remaining ability to access arbitrary HTTPS paths under the exact allowed SNI.

## Apply and validate the host baseline

Unless the user requested Xray-only hardening, run `host-security.md` as a separate transaction after the Xray structure is classified. An equivalent existing SSH, Fail2ban, firewall, or update control should be validated and preserved rather than duplicated. Roll back only the failed host component, then rerun the Xray authenticated path because firewall changes can affect it.

Do not configure or troubleshoot the user's desktop/mobile client application in this mode.
