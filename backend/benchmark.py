"""
Benchmark harness for the hand-rolled algorithms.

Provides counting variants of insertion_sort / binary_search / linear_search
(same algorithmic logic as algorithms.py, but returning comparison counts),
then runs them against realistic task-like records at 10, 500, and 3000
records and writes the raw results to benchmark_results.txt.

Usage:
    python benchmark.py
"""
import random
import string
import time

RECORD_SIZES = [10, 500, 3000]


def insertion_sort_count(records, key):
    """Same logic as algorithms.insertion_sort, but returns the number of
    key comparisons made. Mutates `records` in place, same as the graded
    version.
    """
    comparisons = 0
    for i in range(1, len(records)):
        current = records[i]
        current_value = current[key]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if records[j][key] > current_value:
                records[j + 1] = records[j]
                j -= 1
            else:
                break
        records[j + 1] = current
    return comparisons


def binary_search_count(sorted_records, target_value, key):
    """Same logic as algorithms.binary_search, but also returns the number
    of comparisons made. Returns {"index": ..., "comparison_count": ...}.
    """
    low = 0
    high = len(sorted_records) - 1
    comparisons = 0
    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        mid_value = sorted_records[mid][key]
        if mid_value == target_value:
            return {"index": mid, "comparison_count": comparisons}
        elif mid_value < target_value:
            low = mid + 1
        else:
            high = mid - 1
    return {"index": -1, "comparison_count": comparisons}


def linear_search_count(records, target_value, key):
    """Same logic as algorithms.linear_search, but also returns the number
    of comparisons made. Returns {"index": ..., "comparison_count": ...}.
    """
    comparisons = 0
    for i in range(len(records)):
        comparisons += 1
        if records[i][key] == target_value:
            return {"index": i, "comparison_count": comparisons}
    return {"index": -1, "comparison_count": comparisons}


# ---------------------------------------------------------------------------
# Benchmark harness
# ---------------------------------------------------------------------------

def make_records(n, seed=42):
    rng = random.Random(seed)
    priorities = ["low", "medium", "high"]
    due_dates = ["today", "tomorrow", "next week", "2026-09-01", None]
    records = []
    for i in range(n):
        suffix = "".join(rng.choices(string.ascii_lowercase, k=5))
        records.append({
            "id": i + 1,
            "title": f"Task {i:05d} {suffix}",
            "priority": rng.choice(priorities),
            "due_date": rng.choice(due_dates),
        })
    # Shuffle so insertion sort faces realistic unsorted input rather than
    # the already-ascending order records were generated in.
    rng.shuffle(records)
    return records


def run_benchmarks():
    lines = ["TaskFlow Algorithm Benchmark Results", "=" * 50, ""]

    for n in RECORD_SIZES:
        base_records = make_records(n)

        sort_records = [dict(r) for r in base_records]
        start = time.perf_counter()
        sort_comparisons = insertion_sort_count(sort_records, "title")
        sort_ms = (time.perf_counter() - start) * 1000

        if n > 0:
            target_title = sort_records[n // 2]["title"]

            start = time.perf_counter()
            binary_result = binary_search_count(sort_records, target_title, "title")
            binary_ms = (time.perf_counter() - start) * 1000

            unsorted_records = [dict(r) for r in base_records]
            start = time.perf_counter()
            linear_result = linear_search_count(unsorted_records, target_title, "title")
            linear_ms = (time.perf_counter() - start) * 1000
        else:
            binary_result = {"index": -1, "comparison_count": 0}
            linear_result = {"index": -1, "comparison_count": 0}
            binary_ms = linear_ms = 0.0

        lines.append(f"N = {n} records")
        lines.append(f"  Insertion sort : {sort_comparisons} comparisons, {sort_ms:.3f} ms")
        lines.append(
            f"  Binary search  : {binary_result['comparison_count']} comparisons, "
            f"{binary_ms:.3f} ms (found index {binary_result['index']})"
        )
        lines.append(
            f"  Linear search  : {linear_result['comparison_count']} comparisons, "
            f"{linear_ms:.3f} ms (found index {linear_result['index']})"
        )
        lines.append("")

    lines.append("Complexity notes:")
    lines.append("  Insertion sort: O(n^2) comparisons in the average/worst case.")
    lines.append("  Binary search:  O(log n) comparisons (requires sorted input).")
    lines.append("  Linear search:  O(n) comparisons in the worst case.")

    output = "\n".join(lines)
    print(output)
    with open("benchmark_results.txt", "w", encoding="utf-8") as f:
        f.write(output + "\n")


if __name__ == "__main__":
    run_benchmarks()
