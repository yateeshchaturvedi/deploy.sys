# `@deploy.sys` — 30-Day Instagram Reels Master Calendar (150 Reels)

- **Cadence:** 5 Reels/day across 30 days = **150 unique Reels**
- **Daily Slots:** `09:00` Visual Architecture · `12:00` Sev-1 Interview Quiz · `15:00` Deep Production Fix (Terminal Demo) · `18:30` Real Outage / Cloud Mistake Story · `21:00` Contrarian Take / 2026 Infra Trend
- **Deduplication:** Verified **0 collisions** against all 56 prompt-excluded topics AND 32 additional previously posted topics in `content/history.json` (88 total excluded IDs).
- **Schema:** Strict Phase-2 JSON arrays saved per day in `day_01.json`–`day_30.json` and merged into `all_150_reels.json`.
- **Validation:** Run `python content/reels_30_day_plan/validate_plan.py` to re-verify all 150 Reels.

## Pillar Distribution

| Pillar | Reels |
| :--- | ---: |
| KUBERNETES | 21 |
| LINUX & SRE | 20 |
| NETWORKING | 19 |
| DEVSECOPS | 17 |
| SYSTEM DESIGN | 16 |
| FINOPS & CLOUD | 15 |
| AI INFRA | 10 |
| CI/CD | 9 |
| CONTAINERS | 9 |
| OBSERVABILITY | 8 |
| INFRASTRUCTURE AS CODE | 6 |

## Slot / Format Distribution

| Format Archetype | Reels |
| :--- | ---: |
| `contrarian_trend` | 30 |
| `interview_quiz` | 30 |
| `outage_story` | 30 |
| `terminal_fix` | 30 |
| `visual_architecture` | 30 |

## Day 01 ([`day_01.json`](day_01.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | NETWORKING | SILENT PACKET DROPS EXPOSED | `tcp-three-way-handshake-syn-backlog` | 35s |
| 2 | `12:00` | `interview_quiz` | KUBERNETES | LOCAL IMAGE STILL FAILS PULL | `quiz-k8s-image-pull-local-vs-cluster` | 35s |
| 3 | `15:00` | `terminal_fix` | LINUX & SRE | STOP ONE SERVICE KILLING THE HOST | `fix-linux-systemd-oom-slice-limit` | 35s |
| 4 | `18:30` | `outage_story` | FINOPS & CLOUD | ONE TYPO BROKE AWS S3 US-EAST-1 | `outage-aws-s3-2017-typo` | 40s |
| 5 | `21:00` | `contrarian_trend` | KUBERNETES | 5 ENGINEERS ZERO EKS NEEDED | `trend-you-dont-need-kubernetes` | 35s |

## Day 02 ([`day_02.json`](day_02.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | KUBERNETES | AFTER KUBECTL APPLY HITS ENTER | `k8s-kubectl-apply-request-lifecycle` | 35s |
| 2 | `12:00` | `interview_quiz` | LINUX & SRE | 1MS PING BUT 30S SSH LOGIN | `quiz-linux-ssh-slow-30s-login` | 35s |
| 3 | `15:00` | `terminal_fix` | KUBERNETES | STOP USING CLUSTER-ADMIN FIXES | `fix-k8s-rbac-auth-can-i-debug` | 35s |
| 4 | `18:30` | `outage_story` | LINUX & SRE | 21 VS 20 CRASHED 8.5M PCS | `outage-crowdstrike-2024-channel-291` | 40s |
| 5 | `21:00` | `contrarian_trend` | INFRASTRUCTURE AS CODE | OPENTOFU VS TERRAFORM NOW | `trend-opentofu-vs-terraform-2026` | 35s |

