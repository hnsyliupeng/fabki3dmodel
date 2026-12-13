#!/usr/bin/env python3
"""
FabKit 资产下载器 — 从 HuggingFace + fabkit.dev 下载 USD / GLB（可选 FBX / SimReady / STEP），按分类保存。

来源：
  - 整机 + 机加工零件 (machine-parts): HuggingFace 数据集 alaaeldakrory/fabkit
    https://huggingface.co/datasets/alaaeldakrory/fabkit  (CC BY 4.0, 共约 34.1 GB)
    文件布局: assets/<id>/<id>_<size>_usd.zip / _fbx.zip / .glb / _simready.zip / _sim.glb / _sim.json
    清单: https://huggingface.co/datasets/alaaeldakrory/fabkit/resolve/main/manifest.json (含 sha256 + bytes)
  - 标准/非标组件: https://fabkit.dev/components/files/<id>/<variant>/<id>_<variant>.{step,_usd.zip,.model.bin,.json}

用法（在本仓库根目录）：
  # 列出全部整机（不下载）
  python3 scripts/download_fabkit.py --list

  # 只下 USD + GLB，默认尺寸（default），全部 179 台整机 —— 最常用
  python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes default

  # 下全部尺寸
  python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes all

  # 只下某个分类 / 某个资产
  python3 scripts/download_fabkit.py --category automation --formats usd,glb --sizes default
  python3 scripts/download_fabkit.py --asset press_brake --formats usd,glb,fbx,simready --sizes all

  # 组件（标准件 STEP + USD + GLB）
  python3 scripts/download_fabkit.py --kind components --formats step,usd,glb --sizes all

  # 先看会下什么，不实际下载
  python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes default --dry-run

  # 断点续传 + 校验 sha256（默认开启）
  python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes default --verify

依赖：仅 Python 3.9+ 标准库（urllib）；不需要安装额外包。
输出：assets/<category-slug>/<asset_id>/<原始文件名>，并写 assets/_download_report.json
许可：CC BY 4.0，使用请注明 FabKit（https://fabkit.dev）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HF_REPO = "alaaeldakrory/fabkit"
HF_BASE = f"https://huggingface.co/datasets/{HF_REPO}/resolve/main"
MANIFEST_URL = f"{HF_BASE}/manifest.json"
ROOT = Path(__file__).resolve().parent.parent
CATALOG_MACHINES = ROOT / "catalog" / "machines.json"
CATALOG_COMPONENTS = ROOT / "catalog" / "components.json"

UA = {"User-Agent": "fabki3dmodel-downloader/1.0 (+https://github.com/hnsyliupeng/fabki3dmodel)"}


def log(msg: str) -> None:
    print(msg, flush=True)


def http_get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310
        return r.read()


def http_get_json(url: str, timeout: int = 60):
    return json.loads(http_get(url, timeout=timeout).decode("utf-8"))


def sha256_file(p: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def download_one(url: str, dest: Path, expected_sha: str | None, expected_bytes: int | None,
                 verify: bool, retries: int = 3) -> str:
    """Download one file with HTTP Range resume and optional SHA-256 validation."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        if verify and expected_sha:
            if sha256_file(dest) == expected_sha:
                return "skip"
        elif expected_bytes is None or dest.stat().st_size == expected_bytes:
            return "skip"

    last_err = None
    for attempt in range(1, retries + 1):
        try:
            resume_from = dest.stat().st_size if dest.exists() else 0
            headers = dict(UA)
            if resume_from:
                headers["Range"] = f"bytes={resume_from}-"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=120) as r:  # noqa: S310
                append = resume_from > 0 and r.status == 206
                if not append:
                    resume_from = 0
                total_header = r.headers.get("Content-Length")
                total = int(total_header) + resume_from if total_header else expected_bytes
                done = resume_from
                t0 = time.time()
                with dest.open("ab" if append else "wb") as f:
                    while True:
                        buf = r.read(1 << 20)
                        if not buf:
                            break
                        f.write(buf)
                        done += len(buf)
                        if total and done % (8 << 20) < (1 << 20):
                            log(f"    {dest.name}: {done * 100 // total}% ({done/1e6:.1f} MB)")
            actual_size = dest.stat().st_size
            if expected_bytes is not None and actual_size != expected_bytes:
                raise IOError(f"size mismatch: got {actual_size}, want {expected_bytes}")
            if verify and expected_sha and sha256_file(dest) != expected_sha:
                raise IOError("sha256 mismatch")
            log(f"    OK {dest.name} ({actual_size/1e6:.1f} MB, {time.time()-t0:.1f}s)")
            return "ok"
        except Exception as e:  # noqa: BLE001
            last_err = e
            # Restart only when the local file is known to be invalid; preserve partial
            # downloads after transient network errors so the next attempt can use Range.
            invalid_file = (str(e).startswith("size mismatch") or str(e) == "sha256 mismatch"
                            or (isinstance(e, urllib.error.HTTPError) and e.code == 416)
                            or (expected_bytes is not None and dest.exists()
                                and dest.stat().st_size > expected_bytes))
            if invalid_file and dest.exists():
                try:
                    dest.unlink()
                except OSError:
                    pass
            log(f"    retry {attempt}/{retries} {dest.name}: {e}")
            if attempt < retries:
                time.sleep(2 * attempt)
    log(f"    FAIL {dest.name}: {last_err}")
    return "fail"


