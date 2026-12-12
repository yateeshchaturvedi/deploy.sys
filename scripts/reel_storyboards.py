"""Concept-driven, variable-duration Reel storyboards for DevOps topics."""

from __future__ import annotations

import html as html_lib
import re
from pathlib import Path
from typing import Any, Callable

from reel_scenes import (
    AMBER,
    CORAL,
    CYAN,
    EMERALD,
    SLATE_BORDER,
    VIOLET,
    FlowCase,
    FlowNode,
    SceneSpec,
    Storyboard,
    render_architecture_flow,
    render_code_terminal,
    render_decision_matrix,
    render_failure_flow,
    render_hook_compare,
    render_layer_compare,
    render_timeline_sequence,
)


def _hook(dur: float, **kwargs: Any) -> SceneSpec:
    return SceneSpec("hook", dur, lambda d, f, lt, sd: render_hook_compare(d, f, lt, sd, **kwargs))


def _flow(dur: float, **kwargs: Any) -> SceneSpec:
    return SceneSpec("flow", dur, lambda d, f, lt, sd: render_architecture_flow(d, f, lt, sd, **kwargs))


def _failure(dur: float, **kwargs: Any) -> SceneSpec:
    return SceneSpec("failure", dur, lambda d, f, lt, sd: render_failure_flow(d, f, lt, sd, **kwargs))


def _compare(dur: float, **kwargs: Any) -> SceneSpec:
    return SceneSpec("compare", dur, lambda d, f, lt, sd: render_layer_compare(d, f, lt, sd, **kwargs))


def _timeline(dur: float, **kwargs: Any) -> SceneSpec:
    return SceneSpec("timeline", dur, lambda d, f, lt, sd: render_timeline_sequence(d, f, lt, sd, **kwargs))


def _code(dur: float, **kwargs: Any) -> SceneSpec:
    return SceneSpec("code", dur, lambda d, f, lt, sd: render_code_terminal(d, f, lt, sd, **kwargs))


def _decision(dur: float, **kwargs: Any) -> SceneSpec:
    return SceneSpec("decision", dur, lambda d, f, lt, sd: render_decision_matrix(d, f, lt, sd, **kwargs))


# ---------------------------------------------------------------------------
# Topic-specific deep storyboards (25s - 32s+ based on concept complexity)
# ---------------------------------------------------------------------------

def _sb_reverse_proxy(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="L4",
            left_sub="TCP / UDP",
            right_title="L7",
            right_sub="HTTP / gRPC",
        ),
        _flow(
            5.0,
            title="L4",
            subtitle="Forwards the connection",
            title_color=CYAN,
            top_node=FlowNode("Client", "", SLATE_BORDER),
            mid_nodes=[FlowNode("L4 load balancer", "reads only IP + port", CYAN)],
            bot_nodes=[
                FlowNode("Server 1", "decrypts TLS"),
                FlowNode("Server 2", "decrypts TLS"),
                FlowNode("Server 3", "decrypts TLS"),
            ],
            packet_style="lock",
            default_callout=["Routes by IP/port. No HTTP headers, no TLS decryption (passthrough). Very fast, very low overhead."],
            callout_accent=CYAN,
        ),
        _flow(
            6.0,
            title="L7",
            subtitle="Reads the request, then decides",
            title_color=VIOLET,
            mid_nodes=[FlowNode("L7 load balancer", "paths  •  headers  •  cookies", VIOLET)],
            bot_nodes=[
                FlowNode("orders", "/api"),
                FlowNode("static", "/images"),
                FlowNode("canary", "beta users"),
            ],
            cases=[
                FlowCase("TLS terminated, request visible:", "GET /api/orders", CYAN, 0),
                FlowCase("TLS terminated, request visible:", "GET /images/a.png", EMERALD, 1),
                FlowCase("TLS terminated, request visible:", "cookie: beta=true", AMBER, 2),
            ],
            default_callout=["Path, header and cookie routing for canary splits & rate limits."],
            callout_accent=VIOLET,
        ),
        _flow(
            5.0,
            title="L4 + L7",
            subtitle="Use both in production",
            title_color=EMERALD,
            top_node=FlowNode("Internet", "", SLATE_BORDER),
            mid_nodes=[
                FlowNode("Envoy / NGINX", "L7 routing + TLS", VIOLET),
                FlowNode("Envoy / NGINX", "L7 routing + TLS", VIOLET),
            ],
            bot_nodes=[
                FlowNode("Service A", "keepalive 64"),
                FlowNode("Service B", "keepalive 64"),
                FlowNode("Service C", "keepalive 64"),
            ],
            cases=[
                FlowCase("Edge NLB (L4) across AZs:", "TCP Burst -> Auto-Scaled L7 Pool", EMERALD, 1, mid_idx=0),
                FlowCase("Edge NLB (L4) across AZs:", "HTTP/2 Re-Balanced Per Stream", CYAN, 2, mid_idx=1),
            ],
            default_callout=["NLB (L4) in front of Envoy / NGINX (L7) = scale + flexibility."],
            callout_accent=EMERALD,
        ),
        _decision(
            5.5,
            title="Terminate or pass through?",
            card_a_title="TERMINATE TLS when you need",
            card_a_accent=VIOLET,
            card_a_items=[
                "Path / header / cookie routing",
                "Canary splits, rate limits, WAF",
                "Per-request gRPC balancing",
            ],
            card_b_title="PASS THROUGH when you need",
            card_b_accent=CYAN,
            card_b_items=[
                "TLS end to end, up to the app",
                "App-level mTLS client auth",
                "Non-HTTP protocols over TCP/UDP",
            ],
            mono_rows=[
                ("L4", "TCP/UDP", "ultra-low latency"),
                ("L7", "HTTP/gRPC", "smart routing"),
            ],
        ),
    ]


def _sb_prometheus_otel(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="SILOED",
            left_sub="Vendor Agents",
            right_title="OTLP",
            right_sub="1 Open Pipeline",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why Direct Export Breaks",
            subtitle="App -> SaaS without a Collector leaks PII & drops errors",
            steps=[
                ("Disconnected Metrics & Logs", "5xx spikes in Prometheus lack trace_id links to logs", AMBER),
                ("1% Blind Head Sampling", "Random sampling drops 99% of slow or failing traces", CORAL),
                ("PII & OOM Explosions", "Auth headers leak to SaaS; bursts OOMKill exporters", CORAL),
            ],
            metric_badge="20+ min wasted per Sev-1 hunting timestamps",
        ),
        _flow(
            6.5,
            title="OTel Collector Pipeline",
            subtitle="Receivers -> Processors -> Exporters",
            title_color=CYAN,
            mid_nodes=[FlowNode("OTel Collector", "memory_limiter -> scrub -> batch", CYAN)],
            bot_nodes=[
                FlowNode("Prometheus", "TSDB + PromQL"),
                FlowNode("Tempo", "Error Traces"),
                FlowNode("Loki", "JSON + trace_id"),
            ],
            cases=[
                FlowCase("OTLP gRPC :4317 -> Metrics", "http_request_duration_seconds", CYAN, 0),
                FlowCase("Tail-Based Sampling -> Traces", "status=ERROR || latency > 500ms", VIOLET, 1),
                FlowCase("Correlation Propagation -> Logs", "traceparent -> trace_id=9f3a", EMERALD, 2),
            ],
            default_callout=["Scrub auth headers & keep 100% of error traces centrally."],
            callout_accent=CYAN,
        ),
        _code(
            7.0,
            title="Collector Pipeline Config",
            subtitle="Bound memory first, scrub PII, batch before export",
            filename="otel-collector.yaml",
            code_lines=[
                ("receivers:", "normal"),
                ("  otlp: { protocols: { grpc: { endpoint: 0.0.0.0:4317 } } }", "accent"),
                ("processors:", "normal"),
                ("  memory_limiter: { check_interval: 1s, limit_mib: 512 }", "highlight"),
                ("  attributes/scrub:", "normal"),
                ("    actions: [{ key: http.request.header.authorization,", "accent"),
                ("               action: delete }]", "accent"),
                ("  batch: { timeout: 5s, send_batch_size: 1024 }", "normal"),
                ("exporters:", "normal"),
                ("  prometheusremotewrite:", "ok"),
                ("    endpoint: http://prometheus:9090/api/v1/write", "ok"),
                ("  otlp/tempo: { endpoint: tempo:4317 }", "ok"),
            ],
            verify_cmd="curl -s :8888/metrics | grep otelcol_exporter_sent",
            verify_out="otelcol_exporter_sent_metric_points 48210  [OK]",
        ),
        _decision(
            6.5,
            title="Telemetry Rules for Prod",
            card_a_title="AVOID IN PRODUCTION",
            card_a_accent=CORAL,
            card_a_items=[
                "Omitting memory_limiter (Collector OOMs)",
                "Blind 1% head sampling in app SDKs",
                "Missing traceparent on Kafka/SQS jobs",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "memory_limiter first, batch last in chain",
                "Scrub tokens & PII inside Collector",
                "Inject trace_id into JSON logs + metrics",
            ],
            mono_rows=[
                ("SDK", "OTLP gRPC", "vendor-neutral"),
                ("Prom", "TSDB + Alerts", "metrics + burn rate"),
            ],
        ),
    ]


