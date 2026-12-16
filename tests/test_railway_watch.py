import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from morning_report import ten_kem_du_an  # noqa: E402
from railway_watch import find_problems, step  # noqa: E402


def metric(name, pct):
    return {"name": name, "memory": {"utilization_pct": pct, "current_mb": pct * 10.24, "limit_mb": 1024}}


class RailwayWatch(unittest.TestCase):
    def test_find_problems(self):
        statuses = {"a": {"status": "CRASHED"}, "b": {"status": "SUCCESS"}, "cu": {"status": "FAILED"}}
        metrics = [metric("a", 84.9), metric("b ", 85), {"name": "db"}]
        self.assertEqual(find_problems("p", statuses, metrics, {("p", "cu")}),
                         {"p/a/deploy": "deploy CRASHED", "p/b/ram": "RAM 85% (0.8/1.0 GB)"})

    def test_alerts_once_on_second_sighting(self):
        now, seen = {"p/a/ram": "RAM 90%"}, []
        count = {}
        for problems in (now, now, now, {}, now, now):
            count, alerts = step(count, problems, [])
            seen.append(len(alerts))
        self.assertEqual(seen, [0, 1, 0, 0, 0, 1])

    def test_unreadable_project_keeps_state(self):
        self.assertEqual(step({"p/a/ram": 5, "q/b/ram": 5}, {}, ["p"]), ({"p/a/ram": 5}, []))

    def test_names_the_project(self):
        cfg = {"repos": [{"github": "o/CQA_BE", "railway": {"project": "p", "service": "cqa-be"}}],
               "railway_only": [{"project": "p", "service": "job"}]}
        self.assertEqual([ten_kem_du_an(cfg, "p", s) for s in ("cqa-be", "job", "la")],
                         ["cqa-be (CQA_BE)", "job (Railway p)", "la (Railway p, chưa có trong config)"])


if __name__ == "__main__":
    unittest.main()
