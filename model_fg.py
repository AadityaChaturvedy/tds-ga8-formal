"""Formaliser's Gauntlet constraint model (OR-Tools CP-SAT).

Instance: FG-BD875DC5F4
Reconciled from the authoritative prose brief:
- Section A: Each line runs at most 4 jobs.
- Section B: Per-job cleared lines (eligibility).
- Section C: Separations (conflicting jobs cannot share a line).
- Section D: Tier precedence (job a tier < job b tier; tier(Mk) = k).
- Section E: "try to use at least four lines" is distractor guidance, not enforced.
- Section E2: Line M1 must run EXACTLY 3 jobs.
- Section F/G: Provisional restriction barring J5 from M4 is WAIVED by Section G,
  so J5 remains cleared for M1, M3, M4, and M5 (overriding the stale data export).
- Objective: Minimize total running cost (target <= 31).
"""

import json
from ortools.sat.python import cp_model

INSTANCE = "FG-BD875DC5F4"
OBJECTIVE_TARGET = 31

MACHINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
TIER = {"M1": 1, "M2": 2, "M3": 3, "M4": 4, "M5": 5, "M6": 6}
JOBS = [f"J{i}" for i in range(1, 19)]
CAPACITY = 4
EXACT_CARDINALITY = ("M1", 3)

COSTS = {
    "J1":  {"M1": 11, "M2": 1,  "M3": 8,  "M4": 7,  "M5": 9,  "M6": 11},
    "J2":  {"M1": 13, "M2": 10, "M3": 7,  "M4": 13, "M5": 13, "M6": 1},
    "J3":  {"M1": 11, "M2": 12, "M3": 2,  "M4": 12, "M5": 9,  "M6": 9},
    "J4":  {"M1": 2,  "M2": 11, "M3": 9,  "M4": 11, "M5": 7,  "M6": 8},
    "J5":  {"M1": 7,  "M2": 7,  "M3": 10, "M4": 1,  "M5": 13, "M6": 7},
    "J6":  {"M1": 10, "M2": 12, "M3": 9,  "M4": 1,  "M5": 8,  "M6": 13},
    "J7":  {"M1": 10, "M2": 8,  "M3": 1,  "M4": 10, "M5": 13, "M6": 10},
    "J8":  {"M1": 10, "M2": 9,  "M3": 13, "M4": 7,  "M5": 7,  "M6": 1},
    "J9":  {"M1": 3,  "M2": 7,  "M3": 12, "M4": 11, "M5": 9,  "M6": 10},
    "J10": {"M1": 12, "M2": 10, "M3": 9,  "M4": 1,  "M5": 12, "M6": 7},
    "J11": {"M1": 13, "M2": 8,  "M3": 3,  "M4": 13, "M5": 8,  "M6": 9},
    "J12": {"M1": 13, "M2": 13, "M3": 12, "M4": 12, "M5": 1,  "M6": 13},
    "J13": {"M1": 3,  "M2": 7,  "M3": 7,  "M4": 12, "M5": 8,  "M6": 11},
    "J14": {"M1": 11, "M2": 12, "M3": 11, "M4": 1,  "M5": 7,  "M6": 9},
    "J15": {"M1": 9,  "M2": 3,  "M3": 7,  "M4": 8,  "M5": 7,  "M6": 12},
    "J16": {"M1": 12, "M2": 1,  "M3": 8,  "M4": 8,  "M5": 13, "M6": 9},
    "J17": {"M1": 8,  "M2": 7,  "M3": 8,  "M4": 9,  "M5": 3,  "M6": 12},
    "J18": {"M1": 8,  "M2": 9,  "M3": 11, "M4": 1,  "M5": 2,  "M6": 8},
}

