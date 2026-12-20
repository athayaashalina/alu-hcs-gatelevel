"""Mesin netlist gate-level mini dengan pelacakan biaya, jumlah gerbang, delay, dan switching activity.

ASUMSI MODEL (satuan relatif, BUKAN nanodetik atau daya listrik nyata mW):
  delay : NOT=1, AND=1, OR=1, XOR=2, MUX=2
  biaya : NOT=1, AND=2, OR=2, XOR=4, MUX=3  (~NAND2-equivalent relatif)
Konstanta 0/1 dilipat (constant folding) dan gerbang identik dibagi (common subexpression sharing).
"""

DELAY = {"NOT": 1, "AND": 1, "OR": 1, "XOR": 2, "MUX": 2}
COST = {"NOT": 1, "AND": 2, "OR": 2, "XOR": 4, "MUX": 3}


class Netlist:
    def __init__(self):
        # Indeks 0 = konstanta 0, indeks 1 = konstanta 1
        self.kind = ["CONST", "CONST"]
        self.ins = [(), ()]
        self.arr = [0, 0]
        self.names = {}
        self.cache = {}
        self._prev_state = None

    def reset_state(self):
        self._prev_state = [0] * len(self.kind)
        self._prev_state[1] = 1

    def inp(self, name: str) -> int:
        self.kind.append("IN")
        self.ins.append(())
        self.arr.append(0)
        idx = len(self.kind) - 1
        self.names[name] = idx
        return idx

    def _gate(self, k: str, ins: tuple) -> int:
        key = (k, ins)
        if key in self.cache:
            return self.cache[key]
        self.kind.append(k)
        self.ins.append(ins)
        self.arr.append(max(self.arr[i] for i in ins) + DELAY[k])
        idx = len(self.kind) - 1
        self.cache[key] = idx
        return idx

    def NOT(self, a: int) -> int:
        if a == 0: return 1
        if a == 1: return 0
        return self._gate("NOT", (a,))

    def AND(self, a: int, b: int) -> int:
        if a == 0 or b == 0: return 0
        if a == 1: return b
        if b == 1: return a
        if a == b: return a
        return self._gate("AND", tuple(sorted((a, b))))

    def OR(self, a: int, b: int) -> int:
        if a == 1 or b == 1: return 1
        if a == 0: return b
        if b == 0: return a
        if a == b: return a
        return self._gate("OR", tuple(sorted((a, b))))

    def XOR(self, a: int, b: int) -> int:
        if a == 0: return b
        if b == 0: return a
        if a == 1: return self.NOT(b)
        if b == 1: return self.NOT(a)
        if a == b: return 0
        return self._gate("XOR", tuple(sorted((a, b))))

    def MUX(self, s: int, a0: int, a1: int) -> int:
        if s == 0: return a0
        if s == 1: return a1
        if a0 == a1: return a0
        return self._gate("MUX", (s, a0, a1))

    def _balanced(self, fn, xs, neutral: int) -> int:
        xs = list(xs)
        if not xs: return neutral
        while len(xs) > 1:
            xs.sort(key=lambda s: self.arr[s])
            x, y = xs.pop(0), xs.pop(0)
            xs.append(fn(x, y))
        return xs[0]

    def OR_N(self, xs) -> int:
        return self._balanced(self.OR, xs, 0)

    def evaluate(self, inputs: dict, track_switching: bool = False):
        v = [0] * len(self.kind)
        v[1] = 1
        for name, idx in self.names.items():
            v[idx] = inputs[name] & 1
        for i, k in enumerate(self.kind):
            if k in ("CONST", "IN"):
                continue
            ins = self.ins[i]
            if k == "NOT": v[i] = 1 - v[ins[0]]
            elif k == "AND": v[i] = v[ins[0]] & v[ins[1]]
            elif k == "OR": v[i] = v[ins[0]] | v[ins[1]]
            elif k == "XOR": v[i] = v[ins[0]] ^ v[ins[1]]
            elif k == "MUX": v[i] = v[ins[2]] if v[ins[0]] else v[ins[1]]

        sw = 0
        if track_switching:
            if self._prev_state is None or len(self._prev_state) != len(v):
                self.reset_state()
            sw = sum(1 for a, b in zip(self._prev_state, v) if a != b)
            self._prev_state = v
        return v, sw

    def cone(self, outputs) -> set:
        seen, stack = set(), list(outputs)
        while stack:
            s = stack.pop()
            if s in seen: continue
            seen.add(s)
            stack.extend(self.ins[s])
        return seen

    def area(self, outputs) -> int:
        return sum(COST[self.kind[s]] for s in self.cone(outputs) if self.kind[s] in COST)

    def gate_count(self, outputs) -> int:
        return sum(1 for s in self.cone(outputs) if self.kind[s] in COST)

    def gate_breakdown(self, outputs) -> dict:
        counts = {"NOT": 0, "AND": 0, "OR": 0, "XOR": 0, "MUX": 0}
        for s in self.cone(outputs):
            k = self.kind[s]
            if k in counts:
                counts[k] += 1
        return counts

    def delay(self, outputs) -> int:
        return max((self.arr[o] for o in outputs), default=0)
