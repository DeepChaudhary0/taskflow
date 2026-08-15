"""
Manual algorithm check script — plain if/else checks, no pytest/unittest/
assert. Prints PASS/FAIL for each case and exits cleanly either way.

Usage:
    python check_algorithms.py
"""
from algorithms import binary_search, insertion_sort, linear_search
from benchmark import binary_search_count, insertion_sort_count, linear_search_count

results = []


def check(name, passed, expected=None, got=None):
    if passed:
        results.append(f"PASS: {name}")
    else:
        results.append(f"FAIL: {name} — expected {expected}, got {got}")


# ---------------------------------------------------------------------------
# insertion_sort
# ---------------------------------------------------------------------------

try:
    empty = []
    insertion_sort(empty, "value")
    check("insertion_sort empty list", empty == [])
except Exception as e:
    check("insertion_sort empty list", False, expected="no exception", got=repr(e))

try:
    single = [{"value": 42}]
    insertion_sort(single, "value")
    check("insertion_sort single-element list", single == [{"value": 42}],
          expected=[{"value": 42}], got=single)
except Exception as e:
    check("insertion_sort single-element list", False, expected="unchanged", got=repr(e))

try:
    unsorted = [{"value": 5}, {"value": 1}, {"value": 4}, {"value": 2}, {"value": 3}]
    insertion_sort(unsorted, "value")
    values = [r["value"] for r in unsorted]
    check("insertion_sort orders ascending", values == [1, 2, 3, 4, 5],
          expected=[1, 2, 3, 4, 5], got=values)
except Exception as e:
    check("insertion_sort orders ascending", False, expected="[1, 2, 3, 4, 5]", got=repr(e))

# ---------------------------------------------------------------------------
# binary_search
# ---------------------------------------------------------------------------

sorted_data = [{"value": 10}, {"value": 20}, {"value": 30}, {"value": 40}, {"value": 50}]

idx = binary_search(sorted_data, 10, "value")
check("binary_search first element", idx == 0, expected=0, got=idx)

idx = binary_search(sorted_data, 30, "value")
check("binary_search middle element", idx == 2, expected=2, got=idx)

idx = binary_search(sorted_data, 50, "value")
check("binary_search last element", idx == 4, expected=4, got=idx)

idx = binary_search(sorted_data, 99, "value")
check("binary_search missing value", idx == -1, expected=-1, got=idx)

# ---------------------------------------------------------------------------
# linear_search
# ---------------------------------------------------------------------------

idx = linear_search(sorted_data, 30, "value")
check("linear_search finds existing value", idx == 2, expected=2, got=idx)

idx = linear_search(sorted_data, 99, "value")
check("linear_search missing value", idx == -1, expected=-1, got=idx)

# ---------------------------------------------------------------------------
# Counting wrappers (benchmark.py)
# ---------------------------------------------------------------------------

count_data = [{"value": 3}, {"value": 1}, {"value": 2}]
comparisons = insertion_sort_count(count_data, "value")
values = [r["value"] for r in count_data]
check(
    "insertion_sort_count",
    values == [1, 2, 3] and type(comparisons) == int and comparisons > 0,
    expected="sorted list + comparison_count as a plain int > 0",
    got=(values, comparisons),
)

result = binary_search_count(sorted_data, 30, "value")
check(
    "binary_search_count",
    isinstance(result, dict) and result.get("index") == 2
    and type(result.get("comparison_count")) == int and result.get("comparison_count") > 0,
    expected={"index": 2, "comparison_count": "> 0"},
    got=result,
)

result = linear_search_count(sorted_data, 50, "value")
check(
    "linear_search_count finds existing value",
    isinstance(result, dict) and result.get("index") == 4
    and type(result.get("comparison_count")) == int,
    expected={"index": 4, "comparison_count": "int"},
    got=result,
)

result = linear_search_count(sorted_data, 99, "value")
check(
    "linear_search_count on absent value",
    isinstance(result, dict) and result.get("index") == -1
    and result.get("comparison_count") == len(sorted_data),
    expected={"index": -1, "comparison_count": len(sorted_data)},
    got=result,
)

# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

for line in results:
    print(line)

fail_count = sum(1 for line in results if line.startswith("FAIL"))
print()
print(f"{len(results) - fail_count}/{len(results)} checks passed.")