## Day 03 ([`day_03.json`](day_03.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | NETWORKING | ONE DROPPED PACKET STALLS HTTP/2 | `http3-quic-vs-tcp-hol-blocking` | 35s |
| 2 | `12:00` | `interview_quiz` | SYSTEM DESIGN | DISK 40% FREE POSTGRES REFUSES WRITES | `quiz-postgres-wraparound-read-only` | 35s |
| 3 | `15:00` | `terminal_fix` | CONTAINERS | RECLAIM 60GB OF DEAD BUILD CACHE | `fix-docker-disk-bloat-buildx-prune` | 35s |
| 4 | `18:30` | `outage_story` | NETWORKING | META ERASED ITSELF FROM INTERNET | `outage-meta-2021-bgp-withdrawal` | 40s |
| 5 | `21:00` | `contrarian_trend` | DEVSECOPS | ALERTS ARE TOO LATE. USE EBPF. | `trend-ebpf-cilium-tetragon-runtime` | 35s |

## Day 04 ([`day_04.json`](day_04.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | SYSTEM DESIGN | MODULO HASHING MELTS YOUR CACHE | `consistent-hashing-ring-failover` | 35s |
| 2 | `12:00` | `interview_quiz` | FINOPS & CLOUD | S3 GETOBJECT ALLOW STILL RETURNS 403 | `quiz-aws-s3-kms-cross-account-403` | 35s |
| 3 | `15:00` | `terminal_fix` | NETWORKING | CATCH MYSTERY TCP RESETS FAST | `fix-linux-tcp-packet-drop-tshark` | 35s |
| 4 | `18:30` | `outage_story` | SYSTEM DESIGN | RM -RF ON DB1 5 BACKUPS FAILED | `outage-gitlab-2017-rm-rf-backups` | 40s |
| 5 | `21:00` | `contrarian_trend` | KUBERNETES | CLUSTER AUTOSCALER WASTES 30% COMPUTE | `trend-karpenter-vs-cluster-autoscaler` | 35s |

## Day 05 ([`day_05.json`](day_05.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | CONTAINERS | CONTAINERS ARE NOT MINI VMS | `container-namespaces-cgroups-unionfs` | 35s |
| 2 | `12:00` | `interview_quiz` | LINUX & SRE | 60GB RAM FREE STILL CAN'T FORK | `quiz-linux-zombie-processes-fork-fail` | 35s |
| 3 | `15:00` | `terminal_fix` | DEVSECOPS | PURGE LEAKED GIT KEYS RIGHT | `fix-git-secret-purge-filter-repo` | 35s |
| 4 | `18:30` | `outage_story` | CI/CD | 1 MISSED SERVER COST $440 MILLION | `outage-knight-capital-2012-8th-server` | 40s |
| 5 | `21:00` | `contrarian_trend` | OBSERVABILITY | MONITORING COSTS MORE THAN COMPUTE | `trend-observability-bill-exceeds-compute` | 35s |

## Day 06 ([`day_06.json`](day_06.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | NETWORKING | CUT TLS LATENCY BY HALF NOW | `tls13-1rtt-vs-tls12-2rtt-handshake` | 35s |
| 2 | `12:00` | `interview_quiz` | KUBERNETES | CRONJOB SILENTLY DIED FOR 3 DAYS | `quiz-k8s-cronjob-forbid-stuck-silent` | 35s |
| 3 | `15:00` | `terminal_fix` | KUBERNETES | COREDNS LOOP CRASH FIXED IN 60S | `fix-k8s-coredns-loop-crash-debug` | 35s |
| 4 | `18:30` | `outage_story` | DEVSECOPS | ONE REGEX DROPPED 82% OF TRAFFIC | `outage-cloudflare-2019-regex-redos` | 40s |
| 5 | `21:00` | `contrarian_trend` | SYSTEM DESIGN | MICROSERVICES TAXED YOUR SMALL TEAM | `trend-microservices-to-modular-monolith` | 35s |

