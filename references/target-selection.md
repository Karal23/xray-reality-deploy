# Target and SNI selection

Run target assessment from the server being configured because DNS answers and network latency vary by location. This reference selects a server-side camouflage target; it does not inspect or configure the user's client application.

## Candidate set

Keep probing bounded and intentional; do not scan address ranges or the public internet.

For fresh full-flow mode, build candidates from, in order:

1. a target explicitly supplied by the user;
2. the default `www.intel.com:443` when no target was supplied;
3. other domains supplied by the user;
4. at most five additional well-known public HTTPS domains selected at run time only when the default fails or the user asks for comparison.

For harden-only mode, probe only the existing external target and SNI. Do not build alternatives.

Do not maintain a large static target list. Domain behavior, censorship status, certificates, CDN placement, and redirects change. If adding comparison candidates, verify their current public behavior and explain why they were included. Avoid a domain known to be blocked for the user's client region, a login- or account-specific site, or a site whose use would be misleading.

## Mandatory checks

Probe from the server and reject a candidate when any mandatory item fails:

- DNS resolution succeeds;
- every resolved address intended for the connection is globally routable; reserved, private, documentation, or Fake-IP ranges invalidate the probe environment;
- TCP port 443 is reachable;
- certificate validation succeeds for the intended SNI;
- every repeated probe negotiates TLS 1.3 and ALPN `h2` consistently;
- the HTTP root check completes and the domain is not merely a redirect to a different hostname;
- `xray tls ping <host>` succeeds when the installed Xray provides that command;
- the hostname is one of the certificate names accepted by the target.

Use `scripts/probe_reality_targets.py` for consistent DNS, TLS, ALPN, redirect, latency, and optional `xray tls ping` evidence. `PRECHECK` means ordinary TLS checks passed but Xray was unavailable; it is sufficient only before a fresh installation. Rerun after installing Xray and require `PASS` before writing the active configuration. Confirm important results with the installed Xray and ordinary TLS tooling rather than relying on the script's label alone.

## Advanced discovery

When the user explicitly asks for same-ASN, IP-range, or certificate-domain discovery, the official [XTLS/RealiTLScanner](https://github.com/XTLS/RealiTLScanner) may be used after reviewing its current instructions and source provenance.

This is opt-in only:

- present the exact domain, IP, or CIDR scope and concurrency before running it;
- obtain confirmation for IP/CIDR scanning even when node deployment itself was already authorized;
- prefer running broad discovery from the user's local environment, because the official project warns that cloud/VPS scanning can trigger provider flags;
- never derive and sweep the server provider's whole prefix automatically;
- use low concurrency and stop after enough credible candidates are found;
- treat discovered certificate domains as candidates, then rerun the mandatory hostname, redirect, latency, and `xray tls ping` checks from the server;
- require target confirmation after discovery; never write the top scanner result directly into production.

Ordinary deployment does not need advanced discovery. The bounded hostname probe is the default.

## Ranking signals

For candidates that pass all mandatory checks, prefer:

- lower median handshake latency from the server;
- an endpoint topologically close to the proxy server or plausibly in the same ASN;
- TLS behavior that is stable across repeated probes;
- X25519MLKEM768 support reported by current `xray tls ping`;
- no dependence on a broad shared CDN when another equally suitable choice exists;
- an uncommon but credible target rather than a target selected solely because many tutorials use it.

Same-ASN or CDN ownership cannot be proven from latency alone. If it materially affects the recommendation, use current authoritative registration/provider information and label any topology conclusion as an inference. Do not send the user's node IP to arbitrary target-discovery services unless the user authorizes that disclosure.

## Confirmation presentation

When the default fails or the user requested comparison, show a compact table:

| Candidate | Mandatory checks | Median handshake | Redirect | PQ support | Shared-CDN concern | Recommendation |
|---|---|---:|---|---|---|---|

In fresh full-flow mode, `www.intel.com` is the documented default and needs no additional confirmation when it passes every mandatory post-install check. Ask the user to confirm when selecting any automatically discovered replacement. A target explicitly named in the current request counts as selected but must still pass.

In harden-only mode, keep the existing target/SNI. Changing it is outside that mode and requires a separate request because every client configuration must also change.

## Anti-abuse implications

The fallback filter should allow the exact confirmed `serverNames` and connect to the confirmed original target. Shared CDN use is no longer an arbitrary-SNI relay after exact filtering, but the exact allowed hostname and every HTTPS path beneath it remain reachable by authentication-failed clients.

Do not claim that target scanning eliminates blocking or traffic theft. It only improves target suitability at the time and location tested.

Official references:

- <https://xtls.github.io/config/transports/reality.html>
- <https://github.com/XTLS/REALITY/blob/main/README.en.md>
- <https://github.com/XTLS/Xray-examples/tree/main/VLESS-TCP-REALITY%20(without%20being%20stolen)>
- <https://github.com/XTLS/RealiTLScanner>
