#!/usr/bin/env python3
"""
审计 catalog/*.json：对比 https://fabkit.dev/library 与 /components 当前 ID 列表。
只报告上游新增/下线项；分类与名称需人工核对后更新，避免把不完整抓取写入目录。
用法：
  python3 scripts/scrape_catalog.py            # 检查 machines + components
  python3 scripts/scrape_catalog.py --machines # 只检查整机
"""
from __future__ import annotations
import argparse, csv, json, re, sys, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "fabki3dmodel-scraper/1.0"}

def get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="ignore")

def slug(s: str) -> str:
    return s.lower().replace(" & ", "-").replace(" ", "-")

# 分类 slug（与 catalog/categories.json 一致）
MACHINE_SLUGS = {
    "Automation": "automation", "Cutting & forming": "cutting-forming",
    "Machine tools": "machine-tools", "Material handling": "material-handling",
    "Metrology": "metrology", "Packaging": "packaging", "Welding": "welding",
    "Lifting": "lifting", "Assembly tools": "assembly-tools", "Facility": "facility",
    "Storage": "storage", "Additive": "additive", "Plastics & casting": "plastics-casting",
    "Safety": "safety", "Hand tools": "hand-tools",
}

def scrape_machines():
    html = get("https://fabkit.dev/library")
    # 形如: <category>\<b>**<name>** ... asset.html?id=<id>
    # 用 id + 前后文推断分类与名称
    pat = re.compile(r"asset\.html\?id=([a-z0-9_]+)", re.I)
    ids = []
    for m in pat.finditer(html):
        if m.group(1) not in ids:
            ids.append(m.group(1))
    # 分类/名称从渲染文本提取（页面为 JS 渲染时可能为空，此时回退到已有 catalog）
    print(f"library 页找到 {len(ids)} 个 id（预期 179）")
    return ids

def scrape_components():
    html = get("https://fabkit.dev/components")
    pat = re.compile(r"(?:component|asset)\.html\?id=([a-z0-9_]+)", re.I)
    ids = []
    for m in pat.finditer(html):
        if m.group(1) not in ids:
            ids.append(m.group(1))
    print(f"components 页找到 {len(ids)} 个 id（预期 270）")
    return ids

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--machines", action="store_true")
    ap.add_argument("--components", action="store_true")
    args = ap.parse_args()
    do_m = args.machines or not args.components
    do_c = args.components or not args.machines
    if do_m:
        ids = scrape_machines()
        old = json.loads((ROOT / "catalog" / "machines.json").read_text(encoding="utf-8"))
        old_by_id = {m["id"]: m for m in old.get("machines", [])}
        missing = [i for i in ids if i not in old_by_id]
        extra = [i for i in old_by_id if i not in ids]
        print(f"新增: {missing}\n消失: {extra}")
        if missing:
            print("新资产需人工补 category/name 后重跑 _gen_machines.py（或直接编辑 machines.json）")
    if do_c:
        ids = scrape_components()
        old = json.loads((ROOT / "catalog" / "components.json").read_text(encoding="utf-8"))
        old_by_id = {c["id"]: c for c in old.get("components", [])}
        missing = [i for i in ids if i not in old_by_id]
        extra = [i for i in old_by_id if i not in ids]
        print(f"新增: {missing}\n消失: {extra}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
