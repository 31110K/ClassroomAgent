import importlib.util
from datetime import datetime, timezone
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

urgency = load("calculate_urgency")
validation = load("validate_assignment")
planner = load("generate_study_plan")

class UrgencyTests(unittest.TestCase):
    def test_high_complexity_near_deadline(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        result = urgency.calculate({"deadline":"2026-01-02T00:00:00+00:00", "complexity":"high", "estimated_hours":10, "description":"Build project"}, now)
        self.assertGreaterEqual(result["risk_score"], .70)
        self.assertEqual(result["risk_band"], "high")
        self.assertEqual(result["components"]["complexity"], .9)

    def test_past_deadline(self):
        now = datetime(2026, 1, 3, tzinfo=timezone.utc)
        result = urgency.calculate({"deadline":"2026-01-01T00:00:00+00:00", "complexity":"low", "estimated_hours":1}, now)
        self.assertEqual(result["components"]["time_pressure"], 1.0)
        self.assertLess(result["days_remaining"], 0)

    def test_missing_deadline_and_workload_are_transparent(self):
        result = urgency.calculate({"deadline":None, "estimated_hours":None, "complexity":"unknown"}, datetime(2026,1,1,tzinfo=timezone.utc))
        self.assertIsNone(result["days_remaining"])
        self.assertEqual(result["components"]["time_pressure"], .35)
        self.assertEqual(result["components"]["missing_information_penalty"], .35)

    def test_invalid_date_and_negative_hours_rejected(self):
        with self.assertRaisesRegex(ValueError, "deadline"):
            urgency.calculate({"deadline":"2026-02-30"})
        with self.assertRaisesRegex(ValueError, "estimated_hours"):
            urgency.calculate({"estimated_hours":-1})

    def test_workload_estimate_and_existing_load_affect_score(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        base = {"deadline":"2026-02-01T00:00:00+00:00", "complexity":"medium", "description":"Write"}
        low = urgency.calculate({**base, "estimated_hours":1, "existing_workload_hours":0}, now)
        heavy = urgency.calculate({**base, "estimated_hours":12, "existing_workload_hours":20}, now)
        self.assertGreater(heavy["risk_score"], low["risk_score"])
        self.assertEqual(heavy["components"]["estimated_workload"], 1.0)
        self.assertEqual(heavy["components"]["existing_workload"], 1.0)

    def test_score_stays_in_unit_interval(self):
        result = urgency.calculate({"deadline":None, "estimated_hours":1000, "existing_workload_hours":500, "description":"x"})
        self.assertGreaterEqual(result["risk_score"], 0)
        self.assertLessEqual(result["risk_score"], 1)

class ValidationTests(unittest.TestCase):
    def test_missing_description_rejected(self):
        with self.assertRaisesRegex(ValueError, "description"):
            validation.validate({"title":"Lab"})

    def test_valid_input_normalized(self):
        result = validation.validate({"title":" Lab ", "description":" Instructions ", "deadline":"2027-02-12", "estimated_hours":2})
        self.assertEqual(result["title"], "Lab")
        self.assertEqual(result["description"], "Instructions")

    def test_invalid_date_and_workload_rejected(self):
        with self.assertRaisesRegex(ValueError, "deadline"):
            validation.validate({"title":"Lab", "description":"Do it", "deadline":"tomorrow"})
        with self.assertRaisesRegex(ValueError, "estimated_hours"):
            validation.validate({"title":"Lab", "description":"Do it", "estimated_hours":float("nan")})

class PlanningTests(unittest.TestCase):
    def test_sequential_plan_reserves_deadline_review(self):
        result = planner.generate({"deadline":"2027-02-12", "start_date":"2027-02-08", "available_hours_per_day":2, "tasks":[{"title":"Read","estimated_minutes":30},{"title":"Draft","estimated_minutes":60,"dependency":"Read"}]})
        self.assertEqual(result["tasks"][-1]["suggested_date"], "2027-02-12")
        self.assertEqual(result["tasks"][-1]["title"], "Final review and submission preparation")
        self.assertTrue(result["feasible_by_estimate"])

    def test_over_capacity_marked(self):
        result = planner.generate({"deadline":"2027-02-09", "start_date":"2027-02-08", "available_hours_per_day":.1, "tasks":[{"title":"Build","estimated_minutes":240}]})
        self.assertFalse(result["feasible_by_estimate"])

    def test_missing_deadline_rejected(self):
        with self.assertRaisesRegex(ValueError, "deadline"):
            planner.generate({"tasks":[{"title":"Read"}]})

if __name__ == "__main__":
    unittest.main()
