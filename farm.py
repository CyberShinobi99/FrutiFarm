#!/usr/bin/env python3
"""Cola de clips Crafty/ComfyUI. Uso: python farm.py jobs.json
Job: {"name":"EP001_c01","prompt":"...","duration":10,"cast":["Fresa","Sirvientes"]}
cast = etiquetas activas en CAST & VISUAL REFS (Fresa, Piña, Sirvientes...).
"""
import json, sys, time, urllib.request, urllib.parse, os, random

HOST = os.environ.get("COMFY_HOST", "http://127.0.0.1:8188")
WF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crafty01_api.json")

def req(path, data=None):
    r = urllib.request.Request(HOST + path, data=json.dumps(data).encode() if data else None,
                               headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.loads(resp.read())

def build(job):
    wf = json.load(open(WF, encoding="utf-8"))
    d = wf["9"]["inputs"]
    d["prompt"] = job["prompt"]
    d["duration"] = job.get("duration", 10)
    state = json.loads(d["state_json"])
    if "cast" in job:
        for item in state["cast_items"]:
            item["enabled"] = item["label"] in job["cast"]
    state["continuity"]["operation"] = "new"
    d["state_json"] = json.dumps(state)
    wf["8"]["inputs"]["seed"] = random.randint(0, 2**31 - 1)
    wf["12"]["inputs"]["filename_prefix"] = f"Crafty/Farm/{job['name']}"
    return wf

def run_job(job):
    wf = build_image(job) if job.get("type")=="image" else build(job)
    pid = req("/prompt", {"prompt": wf})["prompt_id"]
    print(f"[{job['name']}] en cola", flush=True)
    while True:
        time.sleep(10)
        hist = req(f"/history/{pid}")
        if pid in hist:
            files = []
            for out in hist[pid].get("outputs", {}).values():
                for kind in ("videos", "gifs", "images"):
                    for f in out.get(kind, []):
                        q = urllib.parse.urlencode({"filename": f["filename"],
                            "subfolder": f.get("subfolder", ""), "type": f.get("type", "output")})
                        folder = os.path.join("Novelas", job.get("novela", "Sin titulo"))
                        os.makedirs(folder, exist_ok=True)
                        dest = os.path.join(folder, f"{job['name']}_{f['filename']}")
                        urllib.request.urlretrieve(f"{HOST}/view?{q}", dest)
                        files.append(dest)
            print(f"[{job['name']}] listo: {files}", flush=True)
            if job.get("refine") and files:
                rel = f"Crafty/Farm/{files[0].split('_',1)[1]}" if "_" in files[0] else files[0]
                print(f"[{job['name']}] escalando 2x + 60fps...", flush=True)
                pid2 = req("/prompt", {"prompt": build_refine(job, rel)})["prompt_id"]
                while True:
                    time.sleep(10)
                    h2 = req(f"/history/{pid2}")
                    if pid2 in h2:
                        print(f"[{job['name']}] master listo", flush=True)
                        break
            return files

if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "jobs.json", encoding="utf-8"))
    for job in jobs:
        try:
            run_job(job)
        except Exception as e:
            print(f"[{job.get('name','?')}] ERROR: {e}", flush=True)
    print("Cola terminada.")

# --- tipos extra: image (personajes) y refine (escalado 2x + 60fps) ---
def build_image(job):
    wf = json.load(open(os.path.join(os.path.dirname(WF), "crafty05_image_api.json"), encoding="utf-8"))
    wf["10"]["inputs"]["prompt"] = job["prompt"]
    wf["21"]["inputs"]["filename_prefix"] = f"Crafty/Farm/{job['name']}"
    return wf

def build_refine(job, video_rel):
    wf = json.load(open(os.path.join(os.path.dirname(WF), "crafty02_refine_api.json"), encoding="utf-8"))
    wf["3"]["inputs"]["video_path"] = video_rel
    wf["6"]["inputs"]["stream_prefix"] = f"Crafty/Farm/{job['name']}_master"
    wf["7"]["inputs"]["filename_prefix"] = f"Crafty/Farm/{job['name']}_master"
    return wf
