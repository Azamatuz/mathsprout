"""Problem generators: pure functions of a random.Random instance.

Rules: no global random, no DB access, deterministic for a given rng state.
Factory functions (e.g. add_within(10)) return such a generator.
"""
