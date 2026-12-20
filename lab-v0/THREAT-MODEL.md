# LGD Lab Docker pilot — threat model & hardening register

**Date:** 2026-12-21  
**Status:** pilot / not a production multi-tenant sandbox. This page is a threat model and a checklist, not a certification.

## Scope and actors

| Thing | Assumption |
|---|---|
| Operator / host | Trusted for this pilot. The host can control Docker and can change the test source. |
| Docker daemon | Trusted. Daemon access is root-level on the host; a compromised daemon is out of this boundary. |
| Request | Untrusted input (JSON from a stranger). Validated; it must not choose a path or command. |
| AITB source | A local checkout supplied by the operator. Read-only in the container; not proven clean by this run. |
| Image | Derived sandbox image pinned by content ID `sha256:0e638a7b…aedbc` (loaded from release archive sha256 `15e601…fe56`). Built from official base `python:3.13-alpine@sha256:2daf…a06e` plus busybox/busybox-binsh 1.38.0-r13. `--pull=never`. |
| Workload | Only the allowlisted AITB presets `demo` / `selftest`; arbitrary presets are refused unless the operator explicitly sets `--allow-any` for local trusted use. |

## Threat → control

| Threat | Control in this pilot | Residual / not claimed |
|---|---|---|
| preset string injects a command/argument | regex `^[A-Za-z0-9_.-]+$`, cannot start with `-`; allowlist | no fuzzing proof of the whole request parser |
| read or modify host files | mount only `<AITB_SRC>:/src:ro`; container root is `--read-only`; writable dirs are size-limited tmpfs | a future bug in a new mount would void this |
| write to `/src`/rootfs | `--read-only`, source `:ro`, `PYTHONDONTWRITEBYTECODE=1`, output in `/work/runs` | not an integrity proof of source content |
| exfiltrate over network | `--network=none`, `--ipc=none` | Docker's `none` is a config claim; no independent packet capture |
| privilege escalation | uid `65534:65534`, `--cap-drop ALL`, `no-new-privileges:true`, default seccomp left enabled | host kernel / Docker escape is out of scope; seccomp is not tuned or audited |
| fork bomb / memory / CPU starvation | `--pids-limit 64`, `--memory 256m --memory-swap 256m` (256 MB total; no extra swap), `--cpus 1`, `--ulimit nproc=64:64`, `--ulimit nofile=256:256`, wall-clock timeout | no host-wide user quota; no sustained stress proof |
| disk fill | `/work` tmpfs 64 MB, `/tmp` tmpfs 16 MB, root read-only | output volume growth within tmpfs not quota-tested at 64 MB |
| stale or swapped image | default is a full `sha256:` image ID from the release archive; archive sha256 verified in CI; `--pull=never`; unpinned tag override raises | no registry signature attestation / signed SBOM; source-to-image provenance is release notes + recipe, not an OCI attestation |
| arbitrary test code / unexpected preset | `demo`/`selftest` allowlist; no `test_design` execution | `--allow-any` exists for a trusted local operator; do not expose it as a service |
| info leak via environment | small explicit env only (`PYTHONDONTWRITEBYTECODE`, `PYTHONUNBUFFERED`, `AITB_RUNS`) | Docker daemon environment/host secrets are outside this check |
| noisy output / hang | subprocess timeout (container timeout +30s), response caps items to 10 and verdict to 200 chars | no hostile-output fuzzing; not a serving boundary |

## Concrete defaults

```
docker run --rm --pull=never --network=none --ipc=none --read-only
  --tmpfs /work:rw,nosuid,nodev,size=64m
  --tmpfs /tmp:rw,nosuid,nodev,size=16m
  --cap-drop ALL --security-opt no-new-privileges:true
  --pids-limit 64 --memory 256m --memory-swap 256m --cpus 1
  --ulimit nofile=256:256 --ulimit nproc=64:64
  -u 65534:65534
  -v <AITB_SRC>:/src:ro -w /work
  sha256:0e638a7bb497ad2f6bbcfc65b5a639fb32f0db1a6ae68a89ce8f89adf15aedbc
```

OSV history on 2026-12-21: Debian slim 35 → 21 matches; official Alpine base 4 busybox matches. The runnable image above upgrades busybox/busybox-binsh to 1.38.0-r13 (all four had fixed versions) and its 28-package Alpine:v3.25 querybatch returns **0 matches**. AITB demo/selftest and sandbox probes pass. This is a match count, not severity or exploitability judgement. Re-pin deliberately; do not go back to a tag or unverified local build.