def _sb_immutable_infra(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="PETS",
            left_sub="SSH + In-Place Patch",
            right_title="CATTLE",
            right_sub="Bake + Replace",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="How Snowflake Drift Fails",
            subtitle="Live SSH patches silently break auto-scaling",
            steps=[
                ("Ad-hoc SSH apt upgrade", "Node A patched live; Node B left on older libs", AMBER),
                ("Config Drift Accumulates", "Staging and prod nodes diverge after 6 months", CORAL),
                ("Scale-Out Boot Crash", "Black Friday ASG launches crash on missing hotfix", CORAL),
            ],
            metric_badge="Auto-scaling fails when nodes aren't identical",
        ),
        _timeline(
            6.5,
            title="Immutable Replacement Flow",
            subtitle="Build once, verify digest, replace cleanly",
            badge="GOLDEN IMAGE PIPELINE",
            accent=CYAN,
            steps=[
                ("STEP 1", "Bake Golden Artifact", "Packer / Docker bakes OS, binary, & agents into versioned AMI"),
                ("STEP 2", "Stage & Smoke Test", "Same immutable AMI ID or @sha256 digest tested in staging"),
                ("STEP 3", "Rolling Instance Refresh", "Launch fresh v2 nodes -> pass /healthz -> shift LB traffic"),
                ("STEP 4", "Terminate Old Nodes", "Zero SSH writes; rollback = redeploy previous AMI ID"),
            ],
        ),
        _code(
            6.5,
            title="Packer + ASG Refresh",
            subtitle="Pin golden AMI builds and replace with 90% min healthy",
            filename="app-node.pkr.hcl",
            code_lines=[
                ("source \"amazon-ebs\" \"ubuntu\" {", "normal"),
                ("  ami_name      = \"acme-api-{{timestamp}}\"", "accent"),
                ("  instance_type = \"t3.medium\"", "normal"),
                ("  source_ami_filter {", "normal"),
                ("    filters = { name = \"ubuntu-noble-24.04-amd64-*\" }", "normal"),
                ("    most_recent = true", "normal"),
                ("  }", "normal"),
                ("}", "normal"),
                ("# Immutable rollout (never mutate live EC2s):", "comment"),
                ("aws autoscaling start-instance-refresh \\", "highlight"),
                ("  --preferences '{\"MinHealthyPercentage\":90}'", "ok"),
            ],
            verify_cmd="aws autoscaling describe-instance-refreshes --asg acme-prod",
            verify_out="Status: Successful  •  0 SSH mutations",
        ),
        _decision(
            5.5,
            title="Mutable vs Immutable",
            card_a_title="STOP DOING THIS",
            card_a_accent=CORAL,
            card_a_items=[
                "Storing state/uploads on local root EBS",
                "Heavy apt install inside EC2 user-data",
                "Using mutable :latest image tags",
            ],
            card_b_title="IMMUTABLE CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Offload state to RDS, S3, or Redis",
                "Disable SSH writes; use SSM read-only",
                "Pin exact AMI IDs or @sha256 digests",
            ],
            mono_rows=[
                ("Build", "Packer / OCI", "bit-identical"),
                ("Deploy", "Replace Node", "zero drift"),
            ],
        ),
    ]


def _sb_pdb(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="NO PDB",
            left_sub="0 Healthy Pods",
            right_title="WITH PDB",
            right_sub="Safe Drains",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _compare(
            5.5,
            title="Node Drain Without vs With PDB",
            subtitle="Voluntary cluster upgrades drain nodes concurrently",
            bad_heading="NO PDB OR minAvailable == replicas",
            bad_rows=[
                ("No PDB on 3 pods", "All 3 evicted -> OUTAGE", True),
                ("minAvailable: 3 (of 3)", "0 allowed -> UPGRADE STUCK", True),
                ("All pods on 1 AZ", "Zone failure -> 100% DOWN", True),
            ],
            good_heading="maxUnavailable: 1 + multi-AZ spread",
            good_rows=[
                ("kubectl drain node-1", "Evicts 1 -> 2 stay LIVE", True),
                ("HPA scales 6 -> 2", "Drains NEVER deadlock", True),
                ("topologySpreadConstraints", "Survives entire AZ loss", True),
            ],
        ),
        _flow(
            6.0,
            title="Kubernetes Eviction API",
            subtitle="Checks disruptionsAllowed before evicting a pod",
            title_color=CYAN,
            top_node=FlowNode("kubectl drain / Karpenter", "POST pods/eviction", AMBER),
            mid_nodes=[FlowNode("API Server PDB Guard", "reads disruptionsAllowed", CYAN)],
            bot_nodes=[
                FlowNode("Allowed >= 1", "200 Evict Pod"),
                FlowNode("Allowed == 0", "429 Retry Later"),
            ],
            cases=[
                FlowCase("3/3 Pods Ready (maxUnavailable: 1)", "disruptionsAllowed = 1 -> Safe Evict", EMERALD, 0),
                FlowCase("2/3 Pods Ready (1 Booting)", "disruptionsAllowed = 0 -> 429 Hold", AMBER, 1),
            ],
            default_callout=["PDB guards voluntary drains; pair with multi-AZ spread for node crashes."],
            callout_accent=CYAN,
        ),
        _code(
            6.5,
            title="PDB + Multi-AZ Spread",
            subtitle="Never block HPA scale-down or lose a whole zone",
            filename="checkout-api-pdb.yaml",
            code_lines=[
                ("apiVersion: policy/v1", "normal"),
                ("kind: PodDisruptionBudget", "accent"),
                ("metadata: { name: checkout-api-pdb }", "normal"),
                ("spec:", "normal"),
                ("  maxUnavailable: 1   # Safe with HPA!", "highlight"),
                ("  selector: { matchLabels: { app: checkout-api } }", "normal"),
                ("# In Deployment spec.template.spec:", "comment"),
                ("topologySpreadConstraints:", "accent"),
                ("  - maxSkew: 1", "normal"),
                ("    topologyKey: topology.kubernetes.io/zone", "ok"),
                ("    whenUnsatisfiable: DoNotSchedule", "normal"),
            ],
            verify_cmd="kubectl get pdb checkout-api-pdb",
            verify_out="MIN AVAILABLE: N/A | MAX UNAVAILABLE: 1 | ALLOWED: 1",
        ),
        _decision(
            6.0,
            title="PDB Production Guardrails",
            card_a_title="COMMON MISTAKES",
            card_a_accent=CORAL,
            card_a_items=[
                "minAvailable: 100% blocks node patching",
                "Fixed minAvailable deadlocks night HPA",
                "Single-replica PDB either hangs or drops",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Use maxUnavailable: 1 or percentage",
                "Run >= 2–3 replicas for critical apps",
                "Verify ALLOWED DISRUPTIONS >= 1 steady",
            ],
            mono_rows=[
                ("Drain", "Eviction API", "429 waits for Ready"),
                ("Spread", "zone maxSkew=1", "AZ fault tolerance"),
            ],
        ),
    ]


def _sb_hpa(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="CPU 70%",
            left_sub="Lags I/O Spikes",
            right_title="RPS / KEDA",
            right_sub="Tuned Behavior",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _compare(
            6.0,
            title="Why Default HPA Thrashing Happens",
            subtitle="Polling delays + wrong signals break flash traffic",
            bad_heading="DEFAULT CPU HPA (70%)",
            bad_rows=[
                ("I/O or DB wait spike", "CPU stays 25% -> NO SCALE", True),
                ("Scrape + sync delay", "60s+ lag before pods boot", True),
                ("Traffic dips briefly", "Scales down -> thrash loop", True),
            ],
            good_heading="RPS / QUEUE LAG + BEHAVIOR POLICY",
            good_rows=[
                ("Scale on RPS / KEDA lag", "Matches real queue saturation", True),
                ("scaleUp window: 15s", "Add 100% pods immediately", True),
                ("scaleDown window: 300s", "Hold capacity between bursts", True),
            ],
        ),
        _timeline(
            6.5,
            title="Inside the HPA Control Loop",
            subtitle="desired = ceil(current * (metric / target))",
            badge="AUTOSCALING V2 LOOP",
            accent=CYAN,
            steps=[
                ("T+0s", "Metrics Server Scrape", "Scrapes kubelet/cAdvisor or custom Prometheus/KEDA adapter"),
                ("T+15s", "Controller Sync Loop", "Evaluates ratio outside +/-10% deadband tolerance"),
                ("T+30s", "Fast Scale-Up Policy", "scaleUp stabilizationWindowSeconds=15 adds pods fast"),
                ("T+300s", "Safe Scale-Down", "Picks max recommendation over 300s to stop thrashing"),
            ],
        ),
        _code(
            7.0,
            title="Autoscaling v2 Behavior",
            subtitle="Fast scale-up, conservative 5-min scale-down",
            filename="orders-api-hpa.yaml",
            code_lines=[
                ("apiVersion: autoscaling/v2", "normal"),
                ("kind: HorizontalPodAutoscaler", "accent"),
                ("spec:", "normal"),
                ("  minReplicas: 4", "normal"),
                ("  maxReplicas: 40", "normal"),
                ("  behavior:", "accent"),
                ("    scaleUp:", "normal"),
                ("      stabilizationWindowSeconds: 15", "highlight"),
                ("      policies:", "ok"),
                ("        - { type: Percent, value: 100, periodSeconds: 30 }", "ok"),
                ("    scaleDown:", "normal"),
                ("      stabilizationWindowSeconds: 300", "highlight"),
                ("      policies: [{ type: Percent, value: 20, periodSeconds: 60 }]", "normal"),
            ],
            verify_cmd="kubectl describe hpa orders-api-hpa",
            verify_out="ScalingActive: True  •  Current/Target: 180rps / 150rps",
        ),
        _decision(
            6.0,
            title="HPA Production Checklist",
            card_a_title="WATCH OUT FOR",
            card_a_accent=CORAL,
            card_a_items=[
                "CPU scaling on DB/LLM I/O-bound pods",
                "Missing requests.cpu (<unknown> HPA)",
                "HPA + VPA fighting on CPU metric",
            ],
            card_b_title="SCALE RELIABLY",
            card_b_accent=EMERALD,
            card_b_items=[
                "Scale on RPS, concurrency, or KEDA lag",
                "Ensure DB pool (PgBouncer) handles max",
                "Load-test spike + Karpenter boot speed",
            ],
            mono_rows=[
                ("ScaleUp", "window: 15s", "+100% fast burst"),
                ("ScaleDown", "window: 300s", "prevent thrashing"),
            ],
        ),
    ]


