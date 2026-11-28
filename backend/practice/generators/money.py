"""Counting coins. US coins include pennies; Canada has no pennies (and has
loonies and toonies), so Canadian totals are always multiples of 5 cents."""
from ..checking import format_money
from ..problem import Problem

# (name, plural, value in cents, max count on one problem)
US_COINS = [("quarter", "quarters", 25, 3), ("dime", "dimes", 10, 4),
            ("nickel", "nickels", 5, 3), ("penny", "pennies", 1, 4)]
CA_COINS = [("toonie", "toonies", 200, 2), ("loonie", "loonies", 100, 2),
            ("quarter", "quarters", 25, 3), ("dime", "dimes", 10, 3),
            ("nickel", "nickels", 5, 3)]


def count_coins(coin_set):
    def gen(rng) -> Problem:
        while True:
            counts = [rng.randint(0, max_count) for *_, max_count in coin_set]
            if sum(counts) >= 2:
                break
        coins, words, total = [], [], 0
        for (name, plural, cents, _), count in zip(coin_set, counts):
            if count:
                coins.append({"name": name, "cents": cents, "count": count})
                words.append(f"{count} {name if count == 1 else plural}")
                total += cents * count
        return Problem(
            prompt="How much money? " + ", ".join(words),
            answer=format_money(total),
            parts={"kind": "coins", "coins": coins},
        )
    return gen