## Day 07 ([`day_07.json`](day_07.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | LINUX & SRE | STOP COPYING BYTES FOUR TIMES | `zero-copy-sendfile-vs-read-write` | 35s |
| 2 | `12:00` | `interview_quiz` | CONTAINERS | PING IP WORKS CURL NAME FAILS | `quiz-docker-dns-bridge-vs-user-network` | 35s |
| 3 | `15:00` | `terminal_fix` | NETWORKING | SERVFAIL AFTER DNS PROVE IT'S DNSSEC | `fix-linux-dns-dig-trace-servfail` | 35s |
| 4 | `18:30` | `outage_story` | LINUX & SRE | OS THREAD LIMIT HIT US-EAST-1 | `outage-aws-kinesis-2020-os-threads` | 40s |
| 5 | `21:00` | `contrarian_trend` | SYSTEM DESIGN | STOP ADDING REDIS JUST FOR QUEUES | `trend-postgres-replaces-redis-queues` | 35s |

## Day 08 ([`day_08.json`](day_08.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | NETWORKING | ONE IP ADDRESS 300 GLOBAL POPS | `bgp-anycast-edge-packet-routing` | 35s |
| 2 | `12:00` | `interview_quiz` | NETWORKING | EVERY RPC STALLS 40MS TO 200MS | `quiz-tcp-nagle-delayed-ack-stall` | 35s |
| 3 | `15:00` | `terminal_fix` | INFRASTRUCTURE AS CODE | ENCRYPT STATE FILE WITH OPENTOFU | `fix-opentofu-encrypted-state-migration` | 35s |
| 4 | `18:30` | `outage_story` | NETWORKING | ONE VALID CONFIG 85% GLOBAL 503S | `outage-fastly-2021-vcl-bug` | 40s |
| 5 | `21:00` | `contrarian_trend` | AI INFRA | STOP GIVING DEVS FULL 80GB H100S | `trend-gpu-fractional-mig-vs-dedicated` | 35s |

## Day 09 ([`day_09.json`](day_09.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | AI INFRA | WHY LLM TOKENS STALL AT SCALE | `llm-prefill-vs-decode-kv-cache` | 35s |
| 2 | `12:00` | `interview_quiz` | INFRASTRUCTURE AS CODE | SENSITIVE = TRUE STILL LEAKS SECRETS | `quiz-terraform-sensitive-in-state` | 35s |
| 3 | `15:00` | `terminal_fix` | LINUX & SRE | FIND 500MS STALLS WITH EBPF LIVE | `fix-linux-ebpf-bpftrace-slow-syscall` | 35s |
| 4 | `18:30` | `outage_story` | SYSTEM DESIGN | 43-SECOND BLIP 24-HOUR OUTAGE | `outage-github-2018-43s-mysql-split` | 40s |
| 5 | `21:00` | `contrarian_trend` | NETWORKING | KILL PER-POD ENVOY SIDECARS | `trend-sidecarless-istio-ambient-mesh` | 35s |

## Day 10 ([`day_10.json`](day_10.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | KUBERNETES | NEVER RUN TWO ETCD NODES EVER | `k8s-etcd-raft-quorum-split` | 35s |
| 2 | `12:00` | `interview_quiz` | KUBERNETES | EXTERNAL CURL WORKS POD CURL TIMEOUTS | `quiz-k8s-service-nodeport-hairpin` | 35s |
| 3 | `15:00` | `terminal_fix` | KUBERNETES | UNSTICK HELM LOCK WITHOUT DELETING | `fix-k8s-helm-stuck-pending-upgrade` | 35s |
| 4 | `18:30` | `outage_story` | FINOPS & CLOUD | FREE STATIC SITE $104,500 DDOS BILL | `outage-netlify-2024-104k-ddos-bill` | 40s |
| 5 | `21:00` | `contrarian_trend` | OBSERVABILITY | STOP PAYING RAM FOR LOG ARCHIVES | `trend-clickhouse-vs-elasticsearch-logs` | 35s |

