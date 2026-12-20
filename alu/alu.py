"""ALU Mini 8-Bit (Edge Sensor Processing): Baseline RCA vs HCS + Selective Operand Isolation.

Opcode:
  000 ADD | 001 SUB | 010 AND | 011 OR | 100 XOR | 101 SHL | 110 SHR | 111 CMP
"""
from .netlist import Netlist
from .adders import ripple_carry, hybrid_carry_select

OPS = ["ADD", "SUB", "AND", "OR", "XOR", "SHL", "SHR", "CMP"]
OPC = {name: i for i, name in enumerate(OPS)}


class ALU8Bit:
    def __init__(self, width: int = 8, mode: str = "baseline", block: int = 4):
        """mode: 'baseline' | 'v1_zero_clamp' | 'v2_latch_hold'"""
        assert mode in ("baseline", "v1_zero_clamp", "v2_latch_hold")
        self.W = width
        self.mode = mode
        self.block = block
        N = self.N = Netlist()

        a = [N.inp(f"a{i}") for i in range(width)]
        b = [N.inp(f"b{i}") for i in range(width)]
        op = [N.inp(f"op{i}") for i in range(3)]
        cin_ext = N.inp("cin")

        # Decode kelompok operasi
        op0, op1, op2 = op[0], op[1], op[2]
        n0, n1, n2 = N.NOT(op0), N.NOT(op1), N.NOT(op2)
        is_add = N.AND(N.AND(n2, n1), n0)       # 000
        is_sub = N.AND(N.AND(n2, n1), op0)      # 001
        is_cmp = N.AND(N.AND(op2, op1), op0)    # 111
        is_arith = N.OR(N.OR(is_add, is_sub), is_cmp)
        is_sub_or_cmp = N.OR(is_sub, is_cmp)

        is_and = N.AND(N.AND(n2, op1), n0)      # 010
        is_or = N.AND(N.AND(n2, op1), op0)      # 011
        is_xor = N.AND(N.AND(op2, n1), n0)      # 100
        is_logic = N.OR(N.OR(is_and, is_or), is_xor)

        is_shl = N.AND(N.AND(op2, n1), op0)     # 101
        is_shr = N.AND(N.AND(op2, op1), n0)     # 110
        is_shift = N.OR(is_shl, is_shr)

        # Selective Operand Isolation
        if mode == "baseline":
            a_ar, b_ar = a, b
            a_lg, b_lg = a, b
            a_sh = a
        elif mode == "v1_zero_clamp":
            a_ar = [N.AND(x, is_arith) for x in a]
            b_ar = [N.AND(x, is_arith) for x in b]
            a_lg = [N.AND(x, is_logic) for x in a]
            b_lg = [N.AND(x, is_logic) for x in b]
            a_sh = [N.AND(x, is_shift) for x in a]
        else:  # v2_latch_hold: aritmetika & logika diisolasi, shifter bebas
            a_ar = [N.AND(x, is_arith) for x in a]
            b_ar = [N.AND(x, is_arith) for x in b]
            a_lg = [N.AND(x, is_logic) for x in a]
            b_lg = [N.AND(x, is_logic) for x in b]
            a_sh = a

        # Adder
        b_eff = [N.XOR(x, is_sub_or_cmp) for x in b_ar]
        c_in_eff = N.MUX(is_sub_or_cmp, cin_ext, 1)
        if mode == "baseline":
            ad = ripple_carry(N, a_ar, b_eff, c_in_eff)
        else:
            ad = hybrid_carry_select(N, a_ar, b_eff, c_in_eff, block=block)
        s = ad["sum"]
        c_out = ad["c_out"]

        # Signed Overflow V = ~(a_msb ^ b_eff_msb) & (a_msb ^ s_msb)
        v_flag = N.AND(N.NOT(N.XOR(a_ar[width - 1], b_eff[width - 1])),
                       N.XOR(a_ar[width - 1], s[width - 1]))

        # Logic Unit
        land = [N.AND(x, y) for x, y in zip(a_lg, b_lg)]
        lor = [N.OR(x, y) for x, y in zip(a_lg, b_lg)]
        lxor = [N.XOR(x, y) for x, y in zip(a_lg, b_lg)]

        # 1-bit Shifter (SHL=101, SHR=110)
        shl = [0] + [a_sh[i - 1] for i in range(1, width)]
        shr = [a_sh[i + 1] for i in range(width - 1)] + [0]

        # MUX 8:1 Keluaran
        out = []
        for i in range(width):
            ins = [s[i], s[i], land[i], lor[i], lxor[i], shl[i], shr[i], s[i]]
            l1 = [N.MUX(op0, ins[j], ins[j + 1]) for j in range(0, 8, 2)]
            l2 = [N.MUX(op1, l1[0], l1[1]), N.MUX(op1, l1[2], l1[3])]
            out.append(N.MUX(op2, l2[0], l2[1]))

        # Flags Z, N, C, V
        z_flag = N.NOT(N.OR_N(out))
        n_flag = out[width - 1]
        c_sh = N.MUX(is_shl, a_sh[0], a_sh[width - 1])
        c_flag = N.MUX(is_arith, N.MUX(is_shift, 0, c_sh), c_out)
        v_out = N.MUX(is_arith, 0, v_flag)

        self.out = out
        self.flags = {"Z": z_flag, "N": n_flag, "C": c_flag, "V": v_out}
        self.units = {"arith": s, "logic": land + lor + lxor, "shift": shl + shr}
        self.all_outputs = out + list(self.flags.values())

    def reset(self):
        self.N.reset_state()

    def run(self, op: str, x: int, y: int, cin: int = 0, track_switching: bool = False):
        mask = (1 << self.W) - 1
        inp = {"cin": cin & 1}
        for i in range(self.W):
            inp[f"a{i}"] = (x >> i) & 1
            inp[f"b{i}"] = (y >> i) & 1
        opc = OPC[op.upper()]
        for i in range(3):
            inp[f"op{i}"] = (opc >> i) & 1
        v, sw = self.N.evaluate(inp, track_switching=track_switching)
        res = sum(v[o] << i for i, o in enumerate(self.out)) & mask
        fl = {k: v[s] for k, s in self.flags.items()}
        return res, fl, sw

    def metrics(self):
        bd = self.N.gate_breakdown(self.all_outputs)
        return {
            "mode": self.mode,
            "width": self.W,
            "block": self.block if self.mode != "baseline" else "-",
            "area_rel": self.N.area(self.all_outputs),
            "gates": self.N.gate_count(self.all_outputs),
            "critical_path_depth": self.N.delay(self.all_outputs),
            **{f"g_{k}": v for k, v in bd.items()},
        }

    def per_op_latency(self):
        """Delay relatif per jenis operasi (unit delay dari jalur terpanjang ke keluaran + mux)."""
        N = self.N
        mux_delay = 3 * 2
        ar = N.delay(self.units["arith"]) + mux_delay
        lg = N.delay(self.units["logic"]) + mux_delay
        sh = N.delay(self.units["shift"]) + mux_delay
        return {
            "ADD": ar, "SUB": ar, "CMP": ar,
            "AND": lg, "OR": lg, "XOR": lg,
            "SHL": sh, "SHR": sh,
        }


def reference(op: str, x: int, y: int, cin: int = 0, W: int = 8):
    m = (1 << W) - 1
    x &= m
    y &= m
    cin &= 1
    op = op.upper()
    if op == "ADD":
        raw = x + y + cin
        res = raw & m
        c = 1 if raw > m else 0
        v = 1 if (((~(x ^ y)) & (x ^ res)) & (1 << (W - 1))) else 0
    elif op in ("SUB", "CMP"):
        raw = x + ((~y) & m) + 1
        res = raw & m
        c = 1 if x >= y else 0
        v = 1 if (((x ^ y) & (x ^ res)) & (1 << (W - 1))) else 0
    elif op == "AND":
        res, c, v = x & y, 0, 0
    elif op == "OR":
        res, c, v = x | y, 0, 0
    elif op == "XOR":
        res, c, v = x ^ y, 0, 0
    elif op == "SHL":
        res, c, v = (x << 1) & m, (x >> (W - 1)) & 1, 0
    elif op == "SHR":
        res, c, v = (x >> 1) & m, x & 1, 0
    else:
        raise ValueError(f"Unknown op: {op}")
    return res, {"Z": int(res == 0), "N": (res >> (W - 1)) & 1, "C": c, "V": v}
