#!/usr/bin/env python3
"""Dual-node MiniMax H3 (4-step Turbo I2V) parallel dispatcher: Spark GB10 + Windows RTX 5070 Ti (WSL2).

Architecture:
- Shared work queue (producer-consumer): whichever GPU finishes first immediately grabs the next job,
  eliminating straggler tail latency between RTX 5070 Ti (~135s/clip) and DGX Spark GB10 (~164-250s/clip).
- Pre-flight GPU idle check (--check) + code-level anti-gore/anti-talking-head safety gate.
- Auto-cleans remote output copies after scp pull (protects Spark disk) and calls POST /free on both nodes.

Usage:
  python3 multi_node_h3.py --check
  python3 multi_node_h3.py --manifest jobs.json --workers spark,win
  python3 multi_node_h3.py --manifest jobs.json --workers win --allow-busy
"""
from __future__ import annotations

import argparse
import base64
import json
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

BANNED_PROMPT_PAT = re.compile(
    r"anatomical\s+(?:human\s+)?forearm|muscle\s+fibers?|exposed\s+muscle|translucent\s+skin|"
    r"peeled\s+skin|raw\s+flesh|\bblood\b|\btendon|\bgore\b|human\s+face|talking\s+head|presenter",
    re.I,
)

NODES = {
    "spark": {
        "ssh": "spark-ts",
        "wsl": False,
        "port": 8199,
        "comfy_dir": "/home/mako/ComfyUI",
        "label": "Spark GB10 (121GB)",
    },
    "win": {
        "ssh": "thursday-win",
        "wsl": True,
        "port": 8199,
        "comfy_dir": "/home/mako/ComfyUI",
        "label": "Win RTX 5070 Ti (16GB)",
    },
}


def assert_safe_prompt(slug: str, prompt: str) -> None:
    m = BANNED_PROMPT_PAT.search(prompt)
    if m:
        raise ValueError(f"[SAFETY GATE BLOCKED] {slug} contains banned term: {m.group(0)!r}")


def run_remote_bash(node_key: str, bash_script: str, timeout: int = 900) -> subprocess.CompletedProcess:
    cfg = NODES[node_key]
    cmd = ["/usr/bin/ssh", "-o", "ConnectTimeout=8", "-o", "ServerAliveInterval=15", cfg["ssh"]]
    cmd.append("wsl bash -s" if cfg["wsl"] else "bash -s")
    return subprocess.run(cmd, input=bash_script, text=True, capture_output=True, timeout=timeout)


def check_node(node_key: str) -> dict:
    cfg = NODES[node_key]
    probe = f"""
set -e
gpu=$(nvidia-smi --query-gpu=name,utilization.gpu,memory.used,memory.total --format=csv,noheader 2>/dev/null || echo 'UNKNOWN,0,0,0')
disk=$(df -BG / | tail -n 1 | awk '{{print $4}}')
comfy=$(curl --noproxy '*' -sS --max-time 3 http://127.0.0.1:{cfg['port']}/system_stats >/dev/null 2>&1 && echo UP || echo DOWN)
echo "GPU=$gpu"
echo "DISK=$disk"
echo "COMFY=$comfy"
"""
    res = run_remote_bash(node_key, probe, timeout=25)
    if res.returncode != 0:
        return {"node": node_key, "ok": False, "err": (res.stderr or res.stdout).strip()[:200]}
    info = {"node": node_key, "ok": True, "label": cfg["label"]}
    for ln in res.stdout.splitlines():
        if "=" in ln:
            k, v = ln.split("=", 1)
            info[k.lower()] = v.strip()
    # Parse GPU utilization %
    util_m = re.search(r",\s*(\d+)\s*%", info.get("gpu", ""))
    info["util_pct"] = int(util_m.group(1)) if util_m else 0
    return info