def _sb_docker_cache(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="COPY . . FIRST",
            left_sub="10m Full Rebuild",
            right_title="ORDERED LAYERS",
            right_sub="15s Cache Hit",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _compare(
            6.0,
            title="How BuildKit Layer Cache Busts",
            subtitle="One invalidated layer forces every layer below to rebuild",
            bad_heading="BAD ORDER (1-Line src/ Edit)",
            bad_rows=[
                ("FROM node:22-alpine", "CACHED", False),
                ("COPY . .", "MISS (src changed)", True),
                ("RUN npm ci", "MISS -> 6m reinstall!", True),
                ("RUN npm run build", "MISS -> full rebuild", True),
            ],
            good_heading="GOOD ORDER + BUILDKIT MOUNT",
            good_rows=[
                ("COPY package*.json ./", "CACHED (unchanged)", True),
                ("RUN --mount=type=cache npm ci", "CACHED (instant)", True),
                ("COPY src/ ./src/", "ONLY THIS RE-RUNS", False),
                ("RUN npm run build", "15s incremental build", True),
            ],
        ),
        _flow(
            5.5,
            title="BuildKit Cache Pipeline",
            subtitle="Manifests + Mounts + Ephemeral CI Registry Cache",
            title_color=CYAN,
            top_node=FlowNode("Git Commit (src/ edit)", "only app code changed", SLATE_BORDER),
            mid_nodes=[FlowNode("BuildKit Cache Key", "hash(parent + cmd + COPY files)", CYAN)],
            bot_nodes=[
                FlowNode(".dockerignore", "Skip .git & logs"),
                FlowNode("Cache Mount", "Reuse /root/.npm"),
                FlowNode("mode=max", "Save All Stages"),
            ],
            cases=[
                FlowCase("Stage 1: Dependency Layer", "package-lock.json unchanged -> CACHED", EMERALD, 1),
                FlowCase("Stage 2: CI Runner Export", "--cache-to=type=gha,mode=max", CYAN, 2),
            ],
            default_callout=["Isolate volatile source files at the bottom; export mode=max in CI."],
            callout_accent=CYAN,
        ),
        _code(
            6.5,
            title="Fast Dockerfile + .dockerignore",
            subtitle="Syntax 1.7 cache mounts keep npm tarballs warm",
            filename="Dockerfile",
            code_lines=[
                ("# syntax=docker/dockerfile:1.7", "comment"),
                ("FROM node:22-alpine AS builder", "normal"),
                ("WORKDIR /app", "normal"),
                ("# 1. Copy only lockfiles first", "comment"),
                ("COPY package.json package-lock.json ./", "highlight"),
                ("# 2. Mount cache even if lockfile changes", "comment"),
                ("RUN --mount=type=cache,target=/root/.npm \\", "accent"),
                ("    npm ci --ignore-scripts", "ok"),
                ("# 3. Copy source last", "comment"),
                ("COPY . .", "normal"),
                ("RUN npm run build", "normal"),
            ],
            verify_cmd="docker buildx build --cache-from=type=gha --cache-to=type=gha",
            verify_out="=> CACHED [builder 4/6] RUN npm ci   (0.0s)",
        ),
        _decision(
            5.0,
            title="Docker Cache Checklist",
            card_a_title="CACHE KILLERS",
            card_a_accent=CORAL,
            card_a_items=[
                "COPY . . before npm/pip/go install",
                "Missing .dockerignore (.git bloats ctx)",
                "Default mode=min drops builder layers",
            ],
            card_b_title="FAST CI CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Exclude .git, node_modules, dist, .env*",
                "Combine apt-get update && install",
                "Verify 1-line src edit reports CACHED",
            ],
            mono_rows=[
                ("Order", "Rare -> Frequent", "lockfile before src"),
                ("Buildx", "mode=max", "persists all stages"),
            ],
        ),
    ]


def _sb_rootless_security(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="UID 0",
            left_sub="Root in Kernel",
            right_title="UID 10001",
            right_sub="Read-Only Pod",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why UID 0 Containers Escalate",
            subtitle="Containers share the host Linux kernel",
            steps=[
                ("RCE Inside App Container", "Command injection lands inside node/python pod", AMBER),
                ("Process Runs as UID 0", "Matches numeric host root across shared kernel", CORAL),
                ("Writable RootFS + Caps", "Drops binary, binds host ports, abuses mounted socks", CORAL),
            ],
            metric_badge="Never treat namespaces alone as a VM boundary",
        ),
        _flow(
            6.5,
            title="3-Layer Pod Defense",
            subtitle="Kubelet Admission + Linux Capabilities + Read-Only FS",
            title_color=EMERALD,
            top_node=FlowNode("Container Image", "USER 10001:10001", CYAN),
            mid_nodes=[FlowNode("Pod Security Context", "runAsNonRoot + drop: [ALL]", VIOLET)],
            bot_nodes=[
                FlowNode("No UID 0", "Reject Root Image"),
                FlowNode("No Escalation", "Block setuid"),
                FlowNode("Read-Only /", "/tmp emptyDir"),
            ],
            cases=[
                FlowCase("Admission Check 1:", "Image UID == 0 -> CreateContainerConfigError", CORAL, 0),
                FlowCase("Runtime Defense 2:", "drop: [ALL] + allowPrivilegeEscalation: false", VIOLET, 1),
                FlowCase("Filesystem Lock 3:", "readOnlyRootFilesystem: true + emptyDir /tmp", EMERALD, 2),
            ],
            default_callout=["Numeric UID + dropped capabilities + read-only rootfs blocks persistence."],
            callout_accent=EMERALD,
        ),
        _code(
            7.0,
            title="Rootless Dockerfile & K8s Spec",
            subtitle="Always use numeric UID so kubelet verifies runAsNonRoot",
            filename="deployment-security.yaml",
            code_lines=[
                ("# Dockerfile: fixed numeric UID 10001", "comment"),
                ("RUN adduser -u 10001 -S appuser", "accent"),
                ("USER 10001:10001", "highlight"),
                ("# Kubernetes securityContext:", "comment"),
                ("securityContext:", "normal"),
                ("  runAsNonRoot: true", "ok"),
                ("  runAsUser: 10001", "normal"),
                ("  readOnlyRootFilesystem: true", "highlight"),
                ("  allowPrivilegeEscalation: false", "ok"),
                ("  capabilities: { drop: [\"ALL\"] }", "accent"),
                ("  seccompProfile: { type: RuntimeDefault }", "normal"),
            ],
            verify_cmd="kubectl label ns prod pod-security.io/enforce=restricted",
            verify_out="namespace/prod labeled  •  Restricted PSS enforced",
        ),
        _decision(
            6.0,
            title="Container Security Rules",
            card_a_title="DANGEROUS DEFAULTS",
            card_a_accent=CORAL,
            card_a_items=[
                "Named USER appuser fails runAsNonRoot",
                "Forgetting emptyDir for /tmp or /var/run",
                "Mounting /var/run/docker.sock (= root!)",
            ],
            card_b_title="HARDENED POD CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Numeric USER 10001 + runAsNonRoot: true",
                "drop: [ALL] + allowPrivilegeEscalation: false",
                "readOnlyRootFilesystem: true + seccomp",
            ],
            mono_rows=[
                ("UID", "10001:10001", "numeric verified"),
                ("PSS", "restricted", "namespace enforced"),
            ],
        ),
    ]


def _sb_tf_versioning(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="?ref=main",
            left_sub="Surprise Diffs",
            right_title="~> 5.8.0",
            right_sub="Locked Hashes",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="How Unpinned Terraform Breaks",
            subtitle="Friday upstream merges hit Monday morning prod plans",
            steps=[
                ("Module Uses ?ref=main", "Or omits version constraint on registry module", AMBER),
                ("Upstream Merges Breaking Var", "Provider or module major bump alters defaults", CORAL),
                ("Emergency Rollback Fails", "No committed .terraform.lock.hcl hashes to reproduce", CORAL),
            ],
            metric_badge="Unpinned modules turn applies into lottery tickets",
        ),
        _flow(
            6.0,
            title="Dual Dependency Lock Tree",
            subtitle="terraform init resolves modules + provider hashes",
            title_color=CYAN,
            top_node=FlowNode("terraform init", "-lockfile=readonly in CI", CYAN),
            mid_nodes=[
                FlowNode("Module Versions", "~> 5.8.0 or Git Tag", VIOLET),
                FlowNode(".terraform.lock.hcl", "SHA256 Provider Hashes", EMERALD),
            ],
            bot_nodes=[
                FlowNode("Dev", "Test Tag v5.8.1"),
                FlowNode("Staging", "Verify Plan"),
                FlowNode("Prod", "Same Exact Binary"),
            ],
            cases=[
                FlowCase("1. Module Tree Resolution:", "module \"vpc\" { version = \"~> 5.8.0\" }", VIOLET, 1, mid_idx=0),
                FlowCase("2. Provider Checksum Lock:", "linux_amd64 + darwin_arm64 verified", EMERALD, 2, mid_idx=1),
            ],
            default_callout=["Promote immutable module tags dev -> staging -> prod cleanly."],
            callout_accent=CYAN,
        ),
        _code(
            6.5,
            title="versions.tf + Multi-OS Lock",
            subtitle="Include linux_amd64 hashes when locking from Mac/Win",
            filename="versions.tf",
            code_lines=[
                ("terraform {", "normal"),
                ("  required_version = \"~> 1.9.0\"", "accent"),
                ("  required_providers {", "normal"),
                ("    aws = {", "normal"),
                ("      source  = \"hashicorp/aws\"", "normal"),
                ("      version = \"~> 5.60.0\"", "highlight"),
                ("    }", "normal"),
                ("  }", "normal"),
                ("}", "normal"),
                ("# Populate cross-platform SHA hashes:", "comment"),
                ("terraform providers lock -platform=linux_amd64", "ok"),
                ("  -platform=linux_arm64 -platform=darwin_arm64", "ok"),
            ],
            verify_cmd="terraform init -lockfile=readonly",
            verify_out="Success! Provider hashes verified from .terraform.lock.hcl",
        ),
        _decision(
            6.0,
            title="Terraform Pinning Checklist",
            card_a_title="STOP DOING THIS",
            card_a_accent=CORAL,
            card_a_items=[
                "Git ?ref=main or >= 5.0 loose ranges",
                "Adding .terraform.lock.hcl to .gitignore",
                "Locking only macOS hashes (breaks CI)",
            ],
            card_b_title="PRODUCTION CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Use ~> X.Y.Z or immutable Git tags/SHAs",
                "Commit .terraform.lock.hcl with linux_amd64",
                "Enforce -lockfile=readonly in CI/CD",
            ],
            mono_rows=[
                ("Module", "version = \"~> X.Y.Z\"", "patch-safe"),
                ("CI", "-lockfile=readonly", "rejects drift"),
            ],
        ),
    ]