def load_catalog(path: Path):
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("machines") or data.get("components") or []


def fetch_manifest():
    log(f"拉取清单: {MANIFEST_URL}")
    return http_get_json(MANIFEST_URL, timeout=120)


def match_formats(filename: str, formats: set[str]) -> bool:
    fn = filename.lower()
    if "usd" in formats and fn.endswith("_usd.zip"):
        return True
    if "fbx" in formats and fn.endswith("_fbx.zip"):
        return True
    if "glb" in formats and fn.endswith(".glb") and "_sim" not in fn:
        return True
    if "sim" in formats and (fn.endswith("_sim.glb") or fn.endswith("_sim.json")):
        return True
    if "simready" in formats and fn.endswith("_simready.zip"):
        return True
    if "json" in formats and fn.endswith(".json"):
        return True
    return False


def match_sizes(filename: str, sizes: set[str]) -> bool:
    if "all" in sizes:
        return True
    fn = filename.lower()
    # simready/sim/json 只有 default
    if "_simready" in fn or "_sim." in fn or fn.endswith("_sim.json"):
        return "default" in sizes
    for s in ("small", "default", "large"):
        if f"_{s}" in fn or fn.endswith(f"_{s}.glb"):
            return s in sizes
    return True


def plan_machines(machines, manifest, formats, sizes, category=None, asset=None):
    """返回 [(url, rel_path, sha, bytes, local_path)]"""
    plan = []
    assets = manifest.get("assets", {})
    for m in machines:
        aid = m["id"]
        if asset and aid != asset:
            continue
        if category and m.get("category_slug") != category and m.get("category") != category:
            continue
        entry = assets.get(aid)
        if not entry:
            log(f"  ! manifest 无 {aid}，跳过")
            continue
        for rel, meta in entry.get("files", {}).items():
            if not match_formats(rel, formats) or not match_sizes(rel, sizes):
                continue
            url = f"{HF_BASE}/{rel}?download=true"
            local = ROOT / m["local_dir"] / Path(rel).name
            plan.append((url, rel, meta.get("sha256"), meta.get("bytes"), local))
    return plan


def scrape_component_variants(comp_id: str):
    """抓取单个标准组件页，返回 [(variant, step_url, usd_url, glb_url, json_url)]。"""
    url = f"https://fabkit.dev/component.html?id={comp_id}"
    html = http_get(url, timeout=60).decode("utf-8", errors="ignore")
    # 形如 /components/files/<id>/<variant>/<id>_<variant>.step
    pat = re.compile(r"/components/files/" + re.escape(comp_id) + r"/([^\"'<> ]+)/")
    variants = sorted(set(pat.findall(html)))
    out = []
    for v in variants:
        base = f"https://fabkit.dev/components/files/{comp_id}/{v}/{comp_id}_{v}"
        out.append((v, base + ".step", base + "_usd.zip", base + ".model.bin", base + ".json"))
    return out


def plan_components(components, formats, category=None, asset=None):
    plan = []
    for c in components:
        cid = c["id"]
        if asset and cid != asset:
            continue
        if category and c.get("category_slug") != category and c.get("category") != category:
            continue
        if c.get("kind") == "machine-part":
            continue  # 走 HF 路径，见 plan_machines
        try:
            variants = scrape_component_variants(cid)
        except Exception as e:  # noqa: BLE001
            log(f"  ! 组件页抓取失败 {cid}: {e}")
            continue
        for v, step, usd, glb, js in variants:
            if "step" in formats:
                plan.append((step, f"components/{cid}/{v}/{cid}_{v}.step", None, None,
                             ROOT / c["local_dir"] / f"{cid}_{v}.step"))
            if "usd" in formats:
                plan.append((usd, f"components/{cid}/{v}/{cid}_{v}_usd.zip", None, None,
                             ROOT / c["local_dir"] / f"{cid}_{v}_usd.zip"))
            if "glb" in formats:
                plan.append((glb, f"components/{cid}/{v}/{cid}_{v}.model.bin", None, None,
                             ROOT / c["local_dir"] / f"{cid}_{v}.model.bin"))
            if "json" in formats:
                plan.append((js, f"components/{cid}/{v}/{cid}_{v}.json", None, None,
                             ROOT / c["local_dir"] / f"{cid}_{v}.json"))
    return plan