## Supply-chain checklist (partial, not a badge)

- [x] official image pinned by digest in the default launch path
- [x] `--pull=never` so a run uses the pinned local digest, not a moving tag
- [x] unpinned `LAB_DOCKER_IMAGE` override rejected before run
- [x] AITB source read-only inside the container
- [x] no new privileges, all capabilities dropped, non-root uid
- [x] network and IPC disabled
- [x] memory / CPU / pid / open-file limits
- [x] negative-control unit test for unpinned image and command flags
- [ ] independent registry signature / provenance verification (not done)
- [~] partial inventory: 28 apk entries + Alpine:v3.25 OSV querybatch **0 records on the patched image ID** (official base had 4 busybox); earlier Debian:13 screens were 35 then 21 — no full signed SBOM or exploitability triage
- [ ] custom seccomp/AppArmor profile tuned and tested (not done; default left enabled)
- [~] one bounded container-side TCP probe returned `network_connected=false` (2026-12-21); independent observation/egress proof still not done
- [~] repeated cycles passed: 50 cycles (2.219s) and a separate 1000-cycle run (15,000 forks, 44.427s), both 0 errors / 0 OOM kills — hours-long sustained stress not done

## Boundaries

- This is **not** a hardening certificate or a claim that arbitrary code is safe to run.
- The container still runs on a trusted Docker daemon; Docker daemon access is root-level.
- Single trusted operator only; not a multi-tenant service.
- Future changes to `lab_runner.docker_command()` must keep the negative-control tests; if a flag is removed, that is a policy change, not an implementation detail.

## Observed boundary probes (2026-12-21)

`python lab-v0/sandbox_probes.py --json` runs inside the same `docker_base_args()`
hardening (no AITB source mount). Observed:

| Check | Observed |
|---|---|
| external TCP connect to 1.1.1.1:443 | **failed** (`network_connected=false`) |
| write `/etc/lab-probe` | **blocked** (OSError) |
| write `/work/lab-probe` | **works** (tmpfs is intentionally writable) |
| uid / gid | `65534 / 65534` |
| `NoNewPrivs` | `1` |
| `CapEff` | all zero |
| `Seccomp` | `2` (filter mode; Docker default profile — not a custom audit) |
| `RLIMIT_NOFILE` | soft/hard `256` / `256` |
| cgroup memory.max / pids.max / cpu.max | `268435456` / `64` / `100000 100000` |

All eight scripted expectations passed. This is a narrow, container-side probe:
it is not a packet capture, not a kernel-escape test, not a sustained stress test,
and not an independent audit.

## One-shot resource-limit probes (2026-12-21)

`python lab-v0/sandbox_resource_probes.py --json` runs three separate containers with the same flags:

| Probe | Observed | Result |
|---|---|---|
| disk | wrote 67,108,864 bytes into `/work` then `errno=28` (ENOSPC) | tmpfs 64m enforced |
| memory | 300 MB touched pages under `--memory 256m` → **exit 137** (OOM kill) | memory limit enforced **only after** adding `--memory-swap 256m`; before this, default swap left a 256MB+256MB = 512MB envelope and 300MB fit |
| pids | 63 children spawned then `errno=11` (EAGAIN) under pids-limit 64 | pids limit enforced |

This found a real hardening bug in our earlier flag set: `--memory 256m` alone did not cap the memory+swap envelope at 256MB. `--memory-swap 256m` fixes it. The resource probes are one-shot, finite tests, not a sustained stress test.

## Short repeated resource cycles (2026-12-21)

`python lab-v0/sandbox_stress_probes.py --cycles 50 --json` ran 50 consecutive cycles inside one hardened container: 32MB touched allocation + GC, 4MB write/delete in `/work`, and every other cycle 30 forked children (25×30 = 750 forks). Observed: **0 errors, elapsed 2.219s, max `memory.current` 10,944,512 bytes, memory.peak 44,490,752 bytes, memory events oom_kill=0, work_used=0 after each cycle**. A Docker integration test runs 3 cycles. This is a short repeated soak, not a long-duration stress test.

A separate `--cycles 1000 --json` run passed: **0 errors, 15,000 forks, elapsed 44.427s, max `memory.current` 11,108,352 bytes, memory.peak 44,691,456 bytes, oom_kill=0**. Still a finite ~44s soak, not an hours-long stress test.