def _sb_circuit_breakers(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="BLIND RETRY",
            left_sub="10x Retry Storm",
            right_title="BACKOFF + FUSE",
            right_sub="Fast Fallback",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="How Retry Storms Kill Prod",
            subtitle="3 retries across 4 hops = 3^4 = 81x traffic amplification!",
            steps=[
                ("DB Slows Down (1,000 RPS)", "Queries start timing out after 2s", AMBER),
                ("Clients Retry Immediately", "3x retries x 4 service hops = 81x load spike", CORAL),
                ("Synchronized Thundering Herd", "Pods wake on same ms -> connection pools collapse", CORAL),
            ],
            metric_badge="81x amplification turns a blip into total outage",
        ),
        _compare(
            5.5,
            title="Exponential Backoff + Full Jitter",
            subtitle="delay = min(cap, base * 2^attempt) * random(0.5, 1.0)",
            bad_heading="NO JITTER (SYNCHRONIZED SPIKES)",
            bad_rows=[
                ("1000 pods wake at +100ms", "SPIKE -> DB drops", True),
                ("1000 pods wake at +200ms", "SPIKE -> DB drops", True),
                ("Retry 400 Bad Request", "Wastes CPU & quota", True),
            ],
            good_heading="FULL JITTER + RETRY BUDGET",
            good_rows=[
                ("Pods spread 50ms..100ms", "Smooth recovery load", True),
                ("Pods spread 100ms..200ms", "DB pools stay healthy", True),
                ("Retry 502/503/504 ONLY", "Idempotency keys on POST", True),
            ],
        ),
        _flow(
            5.5,
            title="Circuit Breaker State Machine",
            subtitle="Automated fuse protects threads & downstream DBs",
            title_color=VIOLET,
            mid_nodes=[FlowNode("Circuit Breaker", "Sliding Error Window", VIOLET)],
            bot_nodes=[
                FlowNode("CLOSED", "Normal Flow"),
                FlowNode("OPEN", "Fast Fallback"),
                FlowNode("HALF-OPEN", "Probe 1 Req"),
            ],
            cases=[
                FlowCase("State 1: Healthy (< threshold)", "Requests pass -> track 5xx rate", EMERALD, 0),
                FlowCase("State 2: >50% Errors -> Trip OPEN!", "Fail fast in 1ms (protect threads)", CORAL, 1),
                FlowCase("State 3: Cooldown Ends -> HALF-OPEN", "Probe succeeds -> reset CLOSED", CYAN, 2),
            ],
            default_callout=["Retries handle brief blips; circuit breakers survive prolonged outages."],
            callout_accent=VIOLET,
        ),
        _code(
            6.0,
            title="Jittered Retry + Envoy Breaker",
            subtitle="Combine finite retry budget with outlier ejection",
            filename="resilience_policy.yaml",
            code_lines=[
                ("def backoff_delay(attempt, base=0.1, cap=5.0):", "normal"),
                ("    exp = min(cap, base * (2 ** attempt))", "accent"),
                ("    return exp * random.uniform(0.5, 1.0)", "highlight"),
                ("# Envoy DestinationRule Circuit Breaker:", "comment"),
                ("trafficPolicy:", "normal"),
                ("  connectionPool:", "normal"),
                ("    tcp: { maxConnections: 100 }", "normal"),
                ("    http: { http1MaxPendingRequests: 50, maxRetries: 10 }", "accent"),
                ("  outlierDetection:", "highlight"),
                ("    consecutive5xxErrors: 5", "ok"),
            ],
            verify_cmd="promql: envoy_cluster_outlier_detection_ejections",
            verify_out="Unhealthy upstream ejected cleanly  •  0 cascade 504s",
        ),
        _decision(
            5.5,
            title="Resilience Guardrails",
            card_a_title="NEVER DO THIS",
            card_a_accent=CORAL,
            card_a_items=[
                "Retry POST charges without idempotency key",
                "Retry at every hop (3^N amplification)",
                "Retry 400 / 401 / 403 client errors",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Retry edge/safe leaf calls with jitter",
                "Enforce strict total request deadline",
                "Return cached fallback when breaker OPEN",
            ],
            mono_rows=[
                ("Retry", "502/503/504", "exponential + jitter"),
                ("Fuse", "CLOSED->OPEN", "ejected in ms"),
            ],
        ),
    ]


def _sb_graceful_shutdown(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="INSTANT EXIT",
            left_sub="502 Burst",
            right_title="PRE-STOP + DRAIN",
            right_sub="Zero 502s",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.5,
            title="The K8s Async Race Condition",
            subtitle="Pod gets SIGTERM before kube-proxy removes its IP!",
            steps=[
                ("T+0.0s: Pod Enters Terminating", "Control plane begins removing IP from Endpoints", AMBER),
                ("T+0.1s: App Exits on SIGTERM", "Or shell CMD /bin/sh swallows SIGTERM entirely", CORAL),
                ("T+0.5s: Ingress Still Routes Here", "kube-proxy hasn't synced yet -> HTTP 502 Errors!", CORAL),
            ],
            metric_badge="Endpoint propagation across nodes takes 1-3s",
        ),
        _timeline(
            7.0,
            title="Zero-502 Shutdown Timeline",
            subtitle="preStop absorbs race; SIGTERM drains active work",
            badge="K8S TERMINATION SEQUENCE",
            accent=EMERALD,
            steps=[
                ("T+0s", "Pod Terminating + preStop", "Endpoint removal starts in parallel; preStop sleeps 5s"),
                ("T+5s", "SIGTERM -> PID 1", "Exec-form CMD receives SIGTERM; /readyz flips to 503"),
                ("T+6s", "Drain In-Flight HTTP", "server.close() finishes active requests cleanly"),
                ("T+12s", "Close DB & Exit 0", "Flush Kafka/DB pools ONLY after HTTP drain finishes"),
                ("T+45s", "SIGKILL Deadline", "terminationGracePeriodSeconds > preStop + max req"),
            ],
        ),
        _code(
            5.5,
            title="Pod Spec + Exec Form",
            subtitle="Set grace budget > preStop + max request timeout",
            filename="deployment.yaml",
            code_lines=[
                ("spec:", "normal"),
                ("  terminationGracePeriodSeconds: 45", "highlight"),
                ("  containers:", "normal"),
                ("    - name: api", "normal"),
                ("      # Exec form so PID 1 gets SIGTERM!", "comment"),
                ("      command: [\"./server\"]", "accent"),
                ("      lifecycle:", "normal"),
                ("        preStop:", "accent"),
                ("          exec: { command: [\"sleep\", \"5\"] }", "ok"),
            ],
            verify_cmd="hey -z 30s -c 50 https://api.deploy.sys/health",
            verify_out="Status code distribution: [200] 14,820 responses  •  0 [502]",
        ),
        _code(
            5.0,
            title="App SIGTERM Drain Handler",
            subtitle="Close DB pools inside server.close() callback",
            filename="shutdown.js",
            code_lines=[
                ("let shuttingDown = false;", "normal"),
                ("app.get('/readyz', (_req, res) => {", "normal"),
                ("  res.status(shuttingDown ? 503 : 200).send('ok');", "accent"),
                ("});", "normal"),
                ("process.on('SIGTERM', () => {", "highlight"),
                ("  shuttingDown = true;", "normal"),
                ("  server.close(async () => {", "ok"),
                ("    await dbPool.end();", "highlight"),
                ("    process.exit(0);", "ok"),
                ("  });", "normal"),
                ("});", "normal"),
            ],
        ),
        _decision(
            5.5,
            title="Zero-Downtime Checklist",
            card_a_title="STOP DOING THIS",
            card_a_accent=CORAL,
            card_a_items=[
                "Shell CMD node server.js (swallows SIGTERM)",
                "preStop 35s with default 30s grace period",
                "Closing DB pool before HTTP requests drain",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Use JSON exec form CMD [\"...\"] or tini",
                "Add 5s preStop sleep + 45s grace period",
                "Flip /readyz -> 503, drain HTTP, close DB",
            ],
            mono_rows=[
                ("Race", "preStop 5s", "kube-proxy syncs"),
                ("Drain", "SIGTERM -> 0", "zero 502 deploys"),
            ],
        ),
    ]


