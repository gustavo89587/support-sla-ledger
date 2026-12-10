import io
import unittest
from sla_ledger import report, stamp

HEADER = 'ticket_id,priority,event,timestamp\n'
CUTOFF = stamp("2026-01-15T11:00:00Z")


class ReportTests(unittest.TestCase):
    def make(self, rows):
        return report(io.StringIO(HEADER + "\n".join(rows)), CUTOFF)

    def test_out_of_order_and_exact_target(self):
        result, = self.make(["A,urgent,responded,2026-01-15T10:15:00Z",
                             "A,urgent,opened,2026-01-15T07:00:00-03:00"])
        self.assertEqual(result["response"]["status"], "met")
        self.assertEqual(result["response"]["elapsed_minutes"], 15)
        self.assertEqual(result["resolution"]["status"], "pending")

    def test_future_response_does_not_hide_breach(self):
        result, = self.make(["A,urgent,opened,2026-01-15T10:00:00Z",
                             "A,urgent,responded,2026-01-15T11:01:00Z"])
        self.assertEqual(result["response"]["status"], "breached")

    def test_reject_invalid_lifecycle(self):
        with self.assertRaisesRegex(ValueError, "expected opened"):
            self.make(["A,urgent,opened,2026-01-15T10:00:00Z",
                       "A,urgent,resolved,2026-01-15T10:01:00Z"])

    def test_reject_missing_timezone(self):
        with self.assertRaisesRegex(ValueError, "UTC offset"):
            self.make(["A,urgent,opened,2026-01-15T10:00:00"])

    def test_reject_priority_change(self):
        with self.assertRaisesRegex(ValueError, "inconsistent priorities"):
            self.make(["A,urgent,opened,2026-01-15T10:00:00Z",
                       "A,normal,responded,2026-01-15T10:14:00Z"])
