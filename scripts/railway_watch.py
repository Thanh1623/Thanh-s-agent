#!/usr/bin/env python3
"""Thông báo trên Mac khi service Railway hỏng hoặc gần hết RAM. Chỉ đọc, không gọi Claude.

launchd chạy mỗi 5 phút: xem scripts/com.thanh.agent.railway-watch.plist.
Không gọi health_url: gọi đều đặn sẽ giữ các service biết ngủ luôn thức. Báo cáo sáng/chiều lo phần đó.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from morning_report import BAD_STATUS, configured_services, project_statuses, run, ten_kem_du_an  # noqa: E402
from pr_watch import notify  # noqa: E402

STATE = ROOT / "reports" / ".railway-watch.json"
RAM_PCT = 85


def find_problems(proj: str, statuses: dict[str, dict], metrics: list[dict], skip: set) -> dict[str, str]:
    """{khóa ổn định: nội dung báo}. Khóa không chứa số đo, để RAM nhích 86 -> 87% không bị báo lại."""
    out = {}
    for name, info in statuses.items():
        if info["status"] in BAD_STATUS and (proj, name) not in skip:
            out[f"{proj}/{name}/deploy"] = f"deploy {info['status']}"
    for m in metrics:
        name, mem = m["name"].strip(), m.get("memory") or {}
        if (mem.get("utilization_pct") or 0) >= RAM_PCT and (proj, name) not in skip:
            out[f"{proj}/{name}/ram"] = (f"RAM {mem['utilization_pct']:.0f}% "
                                         f"({mem['current_mb'] / 1024:.1f}/{mem['limit_mb'] / 1024:.1f} GB)")
    return out


def step(prev: dict[str, int], now: dict[str, str], failed: list[str]) -> tuple[dict[str, int], list[str]]:
    """Báo đúng một lần, ở lần thấy thứ hai liên tiếp: lúc deploy hai bản chạy chồng làm RAM vọt giả."""
    count = {k: prev.get(k, 0) + 1 for k in now}
    alerts = [k for k, n in count.items() if n == 2]
    # Project không đọc được thì giữ nguyên, kẻo mạng chập chờn làm báo lại từ đầu
    count.update({k: n for k, n in prev.items() if k.split("/")[0] in failed})
    return count, alerts


def main() -> int:
    cfg = json.loads((ROOT / "agent.config.json").read_text())
    skip = {(s["project"], s["service"]) for s in configured_services(cfg) if "bản cũ" in s.get("note", "")}
    stamp = f"{dt.datetime.now():%Y-%m-%d %H:%M} railway_watch:"
    now, failed = {}, []
    for proj, pid in cfg["railway_projects"].items():
        statuses = project_statuses(pid)
        # --since 1h: cửa sổ dài hơn trả số gộp theo giờ, sai khi vừa deploy
        raw = run(["railway", "metrics", "--all", "--project", pid, "--environment", "production",
                   "--since", "1h", "--memory", "--json"])
        if not statuses or raw is None:
            failed.append(proj)
            continue
        now.update(find_problems(proj, statuses, json.loads(raw)["services"], skip))
    prev = json.loads(STATE.read_text()) if STATE.exists() else {}
    count, alerts = step(prev, now, failed)
    for k in alerts:
        ten = ten_kem_du_an(cfg, *k.split("/")[:2])
        notify(f"Railway: {ten}", now[k])
        print(f"{stamp} đã báo {ten}: {now[k]}")
    if failed:
        print(f"{stamp} không đọc được {', '.join(failed)} (mất mạng hoặc railway login hết hạn)")
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(count))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
