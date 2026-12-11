import unittest
from bot.risk import RiskLimits, size_position, daily_loss_reached

class RiskTests(unittest.TestCase):
    def test_risk_budget(self):
        plan = size_position(100, 99, RiskLimits(equity=500, risk_fraction=.005))
        self.assertAlmostEqual(plan.risk_usdt, 2.5)
    def test_notional_cap(self):
        plan = size_position(100, 99.99, RiskLimits(equity=500, max_leverage=3))
        self.assertLessEqual(plan.notional_usdt, 1500)
    def test_invalid_prices(self):
        with self.assertRaises(ValueError):
            size_position(100, 100, RiskLimits())
    def test_daily_stop(self):
        self.assertTrue(daily_loss_reached(-5, RiskLimits(equity=500, daily_loss_fraction=.01)))

if __name__ == "__main__":
    unittest.main()
