#!/usr/bin/env python3
"""精确复核 Mac AI 工具官方下载地址是否失效（绕过浏览器 CORS 限制）。

用法：
    python3 check_links.py              # 检测并写入 link_status.json
    python3 check_links.py --update-html # 同时把最新结果写回 index.html 内嵌状态
"""
import argparse
import concurrent.futures
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(BASE, "tools.json")
STATUS = os.path.join(BASE, "link_status.json")
HTML = os.path.join(BASE, "index.html")

CTX = ssl.create_default_context()
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def probe(url, timeout=18):
    err = ""
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={
                "User-Agent": UA, "Range": "bytes=0-0", "Accept": "*/*"
            })
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
                return {
                    "status": resp.status,
                    "ok": 200 <= resp.status < 400,
                    "method": method,
                    "type": resp.headers.get("Content-Type", ""),
                    "content_range": resp.headers.get("Content-Range", ""),
                    "final_url": resp.geturl(),
                }
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}"
            if e.code in (400, 403, 404, 410):
                break
        except Exception as e:
            err = str(e)[:100]
    return {"status": 0, "ok": False, "error": err}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--update-html", action="store_true", help="同步更新 index.html 内嵌状态")
    args = ap.parse_args()

    tools = json.load(open(TOOLS, encoding="utf-8"))
    jobs = []
    for t in tools:
        jobs.append((t["id"], "arm", t["url"]))
        if t.get("urlIntel"):
            jobs.append((t["id"], "intel", t["urlIntel"]))

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        futs = {ex.submit(probe, u): (tid, key, u) for tid, key, u in jobs}
        for fut in concurrent.futures.as_completed(futs):
            tid, key, u = futs[fut]
            r = fut.result()
            r["url"] = u
            results.setdefault(tid, {})[key] = r

    checked_at = time.strftime("%Y-%m-%d %H:%M:%S")
    out = {"checked_at": checked_at, "results": [
        {"id": tid, **v} for tid, v in sorted(results.items())
    ]}
    with open(STATUS, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    bad = []
    for tid, v in results.items():
        for key, r in v.items():
            if not r["ok"]:
                bad.append((tid, key, r.get("error") or r.get("status"), r["url"]))

    print(f"检测时间：{checked_at}")
    print(f"共检测 {len(jobs)} 条官方直链，可用 {len(jobs) - len(bad)} 条，异常 {len(bad)} 条")
    for tid, key, reason, u in bad:
        print(f"  [失效] {tid} ({key}) {reason} -> {u}")

    if args.update_html:
        initial = {}
        for t in tools:
            r = results.get(t["id"], {})
            initial[t["id"]] = {
                "arm": "ok" if r.get("arm", {}).get("ok") else "bad",
                "intel": ("ok" if r.get("intel", {}).get("ok") else "bad") if t.get("urlIntel") else None,
            }
        html = open(HTML, encoding="utf-8").read()
        pat = r"const INITIAL = \{.*?\};\nconst CHECKED_AT = \"[^\"]*\";"
        repl = ("const INITIAL = " + json.dumps(initial, ensure_ascii=False, separators=(",", ":"))
                + ";\nconst CHECKED_AT = \"" + checked_at + "\";")
        if re.search(pat, html, re.S):
            html = re.sub(pat, lambda _: repl, html, count=1, flags=re.S)
            open(HTML, "w", encoding="utf-8").write(html)
            print("已同步更新 index.html 内嵌检测状态")
        else:
            print("未找到内嵌状态标记，跳过 index.html 更新", file=sys.stderr)


if __name__ == "__main__":
    main()
