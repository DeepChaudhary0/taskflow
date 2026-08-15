"""
Hand-rolled sorting and searching algorithms used by the graded endpoints.

No built-in sorted()/list.sort() and no database ORDER BY are used for the
graded operations — insertion sort, binary search, and linear search are all
implemented from first principles below.

Every function operates on a list of dict-like records and a `key` naming
which field to compare (e.g. "priority_rank" or "title").
"""


def insertion_sort(records, key):
    """Sort `records` in place, ascending by `key`, using insertion sort.

    Starts from the second element, compares it against the elements before
    it, shifts larger elements to the right, and inserts the current element
    into its correct position. Mutates `records` directly; does not build or
    return a new list.
    """
    for i in range(1, len(records)):
        current = records[i]
        current_value = current[key]
        j = i - 1
        while j >= 0 and records[j][key] > current_value:
            records[j + 1] = records[j]
            j -= 1
        records[j + 1] = current


def binary_search(sorted_records, target_value, key):
    """Binary search `sorted_records` (already sorted ascending by `key`)
    for `target_value`. Returns the index if found, else -1.
    """
    low = 0
    high = len(sorted_records) - 1
    while low <= high:
        mid = (low + high) // 2
        mid_value = sorted_records[mid][key]
        if mid_value == target_value:
            return mid
        elif mid_value < target_value:
            low = mid + 1
        else:
            high = mid - 1
    return -1


def linear_search(records, target_value, key):
    """Scan `records` sequentially for the first record whose `key` equals
    `target_value`. Returns the index if found, else -1.
    """
    for i in range(len(records)):
        if records[i][key] == target_value:
            return i
    return -1