## Day 11 ([`day_11.json`](day_11.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | SYSTEM DESIGN | POSTGRES NEVER OVERWRITES YOUR ROW | `postgres-wal-mvcc-vacuum-flow` | 35s |
| 2 | `12:00` | `interview_quiz` | LINUX & SRE | 1 POD REJECTS EVERY FRESH JWT | `quiz-linux-clock-skew-jwt-401` | 35s |
| 3 | `15:00` | `terminal_fix` | DEVSECOPS | VALID CERT STILL FAILS X509 HOSTNAME | `fix-tls-mtls-openssl-verify-san` | 35s |
| 4 | `18:30` | `outage_story` | KUBERNETES | OPENAI LOST 4H TO K8S TELEMETRY | `outage-openai-2024-k8s-telemetry` | 40s |
| 5 | `21:00` | `contrarian_trend` | FINOPS & CLOUD | SERVERLESS BLEEDS CASH AT STEADY TRAFFIC | `trend-serverless-cost-crossover-point` | 35s |

## Day 12 ([`day_12.json`](day_12.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | NETWORKING | 5 HOPS BEFORE 1 PACKET LEAVES | `dns-recursive-lookup-resolution-path` | 35s |
| 2 | `12:00` | `interview_quiz` | SYSTEM DESIGN | REDIS CPU 100% QPS DROPS TO ZERO | `quiz-redis-bigkey-event-loop-freeze` | 35s |
| 3 | `15:00` | `terminal_fix` | FINOPS & CLOUD | S3 403 EVEN WITH FULL ALLOW | `fix-aws-s3-access-denied-policy-sim` | 35s |
| 4 | `18:30` | `outage_story` | CONTAINERS | 1 UBUNTU UPDATE COST DATADOG $5M | `outage-datadog-2023-systemd-cilium` | 40s |
| 5 | `21:00` | `contrarian_trend` | INFRASTRUCTURE AS CODE | SMART IAC CODE HIDES PROD DESTROYS | `trend-iac-pulumi-cdk-vs-hcl` | 35s |

## Day 13 ([`day_13.json`](day_13.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | NETWORKING | WHY 1 POD TAKES 100% GRPC | `envoy-l4-vs-l7-load-balancing` | 35s |
| 2 | `12:00` | `interview_quiz` | CI/CD | DOCKERFILE BROKE WITHOUT ONE EDIT | `quiz-cicd-docker-cache-stale-apt` | 35s |
| 3 | `15:00` | `terminal_fix` | LINUX & SRE | NVME AT 100% FIND THE PID FAST | `fix-linux-disk-io-saturation-iotop` | 35s |
| 4 | `18:30` | `outage_story` | FINOPS & CLOUD | $1,300 BILL ON EMPTY S3 BUCKET | `outage-aws-s3-2024-empty-bucket-bill` | 40s |
| 5 | `21:00` | `contrarian_trend` | FINOPS & CLOUD | MULTI-CLOUD DOUBLES OUTAGE SURFACE AREA | `trend-multi-cloud-myth-lowest-denominator` | 35s |

## Day 14 ([`day_14.json`](day_14.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | CONTAINERS | 1 BYTE EDIT COPIES 2 GIGABYTES | `docker-overlayfs-copy-up-penalty` | 35s |
| 2 | `12:00` | `interview_quiz` | AI INFRA | STEP 1 FITS 40GB STEP 2 CUDA OOM | `quiz-gpu-nvidia-smi-vram-leak-oom` | 35s |
| 3 | `15:00` | `terminal_fix` | KUBERNETES | UNTESTED ETCD BACKUP IS NO BACKUP | `fix-k8s-etcd-snapshot-restore-verify` | 35s |
| 4 | `18:30` | `outage_story` | SYSTEM DESIGN | 23-MINUTE SCRIPT 14-DAY RECOVERY | `outage-atlassian-2022-delete-script` | 40s |
| 5 | `21:00` | `contrarian_trend` | CONTAINERS | STOP DEFAULTING TO ALPINE IN PROD | `trend-alpine-vs-distroless-vs-chainguard` | 35s |

