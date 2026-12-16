#!/usr/bin/env python3
"""Báo cáo sáng/chiều: sức khỏe service Railway và PR đang mở của các repo trong agent.config.json.

Chỉ đọc (gh, railway status/logs, curl health_url), không gọi Claude, không in biến môi trường.
Chạy:  python3 scripts/morning_report.py [--no-notify] [--selftest] [--catch-up]
Ra:    reports/<ngày>-sang.md hoặc -chieu.md, thông báo trên Mac rồi mở file báo cáo.
Hẹn giờ bằng launchd: xem scripts/com.thanh.agent.morning-report.plist.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from merge_gate import check_result  # noqa: E402  dùng chung cách đọc CI với cổng merge

BAD_STATUS = {"FAILED", "CRASHED"}


def run(cmd: list[str], timeout: int = 90) -> str | None:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (subprocess.TimeoutExpired, OSError):
        return None
    return p.stdout if p.returncode == 0 else None


def http_code(url: str) -> int | None:
    """Mã HTTP, hoặc None nếu chính máy này không gọi ra được (DNS, mất mạng): khi đó không kết luận service hỏng."""
    for _ in range(2):
        code = run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "15", url])
        if code and code.isdigit() and code != "000":
            return int(code)
    return None


def ci_label(rollup: list[dict]) -> str:
    if not rollup:
        return "không có CI"
    states = {check_result(c)[1] for c in rollup}
    if "fail" in states:
        return "❌ đỏ"
    if "pending" in states:
        return "⏳ đang chạy"
    return "✅ xanh"


# ---------- Railway ----------

def configured_services(cfg: dict) -> list[dict]:
    out = []
    for r in cfg["repos"]:
        if r.get("railway", {}).get("service"):
            out.append({**r["railway"], "du_an": r["github"].split("/")[1]})
    for s in cfg.get("railway_only", []):
        out.append({**s, "du_an": f"Railway {s['project']}"})
    return out


def ten_kem_du_an(cfg: dict, proj: str, service: str) -> str:
    """'cqa-be' -> 'cqa-be (CQA_BE)'. Không gắn repo thì ghi tên project Railway."""
    du_an = {(s["project"], s["service"]): s["du_an"] for s in configured_services(cfg)}
    return f"{service} ({du_an.get((proj, service), f'Railway {proj}, chưa có trong config')})"


def project_statuses(pid: str) -> dict[str, dict]:
    """{tên service đã bỏ khoảng trắng: {status, sid, source, deployed_at}}."""
    raw = run(["railway", "status", "--project", pid, "--environment", "production", "--json"])
    if raw is None:
        return {}
    res = {}
    for env in json.loads(raw)["environments"]["edges"]:
        for si in env["node"]["serviceInstances"]["edges"]:
            n = si["node"]
            ld = n.get("latestDeployment") or {}
            src = n.get("source") or {}
            res[n["serviceName"].strip()] = {
                "status": ld.get("status") or "-", "sid": n["serviceId"],
                "source": src.get("image") or src.get("repo") or "", "image": src.get("image") or "",
                "deployed_at": ld.get("createdAt")}
    return res


def check_service(svc: dict, pid: str, status: str, sid: str) -> dict:
    errors = health = None
    if status == "SUCCESS" and svc.get("note") != "database":
        # gọi bằng ID: tên trên Railway có thể dính khoảng trắng thừa (vd "vcb-management-ai ")
        logs = run(["railway", "logs", "--service", sid, "--project", pid,
                    "--environment", svc["environment"], "--since", "24h", "--lines", "200",
                    "--filter", "@level:error"])
        errors = None if logs is None else sum(1 for line in logs.splitlines() if line.strip())
    checked = bool(svc.get("health_url")) and status not in ("SLEEPING", "-")
    if checked:
        health = http_code(svc["health_url"])
    problems = []
    if status in BAD_STATUS:
        problems.append(f"deploy {status}")
    if status == "KHÔNG THẤY":
        problems.append("không thấy service trên Railway")
    if health is not None and health != 200:
        problems.append(f"health trả {health}")
    severe = bool(problems) and "bản cũ" not in svc.get("note", "")
    if checked and health is None:
        problems.append("không gọi được health (mạng của máy lỗi?)")
    if errors:
        problems.append(f"{errors} dòng log lỗi/24h" + ("+" if errors >= 200 else ""))
    if errors is None and status == "SUCCESS" and svc.get("note") != "database":
        problems.append("không đọc được log")
    return {**svc, "status": status, "health": health, "errors": errors, "problems": problems,
            "icon": "❌" if severe else "⚠️"}


def railway_section(cfg: dict, statuses: dict[str, dict]) -> tuple[list[str], int, int]:
    projects = cfg["railway_projects"]
    jobs = []
    for svc in configured_services(cfg):
        st = statuses.get(svc["project"], {})
        info = st.get(svc["service"], {"status": "KHÔNG THẤY"}) if st else {"status": "?"}
        jobs.append((svc, projects[svc["project"]], info["status"], info.get("sid", svc["service"])))
    with ThreadPoolExecutor(6) as ex:
        results = list(ex.map(lambda j: check_service(*j), jobs))

    bad = sorted((r for r in results if r["problems"]), key=lambda r: (r["icon"] != "❌", -(r["errors"] or 0)))
    sleeping = [f"{r['service']} ({r['du_an']})" for r in results if r["status"] == "SLEEPING"]
    ok = [f"{r['service']} ({r['du_an']})" for r in results if not r["problems"] and r["status"] != "SLEEPING"]
    lines = ["## Service Railway", ""]
    if bad:
        lines += ["| Service | Dự án | Trạng thái | Vấn đề | Ghi chú |", "|---|---|---|---|---|"]
        lines += [f"| {r['icon']} {r['service']} | {r['du_an']} | {r['status']} | {'; '.join(r['problems'])} "
                  f"| {r.get('note', '')} |"
                  for r in bad]
    else:
        lines.append("Không service nào có vấn đề.")
    lines += ["", f"✅ Ổn ({len(ok)}): {', '.join(ok) or '-'}", "",
              f"😴 Đang ngủ ({len(sleeping)}): {', '.join(sleeping) or '-'}", ""]
    if any(not v for v in statuses.values()):
        lines.append("⚠️ Không đọc được trạng thái của project: "
                     + ", ".join(k for k, v in statuses.items() if not v) + " (railway login còn hạn không?)")
    return lines, sum(r["icon"] == "❌" for r in bad), len(bad)


# ---------- Cấu hình đáng ngờ (những thứ không làm sập service nên dễ bị bỏ qua) ----------

def docker_owner(image: str) -> str | None:
    """'viejhaf/x:latest' -> 'viejhaf'. Image chính thức (redis:8) hoặc registry khác (ghcr.io/...) -> None."""
    first = image.split("/")[0]
    return first if image.count("/") == 1 and "." not in first else None


def findings_section(cfg: dict, statuses: dict[str, dict]) -> tuple[list[str], int]:
    infos = [(proj, name, i) for proj, st in statuses.items() for name, i in st.items()]
    found: list[str] = []

    # 1. Code đã merge nhưng chưa lên production (service chạy từ image không tự deploy khi merge)
    branches_raw = run(["gh", "repo", "list", cfg["owner"], "--limit", "300", "--json", "name,defaultBranchRef"])
    branches = {r["name"]: (r.get("defaultBranchRef") or {}).get("name") or "main"
                for r in json.loads(branches_raw or "[]")}
    hidden = [r["github"].split("/")[1] for r in cfg["repos"] if r["github"].split("/")[1] not in branches]
    if branches_raw is not None and hidden:
        found.append(f"🔒 Tài khoản gh đang dùng không thấy {len(hidden)} repo trong config ({', '.join(hidden[:5])}"
                     f"{'...' if len(hidden) > 5 else ''}): báo cáo này thiếu dữ liệu. Chạy `gh auth switch --user vcb-dev`.")

    def undeployed(repo: dict) -> str | None:
        rw = repo["railway"]
        info = statuses.get(rw["project"], {}).get(rw["service"])
        if not info or not info.get("deployed_at"):
            return None
        name = repo["github"].split("/")[1]
        raw = run(["gh", "pr", "list", "--repo", repo["github"], "--state", "merged", "--base",
                   branches.get(name, "main"), "--limit", "30", "--json", "number,mergedAt"])
        newer = [p["number"] for p in json.loads(raw or "[]") if p["mergedAt"] > info["deployed_at"]]
        if not newer:
            return None
        return (f"📦 **{rw['service']} ({name})**: {len(newer)} PR đã merge sau lần deploy cuối "
                f"({info['deployed_at'][:10]}), ví dụ #{newer[0]}. Code mới chưa lên production.")

    with ThreadPoolExecutor(6) as ex:
        found += [x for x in ex.map(undeployed, [r for r in cfg["repos"] if r.get("railway")]) if x]

    # 2. Service mới trên Railway mà config chưa biết
    managed = {(s["project"], s["service"]) for s in configured_services(cfg)}
    unknown = [f"{name} ({proj})" for proj, name, _ in infos if (proj, name) not in managed]
    if unknown:
        found.append(f"🆕 Service trên Railway chưa có trong config: {', '.join(unknown)}.")

    # 3. Nhiều service chạy chung một image hoặc repo
    known = set(cfg.get("known_shared_sources", []))
    by_src: dict[str, list[str]] = {}
    for proj, name, i in infos:
        if i["source"]:
            by_src.setdefault(i["source"], []).append(ten_kem_du_an(cfg, proj, name))
    for src, names in sorted(by_src.items()):
        if len(names) > 1 and src not in known:
            found.append(f"🔀 **{', '.join(names)}** chạy chung `{src}`: đổi image là đổi cả hai, có thể cấu hình "
                         f"nhầm. Nếu cố ý thì thêm `{src}` vào `known_shared_sources` trong config.")

    # 4. Ghim tag cố định: `/deploy pull` sẽ không bao giờ kéo code mới
    for proj, name, i in infos:
        tag = i["image"].rsplit(":", 1)[1] if docker_owner(i["image"]) and ":" in i["image"] else None
        if tag and tag != "latest":
            found.append(f"📌 **{ten_kem_du_an(cfg, proj, name)}** ghim tag `{tag}` (`{i['image']}`): pull chỉ kéo lại đúng bản này, "
                         "không lấy code mới.")

    # 5. Deploy upload từ máy cá nhân: không biết đang chạy code bản nào
    for proj, name, i in infos:
        if not i["source"] and i["status"] != "-":
            found.append(f"💻 **{ten_kem_du_an(cfg, proj, name)}** deploy bằng upload từ máy, không nối repo hay image: "
                         "không truy được đang chạy code bản nào.")

    # 6. Image lấy từ tài khoản Docker Hub ngoài tổ chức
    org = cfg.get("docker_org")
    owners: dict[str, list[str]] = {}
    for _, name, i in infos:
        o = docker_owner(i["image"])
        if o and org and o != org:
            owners.setdefault(o, []).append(name)
    for o, names in owners.items():
        found.append(f"👤 {len(names)} service kéo image từ tài khoản Docker Hub `{o}` thay vì `{org}`: "
                     "người này nghỉ hoặc lộ mật khẩu thì các service này bị ảnh hưởng.")

    lines = [f"## Cấu hình đáng ngờ ({len(found)})", ""]
    lines += [f"- {f}" for f in found] or ["Không phát hiện gì."]
    if branches_raw is None:
        lines.append("- ⚠️ Không đọc được nhánh mặc định của repo, mục 📦 có thể thiếu.")
    return lines + [""], len(found)


# ---------- GitHub ----------

def pr_section(cfg: dict, now: dt.datetime) -> tuple[list[str], int, int]:
    repos = {r["github"] for r in cfg["repos"]}
    raw = run(["gh", "search", "prs", "--owner", cfg["owner"], "--state", "open", "--limit", "200",
               "--json", "repository,number,title,author,createdAt,isDraft,url"])
    if raw is None:
        return ["## PR đang mở", "", "⚠️ Không đọc được PR (gh auth còn hạn không?)", ""], 0, 0
    prs = [p for p in json.loads(raw) if p["repository"]["nameWithOwner"] in repos]

    def detail(p: dict) -> dict:
        d = run(["gh", "pr", "view", str(p["number"]), "--repo", p["repository"]["nameWithOwner"],
                 "--json", "statusCheckRollup,reviewDecision"])
        d = json.loads(d) if d else {}
        age = (now - dt.datetime.fromisoformat(p["createdAt"].replace("Z", "+00:00"))).days
        ci = ci_label(d.get("statusCheckRollup") or []) if d else "?"
        return {**p, "ci": ci, "age": age, "review": d.get("reviewDecision") or "-"}

    with ThreadPoolExecutor(6) as ex:
        rows = sorted(ex.map(detail, prs), key=lambda r: -r["age"])
    red = sum(r["ci"].startswith("❌") for r in rows)
    lines = [f"## PR đang mở ({len(rows)})", ""]
    if rows:
        lines += ["| Repo | PR | Tác giả | Tuổi | CI | Review |", "|---|---|---|---|---|---|"]
        for r in rows:
            title = r["title"].replace("|", "/")[:70] + (" [draft]" if r["isDraft"] else "")
            lines.append(f"| {r['repository']['name']} | [#{r['number']} {title}]({r['url']}) | "
                         f"{r['author']['login']} | {r['age']} ngày | {r['ci']} | {r['review']} |")
    else:
        lines.append("Không có PR nào đang mở.")
    return lines + [""], len(rows), red


def notify(text: str, path: Path, title: str) -> None:
    safe = text.replace("\\", "").replace('"', "'")
    run(["osascript", "-e", f'display notification "{safe}" with title "{title}"'])
    run(["open", str(path)])


def slot(local: dt.datetime) -> tuple[str, str]:
    """Buổi của báo cáo theo mốc chạy: từ 13:30 là chiều, trước đó là sáng."""
    return ("chiều", "chieu") if (local.hour, local.minute) >= (13, 30) else ("sáng", "sang")


def main() -> int:
    if "--selftest" in sys.argv:
        assert slot(dt.datetime(2026, 12, 14, 8, 30)) == ("sáng", "sang")
        assert slot(dt.datetime(2026, 12, 14, 12, 45)) == ("sáng", "sang")
        assert slot(dt.datetime(2026, 12, 14, 13, 30)) == ("chiều", "chieu")
        assert ci_label([]) == "không có CI"
        assert ci_label([{"name": "t", "status": "COMPLETED", "conclusion": "FAILURE"}]) == "❌ đỏ"
        assert ci_label([{"name": "t", "status": "IN_PROGRESS"}]) == "⏳ đang chạy"
        assert ci_label([{"name": "t", "status": "COMPLETED", "conclusion": "SUCCESS"}]) == "✅ xanh"
        assert docker_owner("viejhaf/cqa-be:latest") == "viejhaf"
        assert docker_owner("redis:8.2.1") is None
        assert docker_owner("ghcr.io/railwayapp-templates/postgres-ssl:17") is None
        print("selftest ok")
        return 0
    local = dt.datetime.now()
    buoi, slug = slot(local)
    out = ROOT / "reports" / f"{local:%Y-%m-%d}-{slug}.md"
    # --catch-up (launchd dùng, cả lúc đăng nhập): chỉ chạy nếu buổi đã tới giờ mà chưa có báo cáo
    if "--catch-up" in sys.argv:
        if local.weekday() >= 5 or (local.hour, local.minute) < (8, 30):
            print(f"{local:%Y-%m-%d %H:%M} bỏ qua: cuối tuần hoặc chưa tới 8:30")
            return 0
        if out.exists():
            print(f"{local:%Y-%m-%d %H:%M} bỏ qua: đã có {out.name}")
            return 0
    cfg = json.loads((ROOT / "agent.config.json").read_text())
    now = dt.datetime.now(dt.timezone.utc)
    projects = cfg["railway_projects"]
    with ThreadPoolExecutor(6) as ex:
        statuses = dict(zip(projects, ex.map(project_statuses, projects.values())))
    rw_lines, n_severe, n_bad = railway_section(cfg, statuses)
    find_lines, n_find = findings_section(cfg, statuses)
    pr_lines, n_pr, n_red = pr_section(cfg, now)
    summary = (f"❌ {n_severe} service hỏng, ⚠️ {n_bad - n_severe} có log lỗi · {n_find} cấu hình đáng ngờ"
               f" · {n_pr} PR đang mở ({n_red} CI đỏ)")
    body = [f"# Báo cáo {buoi} {local:%d/%m/%Y %H:%M}", "", f"**{summary}**", "",
            *rw_lines, *find_lines, *pr_lines,
            "_Tạo tự động bởi scripts/morning_report.py (chỉ đọc). Hỏi agent để xem chi tiết._", ""]
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(body))
    print(summary, "->", out)
    if "--no-notify" not in sys.argv:
        notify(summary, out, f"Agent: báo cáo {buoi}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
