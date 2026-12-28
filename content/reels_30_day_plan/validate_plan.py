"""Strict validator for @deploy.sys 30-day (150-reel) Instagram Reels production JSON plan."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent.parent

REQUIRED_TOP_KEYS = {
    "day",
    "slot",
    "recommended_post_time",
    "format_archetype",
    "id",
    "pillar",
    "headline_top",
    "headline_accent",
    "subtitle",
    "command",
    "points",
    "target_duration_sec",
    "hook_0_3s",
    "voiceover_script",
    "scenes",
    "terminal_vhs_commands",
    "audio_spec",
    "instagram_caption",
    "hashtags",
    "media_type",
}

ALLOWED_PILLARS = {
    "KUBERNETES",
    "CONTAINERS",
    "LINUX & SRE",
    "NETWORKING",
    "INFRASTRUCTURE AS CODE",
    "CI/CD",
    "DEVSECOPS",
    "OBSERVABILITY",
    "SYSTEM DESIGN",
    "FINOPS & CLOUD",
    "AI INFRA",
}

SLOT_ARCHETYPE = {
    1: "visual_architecture",
    2: "interview_quiz",
    3: "terminal_fix",
    4: "outage_story",
    5: "contrarian_trend",
}

ALLOWED_VISUAL_TYPES = {
    "kinetic_hook",
    "diagram_animation",
    "terminal_demo",
    "code_diff",
    "split_comparison",
    "cta_loop",
}

ALLOWED_SFX = {
    "whoosh",
    "keystroke_burst",
    "error_buzz",
    "glitch_hit",
    "success_chime",
    "bass_drop",
}

BANNED_HEADLINE_PATTERNS = re.compile(
    r"\b(EXPLAINED|GUIDE TO|INTRODUCTION TO|BASICS OF|OVERVIEW OF|TUTORIAL|CHEATSHEET FOR)\b",
    re.IGNORECASE,
)

PROMPT_EXCLUDED_56 = {
    "docker-multistage-builds",
    "k8s-liveness-vs-readiness",
    "terraform-remote-state-locking",
    "golden-signals-sre",
    "kubernetes-resource-requests-limits",
    "gitops-pull-vs-push",
    "canary-deployments-explained",
    "linux-troubleshooting-5-commands",
    "secrets-management-zero-trust",
    "helm-vs-kustomize",
    "cicd-caching-speedup",
    "prometheus-vs-opentelemetry",
    "db-migrations-expand-contract",
    "immutable-infrastructure-principle",
    "pod-disruption-budgets",
    "hpa-autoscaling-mistakes",
    "docker-layer-caching-order",
    "container-rootless-security",
    "terraform-modules-versioning",
    "circuit-breakers-retries",
    "graceful-shutdown-sigterm",
    "dns-ttl-cache-gotchas",
    "tls-cert-automation",
    "structured-json-logging",
    "slo-error-budgets-guide",
    "blameless-postmortems",
    "ci-sbom-supply-chain",
    "finops-cloud-waste-cuts",
    "kafka-dlq-poison-pills",
    "redis-cache-stampede",
    "dr-rpo-rto-testing",
    "k8s-crashloopbackoff-empty-logs",
    "k8s-pod-pending-empty-nodes",
    "k8s-pod-stuck-terminating",
    "k8s-service-clusterip-timeout",
    "k8s-oomkill-vs-node-eviction",
    "k8s-rollout-502-prestop-hook",
    "linux-deleted-file-disk-full",
    "docker-buildkit-secrets",
    "docker-multiarch-exec-format-error",
    "container-pid1-exec-sigterm",
    "linux-low-cpu-frozen-server",
    "linux-inode-exhaustion-df-i",
    "aws-nat-gateway-vpc-endpoints",
    "tls-incomplete-cert-chain",
    "distroless-debug-nsenter-netshoot",
    "terraform-console-drift-refresh",
    "terraform-prevent-destroy-rds",
    "terraform-moved-blocks-refactor",
    "terraform-stale-state-lock-recovery",
    "cicd-pin-actions-and-lockfiles",
    "cicd-immutable-image-rollback",
    "resilience-retry-storms-jitter",
    "database-read-replica-lag",
    "zero-downtime-db-secret-rotation",
    "sre-slo-burn-rate-alerting",
}


def load_banned_ids(plan_ids: set[str] | None = None) -> set[str]:
    banned = set(PROMPT_EXCLUDED_56)
    topics_path = REPO_ROOT / "content" / "topics.json"
    history_path = REPO_ROOT / "content" / "history.json"
    if topics_path.exists():
        banned |= {x["id"] for x in json.loads(topics_path.read_text(encoding="utf-8"))}
    if history_path.exists():
        hist_ids = {x["topic_id"] for x in json.loads(history_path.read_text(encoding="utf-8"))["posted"]}
        if plan_ids:
            hist_ids -= plan_ids
        banned |= hist_ids
    return banned


def word_count(text: str) -> int:
    cleaned = re.sub(r"\[pause\]", " ", text, flags=re.IGNORECASE)
    return len([w for w in cleaned.split() if re.search(r"[A-Za-z0-9]", w)])


def validate_reel(reel: dict, expected_day: int, expected_slot: int, banned: set[str], bp_map: dict) -> list[str]:
    errs: list[str] = []
    prefix = f"Day {expected_day:02d} Slot {expected_slot} ({reel.get('id', '?')})"

    missing = REQUIRED_TOP_KEYS - set(reel.keys())
    extra = set(reel.keys()) - REQUIRED_TOP_KEYS
    if missing:
        errs.append(f"{prefix}: missing keys {sorted(missing)}")
    if extra:
        errs.append(f"{prefix}: unexpected keys {sorted(extra)}")

    if reel.get("day") != expected_day:
        errs.append(f"{prefix}: day={reel.get('day')} != {expected_day}")
    if reel.get("slot") != expected_slot:
        errs.append(f"{prefix}: slot={reel.get('slot')} != {expected_slot}")

    rid = str(reel.get("id", ""))
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", rid):
        errs.append(f"{prefix}: id not valid kebab-case: {rid!r}")
    if rid in banned:
        errs.append(f"{prefix}: id collides with excluded/history topic")

    bp_key = (expected_day, expected_slot)
    if bp_key in bp_map and rid != bp_map[bp_key]["id"]:
        errs.append(f"{prefix}: id does not match blueprint {bp_map[bp_key]['id']!r}")

    expected_arch = SLOT_ARCHETYPE[expected_slot]
    if reel.get("format_archetype") != expected_arch:
        errs.append(f"{prefix}: format_archetype={reel.get('format_archetype')!r} != {expected_arch!r}")

    if reel.get("pillar") not in ALLOWED_PILLARS:
        errs.append(f"{prefix}: invalid pillar {reel.get('pillar')!r}")

    if not re.fullmatch(r"\d{2}:\d{2}", str(reel.get("recommended_post_time", ""))):
        errs.append(f"{prefix}: invalid recommended_post_time {reel.get('recommended_post_time')!r}")

    for hk in ("headline_top", "headline_accent"):
        val = str(reel.get(hk, ""))
        if not val or val != val.upper():
            errs.append(f"{prefix}: {hk} must be non-empty UPPERCASE: {val!r}")
        wc = len(val.split())
        if wc > 4:
            errs.append(f"{prefix}: {hk} has {wc} words (max 4): {val!r}")
        if BANNED_HEADLINE_PATTERNS.search(val):
            errs.append(f"{prefix}: {hk} uses flat documentation headline: {val!r}")

    subtitle = str(reel.get("subtitle", ""))
    if not subtitle or len(subtitle.split()) > 12:
        errs.append(f"{prefix}: subtitle word count {len(subtitle.split())} (must be 1-12)")
    if BANNED_HEADLINE_PATTERNS.search(subtitle):
        errs.append(f"{prefix}: subtitle uses flat doc wording: {subtitle!r}")

    if not str(reel.get("command", "")).strip():
        errs.append(f"{prefix}: command is empty")

    pts = reel.get("points", [])
    if not isinstance(pts, list) or len(pts) != 3:
        errs.append(f"{prefix}: points must be array of exactly 3 strings")
    else:
        for i, p in enumerate(pts, 1):
            wc = len(str(p).split())
            if wc == 0 or wc > 14:
                errs.append(f"{prefix}: points[{i}] has {wc} words (max 14)")

    dur = reel.get("target_duration_sec")
    if expected_slot == 4:
        if not isinstance(dur, (int, float)) or not (35 <= dur <= 45):
            errs.append(f"{prefix}: slot 4 target_duration_sec={dur} must be 35..45")
    else:
        if dur != 35:
            errs.append(f"{prefix}: target_duration_sec={dur} must be 35")

    hook = reel.get("hook_0_3s", {})
    if not isinstance(hook, dict) or set(hook.keys()) != {"spoken", "on_screen"}:
        errs.append(f"{prefix}: hook_0_3s must have exact keys spoken, on_screen")
    else:
        hs = len(str(hook["spoken"]).split())
        ho = len(str(hook["on_screen"]).split())
        if hs == 0 or hs > 14:
            errs.append(f"{prefix}: hook_0_3s.spoken has {hs} words (max 14)")
        if ho == 0 or ho > 6:
            errs.append(f"{prefix}: hook_0_3s.on_screen has {ho} words (max 6)")

    vo = str(reel.get("voiceover_script", ""))
    vo_wc = word_count(vo)
    if not (85 <= vo_wc <= 110):
        errs.append(f"{prefix}: voiceover_script has {vo_wc} spoken words (must be 85-110)")
    if "[pause]" not in vo:
        errs.append(f"{prefix}: voiceover_script missing [pause] marker")

    # Scenes check
    scenes = reel.get("scenes", [])
    if not isinstance(scenes, list) or len(scenes) < 8:
        errs.append(f"{prefix}: scenes must be list of >=8 items (got {len(scenes) if isinstance(scenes, list) else type(scenes)})")
    else:
        prev_end = 0.0
        for idx, sc in enumerate(scenes):
            sc_req = {"start_sec", "end_sec", "visual_type", "on_screen_text", "visual_direction", "sfx"}
            if not isinstance(sc, dict) or set(sc.keys()) != sc_req:
                errs.append(f"{prefix}: scene[{idx}] keys mismatch")
                continue
            s0, s1 = sc["start_sec"], sc["end_sec"]
            if abs(s0 - prev_end) > 1e-6:
                errs.append(f"{prefix}: scene[{idx}] gap/overlap start_sec={s0} != prev_end={prev_end}")
            sd = s1 - s0
            if not (2.5 - 1e-6 <= sd <= 4.0 + 1e-6):
                errs.append(f"{prefix}: scene[{idx}] duration {sd}s outside [2.5, 4.0]")
            prev_end = s1
            if sc["visual_type"] not in ALLOWED_VISUAL_TYPES:
                errs.append(f"{prefix}: scene[{idx}] invalid visual_type {sc['visual_type']!r}")
            if sc["sfx"] not in ALLOWED_SFX:
                errs.append(f"{prefix}: scene[{idx}] invalid sfx {sc['sfx']!r}")
            ost_wc = len(str(sc["on_screen_text"]).split())
            if ost_wc == 0 or ost_wc > 8:
                errs.append(f"{prefix}: scene[{idx}] on_screen_text has {ost_wc} words (max 8): {sc['on_screen_text']!r}")
            if not str(sc["visual_direction"]).strip():
                errs.append(f"{prefix}: scene[{idx}] empty visual_direction")
        if isinstance(dur, (int, float)) and abs(prev_end - dur) > 1e-6:
            errs.append(f"{prefix}: scenes end at {prev_end}s != target_duration_sec={dur}s")
        if scenes and scenes[0].get("visual_type") != "kinetic_hook":
            errs.append(f"{prefix}: scene[0] must be kinetic_hook")
        if scenes and scenes[-1].get("visual_type") != "cta_loop":
            errs.append(f"{prefix}: last scene must be cta_loop")

    # VHS commands
    vhs = reel.get("terminal_vhs_commands", [])
    if not isinstance(vhs, list):
        errs.append(f"{prefix}: terminal_vhs_commands must be an array")
    else:
        if expected_slot == 3 and len(vhs) == 0:
            errs.append(f"{prefix}: slot 3 terminal_fix MUST include terminal_vhs_commands")
        for idx, item in enumerate(vhs):
            if not isinstance(item, dict) or set(item.keys()) != {"cmd", "output"}:
                errs.append(f"{prefix}: terminal_vhs_commands[{idx}] must have keys cmd, output")
                continue
            if not str(item["cmd"]).strip():
                errs.append(f"{prefix}: terminal_vhs_commands[{idx}].cmd empty")
            out_lines = [ln for ln in str(item["output"]).splitlines() if ln.strip() != ""]
            if len(out_lines) > 4:
                errs.append(f"{prefix}: terminal_vhs_commands[{idx}].output has {len(out_lines)} lines (max 4)")

    # Audio spec
    audio = reel.get("audio_spec", {})
    audio_req = {"voice_style", "speech_rate", "bgm_vibe", "bgm_volume_db"}
    if not isinstance(audio, dict) or set(audio.keys()) != audio_req:
        errs.append(f"{prefix}: audio_spec keys mismatch")
    elif not isinstance(audio["bgm_volume_db"], (int, float)) or not (-36 <= audio["bgm_volume_db"] <= -10):
        errs.append(f"{prefix}: audio_spec.bgm_volume_db={audio['bgm_volume_db']} unreasonable")

    # Caption & hashtags
    cap = str(reel.get("instagram_caption", "")).strip()
    if not cap:
        errs.append(f"{prefix}: instagram_caption empty")
    tags = str(reel.get("hashtags", "")).strip().split()
    if not (5 <= len(tags) <= 6):
        errs.append(f"{prefix}: hashtags count {len(tags)} (must be 5-6): {tags}")
    if not tags or tags[-1] != "#DeploySys":
        errs.append(f"{prefix}: hashtags must end with #DeploySys: {tags}")
    if any(not t.startswith("#") for t in tags):
        errs.append(f"{prefix}: all hashtags must start with '#': {tags}")

    if reel.get("media_type") != "REELS":
        errs.append(f"{prefix}: media_type must be 'REELS'")

    return errs


def main(args: list[str]) -> int:
    bp_path = ROOT / "blueprint.json"
    bp_map = {}
    if bp_path.exists():
        for entry in json.loads(bp_path.read_text(encoding="utf-8")):
            for item in entry["reels"]:
                bp_map[(item["day"], item["slot"])] = item
    plan_ids = {item["id"] for item in bp_map.values()}
    banned = load_banned_ids(plan_ids)

    if args:
        day_nums = [int(a) for a in args]
    else:
        day_nums = list(range(1, 31))

    all_errs: list[str] = []
    seen_ids: set[str] = set()
    pillar_counts: Counter[str] = Counter()
    total_reels = 0
    vo_words: list[int] = []

    for d in day_nums:
        fp = ROOT / f"day_{d:02d}.json"
        if not fp.exists():
            all_errs.append(f"Missing file: {fp.name}")
            continue
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            all_errs.append(f"{fp.name}: invalid JSON: {exc}")
            continue
        if not isinstance(data, list) or len(data) != 5:
            all_errs.append(f"{fp.name}: must be a JSON array of exactly 5 objects")
            continue
        for slot_idx, reel in enumerate(data, 1):
            total_reels += 1
            if not isinstance(reel, dict):
                all_errs.append(f"{fp.name} slot {slot_idx}: not an object")
                continue
            rid = str(reel.get("id", ""))
            if rid in seen_ids:
                all_errs.append(f"{fp.name} slot {slot_idx}: duplicate id across plan: {rid}")
            seen_ids.add(rid)
            pillar_counts[str(reel.get("pillar", ""))] += 1
            vo_words.append(word_count(str(reel.get("voiceover_script", ""))))
            all_errs.extend(validate_reel(reel, d, slot_idx, banned, bp_map))

    if all_errs:
        print(f"FAIL: {len(all_errs)} errors across {total_reels} checked Reels:")
        for e in all_errs:
            print(f"  - {e}")
        return 1

    avg_vo = sum(vo_words) / len(vo_words) if vo_words else 0
    print(f"PASS: {total_reels} Reels validated across {len(day_nums)} day file(s). 0 errors!")
    print(f"Voiceover word count: min={min(vo_words)}, avg={avg_vo:.1f}, max={max(vo_words)}")
    print("Pillar counts:", dict(sorted(pillar_counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