## Day 15 ([`day_15.json`](day_15.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | SYSTEM DESIGN | WHY KAFKA BEATS CLASSIC DISK QUEUES | `kafka-zero-copy-partition-consumer-flow` | 35s |
| 2 | `12:00` | `interview_quiz` | LINUX & SRE | LOAD 80 BUT USER CPU IS 4% | `quiz-linux-swap-thrash-high-load-low-cpu` | 35s |
| 3 | `15:00` | `terminal_fix` | DEVSECOPS | NEVER FIX EPERM WITH --PRIVILEGED | `fix-container-seccomp-strace-eperm` | 35s |
| 4 | `18:30` | `outage_story` | NETWORKING | 1 REORDERED RULE DROPPED 50% TRAFFIC | `outage-cloudflare-2022-bgp-policy` | 40s |
| 5 | `21:00` | `contrarian_trend` | AI INFRA | NEVER GIVE AI KUBECTL DELETE PROD | `trend-ai-sre-agents-wont-replace-oncall` | 35s |

## Day 16 ([`day_16.json`](day_16.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | LINUX & SRE | TEN THOUSAND CONNECTIONS ONE SINGLE THREAD | `linux-epoll-vs-thread-per-request` | 35s |
| 2 | `12:00` | `interview_quiz` | KUBERNETES | RESIZED TO 50GI STILL DISK FULL | `quiz-k8s-pv-resize-pod-still-full` | 35s |
| 3 | `15:00` | `terminal_fix` | DEVSECOPS | SILENT TLS EXPIRY CATCH IT 14D EARLY | `fix-linux-cert-expiry-cron-audit` | 35s |
| 4 | `18:30` | `outage_story` | NETWORKING | EMPTY DNS RECORD 14 HOURS OF PAIN | `outage-aws-dynamodb-2025-dns-race` | 40s |
| 5 | `21:00` | `contrarian_trend` | CI/CD | YOUR PORTAL FAILED IT STILL LEAKS YAML | `trend-platform-eng-golden-paths-vs-yaml` | 35s |

## Day 17 ([`day_17.json`](day_17.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | FINOPS & CLOUD | HUNDRED EDGE MISSES ONE ORIGIN HIT | `aws-cloudfront-origin-shield-cache-flow` | 35s |
| 2 | `12:00` | `interview_quiz` | NETWORKING | ROOT CNAME ADDED COMPANY EMAIL DIED | `quiz-dns-cname-at-zone-apex` | 35s |
| 3 | `15:00` | `terminal_fix` | SYSTEM DESIGN | TABLE BLOAT EXPLODING KILL THE STUCK PID | `fix-postgres-bloat-dead-tuples-index` | 35s |
| 4 | `18:30` | `outage_story` | OBSERVABILITY | HARDCODED 200 LIMIT CRASHED THE EDGE | `outage-cloudflare-2025-bot-200-limit` | 40s |
| 5 | `21:00` | `contrarian_trend` | CONTAINERS | DOCKERFILES STILL DRIFT NIX LOCKS EVERY BIT | `trend-nix-reproducible-builds-vs-docker` | 35s |

## Day 18 ([`day_18.json`](day_18.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | INFRASTRUCTURE AS CODE | WHY TERRAFORM RUNS OUT OF FILE ORDER | `iac-terraform-dag-dependency-graph` | 35s |
| 2 | `12:00` | `interview_quiz` | DEVSECOPS | DELETED THE DOT ENV STILL GOT HACKED | `quiz-devsecops-git-history-leaked-key` | 35s |
| 3 | `15:00` | `terminal_fix` | KUBERNETES | FAKE INGRESS CERT FIND THE TYPO FAST | `fix-k8s-ingress-tls-secret-mismatch` | 35s |
| 4 | `18:30` | `outage_story` | SYSTEM DESIGN | ONE NULL FIELD CRASHED GCP GLOBALLY | `outage-gcp-2025-service-control-null` | 40s |
| 5 | `21:00` | `contrarian_trend` | FINOPS & CLOUD | STILL DEFAULTING X86 BURNING 30% CLOUD CASH | `trend-arm64-graviton-default-2026` | 35s |