def ensure_comfy_up(node_key: str) -> None:
    cfg = NODES[node_key]
    if node_key == "win":
        script = f"""
set -euo pipefail
if ! curl --noproxy '*' -sS --max-time 3 http://127.0.0.1:{cfg['port']}/system_stats >/dev/null 2>&1; then
  systemctl --user reset-failed comfyui-{cfg['port']}.service 2>/dev/null || true
  systemd-run --user --unit comfyui-{cfg['port']} --collect \
    --working-directory={cfg['comfy_dir']} \
    /home/mako/miniconda3/envs/comfyui-fp4/bin/python {cfg['comfy_dir']}/main.py \
    --listen 0.0.0.0 --port {cfg['port']} --disable-auto-launch
  for i in $(seq 1 40); do
    if curl --noproxy '*' -sS --max-time 2 http://127.0.0.1:{cfg['port']}/system_stats >/dev/null 2>&1; then
      echo "READY"
      exit 0
    fi
    sleep 2
  done
  exit 1
fi
echo "ALREADY_UP"
"""
    else:
        script = f"""
set -euo pipefail
curl --noproxy '*' -sS --max-time 4 http://127.0.0.1:{cfg['port']}/system_stats >/dev/null
echo "ALREADY_UP"
"""
    res = run_remote_bash(node_key, script, timeout=120)
    if res.returncode != 0:
        raise RuntimeError(f"[{node_key}] ComfyUI :{cfg['port']} unavailable: {res.stderr or res.stdout}")


def free_vram(node_key: str) -> None:
    cfg = NODES[node_key]
    script = (
        f"curl --noproxy '*' -s -X POST http://127.0.0.1:{cfg['port']}/free "
        f"-H 'Content-Type: application/json' -d '{{\"unload_models\":true,\"free_memory\":true}}' >/dev/null || true"
    )
    run_remote_bash(node_key, script, timeout=20)


def make_h3_workflow(slug: str, prompt: str, seed: int, frame_name: str, width: int, height: int, length: int) -> dict:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_fl2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors", "strength_model": 1.0}},
        "3": {"class_type": "LoadImage", "inputs": {"image": frame_name}},
        "4": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}},
        "5": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "6": {
            "class_type": "MiniMaxH3ImageToVideo",
            "inputs": {
                "clip": ["4", 0],
                "vae": ["5", 0],
                "first_frame": ["3", 0],
                "prompt": prompt,
                "width": width,
                "height": height,
                "length": length,
            },
        },
        "7": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "8": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "9": {"class_type": "BasicScheduler", "inputs": {"model": ["2", 0], "scheduler": "simple", "steps": 4, "denoise": 1.0}},
        "10": {"class_type": "BasicGuider", "inputs": {"model": ["2", 0], "conditioning": ["6", 0]}},
        "11": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["7", 0], "guider": ["10", 0], "sampler": ["8", 0], "sigmas": ["9", 0], "latent_image": ["6", 1]}},
        "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["5", 0]}},
        "13": {"class_type": "CreateVideo", "inputs": {"images": ["12", 0], "fps": 24.0}},
        "14": {"class_type": "SaveVideo", "inputs": {"video": ["13", 0], "filename_prefix": f"video/mn_{slug}", "format": "auto", "codec": "auto"}},
    }