def _sb_dns_ttl(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="TTL 3600s",
            left_sub="Stale Cache Hits",
            right_title="TTL 60s (T-24h)",
            right_sub="Clean Cutover",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why Old IPs Keep Getting Traffic",
            subtitle="DNS never pushes invalidations on record updates",
            steps=[
                ("TTL Lowered 5 Min Before Switch", "Resolvers holding old 3600s entry ignore new 60s TTL", AMBER),
                ("Java / NGINX Cache IP Forever", "NGINX proxy_pass literal caches at reload; JVM pins IP", CORAL),
                ("Old Server Shut Down Too Early", "Clients on persistent HTTP/2 sockets crash for hours", CORAL),
            ],
            metric_badge="A DNS cutover starts 24h BEFORE you change the IP",
        ),
        _timeline(
            6.5,
            title="Zero-Drop DNS Migration",
            subtitle="Drain resolvers AND keep-alive pools before teardown",
            badge="DNS CUTOVER RUNBOOK",
            accent=CYAN,
            steps=[
                ("T-24 Hours", "Lower TTL 3600s -> 60s", "Wait >= 1 full old TTL cycle so global caches expire"),
                ("Cutover", "Update A / CNAME Record", "Verify authoritative NS, 1.1.1.1, and 8.8.8.8 via dig"),
                ("Drain", "Watch Old Access Logs", "Keep old endpoint healthy while keep-alive pools recycle"),
                ("Post-Cut", "Restore TTL -> 300s-900s", "Decommission old target only after traffic hits 0 RPS"),
            ],
        ),
        _code(
            7.0,
            title="Verify Resolvers + Fix NGINX",
            subtitle="Use a variable + resolver in NGINX so ALB IPs re-resolve",
            filename="dns_cutover.sh",
            code_lines=[
                ("# 1. Query authoritative NS & public resolvers:", "comment"),
                ("dig @ns-123.awsdns-45.com api.deploy.sys A +noall +answer", "accent"),
                ("dig @1.1.1.1 api.deploy.sys A +noall +answer", "normal"),
                ("# 2. NGINX dynamic DNS resolution (nginx.conf):", "comment"),
                ("http {", "normal"),
                ("  resolver 169.254.169.253 valid=30s ipv6=off;", "highlight"),
                ("  location /api/ {", "normal"),
                ("    set $upstream_api \"https://internal-api.deploy.sys\";", "accent"),
                ("    proxy_pass $upstream_api;", "ok"),
                ("  }", "normal"),
                ("}", "normal"),
            ],
            verify_cmd="dig +nocmd api.deploy.sys A +noall +answer",
            verify_out="api.deploy.sys.  60  IN  A  203.0.113.55  [TTL=60s OK]",
        ),
        _decision(
            6.5,
            title="DNS Cache Checklist",
            card_a_title="COMMON TRAPS",
            card_a_accent=CORAL,
            card_a_items=[
                "Dropping TTL 5 mins before the switch",
                "Killing old target before logs drop to 0",
                "Ignoring CoreDNS / nscd / JVM IP caches",
            ],
            card_b_title="PRE-CUTOVER CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Lower TTL to 60s at least 24h prior",
                "Use NGINX resolver + set $upstream var",
                "Keep old & new backends healthy in drain",
            ],
            mono_rows=[
                ("Prep", "T-24h TTL=60s", "drain old caches"),
                ("NGINX", "resolver valid=30s", "tracks rotating ALBs"),
            ],
        ),
    ]


def _sb_tls_certs(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="CALENDAR",
            left_sub="2 AM Cert Outage",
            right_title="ACME / ACM",
            right_sub="Auto-Renew 2/3",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why Manual TLS Always Breaks",
            subtitle="TLS fails BEFORE any HTTP fallback or error page runs",
            steps=[
                ("Spreadsheets & Emails Rot", "Owner leaves team or staging subdomain forgotten", AMBER),
                ("Testing Against Prod ACME", "Misconfigured challenges hit 5 failures/hr rate limit", CORAL),
                ("WAF Blocks HTTP-01 Path", "/.well-known/acme-challenge/ redirected -> renewal fails", CORAL),
            ],
            metric_badge="1 expired cert = 100% client & API outage",
        ),
        _timeline(
            6.5,
            title="Automated ACME Lifecycle",
            subtitle="Continuous renewal at 2/3 lifetime + safety alert",
            badge="CERT-MANAGER + BLACKBOX",
            accent=CYAN,
            steps=[
                ("Annotate", "Ingress Watches ClusterIssuer", "cert-manager creates Certificate & ACME Order"),
                ("Verify", "HTTP-01 or DNS-01 Challenge", "DNS-01 works behind WAF/private nets & wildcards"),
                ("Auto-Renew", "Rotates at 2/3 Lifetime", "90-day cert renews automatically at day 60"),
                ("Safety Net", "Blackbox Alert < 14 Days", "Pages SRE weeks before expiry if ACME ever breaks"),
            ],
        ),
        _code(
            6.5,
            title="ClusterIssuer + Expiry Alert",
            subtitle="Validate on ACME staging first, then switch to prod",
            filename="tls-automation.yaml",
            code_lines=[
                ("apiVersion: cert-manager.io/v1", "normal"),
                ("kind: ClusterIssuer", "accent"),
                ("metadata: { name: letsencrypt-prod }", "normal"),
                ("spec:", "normal"),
                ("  acme:", "normal"),
                ("    server: https://acme-v02.api.letsencrypt.org/directory", "normal"),
                ("# Ingress annotation:", "comment"),
                ("annotations:", "highlight"),
                ("  cert-manager.io/cluster-issuer: letsencrypt-prod", "highlight"),
                ("# Prometheus Blackbox Exporter safety alert:", "comment"),
                ("- alert: TLSCertExpiringSoon", "accent"),
                ("  expr: (probe_ssl_earliest_cert_expiry - time()) / 86400 < 14", "ok"),
            ],
            verify_cmd="kubectl get certificate -A",
            verify_out="api-tls   READY: True   SECRET: api-tls-secret",
        ),
        _decision(
            6.0,
            title="TLS Automation Checklist",
            card_a_title="AVOID IN PROD",
            card_a_accent=CORAL,
            card_a_items=[
                "Manual uploads or calendar reminders",
                "Testing against prod Let's Encrypt",
                "Forgetting internal mTLS/webhook certs",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Test ClusterIssuer on letsencrypt-staging",
                "Use DNS-01 or exempt /.well-known/ WAF",
                "Alert at <14d via Blackbox + hot-reload",
            ],
            mono_rows=[
                ("Renew", "Day 60 / 90", "auto-rotated"),
                ("Alert", "< 14 days left", "Blackbox safety net"),
            ],
        ),
    ]


def _sb_json_logging(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="RAW TEXT",
            left_sub="Regex + PII Leaks",
            right_title="JSON LOGS",
            right_sub="1ms Trace Filter",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why Plain Text Logs Fail Incidents",
            subtitle="Multi-pod stdout interleaves and leaks secrets",
            steps=[
                ("Multi-Line Stack Traces Split", "One exception breaks into 20 unparseable log records", AMBER),
                ("Dynamic Field Type Conflicts", "latency: \"340ms\" vs 340 causes ES to drop logs", CORAL),
                ("Raw Auth Headers Printed", "Cookies, JWTs & PII leak into Loki/Datadog forever", CORAL),
            ],
            metric_badge="Regex breaks right when 50 pods crash at once",
        ),
        _flow(
            6.0,
            title="Structured Telemetry Flow",
            subtitle="Ingress ID -> Async Context -> Scrubbed JSON -> Loki",
            title_color=CYAN,
            top_node=FlowNode("Ingress Gateway", "injects X-Request-Id / traceparent", CYAN),
            mid_nodes=[FlowNode("Pino / Zap Logger", "AsyncLocalStorage + Redact", VIOLET)],
            bot_nodes=[
                FlowNode("stdout JSON", "1 line / event"),
                FlowNode("Vector / OTel", "No regex needed"),
                FlowNode("Loki / ELK", "ms LogQL queries"),
            ],
            cases=[
                FlowCase("Single-Line Event:", "{\"status\":502,\"trace_id\":\"9f3a\",\"ms\":342}", EMERALD, 0),
                FlowCase("LogQL Query:", "{app=\"checkout\"} | json | status >= 500", CYAN, 2),
            ],
            default_callout=["Logs are machine-first event records; propagate trace_id everywhere."],
            callout_accent=CYAN,
        ),
        _code(
            6.5,
            title="Pino Redact + LogQL",
            subtitle="Strip secrets at middleware BEFORE stdout",
            filename="logger.ts",
            code_lines=[
                ("export const logger = pino({", "normal"),
                ("  level: process.env.LOG_LEVEL || 'info',", "normal"),
                ("  timestamp: pino.stdTimeFunctions.isoTime,", "normal"),
                ("  redact: {", "highlight"),
                ("    paths: ['req.headers.authorization', '*.password'],", "accent"),
                ("    censor: '[REDACTED]',", "ok"),
                ("  },", "normal"),
                ("});", "normal"),
                ("# Single-line JSON output -> instant LogQL:", "comment"),
                ("{app=\"checkout-api\"} | json | trace_id=\"9f3a7c12\"", "ok"),
            ],
            verify_cmd="kubectl logs deploy/checkout-api --tail=1 | jq .trace_id",
            verify_out="\"9f3a7c12\"",
        ),
        _decision(
            6.0,
            title="Structured Logging Rules",
            card_a_title="STOP LOGGING",
            card_a_accent=CORAL,
            card_a_items=[
                "Multi-line unescaped stack traces",
                "Full request/response bodies & PII",
                "Writing logs to local container files",
            ],
            card_b_title="PRODUCTION SCHEMA",
            card_b_accent=EMERALD,
            card_b_items=[
                "Single-line JSON to stdout/stderr",
                "Standardize level, trace_id, status, ms",
                "Enforce centralized redaction in CI",
            ],
            mono_rows=[
                ("Format", "1-line JSON", "zero ES type clashes"),
                ("Query", "| json | status>=500", "sub-second triage"),
            ],
        ),
    ]