## Day 19 ([`day_19.json`](day_19.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | DEVSECOPS | NO PRIVATE KEYS STILL PROVEN LEGIT | `cicd-slsa-artifact-signing-cosign-flow` | 35s |
| 2 | `12:00` | `interview_quiz` | OBSERVABILITY | TRACES WORK ON HTTP BLANK ACROSS KAFKA | `quiz-otel-trace-context-broken-kafka` | 35s |
| 3 | `15:00` | `terminal_fix` | LINUX & SRE | CROSS-SOCKET LATENCY PIN THE HOT WORKER | `fix-linux-numa-perf-cache-miss` | 35s |
| 4 | `18:30` | `outage_story` | NETWORKING | FALLBACK WAS POISONED 8 HOURS 24 MINUTES | `outage-azure-front-door-2025-config` | 40s |
| 5 | `21:00` | `contrarian_trend` | AI INFRA | SELF-HOSTING VLLM OFTEN COSTS MORE | `trend-self-hosted-inference-vs-api-tokens` | 35s |

## Day 20 ([`day_20.json`](day_20.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | KUBERNETES | PVC TO CONTAINER THE 4 CSI HOPS | `k8s-kubelet-volume-mount-csi-lifecycle` | 35s |
| 2 | `12:00` | `interview_quiz` | KUBERNETES | SECRET UPDATED LIVE PODS IGNORE IT | `quiz-k8s-secret-env-update-ignored` | 35s |
| 3 | `15:00` | `terminal_fix` | DEVSECOPS | REJECT UNSIGNED IMAGES VERIFY BY DIGEST | `fix-cicd-cosign-verify-image-digest` | 35s |
| 4 | `18:30` | `outage_story` | FINOPS & CLOUD | AUTOSCALER SCALED DOWN DURING A 4H OUTAGE | `outage-slack-2021-tgw-autoscaler` | 40s |
| 5 | `21:00` | `contrarian_trend` | LINUX & SRE | SKIP CHAOS MESH UNTIL BASICS WORK | `trend-chaos-engineering-before-ha-myth` | 35s |

## Day 21 ([`day_21.json`](day_21.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | OBSERVABILITY | STOP VENDOR LOCK-IN TELEMETRY | `otel-collector-pipeline-flow` | 35s |
| 2 | `12:00` | `interview_quiz` | FINOPS & CLOUD | DB LATENCY 10X AT 2PM | `quiz-aws-ebs-gp2-burst-credit-cliff` | 35s |
| 3 | `15:00` | `terminal_fix` | DEVSECOPS | LOCK DOWN EC2 IMDSV1 NOW | `fix-aws-ec2-imdsv2-enforce-audit` | 35s |
| 4 | `18:30` | `outage_story` | NETWORKING | 7-HOUR AWS BLIND RETRY STORM | `outage-aws-dec-2021-network-congestion` | 40s |
| 5 | `21:00` | `contrarian_trend` | CI/CD | DELETE YOUR RELEASE BRANCHES | `trend-feature-flags-replace-release-branches` | 35s |

## Day 22 ([`day_22.json`](day_22.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | AI INFRA | WHY YOUR GPUS STALL ON PCIE | `gpu-nvlink-vs-pcie-allreduce-flow` | 35s |
| 2 | `12:00` | `interview_quiz` | LINUX & SRE | RW PERMISSIONS READ-ONLY CRASH | `quiz-linux-readonly-remount-ext4` | 35s |
| 3 | `15:00` | `terminal_fix` | NETWORKING | BLOCK SYN FLOODS IN KERNEL NFT | `fix-linux-nftables-rate-limit-syn` | 35s |
| 4 | `18:30` | `outage_story` | LINUX & SRE | 4-MINUTE UPS 40H OUTAGE | `outage-cloudflare-2023-pdx-power` | 40s |
| 5 | `21:00` | `contrarian_trend` | OBSERVABILITY | STOP FEEDING PROMETHEUS 64GB RAM | `trend-victoria-metrics-vs-prometheus-scale` | 35s |

