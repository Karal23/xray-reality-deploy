# Fresh deployment runbook

Use this only when the user explicitly requested full deployment on a new ordinary server whose SSH host or alias already works locally. Read `host-security.md`; the complete secure flow requires a supported Debian or Ubuntu systemd host unless the user explicitly accepts Xray-only deployment.

## Preflight

1. Use only the exact SSH host or alias supplied by the user. Require noninteractive SSH with normal host-key verification. If it fails, stop; do not repair or weaken SSH.
2. Determine whether the session is root or has an already-authorized noninteractive sudo path. Never request, capture, or embed a password.
3. Inspect OS, architecture, init system, virtualization/container context, time synchronization, DNS, disk space, current Xray installation, effective systemd units, active listeners, OpenSSH, Fail2ban, automatic updates, and firewall state.
4. Require a systemd Linux host not managed by a server panel, container runtime, or orchestration layer. Require Debian or Ubuntu for automatic host-baseline mutation. If the distribution is unsupported, stop before mutation and ask whether the user accepts an Xray-only deployment.
5. If Xray or a REALITY inbound already exists, stop and ask whether the user wants existing-node mode; do not reinterpret full deployment as permission to overwrite it.
6. When the user did not choose a port, use TCP 443 without another question if it is free. Validate the public endpoint supplied by or resolved from the SSH target; ask for the public address or domain only when no usable endpoint can be established. If 443 is occupied, stop and ask for a different port rather than displacing the listener.
7. Run the target-selection workflow. In ordinary full-flow mode, use the default `www.intel.com:443` without an extra confirmation only if all available pre-install checks pass. If it fails or the user requested comparison, obtain a target choice before mutation.

## Install Xray

Use the current stable release through the official `XTLS/Xray-install` project. Download the installer to a unique private temporary directory, confirm its URL and repository provenance, record the downloaded script checksum for the run, and execute that file rather than piping a remote response directly into a shell. Do not request beta mode. Remove the installer temporary directory afterward.

After installation, discover rather than assume:

- Xray binary path and version;
- systemd unit name and `ExecStart`;
- config file or config directory actually loaded;
- service account and required file ownership.

Require the resulting service to load one explicit config file. If installation unexpectedly produces `-confdir`, multiple config inputs, a container, or a panel-owned runtime, stop without writing the REALITY config.

After Xray is installed, rerun the selected target with the installed `xray tls ping`. A pre-install probe is not sufficient for activation. Stop if this mandatory check fails.

Official installer: <https://github.com/XTLS/Xray-install>

## Generate configuration

Generate a new UUID, x25519 private/client-password pair, and nonempty random short ID using the installed Xray and a cryptographically secure random source. Do not put generated secrets into shell tracing, process arguments when avoidable, shared temporary paths, or commentary output.

Create the smallest configuration that supplies:

- VLESS inbound on the confirmed public port;
- `decryption: none`;
- one authorized client using `xtls-rprx-vision`;
- `network: raw` and `security: reality` using syntax supported by the installed stable version;
- confirmed exact `serverNames`;
- a REALITY target pointing to a free loopback filter port;
- REALITY `xver: 0`;
- loopback-only `dokodemo-door` filter whose actual address and port are the confirmed original target;
- TLS sniffing with `destOverride: ["tls"]` and `routeOnly: true`;
- a normal direct outbound and blackhole outbound;
- the two anti-abuse routing rules before unrelated routing rules.

Do not add empty server names, fallback rate limits, geodata rules, DNS overrides, extra users, extra protocols, or system tuning unless requested.

Use a loopback port such as 4431 only if it is free. The port number itself is not a security control; binding it exclusively to loopback is.

Set permissions so only root and the effective Xray service identity can read secrets. Use the packaging convention when it already provides that property; otherwise use mode `0600` owned by the effective service identity. Do not make the config world-readable.

## Activate safely

1. Create a private staging subdirectory on the same filesystem as the active explicit config. Put the candidate inside it as `config.json`; never leave another loadable `.json` beside an active config set.
2. Run the installed version's supported config-test command against that explicit staged file.
3. Create a unique timestamped backup of the installer-created active config, outside any `-confdir` loading set, immediately before replacement. Preserve it with secret-safe permissions.
4. Set intended ownership and mode on the staged file, then atomically replace only the active explicit config.
5. Restart the discovered Xray unit and inspect status, restart count, process count, listeners, and new journal entries.
6. If activation or health validation fails, restore the backup, restart the prior config, verify recovery, and stop. Do not uninstall Xray automatically.
7. Remove the private staging directory and any non-backup temporary artifacts.

## Apply the minimal host baseline

Run `host-security.md` as part of the full flow. Verify an independent public-key SSH connection before changing SSH authentication. Apply and validate the SSH drop-in, Fail2ban `sshd` jail, unattended security updates, and time synchronization independently. Configure the firewall only after both the effective SSH port and Xray public port are known and allowed.

Keep the original SSH control session alive while changing SSH or firewall state. Each component needs its own backup and rollback. If a host-baseline component cannot be activated safely, restore that component and stop without uninstalling Xray automatically; report that the complete secure flow did not pass.

## Validate and hand off

Run the full completion gate in `SKILL.md`. Use a real temporary Xray client with a local SOCKS inbound and an HTTPS `204` endpoint. Keep its directory mode `0700`, config mode `0600`, pass secrets through the config rather than process arguments, install a cleanup trap before starting it, and test the node's actual public path rather than only loopback.

Remove temporary configs and processes. Provide the user with:

- server address and port;
- UUID and flow;
- selected SNI;
- current client field name for the x25519 client password/public key;
- short ID and fingerprint recommendation;
- generic connection fields and a standard VLESS URI when practical;
- backup path, service status, validation results, and residual exact-SNI fallback risk;
- SSH effective settings, Fail2ban jail state, firewall manager/policy, automatic-update state, and the backup paths for each changed host component.

Describe the result as a validated Xray REALITY deployment with a minimal host-security baseline, not as a comprehensive host audit or proof that the server cannot be compromised.

Never include the server private key in a client configuration.

Do not install or configure v2rayN, Shadowrocket, sing-box, Mihomo, mobile apps, browser extensions, or any other user client. Client-specific import or troubleshooting is a separate task.