def _sb_slo_budgets(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="NO SLO",
            left_sub="Release Politics",
            right_title="99.9% SLO",
            right_sub="43.2m Budget",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why Naive Monitoring Fails",
            subtitle="CPU alerts miss 500s; unrealistic SLAs block shipping",
            steps=[
                ("Alerting on CPU Instead of UX", "API at 20% CPU while returning 500s to users", AMBER),
                ("Promising 99.999% Over 99.9% DB", "Impossible math when managed DB SLA is 99.9%", CORAL),
                ("Budget Has No Policy Teeth", "Leadership overrides freezes -> SLO becomes noise", CORAL),
            ],
            metric_badge="Measure SLIs at the edge/gateway, not CPU",
        ),
        _compare(
            6.5,
            title="SLI -> SLO -> Error Budget Math",
            subtitle="100% - 99.9% = 0.1% = 43.2 mins allowed / 30 days",
            bad_heading="BUDGET DEPLETED (0m LEFT)",
            bad_rows=[
                ("New feature deploys", "FREEZE RELEASES", True),
                ("Engineering focus", "Harden tests & rollback", True),
                ("Fast burn (14.4x)", "Exhausts 30d in 2 days!", True),
            ],
            good_heading="BUDGET HEALTHY (> 50% LEFT)",
            good_rows=[
                ("New feature deploys", "SHIP FAST", True),
                ("4xx client typos", "Excluded from SLI", False),
                ("1h + 5m multi-window", "Pages ONLY real outages", True),
            ],
        ),
        _code(
            7.5,
            title="Multi-Window Burn-Rate Rule",
            subtitle="Require BOTH 1h & 5m windows to prevent stale pages",
            filename="slo-checkout-api.yaml",
            code_lines=[
                ("# 14.4x burn exhausts 30-day budget in 2 days", "comment"),
                ("- alert: CheckoutErrorBudgetFastBurn", "accent"),
                ("  expr: |", "normal"),
                ("    (", "normal"),
                ("      sum(rate(http_requests_total{status=~\"5..\"}[1h]))", "highlight"),
                ("      / sum(rate(http_requests_total[1h])) > (14.4 * 0.001)", "normal"),
                ("    )", "normal"),
                ("    and", "ok"),
                ("    (", "normal"),
                ("      sum(rate(http_requests_total{status=~\"5..\"}[5m]))", "highlight"),
                ("      / sum(rate(http_requests_total[5m])) > (14.4 * 0.001)", "normal"),
                ("    )", "normal"),
            ],
            verify_cmd="promtool check rules slo-checkout-api.yaml",
            verify_out="SUCCESS: 1 rules found  •  Edge SLI active",
        ),
        _decision(
            7.0,
            title="SLO Governance Checklist",
            card_a_title="SLO PITFALLS",
            card_a_accent=CORAL,
            card_a_items=[
                "Target stricter than DB/payment SLA",
                "Counting 4xx user errors in availability",
                "Measuring SLIs only inside app pods",
            ],
            card_b_title="SRE BEST PRACTICES",
            card_b_accent=EMERALD,
            card_b_items=[
                "Measure at API gateway / load balancer",
                "Page on multi-window burn rates, not CPU",
                "Review error budget weekly with product",
            ],
            mono_rows=[
                ("99.9%", "43.2m / 30d", "balanced velocity"),
                ("99.99%", "4.3m / 30d", "strict dependencies"),
            ],
        ),
    ]


def _sb_postmortems(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="BLAME PEOPLE",
            left_sub="Repeat Outages",
            right_title="FIX SYSTEMS",
            right_sub="Lasting Guardrails",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why Finger-Pointing Breaks Teams",
            subtitle="If one typo can break prod, the missing guardrail is the bug",
            steps=[
                ("Blame 'Human Error'", "People hide near-misses and fear incident deploys", AMBER),
                ("Vague Fix: 'Be More Careful'", "Reminders decay in weeks -> same outage repeats", CORAL),
                ("25 Unowned Action Items", "Wait 2 weeks -> Slack blurs -> wishlist rots in wiki", CORAL),
            ],
            metric_badge="Replace willpower with CI & automated guardrails",
        ),
        _timeline(
            7.0,
            title="Blameless Postmortem Pipeline",
            subtitle="Draft within 24-48h while logs & graphs are fresh",
            badge="4 CONCRETE ARTIFACTS",
            accent=CYAN,
            steps=[
                ("T+0h", "Mitigate & Preserve Context", "Save Grafana graphs, exact UTC times, & Slack calls"),
                ("T+24h", "Objective UTC Timeline", "Start time -> alert time -> mitigation -> impact metrics"),
                ("Review", "Contributing Factors", "Ask 'How did tooling allow this?', never 'Who clicked?'"),
                ("Sprint", "2-4 Owned Action Items", "Every safeguard gets 1 owner, Jira ticket, & due date"),
            ],
        ),
        _code(
            6.0,
            title="Lightweight Postmortem Doc",
            subtitle="Factual timeline + concrete sprint backlog tasks",
            filename="INC-2026-041.md",
            code_lines=[
                ("# Incident: INC-2026-041 (Checkout 502)", "accent"),
                ("- Duration: 2026-12-08 02:14-02:38 UTC (24m)", "normal"),
                ("- Impact: 18,400 failed reqs | 55% error budget", "highlight"),
                ("## Timeline (UTC)", "accent"),
                ("- 02:11 - Terraform apply touched prod-rds", "normal"),
                ("- 02:14 - RDS rebooted; Checkout 5xx hit 62%", "normal"),
                ("- 02:16 - CheckoutErrorBudgetFastBurn paged", "ok"),
                ("## Action Items (2-4 High Leverage)", "accent"),
                ("- [SRE-412] Block RDS param reboot via OPA (@alex)", "ok"),
                ("- [API-109] Add read-replica circuit fallback (@sam)", "ok"),
            ],
            verify_cmd="gh issue list --label postmortem-action",
            verify_out="2 owned P1 safeguards scheduled in active sprint",
        ),
        _decision(
            6.0,
            title="Postmortem Culture Checklist",
            card_a_title="ANTI-PATTERNS",
            card_a_accent=CORAL,
            card_a_items=[
                "Writing 'engineer should be careful'",
                "Waiting 2 weeks to draft the timeline",
                "Skipping near-misses caught at 1% canary",
            ],
            card_b_title="HIGH-LEVERAGE HABITS",
            card_b_accent=EMERALD,
            card_b_items=[
                "Auto-trigger on Sev-1/2 or >20% budget burn",
                "Ship 2-4 automated CI/infra guardrails",
                "Share summaries openly across all teams",
            ],
            mono_rows=[
                ("Draft", "24-48h window", "metrics still fresh"),
                ("Fixes", "Owned Jira", "automated defaults"),
            ],
        ),
    ]


def _sb_sbom_supply_chain(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title=":latest",
            left_sub="Mutable Tag",
            right_title="@sha256 + SBOM",
            right_sub="Signed Provenance",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why Mutable Tags Are Dangerous",
            subtitle="When a 0-day drops, can you find every vulnerable pod?",
            steps=[
                ("Tag :v1.4 Silently Overwritten", "Swapped image passes K8s pull without signature check", AMBER),
                ("Lockfile Scans Miss OS CVEs", "Source checks miss OpenSSL, curl & glibc in base image", CORAL),
                ("Zero-Day Blast Radius", "No SBOM attestation -> scrambling across 50 repos", CORAL),
            ],
            metric_badge="Tags are sticky notes; signed digests are proof",
        ),
        _timeline(
            7.5,
            title="End-to-End Supply Chain Loop",
            subtitle="Build -> SBOM -> Scan -> Cosign -> Cluster Admission",
            badge="ARTIFACT PROVENANCE",
            accent=EMERALD,
            steps=[
                ("1. Build", "Pin Immutable @sha256", "Produce OCI digest; never deploy mutable :latest"),
                ("2. SBOM", "syft Generates SPDX JSON", "Captures OS packages + app deps from final image"),
                ("3. Scan", "grype Offline CVE Gate", "Fails build on high/critical CVEs in seconds"),
                ("4. Sign", "cosign Keyless OIDC Sign", "Signs digest + pushes SBOM attestation to registry"),
                ("5. Admit", "Kyverno ClusterPolicy", "Rejects unsigned or tampered images at deploy time"),
            ],
        ),
        _code(
            7.5,
            title="Syft + Grype + Cosign + Kyverno",
            subtitle="Keyless OIDC signing with Rekor transparency log",
            filename="supply-chain-ci.sh",
            code_lines=[
                ("# 1. Generate SPDX SBOM from final OCI image", "comment"),
                ("syft registry.io/api@sha256:9f86... -o spdx-json > sbom.json", "accent"),
                ("# 2. Offline CVE scan against SBOM", "comment"),
                ("grype sbom:./sbom.json --fail-on high", "highlight"),
                ("# 3. Sign digest & attach SBOM attestation (OIDC)", "comment"),
                ("cosign sign --yes registry.io/api@sha256:9f86...", "ok"),
                ("cosign attest --predicate sbom.json --type spdxjson \\", "ok"),
                ("  registry.io/api@sha256:9f86...", "normal"),
                ("# 4. Kyverno admission:", "comment"),
                ("validationFailureAction: Enforce  # Verify Cosign sig", "highlight"),
            ],
            verify_cmd="cosign verify registry.io/api@sha256:9f86...",
            verify_out="Verified OK  •  Rekor log + SBOM attestation present",
        ),
        _decision(
            6.5,
            title="Supply Chain Checklist",
            card_a_title="WATCH OUT FOR",
            card_a_accent=CORAL,
            card_a_items=[
                "Deploying :v1.2 tags after signing digest",
                "Scanning source lockfiles without OS layers",
                "Enabling Enforce before testing kube-system",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Scan built OCI image with syft + grype",
                "Push cosign signatures + SBOM to registry",
                "Start Kyverno in Audit, then Enforce prod",
            ],
            mono_rows=[
                ("SBOM", "syft + grype", "search 0-days fast"),
                ("Admit", "cosign + Kyverno", "blocks unsigned pods"),
            ],
        ),
    ]