## Day 23 ([`day_23.json`](day_23.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | SYSTEM DESIGN | SKIP DISK READS WITH BLOOM FILTERS | `bloom-filter-vs-db-lookup-path` | 35s |
| 2 | `12:00` | `interview_quiz` | INFRASTRUCTURE AS CODE | 1-CHAR EDIT DESTROYS CLUSTER | `quiz-iac-tf-cidr-forcenew-ripple` | 35s |
| 3 | `15:00` | `terminal_fix` | KUBERNETES | SSH IS DEAD DEBUG THE NODE | `fix-k8s-kubectl-debug-node-host` | 35s |
| 4 | `18:30` | `outage_story` | SYSTEM DESIGN | THE ROLLBACK TRIPLED THE OUTAGE | `outage-stripe-2019-rollback-trap` | 40s |
| 5 | `21:00` | `contrarian_trend` | KUBERNETES | LEAVE POSTGRES OUT OF KUBERNETES | `trend-kubernetes-operators-overengineering` | 35s |

## Day 24 ([`day_24.json`](day_24.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | DEVSECOPS | KILL STATIC API SECRETS FAST | `zero-trust-spiffe-svid-mtls-flow` | 35s |
| 2 | `12:00` | `interview_quiz` | CONTAINERS | 2S ON DEBIAN 18M ON ALPINE | `quiz-docker-alpine-musl-wheel-stall` | 35s |
| 3 | `15:00` | `terminal_fix` | DEVSECOPS | STOP 400-CVE CI ALERT FATIGUE | `fix-trivy-critical-cve-ci-gate` | 35s |
| 4 | `18:30` | `outage_story` | DEVSECOPS | EXPIRED CERT HID 147.9M RECORDS | `outage-equifax-2017-expired-tls-tool` | 40s |
| 5 | `21:00` | `contrarian_trend` | CONTAINERS | WASM WONT KILL CONTAINERS IN PROD | `trend-wasm-wasi-vs-containers-edge` | 35s |

## Day 25 ([`day_25.json`](day_25.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | LINUX & SRE | DISK WRITES ARE LYING TO YOU | `linux-page-cache-writeback-dirty-pages` | 35s |
| 2 | `12:00` | `interview_quiz` | NETWORKING | 50% PACKET LOSS GREEN LINK LIGHTS | `quiz-networking-duplicate-ip-arp-flap` | 35s |
| 3 | `15:00` | `terminal_fix` | LINUX & SRE | RECLAIM 18GB JOURNALD LOGS FAST | `fix-linux-journald-disk-bloat-vacuum` | 35s |
| 4 | `18:30` | `outage_story` | DEVSECOPS | 100M AFFECTED BY ONE SSRF | `outage-capital-one-2019-ssrf-imdsv1` | 40s |
| 5 | `21:00` | `contrarian_trend` | DEVSECOPS | 90-DAY ROTATION IS STILL TOO LONG | `trend-workload-identity-kills-static-keys` | 35s |

## Day 26 ([`day_26.json`](day_26.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | CI/CD | TWO GREEN PRS STILL BREAK MAIN | `cicd-merge-queue-speculative-checks` | 35s |
| 2 | `12:00` | `interview_quiz` | OBSERVABILITY | 14 NIGHT PAGES ZERO REAL OUTAGES | `quiz-sre-alert-fatigue-missing-for` | 35s |
| 3 | `15:00` | `terminal_fix` | FINOPS & CLOUD | NEVER EXPIRE CLOUDWATCH BILL | `fix-aws-cloudwatch-log-retention-cut` | 35s |
| 4 | `18:30` | `outage_story` | CI/CD | TWO MONTHS POISONED CI SCRIPT | `outage-codecov-2021-bash-uploader` | 40s |
| 5 | `21:00` | `contrarian_trend` | DEVSECOPS | 400 LOW CVES BREAKS SECURITY | `trend-shift-left-security-scanner-fatigue` | 35s |