def run_job_on_node(node_key: str, job: dict) -> dict:
    cfg = NODES[node_key]
    slug = job["slug"]
    img_path = Path(job["image"]).expanduser().resolve()
    out_mp4 = Path(job["out_mp4"]).expanduser().resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    frame_name = f"mn_{slug}{img_path.suffix.lower() or '.jpg'}"
    wf = make_h3_workflow(
        slug=slug,
        prompt=job["prompt"],
        seed=int(job.get("seed", 20261219)),
        frame_name=frame_name,
        width=int(job.get("width", 1024)),
        height=int(job.get("height", 576)),
        length=int(job.get("length", 124)),
    )
    img_b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    wf_b64 = base64.b64encode(json.dumps(wf).encode("utf-8")).decode("ascii")

    # Single atomic remote execution: upload frame -> queue prompt -> poll -> emit base64 MP4 -> delete remote temp
    remote_script = f"""set -euo pipefail
mkdir -p {cfg['comfy_dir']}/input
python3 -u - << 'PY'
import base64, json, sys, time, urllib.request
from pathlib import Path

comfy = Path({cfg['comfy_dir']!r})
inp = comfy / 'input' / {frame_name!r}
inp.write_bytes(base64.b64decode({img_b64!r}))
wf = json.loads(base64.b64decode({wf_b64!r}).decode('utf-8'))

opener = urllib.request.build_opener(urllib.request.ProxyHandler({{}}))
req = urllib.request.Request(
    'http://127.0.0.1:{cfg['port']}/prompt',
    data=json.dumps({{'prompt': wf}}).encode(),
    headers={{'Content-Type': 'application/json'}},
)
t0 = time.time()
pid = json.loads(opener.open(req, timeout=20).read().decode())['prompt_id']
rel = None
while True:
    time.sleep(3)
    h = json.loads(opener.open(f'http://127.0.0.1:{cfg['port']}/history/{{pid}}', timeout=15).read().decode())
    if pid in h:
        st = h[pid].get('status', {{}})
        if st.get('status_str') != 'success':
            sys.exit('COMFY_ERR: ' + json.dumps(st, ensure_ascii=False))
        outs = h[pid].get('outputs', {{}}).get('14', {{}})
        arr = outs.get('images') or outs.get('videos') or outs.get('gifs') or []
        fn = arr[0]['filename']
        sub = arr[0].get('subfolder', 'video')
        rel = f'{{sub}}/{{fn}}' if sub else fn
        break
    if time.time() - t0 > 1200:
        sys.exit('TIMEOUT_1200S')

dur = time.time() - t0
out_file = comfy / 'output' / rel
raw = out_file.read_bytes()
# Clean remote temp output & input to keep disk healthy (critical on Spark)
out_file.unlink(missing_ok=True)
inp.unlink(missing_ok=True)
print(f'META_DUR={{dur:.1f}}')
print(f'META_BYTES={{len(raw)}}')
print('BEGIN_MP4_B64')
print(base64.b64encode(raw).decode('ascii'))
print('END_MP4_B64')
PY
"""
    t_start = time.time()
    res = run_remote_bash(node_key, remote_script, timeout=1260)
    if res.returncode != 0:
        raise RuntimeError(f"[{node_key}] failed on {slug}:\n{res.stderr or res.stdout}")

    dur_remote, b64_lines, in_b64 = 0.0, [], False
    for ln in res.stdout.splitlines():
        if ln.startswith("META_DUR="):
            dur_remote = float(ln.split("=", 1)[1])
        elif ln == "BEGIN_MP4_B64":
            in_b64 = True
        elif ln == "END_MP4_B64":
            in_b64 = False
        elif in_b64:
            b64_lines.append(ln)
    if not b64_lines:
        raise RuntimeError(f"[{node_key}] no MP4 payload returned for {slug}")
    mp4_bytes = base64.b64decode("".join(b64_lines))
    out_mp4.write_bytes(mp4_bytes)
    return {
        "slug": slug,
        "node": node_key,
        "remote_dur_s": round(dur_remote, 1),
        "wall_dur_s": round(time.time() - t_start, 1),
        "size_kb": len(mp4_bytes) // 1024,
        "out_mp4": str(out_mp4),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Dual-node MiniMax H3 parallel dispatcher (Spark GB10 + Win RTX 5070 Ti)")
    ap.add_argument("--check", action="store_true", help="Only check GPU/disk/ComfyUI status on nodes")
    ap.add_argument("--manifest", help="Path to JSON list of jobs: [{slug, image, prompt, out_mp4, seed?}]")
    ap.add_argument("--workers", default="win,spark", help="Comma-separated nodes: win,spark (default, RTX 5070 Ti grabs first)")
    ap.add_argument("--allow-busy", action="store_true", help="Proceed even if GPU utilization > 25%%")
    ap.add_argument("--no-free", action="store_true", help="Keep models loaded in VRAM after finishing")
    ap.add_argument("--force", action="store_true", help="Overwrite existing output MP4s")
    args = ap.parse_args()

    worker_keys = [w.strip() for w in args.workers.split(",") if w.strip()]
    for w in worker_keys:
        if w not in NODES:
            sys.exit(f"Unknown worker: {w} (valid: {list(NODES)})")

    print("== Pre-flight Node Check ==", flush=True)
    active_nodes = []
    for w in worker_keys:
        st = check_node(w)
        if not st["ok"]:
            print(f"  [{w}] UNREACHABLE: {st['err']}", flush=True)
            continue
        print(f"  [{w}] {st['label']} | GPU={st['gpu']} | DiskFree={st['disk']} | Comfy={st['comfy']}", flush=True)
        if st["util_pct"] > 25 and not args.allow_busy:
            print(f"  [{w}] SKIPPED (GPU busy {st['util_pct']}% > 25%; pass --allow-busy to override)", flush=True)
            continue
        active_nodes.append(w)

    if args.check:
        return 0 if active_nodes else 1

    if not args.manifest:
        sys.exit("Pass --manifest <jobs.json> or --check")
    if not active_nodes:
        sys.exit("No idle/reachable GPU nodes available.")

    jobs = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    pending_jobs = []
    for j in jobs:
        assert_safe_prompt(j["slug"], j["prompt"])
        out_p = Path(j["out_mp4"]).expanduser()
        if not args.force and out_p.exists() and out_p.stat().st_size > 100_000:
            print(f"[SKIP] {j['slug']} already exists ({out_p.stat().st_size // 1024} KB)", flush=True)
            continue
        pending_jobs.append(j)

    if not pending_jobs:
        print("All jobs already completed.", flush=True)
        return 0

    print(f"== Safety gate passed ({len(pending_jobs)} pending jobs) | Active workers: {active_nodes} ==", flush=True)
    for w in active_nodes:
        ensure_comfy_up(w)
        print(f"  [{w}] ComfyUI ready on :{NODES[w]['port']}", flush=True)

    q: queue.Queue = queue.Queue()
    for j in pending_jobs:
        q.put(j)

    results, errors = [], []
    lock = threading.Lock()
    t_wall0 = time.time()

    def worker_loop(node_key: str) -> None:
        while True:
            try:
                job = q.get_nowait()
            except queue.Empty:
                return
            print(f"  [{node_key}] -> START {job['slug']}", flush=True)
            try:
                r = run_job_on_node(node_key, job)
                with lock:
                    results.append(r)
                print(
                    f"  [{node_key}] <- DONE  {r['slug']} "
                    f"(gpu={r['remote_dur_s']}s, wall={r['wall_dur_s']}s, {r['size_kb']} KB)",
                    flush=True,
                )
            except Exception as exc:
                with lock:
                    errors.append((node_key, job["slug"], str(exc)))
                print(f"  [{node_key}] !! ERROR {job['slug']}: {exc}", file=sys.stderr, flush=True)
            finally:
                q.task_done()

    threads = [threading.Thread(target=worker_loop, args=(w,), daemon=True) for w in active_nodes]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    if not args.no_free:
        for w in active_nodes:
            free_vram(w)

    wall_total = time.time() - t_wall0
    sum_gpu = sum(r["remote_dur_s"] for r in results)
    speedup = (sum_gpu / wall_total) if wall_total > 0 else 1.0
    print(
        f"== DONE: {len(results)}/{len(pending_jobs)} clips | wall={wall_total:.1f}s | "
        f"sum_gpu={sum_gpu:.1f}s | effective_parallel_speedup={speedup:.2f}x ==",
        flush=True,
    )
    if errors:
        print(f"ERRORS ({len(errors)}):", errors, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