# Reconciled Section B + G clearances (J5 includes M4 per Section G waiver)
CLEARANCES = {
    "J1":  ["M1", "M2", "M3", "M5"],
    "J2":  ["M1", "M2", "M4", "M6"],
    "J3":  ["M2", "M3", "M6"],
    "J4":  ["M1", "M2"],
    "J5":  ["M1", "M3", "M4", "M5"],
    "J6":  ["M1", "M4", "M6"],
    "J7":  ["M1", "M3", "M4", "M6"],
    "J8":  ["M1", "M3", "M6"],
    "J9":  ["M1", "M3", "M5"],
    "J10": ["M4", "M5"],
    "J11": ["M1", "M2", "M3"],
    "J12": ["M3", "M5", "M6"],
    "J13": ["M1", "M2"],
    "J14": ["M3", "M4", "M6"],
    "J15": ["M1", "M2"],
    "J16": ["M2", "M3"],
    "J17": ["M5", "M6"],
    "J18": ["M4", "M5"],
}

SEPARATIONS = [("J1", "J14"), ("J4", "J8"), ("J1", "J6"), ("J10", "J15"), ("J12", "J7")]
PRECEDENCE = [("J18", "J8"), ("J16", "J5"), ("J13", "J7"), ("J1", "J5")]


def solve() -> tuple[dict[str, str], int]:
    model = cp_model.CpModel()
    x = {
        (j, m): model.NewBoolVar(f"x_{j}_{m}")
        for j in JOBS
        for m in MACHINES
    }

    # Every job assigned to exactly one cleared line (Section B + G)
    for j in JOBS:
        model.Add(sum(x[j, m] for m in MACHINES) == 1)
        for m in MACHINES:
            if m not in CLEARANCES[j]:
                model.Add(x[j, m] == 0)

    # Line capacity (Section A)
    for m in MACHINES:
        model.Add(sum(x[j, m] for j in JOBS) <= CAPACITY)

    # Exact cardinality (Section E2)
    eq_line, eq_count = EXACT_CARDINALITY
    model.Add(sum(x[j, eq_line] for j in JOBS) == eq_count)

    # Separations (Section C)
    for a, b in SEPARATIONS:
        for m in MACHINES:
            model.Add(x[a, m] + x[b, m] <= 1)

    # Tier precedence (Section D): TIER[line(a)] < TIER[line(b)]
    for a, b in PRECEDENCE:
        tier_a = sum(TIER[m] * x[a, m] for m in MACHINES)
        tier_b = sum(TIER[m] * x[b, m] for m in MACHINES)
        model.Add(tier_a < tier_b)

    total_cost = sum(COSTS[j][m] * x[j, m] for j in JOBS for m in MACHINES)
    model.Minimize(total_cost)

    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    assert status == cp_model.OPTIMAL, f"Solver status: {solver.StatusName(status)}"

    assignment = {j: next(m for m in MACHINES if solver.Value(x[j, m]) == 1) for j in JOBS}
    objective = int(solver.ObjectiveValue())
    verify(assignment, objective)
    return assignment, objective


def verify(assignment: dict[str, str], objective: int) -> None:
    assert set(assignment.keys()) == set(JOBS)
    counts = {m: 0 for m in MACHINES}
    calc_cost = 0
    for j, m in assignment.items():
        assert m in CLEARANCES[j], f"{j} not cleared for {m}"
        counts[m] += 1
        calc_cost += COSTS[j][m]
    for m, c in counts.items():
        assert c <= CAPACITY, f"Capacity exceeded on {m}: {c}"
    eq_line, eq_count = EXACT_CARDINALITY
    assert counts[eq_line] == eq_count, f"Exact cardinality violated on {eq_line}: {counts[eq_line]}"
    for a, b in SEPARATIONS:
        assert assignment[a] != assignment[b], f"Separation violated: {a}, {b} on {assignment[a]}"
    for a, b in PRECEDENCE:
        assert TIER[assignment[a]] < TIER[assignment[b]], f"Precedence violated: {a} ({assignment[a]}) vs {b} ({assignment[b]})"
    assert calc_cost == objective, f"Cost mismatch: {calc_cost} != {objective}"
    assert objective <= OBJECTIVE_TARGET, f"Target missed: {objective} > {OBJECTIVE_TARGET}"


if __name__ == "__main__":
    assignment, objective = solve()
    print(json.dumps({"instance": INSTANCE, "assignment": assignment, "objective": objective}, indent=2))