def _sb_finops(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="BUY RIS FIRST",
            left_sub="Locks Waste In",
            right_title="FINOPS ORDER",
            right_sub="Cut -> Size -> Commit",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Where Cloud Bills Quietly Bleed",
            subtitle="Provisioned zombie infra bills 24/7 with zero traffic",
            steps=[
                ("Unattached EBS + Idle EIPs", "Retain PVCs leave orphaned volumes & billed IPs", AMBER),
                ("168h/wk Non-Prod Clusters", "Dev/staging EKS + RDS run nights & weekends (~45h used)", CORAL),
                ("3-AZ Idle NAT GWs & Cross-AZ", "$100+/mo per NAT GW + $0.02/GB chatty cross-AZ fees", CORAL),
            ],
            metric_badge="Never buy Savings Plans for idle 7 PM instances",
        ),
        _timeline(
            6.5,
            title="The 3-Phase FinOps Sequence",
            subtitle="Always clean waste and right-size BEFORE committing",
            badge="30% SPEND REDUCTION",
            accent=EMERALD,
            steps=[
                ("PHASE 1", "Eliminate Zombie Waste", "Snapshot+delete orphaned EBS, free EIPs, S3 multipart rules"),
                ("PHASE 2", "Stop Non-Prod Off-Hours", "Schedule dev EKS/RDS shutdown evenings & weekends (-65%)"),
                ("PHASE 3", "Right-Size from 30d p95", "Downsize m6i.2xlarge -> m6i.large + migrate gp2 -> gp3"),
                ("PHASE 4", "Commit Savings Plans", "Lock flexible Compute Savings Plans on clean baseline"),
            ],
        ),
        _code(
            7.0,
            title="15-Min AWS Waste Discovery",
            subtitle="Read-only audit commands before automating cleanup",
            filename="finops_audit.sh",
            code_lines=[
                ("# 1. Find unattached EBS volumes (status=available)", "comment"),
                ("aws ec2 describe-volumes \\", "accent"),
                ("  --filters Name=status,Values=available \\", "normal"),
                ("  --query \"Volumes[*].[VolumeId,Size,VolumeType]\"", "highlight"),
                ("# 2. Find idle unassociated Elastic IPs", "comment"),
                ("aws ec2 describe-addresses \\", "accent"),
                ("  --query \"Addresses[?AssociationId==null].PublicIp\"", "highlight"),
                ("# 3. Enforce env + owner tags in Terraform CI", "comment"),
                ("tags = { env = \"dev\", owner = \"payments\", ttl = \"19:00\" }", "ok"),
            ],
            verify_cmd="aws ce get-cost-and-usage --granularity MONTHLY",
            verify_out="Zombie cleanup + dev schedules: -$4,820/mo (-31%)",
        ),
        _decision(
            6.5,
            title="FinOps Execution Checklist",
            card_a_title="EXPENSIVE MISTAKES",
            card_a_accent=CORAL,
            card_a_items=[
                "Deleting EBS without 30d safety snapshot",
                "Ignoring S3 AbortIncompleteMultipartUpload",
                "Buying RIs before right-sizing p95 CPU/RAM",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Audit orphan EBS, EIPs, LBs, & gp2 -> gp3",
                "Schedule non-prod EKS/RDS off-hours stops",
                "Enforce owner/env tags + AWS Budget alerts",
            ],
            mono_rows=[
                ("Storage", "gp2 -> gp3 + S3", "instant savings"),
                ("Compute", "Right-size -> SP", "30%+ monthly cut"),
            ],
        ),
    ]


def _sb_kafka_dlq(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="BLOCKED OFFSET",
            left_sub="1 Bad Msg Stalls All",
            right_title="DLQ ISOLATION",
            right_sub="Partition Flows",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="How Poison Pills Freeze Kafka",
            subtitle="Offsets commit sequentially per partition",
            steps=[
                ("Malformed JSON / Null Hits Partition 0", "Deserialization or schema check throws forever", AMBER),
                ("Consumer Loops on Offset 42", "Cannot advance offset -> 1 bad event holds partition", CORAL),
                ("Millions of Valid Orders Pile Up", "Consumer lag explodes; sleeping > max.poll triggers rebalance", CORAL),
            ],
            metric_badge="1 corrupt payload stalls an entire consumer group",
        ),
        _flow(
            7.0,
            title="DLQ Error Classification Flow",
            subtitle="Separate transient retries from permanent poison pills",
            title_color=CYAN,
            mid_nodes=[FlowNode("Kafka Consumer", "Classify Error + Bounds", CYAN)],
            bot_nodes=[
                FlowNode("Commit Offset", "Processed OK"),
                FlowNode("Retry Topic", "Transient 503"),
                FlowNode("orders.dlq", "+ Headers & Alert"),
            ],
            cases=[
                FlowCase("Event #41: Valid Order JSON", "Business logic OK -> Commit Offset 41", EMERALD, 0),
                FlowCase("Event #42: Transient DB Timeout", "Bounded retry x3 -> Non-blocking retry", AMBER, 1),
                FlowCase("Event #43: Bad Schema Poison Pill!", "Flush to orders.dlq + ACK -> Advance!", CORAL, 2),
            ],
            default_callout=["Flush DLQ producer ACK BEFORE committing source offset!"],
            callout_accent=CYAN,
        ),
        _code(
            7.0,
            title="Safe DLQ Consumer + Alert",
            subtitle="Attach forensic headers & alert when DLQ rate > 0",
            filename="dlq_consumer.py",
            code_lines=[
                ("MAX_RETRIES = 3", "normal"),
                ("def process_record(msg):", "normal"),
                ("  try:", "normal"),
                ("    handle(parse_and_validate(msg.value()))", "accent"),
                ("  except NonRetryableSchemaError as exc:", "highlight"),
                ("    dlq_headers = { 'orig_topic': msg.topic(),", "accent"),
                ("      'offset': msg.offset(), 'error': str(exc) }", "accent"),
                ("    dlq_producer.produce(", "ok"),
                ("      'orders.dlq', msg.value(), headers=dlq_headers)", "ok"),
                ("    dlq_producer.flush()  # Verify ACK before commit!", "highlight"),
                ("    consumer.commit(msg)", "ok"),
            ],
            verify_cmd="promql: rate(kafka_dlq_messages_total[5m]) > 0",
            verify_out="Partition 0 lag: 0  •  Poison pill isolated to orders.dlq",
        ),
        _decision(
            7.0,
            title="DLQ Production Rules",
            card_a_title="DLQ ANTI-PATTERNS",
            card_a_accent=CORAL,
            card_a_items=[
                "Write-only DLQ with no alert or replay CLI",
                "Committing offset before DLQ flush() ACK",
                "Sleeping 60s inside poll() -> rebalance storm",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Include topic, partition, offset, & exception",
                "Set 14-30d retention on *.dlq + alert > 0",
                "Make handlers idempotent for safe DLQ replay",
            ],
            mono_rows=[
                ("Transient", "Retry x3", "non-blocking topic"),
                ("Poison", "Flush DLQ -> ACK", "partition unblocked"),
            ],
        ),
    ]


def _sb_redis_stampede(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="10,000 MISSES",
            left_sub="DB 100% CPU",
            right_title="SINGLEFLIGHT",
            right_sub="1 Rebuild Query",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="How Cache Stampedes Flatten DBs",
            subtitle="10,000 RPS hits one expired hot key simultaneously",
            steps=[
                ("Hot Key Expires at Peak Traffic", "Or 50,000 warmed keys share identical EX 3600 TTL", AMBER),
                ("500+ Pods See Cache Miss", "All 500 pods fire the exact same 200ms SQL query", CORAL),
                ("Postgres Saturates -> Cascade", "CPU hits 100%, pools exhaust, unrelated routes time out", CORAL),
            ],
            metric_badge="Never let N cache misses trigger N DB rebuilds",
        ),
        _compare(
            6.5,
            title="3-Layer Stampede Defense",
            subtitle="TTL Jitter + Singleflight Mutex + Stale-While-Revalidate",
            bad_heading="UNPROTECTED REDIS CACHE",
            bad_rows=[
                ("EX 3600 on 50k bulk keys", "CLIFF -> all expire at 01:00", True),
                ("500 concurrent misses", "500 identical DB queries", True),
                ("Nonexistent IDs (penetration)", "Bypasses cache on every hit", True),
            ],
            good_heading="STAMPEDE-PROOF REDIS CACHE",
            good_rows=[
                ("300s + random(0, 60s)", "Smooth staggered expiry", True),
                ("SET lock NX PX 5000", "ONLY 1 worker queries DB", True),
                ("Soft TTL + Negative Cache", "Serves stale + 30s null cache", True),
            ],
        ),
        _code(
            8.0,
            title="Soft TTL + Distributed Mutex",
            subtitle="Background refresh serves stale fast; unlock by token!",
            filename="cache_stampede.py",
            code_lines=[
                ("entry = json.loads(redis.get(key))", "normal"),
                ("if now < entry['refresh_at']:", "ok"),
                ("  return entry['data']  # Fresh hit", "normal"),
                ("token = str(uuid.uuid4())", "normal"),
                ("if redis.set(f'lock:{key}', token, nx=True, px=5000):", "highlight"),
                ("  data = fetch_fn()  # Only 1 caller rebuilds!", "accent"),
                ("  ttl = hard_ttl + random.randint(0, 60)  # Jitter", "ok"),
                ("  redis.set(key, encode(data, soft_ttl), ex=ttl)", "normal"),
                ("  release_if_owner(f'lock:{key}', token)", "accent"),
                ("  return data", "normal"),
                ("return entry['data']  # Peers serve stale safely!", "ok"),
            ],
            verify_cmd="k6 run --vus 500 cache_flush_spike.js",
            verify_out="DB active connections: 1 (coalesced)  •  p99: 8ms",
        ),
        _decision(
            7.5,
            title="Cache Protection Checklist",
            card_a_title="SUBTLE BUGS TO AVOID",
            card_a_accent=CORAL,
            card_a_items=[
                "Blind finally: del(lock) without owner token",
                "Uniform EX 3600 on bulk cache warm-ups",
                "Failing open to DB when Redis restarts",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Add 10-20% randomized jitter to all TTLs",
                "Use singleflight / SET NX PX on hot keys",
                "Cache negative nulls 15-30s + breaker guard",
            ],
            mono_rows=[
                ("Jitter", "TTL + rand(10-20%)", "no expiry cliffs"),
                ("Lock", "SET NX PX + token", "1 DB query per miss"),
            ],
        ),
    ]


