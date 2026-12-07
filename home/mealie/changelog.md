# Changelog

Every change to the Mealie deployment, in order, with the evidence that it worked. Newest at
the bottom. See [README.md](README.md) for the current state.

## 2026-11-03 — area created, nothing deployed

Wrote the manifests and the setup procedure. Nothing exists at Infomaniak yet: no project,
cluster, DNS record or certificate. Nothing has been applied to a cluster, so nothing is
verified against a running system.

Versions picked (latest stable that day, from the GitHub releases API): Mealie v3.30.0
(2026-10-31), Traefik Helm chart 42.3.0 (2026-11-03, Traefik v3.7.17), cert-manager v1.21.3
(2026-10-23). The registries themselves (ghcr.io, quay.io) were blocked from the sandbox, so
the image and OCI chart pulls are untested.

Checked in upstream source rather than assumed:

- Mealie's entrypoint (`docker/entry.sh` at v3.30.0) skips its usermod/chown/gosu step when
  started directly as `$PUID` (911 by default), so `runAsUser: 911` works without root. All of
  Mealie's writes go under `/app/data` (`mealie/core/settings/directories.py`).
- Mealie's default admin (`changeme@example.com` / `MyPassword`) is hard-coded
  (`_DEFAULT_EMAIL`/`_DEFAULT_PASSWORD`, private settings), hence the split between `k8s/app/`
  and `k8s/`.
- Traefik v3.7.17: an Ingress's router takes TLS only from annotations, not from
  `spec.tls` (`pkg/provider/kubernetes/ingress/kubernetes.go`); the redirect middleware
  passes the request through when the target URL equals the request URL
  (`pkg/middlewares/redirect/redirect.go`). The entrypoint-wide redirect's router gets
  priority `MaxInt-1` (`pkg/config/static/entrypoints.go`), which would win over
  cert-manager's challenge router.
- cert-manager v1.21.3's HTTP-01 solver pods are non-root, RuntimeDefault seccomp, no
  capabilities (`pkg/issuer/acme/http/pod.go`), so they pass the `mealie` namespace's
  `restricted` Pod Security level.

## 2026-12-07 — installed as a Home Assistant add-on; API access planned

Guillaume installed Mealie as an HA add-on (`a0d7b954_mealie`, ingress at
https://home.ledcom.fr/a0d7b954_mealie). The Infomaniak cluster was never created; that plan
is on hold.

Checked from the sandbox: the ingress URL answers 200 on `home.ledcom.fr:443`. Ports 8123 and
9925 on `home.ledcom.fr` fail (proxy 502), and `192.168.20.60` is not on the nono allowlist
(proxy 403). So there is no API path for a Mealie token yet. Decided: a LAN host port on the
add-on behind `mealie.home.ledcom.fr`, with a non-admin `claude` Mealie user's token, rather
than an HA long-lived token through ingress. Mealie runs next to KitchenOwl for now. Steps in
README.md, "API access from the sandbox". Nothing of it is done or verified yet.

**Token (2026-12-07):** the first `secret-tool store` ran in the IDE's terminal and saved the
token outside the GNOME keyring (`[no path]`). nono, which reads the real keyring, said
`Secret not found in keystore: mealie_token`, also in a plain `nono run --env-credential-map`
on the host. Stored again from a normal terminal: entry `[/19]`, `service = nono`,
`username = mealie_token`, in the `login` collection next to KitchenOwl's `[/18]`. Not yet
checked from inside the sandbox.

**API access verified (2026-12-07, after a Claude restart):** `MEALIE_TOKEN` is set in the
sandbox. `GET /api/app/about` gives `v3.29.0`, not v3.30.0 as the Kubernetes plan pinned.
`GET /api/users/self` gives `claude`, household `Family`, group `Home`, `admin` false,
`canOrganize` true, the other `can*` false. Shopping lists, meal plans, recipes, foods and
units all list with `total 0`. Write check: created a shopping list `claude-test` and
deleted it (HTTP 200).
