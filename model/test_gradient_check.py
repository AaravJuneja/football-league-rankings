import json
import unittest

from model.gradient_check import json_number


class GradientCheckTests(unittest.TestCase):
    def test_nonfinite_diagnostics_are_json_null(self):
        self.assertIsNone(json_number(float('nan')))
        self.assertIsNone(json_number(float('inf')))
        self.assertEqual(json_number(0.125), 0.125)
        self.assertEqual(json.dumps({'value': json_number(float('nan'))}, allow_nan=False), '{"value": null}')


if __name__ == '__main__':
    unittest.main()
