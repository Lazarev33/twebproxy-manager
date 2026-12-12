# TWebProxy Manager 0.9.0-rc3

## Everyday administration

Run `sudo twebproxy`. The dashboard shows each configured hostname, infrastructure health, selected transport, and the lifetime of the served HTTPS certificate when available. Check certificate trust and renewal details in **Website and HTTPS**. Use **Connections and profiles** to show an existing link or manage access. Keep proxy links private.

Under **Foreign Nodes / Bridge**, use **Refresh status** to check the data tunnel, backend TCP, remote administration and watchdog separately. Use **Technical Bridge details** for raw results and service-state evidence. A failed management check can coexist with a responsive Telegram data path. If backend and data tunnel remain healthy, refresh status before taking any action on the tunnel. Reconnect, switching, repair, removal and forwarding key rotation can interrupt current client streams.

- **Diagnostics & Logs → Logs and report bundles → Create a sanitized support bundle** includes recent bounded history, selected Bridge state and management error categories. Review it before sharing because hostnames, addresses, ports and service metadata can remain.
- The private report prompts before collection and may contain proxy secrets. Keep it on a trusted host.
- Statistics distinguish currently observed sessions/streams, cumulative relay bytes and CPU time, current relay memory, and service uptime. Rates without a verified sample and unavailable backend counters stay unavailable.

## Upgrade an installed RC2 Bridge without changing transport

On Entry, obtain the full runtime distribution and verify its SHA-256 against the independently approved value. Use the complete-distribution installer:

```sh
sudo twebproxy manager-update --archive /absolute/path/twebproxy-manager-distribution.tar.gz \
  --sha256 APPROVED_RUNTIME_SHA256
sudo twebproxy foreign-node status
```

RC3 changes the Entry Manager and controller. The RC2 agent executable is byte-identical. Both hosts keep their enrolled digest, configuration, restricted credentials, selected transport and running backend. An independent local Manager on Exit can be updated separately when its own maintenance scope permits it. The numeric state schema stays `0.9.0`, while the release label advances to `0.9.0-rc3`.

Record the `backup_id` from `UPDATE_SUCCESS`. To revert use `sudo twebproxy manager-rollback BACKUP_ID`, then check `foreign-node status`. This path applies to an active SSH Bridge and takes the installed agent compatibility check. Keep recovery materials. RC1 agents still need the documented coordinated RC1-to-RC2 upgrade before installing RC3.

## What the management retry covers

RC2 gave up after one interrupted management establishment. RC3 retries transient TCP, handshake and authentication-transport failures up to three connection attempts with short backoff. An observed incompatibility, host identity mismatch or rejection of credentials is definitive for that invocation. An observational status RPC can reopen a lost channel once. The controller does not resubmit a remote mutation after a lost response. The separate forwarding daemon, SSH data key, watchdog and agent are unchanged.

The reported live reboot error identifies a failure during SSH establishment. The original disconnect could not be tied to a specific server log entry. Exit recorded routine pre-authentication errors and some MaxStartups events over its current boot, without evidence connecting any event to the reported attempt. A subsequent status call succeeded. RC2 Reconnect restarted the data tunnel and then made a fresh status request; it had no mechanism to repair the independent management session. The timing alone cannot establish causation.

[Security](SECURITY.md) · [Bridge operations](SSH-BRIDGE.md) · [Distribution updates](DISTRIBUTION-UPDATES.md)