def _sb_dr_rpo_rto(t: dict[str, Any]) -> list[SceneSpec]:
    return [
        _hook(
            3.5,
            headline_top=t["headline_top"],
            headline_accent=t["headline_accent"],
            subtitle=t["subtitle"],
            left_title="CHECKBOX DR",
            left_sub="Untested Snapshots",
            right_title="WEEKLY DRILL",
            right_sub="Proven RPO/RTO",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.5,
            title="Why Untested Backups Fail Incidents",
            subtitle="Daily snapshots mean nothing without verified restoration",
            steps=[
                ("Same-Account Backup Storage", "Compromised root/CI deletes DB + every snapshot", AMBER),
                ("EBS Lazy Hydration Stalls", "Volumes restore fast, then crawl on first read I/O", CORAL),
                ("Missing DNS/KMS/VPC Runbooks", "20m DB restore still misses 1h RTO without DNS plan", CORAL),
            ],
            metric_badge="Unverified backup = unverified assumption",
        ),
        _timeline(
            7.0,
            title="Automated Isolated Restore Drill",
            subtitle="Prove RPO (data loss) and RTO (recovery time) weekly",
            badge="WEEKLY SANDBOX DR DRILL",
            accent=CYAN,
            steps=[
                ("RPO Anchor", "Cross-Account WORM Copy", "PITR + immutable snapshots in SCP-locked backup account"),
                ("Restore", "Isolated Sandbox VPC", "Zero external egress so drills never email/charge users"),
                ("Validate", "Checksums & Newest Row", "Assert row counts, schema integrity & latest txn time"),
                ("Measure", "Log Actual RTO Timing", "Track end-to-end minutes including KMS & DNS cutover"),
            ],
        ),
        _code(
            7.5,
            title="Automated Sandbox DR Script",
            subtitle="Measure real restore seconds without touching prod",
            filename="weekly_dr_drill.sh",
            code_lines=[
                ("#!/usr/bin/env bash", "comment"),
                ("set -euo pipefail", "normal"),
                ("START_TS=$(date +%s)", "normal"),
                ("TARGET_ID=\"dr-drill-$(date +%Y%m%d-%H%M)\"", "accent"),
                ("aws rds restore-db-instance-to-point-in-time \\", "highlight"),
                ("  --source-db-instance-identifier prod-orders-db \\", "normal"),
                ("  --target-db-instance-identifier \"$TARGET_ID\" \\", "normal"),
                ("  --db-subnet-group-name isolated-dr-subnets", "accent"),
                ("aws rds wait db-instance-available", "normal"),
                ("  --db-instance-identifier \"$TARGET_ID\"", "normal"),
                ("psql \"$DR_URL\" -c \"SELECT count(*) FROM orders;\"", "ok"),
                ("echo \"Measured RTO: $(( $(date +%s) - START_TS ))s\"", "highlight"),
            ],
            verify_cmd="./weekly_dr_drill.sh",
            verify_out="Checksum OK  •  RPO: 42s  •  Measured RTO: 14m 18s (Target < 30m)",
        ),
        _decision(
            6.5,
            title="Disaster Recovery Checklist",
            card_a_title="DANGEROUS GAPS",
            card_a_accent=CORAL,
            card_a_items=[
                "Backups stored in same AWS/GCP account",
                "Restoring into VPC with live cron/webhooks",
                "Forgetting EBS Fast Snapshot Restore I/O",
            ],
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=[
                "Replicate cross-region to locked account",
                "Automate weekly isolated restore + checksum",
                "Test KMS rotation & DNS cutover in runbook",
            ],
            mono_rows=[
                ("RPO", "Max Data Loss", "PITR + immutable copy"),
                ("RTO", "Max Downtime", "timed weekly restore"),
            ],
        ),
    ]


STORYBOARD_BUILDERS: dict[str, Callable[[dict[str, Any]], list[SceneSpec]]] = {
    "reverse-proxy-vs-load-balancer": _sb_reverse_proxy,
    "prometheus-vs-opentelemetry": _sb_prometheus_otel,
    "immutable-infrastructure-principle": _sb_immutable_infra,
    "pod-disruption-budgets": _sb_pdb,
    "hpa-autoscaling-mistakes": _sb_hpa,
    "docker-layer-caching-order": _sb_docker_cache,
    "container-rootless-security": _sb_rootless_security,
    "terraform-modules-versioning": _sb_tf_versioning,
    "circuit-breakers-retries": _sb_circuit_breakers,
    "graceful-shutdown-sigterm": _sb_graceful_shutdown,
    "dns-ttl-cache-gotchas": _sb_dns_ttl,
    "tls-cert-automation": _sb_tls_certs,
    "structured-json-logging": _sb_json_logging,
    "slo-error-budgets-guide": _sb_slo_budgets,
    "blameless-postmortems": _sb_postmortems,
    "ci-sbom-supply-chain": _sb_sbom_supply_chain,
    "finops-cloud-waste-cuts": _sb_finops,
    "kafka-dlq-poison-pills": _sb_kafka_dlq,
    "redis-cache-stampede": _sb_redis_stampede,
    "dr-rpo-rto-testing": _sb_dr_rpo_rto,
}

from reel_storyboards_practical import PRACTICAL_STORYBOARD_BUILDERS

STORYBOARD_BUILDERS.update(PRACTICAL_STORYBOARD_BUILDERS)


# ---------------------------------------------------------------------------
# Generic deep fallback for any future / custom topics (25s+ automatically)
# ---------------------------------------------------------------------------

def _strip_tags(fragment: str) -> str:
    return html_lib.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def _extract_html_hints(html_text: str) -> dict[str, Any]:
    """Extract failure bullets, code lines, pitfalls, and checklist from explanation HTML."""
    hints: dict[str, Any] = {"breaks": [], "code": [], "pitfalls": [], "checklist": []}
    sections = re.split(r"<h2>(.*?)</h2>", html_text, flags=re.S | re.I)
    for idx in range(1, len(sections), 2):
        heading = _strip_tags(sections[idx]).lower()
        body = sections[idx + 1]
        if "break" in heading:
            for p in re.findall(r"<p>(.*?)</p>", body, flags=re.S):
                clean = _strip_tags(p)
                if clean:
                    hints["breaks"].append(clean[:120])
        elif "config" in heading or "command" in heading or "walkthrough" in heading:
            codes = re.findall(r"<pre><code>(.*?)</code></pre>", body, flags=re.S)
            if codes:
                raw_lines = [ln for ln in html_lib.unescape(codes[0]).splitlines() if ln.strip()]
                hints["code"] = raw_lines[:10]
        elif "pitfall" in heading:
            for li in re.findall(r"<li>(.*?)</li>", body, flags=re.S):
                clean = _strip_tags(li)
                if clean:
                    hints["pitfalls"].append(clean.split(":")[0][:68])
        elif "checklist" in heading:
            for li in re.findall(r"<li>(.*?)</li>", body, flags=re.S):
                clean = _strip_tags(li)
                if clean:
                    hints["checklist"].append(clean[:72])
    return hints


def build_fallback_storyboard(
    topic: dict[str, Any],
    html_text: str | None = None,
) -> list[SceneSpec]:
    """Build a 25s+ deep 5-scene storyboard from any topic dict + optional HTML."""
    hints = _extract_html_hints(html_text) if html_text else {"breaks": [], "code": [], "pitfalls": [], "checklist": []}
    points = list(topic.get("points", []))
    while len(points) < 3:
        points.append("Apply automated guardrails and verify in staging before production")

    break_steps = [
        ("Misconfigured Defaults", hints["breaks"][0] if hints["breaks"] else points[0], AMBER),
        ("Production Impact", hints["breaks"][1] if len(hints["breaks"]) > 1 else "Cascading latency, drift, or downtime under load", CORAL),
        ("Fix Pattern", str(topic.get("command", points[1])), EMERALD),
    ]
    code_lines = [
        (ln, "accent" if idx % 3 == 1 else "normal")
        for idx, ln in enumerate(hints["code"])
    ] or [
        ("# Production Pattern:", "comment"),
        (str(topic.get("command", "")), "highlight"),
        ("# Rules:", "comment"),
        (f"1. {points[0]}", "normal"),
        (f"2. {points[1]}", "accent"),
        (f"3. {points[2]}", "ok"),
    ]
    pitfalls = hints["pitfalls"][:3] or [
        "Skipping automated validation in CI/CD",
        "Deploying unpinned or unverified defaults",
        "Missing observability before traffic cutover",
    ]
    checklist = hints["checklist"][:3] or [str(p)[:72] for p in points[:3]]

    return [
        _hook(
            3.5,
            headline_top=str(topic["headline_top"]),
            headline_accent=str(topic["headline_accent"]),
            subtitle=str(topic["subtitle"]),
            left_title="NAIVE",
            left_sub="Prod Risk",
            right_title="HARDENED",
            right_sub="Zero-Drift",
            left_accent=CORAL,
            right_accent=EMERALD,
        ),
        _failure(
            5.0,
            title="Why Naive Setups Fail",
            subtitle=str(topic["subtitle"]),
            steps=break_steps,
        ),
        _timeline(
            6.0,
            title="How To Implement Safely",
            subtitle=str(topic["command"]),
            badge=str(topic.get("pillar", "DEVOPS")).upper(),
            accent=CYAN,
            steps=[
                ("STEP 1", "Core Guardrail", str(points[0])),
                ("STEP 2", "Operational Safety", str(points[1])),
                ("STEP 3", "Verify & Monitor", str(points[2])),
            ],
        ),
        _code(
            6.0,
            title="Production Walkthrough",
            subtitle="Reference configuration & verification",
            filename=f"{topic['id']}.conf",
            code_lines=code_lines,
            verify_cmd=str(topic["command"]),
            verify_out="[OK] Production guardrails verified",
        ),
        _decision(
            5.5,
            title="Avoid vs Production Checklist",
            card_a_title="COMMON PITFALLS",
            card_a_accent=CORAL,
            card_a_items=pitfalls,
            card_b_title="PRE-DEPLOY CHECKLIST",
            card_b_accent=EMERALD,
            card_b_items=checklist,
            mono_rows=[
                ("Pillar", str(topic.get("pillar", "DEVOPS")), "deep-dive ready"),
                ("Cmd", str(topic["command"])[:36], "save for deploy"),
            ],
        ),
    ]


def build_storyboard(
    topic: dict[str, Any],
    *,
    repo_root: Path | None = None,
    duration: float | None = None,
) -> Storyboard:
    """Resolve the concept storyboard for topic and optionally scale duration."""
    topic_id = str(topic["id"])
    pillar = str(topic.get("pillar", "DEVOPS"))

    builder = STORYBOARD_BUILDERS.get(topic_id)
    if builder is not None:
        scenes = builder(topic)
    else:
        html_text: str | None = None
        if repo_root is not None:
            html_path = repo_root / "content" / "explanations" / f"{topic_id}.html"
            if html_path.is_file():
                html_text = html_path.read_text(encoding="utf-8")
        scenes = build_fallback_storyboard(topic, html_text=html_text)

    sb = Storyboard(topic_id=topic_id, pillar=pillar, scenes=scenes)
    if duration is not None:
        return sb.scaled(duration)
    return sb