def main():
    ap = argparse.ArgumentParser(description="FabKit 资产下载器（USD/GLB 按分类保存）")
    ap.add_argument("--kind", choices=["machines", "components", "all"], default="machines")
    ap.add_argument("--category", help="分类 slug，如 automation / cutting-forming / material-handling")
    ap.add_argument("--asset", help="单个资产 id，如 press_brake")
    ap.add_argument("--formats", default="usd,glb",
                    help="逗号分隔: usd,glb,fbx,simready,sim,step,json（默认 usd,glb）")
    ap.add_argument("--sizes", default="default", help="default | all | small,default,large")
    ap.add_argument("--dry-run", action="store_true", help="只列计划，不下载")
    ap.add_argument("--list", action="store_true", help="只列目录，不下载")
    ap.add_argument("--verify", action="store_true", default=True, help="校验 sha256（默认开）")
    ap.add_argument("--no-verify", dest="verify", action="store_false")
    ap.add_argument("--force", action="store_true", help="已存在也重下")
    args = ap.parse_args()

    formats = {f.strip().lower() for f in args.formats.split(",") if f.strip()}
    sizes = {s.strip().lower() for s in args.sizes.split(",") if s.strip()}
    machines = load_catalog(CATALOG_MACHINES) if args.kind in ("machines", "all") else []
    components = load_catalog(CATALOG_COMPONENTS) if args.kind in ("components", "all") else []

    if args.list:
        log(f"整机 {len(machines)} 台，组件 {len(components)} 个（见 catalog/*.json）")
        for m in machines:
            log(f"  [{m['category_slug']}] {m['id']} — {m['name']}")
        return 0

    plan = []
    manifest = None
    if machines:
        manifest = fetch_manifest()
        log(f"上游清单生成时间: {manifest.get('generated')}，资产数: {len(manifest.get('assets', {}))}")
        plan += plan_machines(machines, manifest, formats, sizes, args.category, args.asset)
    if components:
        # machine-parts 也由同一 HuggingFace manifest 提供。
        mp = [c for c in components if c.get("kind") == "machine-part"]
        if mp:
            if manifest is None:
                manifest = fetch_manifest()
                log(f"上游清单生成时间: {manifest.get('generated')}，资产数: {len(manifest.get('assets', {}))}")
            mp_as_m = [{"id": c["id"], "category_slug": c["category_slug"], "category": c["category"],
                        "local_dir": c["local_dir"]} for c in mp]
            plan += plan_machines(mp_as_m, manifest, formats, sizes, args.category, args.asset)
        plan += plan_components(components, formats, args.category, args.asset)

    total_bytes = sum(b or 0 for _, _, _, b, _ in plan)
    log(f"计划下载 {len(plan)} 个文件，预计 {total_bytes/1e9:.2f} GB，格式={sorted(formats)}，尺寸={sorted(sizes)}")
    if args.dry_run:
        for url, rel, sha, b, local in plan[:50]:
            log(f"  {rel}  ({(b or 0)/1e6:.1f} MB) -> {local.relative_to(ROOT)}")
        if len(plan) > 50:
            log(f"  ... 还有 {len(plan)-50} 个")
        return 0

    if args.force:
        for _, _, _, _, local in plan:
            if local.exists():
                local.unlink()

    ok = skip = fail = 0
    report = []
    for i, (url, rel, sha, b, local) in enumerate(plan, 1):
        log(f"[{i}/{len(plan)}] {rel}")
        r = download_one(url, local, sha, b, args.verify)
        report.append({"file": rel, "url": url, "local": str(local.relative_to(ROOT)),
                       "sha256": sha, "bytes": b, "status": r})
        ok += r == "ok"; skip += r == "skip"; fail += r == "fail"

    report_path = ROOT / "assets" / "_download_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps({"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                       "ok": ok, "skip": skip, "fail": fail, "files": report},
                                      indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"完成: 成功 {ok}，跳过 {skip}，失败 {fail}。报告: {report_path.relative_to(ROOT)}")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