## Day 27 ([`day_27.json`](day_27.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | KUBERNETES | 500 NODES 1 POD WINNER | `k8s-scheduler-filter-score-binding` | 35s |
| 2 | `12:00` | `interview_quiz` | KUBERNETES | 48 OF 50 NODES CONTROL PLANE BLIND | `quiz-k8s-daemonset-missing-control-plane` | 35s |
| 3 | `15:00` | `terminal_fix` | KUBERNETES | HPA STUCK UNKNOWN OVER 50% | `fix-k8s-hpa-metrics-api-unavailable` | 35s |
| 4 | `18:30` | `outage_story` | DEVSECOPS | EXPIRED ROOT CA BROKE LEGACY TLS | `outage-lets-encrypt-2021-dst-root` | 40s |
| 5 | `21:00` | `contrarian_trend` | FINOPS & CLOUD | CLOUD EXIT MATH LIES | `trend-cloud-exit-bare-metal-math` | 35s |

## Day 28 ([`day_28.json`](day_28.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | SYSTEM DESIGN | 2X BURST TRAP IN RATE LIMITERS | `rate-limiter-token-bucket-vs-sliding-window` | 35s |
| 2 | `12:00` | `interview_quiz` | CI/CD | ONE WORKFLOW WORD STOLE ALL SECRETS | `quiz-cicd-pr-fork-target-pwn-trap` | 35s |
| 3 | `15:00` | `terminal_fix` | AI INFRA | MULTI-GPU CRAWLING ON SLOW SOCKETS | `fix-gpu-nccl-ib-debug-bandwidth` | 35s |
| 4 | `18:30` | `outage_story` | LINUX & SRE | FEB 29, 2013 CRASHED AZURE | `outage-azure-2012-leap-year-cert` | 40s |
| 5 | `21:00` | `contrarian_trend` | CI/CD | SHARED STAGING IS ALWAYS BROKEN | `trend-ephemeral-pr-environments-vs-staging` | 35s |

## Day 29 ([`day_29.json`](day_29.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | FINOPS & CLOUD | HYPERVISOR TAX KILLED BY NITRO | `aws-nitro-vs-traditional-hypervisor` | 35s |
| 2 | `12:00` | `interview_quiz` | AI INFRA | 98% VRAM FULL 6% GPU UTIL | `quiz-ai-gpu-util-6pct-dataloader-starve` | 35s |
| 3 | `15:00` | `terminal_fix` | LINUX & SRE | DISK 100% FULL EXPAND XFS LIVE | `fix-linux-lvm-live-extend-xfs` | 35s |
| 4 | `18:30` | `outage_story` | CI/CD | 11 LINES GONE BROKE JS BUILDS | `outage-npm-left-pad-2016-unpublish` | 40s |
| 5 | `21:00` | `contrarian_trend` | AI INFRA | RESERVED GPUS BURN TRAINING CASH | `trend-spot-gpus-vs-reserved-training` | 35s |

## Day 30 ([`day_30.json`](day_30.json))

| Slot | Time | Archetype | Pillar | Headline | ID | Dur |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `09:00` | `visual_architecture` | AI INFRA | KV CACHE WASTE SOLVED BY PAGING | `ai-inference-vllm-paged-attention` | 35s |
| 2 | `12:00` | `interview_quiz` | SYSTEM DESIGN | KEY ROTATED 40% AUTH DROPPED | `quiz-system-jwks-rotation-auth-drop` | 35s |
| 3 | `15:00` | `terminal_fix` | OBSERVABILITY | 48MS AVERAGE 1.8S REAL P99 | `fix-observability-promql-latency-histogram` | 35s |
| 4 | `18:30` | `outage_story` | FINOPS & CLOUD | INFINITE LAMBDA RECURSIVE LOOP | `outage-pattern-serverless-recursive-loop` | 40s |
| 5 | `21:00` | `contrarian_trend` | LINUX & SRE | DORA BONUSES BREAK ENGINEERING | `trend-dora-metrics-goodhart-trap` | 35s |
