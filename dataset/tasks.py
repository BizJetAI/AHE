"""Built-in coding task dataset for AHE evaluation."""

from dataclasses import dataclass, field


@dataclass
class CodingTask:
    """A coding challenge with test cases."""
    id: str
    title: str
    difficulty: str  # easy, medium
    description: str
    function_name: str
    test_code: str  # Python test code that imports and tests the solution


def get_builtin_tasks() -> list[CodingTask]:
    """Return the built-in dataset of 13 coding tasks."""
    return [
        CodingTask(
            id="two_sum",
            title="Two Sum",
            difficulty="easy",
            description=(
                "Given a list of integers `nums` and an integer `target`, return the indices "
                "of the two numbers that add up to `target`. You may assume each input has "
                "exactly one solution, and you may not use the same element twice. Return the "
                "indices as a list of two integers in ascending order."
            ),
            function_name="two_sum",
            test_code="""
from solution import two_sum

assert sorted(two_sum([2, 7, 11, 15], 9)) == [0, 1]
assert sorted(two_sum([3, 2, 4], 6)) == [1, 2]
assert sorted(two_sum([3, 3], 6)) == [0, 1]
assert sorted(two_sum([1, 5, 3, 7], 8)) == [1, 2]
print("PASS")
""",
        ),
        CodingTask(
            id="reverse_string",
            title="Reverse String",
            difficulty="easy",
            description=(
                "Write a function `reverse_string(s: str) -> str` that reverses a string. "
                "Do not use Python's built-in reverse or slicing shortcuts."
            ),
            function_name="reverse_string",
            test_code="""
from solution import reverse_string

assert reverse_string("hello") == "olleh"
assert reverse_string("") == ""
assert reverse_string("a") == "a"
assert reverse_string("abcdef") == "fedcba"
print("PASS")
""",
        ),
        CodingTask(
            id="valid_parentheses",
            title="Valid Parentheses",
            difficulty="easy",
            description=(
                "Given a string `s` containing only '(', ')', '{', '}', '[' and ']', "
                "write a function `is_valid(s: str) -> bool` that determines if the input "
                "string has valid (properly opened and closed, in correct order) brackets."
            ),
            function_name="is_valid",
            test_code="""
from solution import is_valid

assert is_valid("()") == True
assert is_valid("()[]{}") == True
assert is_valid("(]") == False
assert is_valid("([)]") == False
assert is_valid("{[]}") == True
assert is_valid("") == True
assert is_valid("((") == False
print("PASS")
""",
        ),
        CodingTask(
            id="fibonacci",
            title="Fibonacci Number",
            difficulty="easy",
            description=(
                "Write a function `fibonacci(n: int) -> int` that returns the n-th Fibonacci "
                "number. F(0) = 0, F(1) = 1, F(n) = F(n-1) + F(n-2) for n > 1."
            ),
            function_name="fibonacci",
            test_code="""
from solution import fibonacci

assert fibonacci(0) == 0
assert fibonacci(1) == 1
assert fibonacci(2) == 1
assert fibonacci(10) == 55
assert fibonacci(20) == 6765
print("PASS")
""",
        ),
        CodingTask(
            id="binary_search",
            title="Binary Search",
            difficulty="easy",
            description=(
                "Write a function `binary_search(nums: list[int], target: int) -> int` that "
                "searches for `target` in a sorted list `nums`. Return the index if found, "
                "otherwise return -1."
            ),
            function_name="binary_search",
            test_code="""
from solution import binary_search

assert binary_search([1, 3, 5, 7, 9], 5) == 2
assert binary_search([1, 3, 5, 7, 9], 6) == -1
assert binary_search([], 1) == -1
assert binary_search([1], 1) == 0
assert binary_search([1, 2, 3, 4, 5, 6], 4) == 3
print("PASS")
""",
        ),
        CodingTask(
            id="max_subarray",
            title="Maximum Subarray (Kadane's)",
            difficulty="medium",
            description=(
                "Given an integer array `nums`, find the contiguous subarray with the largest "
                "sum and return its sum. Write a function `max_subarray(nums: list[int]) -> int`."
            ),
            function_name="max_subarray",
            test_code="""
from solution import max_subarray

assert max_subarray([-2,1,-3,4,-1,2,1,-5,4]) == 6
assert max_subarray([1]) == 1
assert max_subarray([5,4,-1,7,8]) == 23
assert max_subarray([-1]) == -1
assert max_subarray([-2, -1]) == -1
print("PASS")
""",
        ),
        CodingTask(
            id="merge_sorted_lists",
            title="Merge Two Sorted Lists",
            difficulty="easy",
            description=(
                "Write a function `merge_sorted(a: list[int], b: list[int]) -> list[int]` "
                "that merges two sorted lists into a single sorted list."
            ),
            function_name="merge_sorted",
            test_code="""
from solution import merge_sorted

assert merge_sorted([1,3,5], [2,4,6]) == [1,2,3,4,5,6]
assert merge_sorted([], [1,2]) == [1,2]
assert merge_sorted([1,2], []) == [1,2]
assert merge_sorted([], []) == []
assert merge_sorted([1,1,1], [1,1]) == [1,1,1,1,1]
print("PASS")
""",
        ),
        CodingTask(
            id="flatten_list",
            title="Flatten Nested List",
            difficulty="medium",
            description=(
                "Write a function `flatten(lst) -> list` that takes an arbitrarily nested "
                "list of integers and returns a flat list of all integers in order. "
                "Example: flatten([1, [2, [3, 4], 5]]) -> [1, 2, 3, 4, 5]"
            ),
            function_name="flatten",
            test_code="""
from solution import flatten

assert flatten([1, [2, [3, 4], 5]]) == [1, 2, 3, 4, 5]
assert flatten([]) == []
assert flatten([1, 2, 3]) == [1, 2, 3]
assert flatten([[[[1]]]]) == [1]
assert flatten([1, [2], [3, [4, [5]]]]) == [1, 2, 3, 4, 5]
print("PASS")
""",
        ),
        CodingTask(
            id="group_anagrams",
            title="Group Anagrams",
            difficulty="medium",
            description=(
                "Write a function `group_anagrams(strs: list[str]) -> list[list[str]]` "
                "that groups anagrams together. Each group should be sorted alphabetically, "
                "and the groups should be sorted by their first element."
            ),
            function_name="group_anagrams",
            test_code="""
from solution import group_anagrams

result = group_anagrams(["eat","tea","tan","ate","nat","bat"])
result = [sorted(g) for g in result]
result.sort(key=lambda g: g[0])
assert result == [['ate', 'eat', 'tea'], ['bat'], ['nat', 'tan']]

result2 = group_anagrams([""])
assert result2 == [[""]]

result3 = group_anagrams(["a"])
assert result3 == [["a"]]
print("PASS")
""",
        ),
        CodingTask(
            id="lru_cache",
            title="LRU Cache",
            difficulty="medium",
            description=(
                "Implement an LRU (Least Recently Used) cache class `LRUCache` with:\n"
                "- `__init__(self, capacity: int)` — Initialize with positive capacity.\n"
                "- `get(self, key: int) -> int` — Return value if key exists, else -1.\n"
                "- `put(self, key: int, value: int) -> None` — Update or insert. "
                "If capacity exceeded, evict the least recently used key."
            ),
            function_name="LRUCache",
            test_code="""
from solution import LRUCache

cache = LRUCache(2)
cache.put(1, 1)
cache.put(2, 2)
assert cache.get(1) == 1
cache.put(3, 3)
assert cache.get(2) == -1
cache.put(4, 4)
assert cache.get(1) == -1
assert cache.get(3) == 3
assert cache.get(4) == 4
print("PASS")
""",
        ),
        CodingTask(
            id="count_islands",
            title="Count Islands",
            difficulty="medium",
            description=(
                "Given a 2D grid of '1's (land) and '0's (water), write a function "
                "`count_islands(grid: list[list[str]]) -> int` that counts the number of "
                "islands. An island is surrounded by water and is formed by connecting "
                "adjacent lands horizontally or vertically."
            ),
            function_name="count_islands",
            test_code="""
from solution import count_islands

grid1 = [
    ["1","1","1","1","0"],
    ["1","1","0","1","0"],
    ["1","1","0","0","0"],
    ["0","0","0","0","0"]
]
assert count_islands(grid1) == 1

grid2 = [
    ["1","1","0","0","0"],
    ["1","1","0","0","0"],
    ["0","0","1","0","0"],
    ["0","0","0","1","1"]
]
assert count_islands(grid2) == 3

assert count_islands([]) == 0
assert count_islands([["0"]]) == 0
assert count_islands([["1"]]) == 1
print("PASS")
""",
        ),
        CodingTask(
            id="longest_common_prefix",
            title="Longest Common Prefix",
            difficulty="easy",
            description=(
                "Write a function `longest_common_prefix(strs: list[str]) -> str` that "
                "finds the longest common prefix string among a list of strings. "
                "If there is no common prefix, return an empty string."
            ),
            function_name="longest_common_prefix",
            test_code="""
from solution import longest_common_prefix

assert longest_common_prefix(["flower","flow","flight"]) == "fl"
assert longest_common_prefix(["dog","racecar","car"]) == ""
assert longest_common_prefix(["interspecies","interstellar","interstate"]) == "inters"
assert longest_common_prefix([""]) == ""
assert longest_common_prefix(["a"]) == "a"
assert longest_common_prefix(["ab","ab","ab"]) == "ab"
print("PASS")
""",
        ),
        CodingTask(
            id="matrix_rotation",
            title="Rotate Matrix 90 Degrees",
            difficulty="medium",
            description=(
                "Write a function `rotate_matrix(matrix: list[list[int]]) -> list[list[int]]` "
                "that rotates an NxN matrix 90 degrees clockwise. Return the new matrix."
            ),
            function_name="rotate_matrix",
            test_code="""
from solution import rotate_matrix

assert rotate_matrix([[1,2],[3,4]]) == [[3,1],[4,2]]
assert rotate_matrix([[1,2,3],[4,5,6],[7,8,9]]) == [[7,4,1],[8,5,2],[9,6,3]]
assert rotate_matrix([[1]]) == [[1]]
print("PASS")
""",
        ),
    ]
