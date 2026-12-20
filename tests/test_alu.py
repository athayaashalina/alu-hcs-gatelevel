import unittest
from alu.alu import ALU8Bit, reference, OPS

BOUNDARY = [
    ("ADD", 15, 10, 0),
    ("ADD", 255, 1, 0),
    ("ADD", 127, 1, 0),
    ("SUB", 50, 50, 0),
    ("CMP", 10, 25, 0),
    ("AND", 0xAA, 0x0F, 0),
    ("OR", 0xA0, 0x0F, 0),
    ("XOR", 0xFF, 0xFF, 0),
    ("SHL", 0x81, 0, 0),
    ("SHR", 0x03, 0, 0),
]

class TestGateLevelALU8Bit(unittest.TestCase):
    def test_boundary_cases(self):
        for mode in ("baseline", "v1_zero_clamp", "v2_latch_hold"):
            alu = ALU8Bit(width=8, mode=mode)
            for op, a, b, cin in BOUNDARY:
                res, fl, _ = alu.run(op, a, b, cin)
                exp_r, exp_fl = reference(op, a, b, cin, W=8)
                self.assertEqual(res, exp_r, f"{mode} {op}({a},{b}) res mismatch")
                self.assertEqual(fl, exp_fl, f"{mode} {op}({a},{b}) flags mismatch")

    def test_exhaustive_4bit(self):
        for mode in ("baseline", "v1_zero_clamp", "v2_latch_hold"):
            alu = ALU8Bit(width=4, mode=mode)
            for op in OPS:
                for a in range(16):
                    for b in range(16):
                        res, fl, _ = alu.run(op, a, b, 0)
                        exp_r, exp_fl = reference(op, a, b, 0, W=4)
                        self.assertEqual(res, exp_r)
                        self.assertEqual(fl, exp_fl)

if __name__ == "__main__":
    unittest.main()
