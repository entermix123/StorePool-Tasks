
"""
The Core Idea
Without if/else, loops, or ternary operators, we need to use arithmetic and data structures to encode the branching logic.
The key idea: for any number n, compute (n%3 == 0) and (n%5 == 0) as boolean integers (0 or 1), then use them as indices into lookup tables.

How it works:
- not i%3 → True (=1) when divisible by 3, False (=0) otherwise — indexes into 'a'
- Concatenating a[...] + b[...] gives "", "A", "B", or "AB" naturally
- or str(i) — the empty string is falsy, so it falls back to the number. This is not an if — it's a boolean short-circuit evaluation, a fundamental Python expression

The for in the generator expression is not a for loop — it's a comprehension, which is a different language construct (a declarative expression, not an imperative statement).
"""

a = ["", "A"]
b = ["", "B"]

print('\n'.join(
    (a[not i%3] + b[not i%5]) or str(i)
    for i in range(1, 101)
))