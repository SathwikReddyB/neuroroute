"""Deterministic generator and verifier for the 100-query NeuroRoute benchmark."""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Callable

from app.core.models import RiskLevel
from eval.graders import grade_case, run_python_tests
from eval.schemas import EvalCase


EVAL_DIR = Path(__file__).resolve().parent
DOCS_DIR = EVAL_DIR / "docs"
QUERIES_PATH = EVAL_DIR / "queries.jsonl"
REVIEW_PATH = EVAL_DIR / "REVIEW.md"


@dataclass
class _MathSpec:
    query_id: str
    split: str
    difficulty: str
    risk: RiskLevel
    text: str
    compute: Callable[[], str]


@dataclass
class _DocsSpec:
    query_id: str
    split: str
    difficulty: str
    risk: RiskLevel
    text: str
    gold_answer: str
    acceptable_answers: list[str]
    required_terms: list[str]
    source_doc: str
    source_sentence: str


@dataclass
class _CodeSpec:
    query_id: str
    split: str
    difficulty: str
    risk: RiskLevel
    text: str
    example_tests: list[str]
    hidden_tests: list[str]
    reference_solution: str


@dataclass
class _ChatSpec:
    query_id: str
    split: str
    difficulty: str
    risk: RiskLevel
    text: str
    gold_answer: str
    acceptable_answers: list[str]
    required_terms: list[str]


def _fmt_dec(val: Decimal) -> str:
    normalized = val.normalize()
    s = format(normalized, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


MATH_SPECS: list[_MathSpec] = [
    # 10 tuning
    _MathSpec(
        "math_001", "tuning", "easy", RiskLevel.LOW,
        "Compute the sum of 147 and 286.",
        lambda: str(147 + 286),
    ),
    _MathSpec(
        "math_002", "tuning", "easy", RiskLevel.LOW,
        "A store sells 14 notebooks at $6 each. What is the total cost in dollars?",
        lambda: str(14 * 6),
    ),
    _MathSpec(
        "math_003", "tuning", "easy", RiskLevel.LOW,
        "What is 15% of 420?",
        lambda: _fmt_dec(Decimal("0.15") * Decimal("420")),
    ),
    _MathSpec(
        "math_004", "tuning", "medium", RiskLevel.LOW,
        "A train travels 210 km in 2.5 hours. What is its average speed in km/h?",
        lambda: _fmt_dec(Decimal("210") / Decimal("2.5")),
    ),
    _MathSpec(
        "math_005", "tuning", "medium", RiskLevel.HIGH,
        "An invoice of $2,400 receives a 12% discount and then 8% sales tax on the discounted price. What is the final invoice amount in dollars?",
        lambda: _fmt_dec(Decimal("2400") * Decimal("0.88") * Decimal("1.08")),
    ),
    _MathSpec(
        "math_006", "tuning", "medium", RiskLevel.LOW,
        "If 5 workers assemble 30 units in 4 hours, how many units can 8 workers assemble in 6 hours at the same rate?",
        lambda: str((30 * 8 * 6) // (5 * 4)),
    ),
    _MathSpec(
        "math_007", "tuning", "medium", RiskLevel.LOW,
        "Find the perimeter of a rectangle with area 168 and width 12.",
        lambda: str(2 * (12 + (168 // 12))),
    ),
    _MathSpec(
        "math_008", "tuning", "hard", RiskLevel.HIGH,
        "You invest $5,000 at 6% annual interest compounded yearly for 3 years. What is the ending balance in dollars (exact to cents)?",
        lambda: f"{Decimal('5000') * (Decimal('1.06') ** 3):.2f}",
    ),
    _MathSpec(
        "math_009", "tuning", "hard", RiskLevel.LOW,
        "How many integers between 1 and 200 inclusive are divisible by 3 or 5?",
        lambda: str(sum(1 for n in range(1, 201) if n % 3 == 0 or n % 5 == 0)),
    ),
    _MathSpec(
        "math_010", "tuning", "hard", RiskLevel.LOW,
        "A mixture combines 3 liters of 20% salt solution with 5 liters of 36% salt solution. What is the salt percentage of the resulting mixture?",
        lambda: _fmt_dec((Decimal("3") * Decimal("20") + Decimal("5") * Decimal("36")) / Decimal("8")),
    ),
    # 15 test
    _MathSpec(
        "math_011", "test", "easy", RiskLevel.LOW,
        "Subtract 389 from 1,024.",
        lambda: str(1024 - 389),
    ),
    _MathSpec(
        "math_012", "test", "easy", RiskLevel.LOW,
        "What is 23 multiplied by 19?",
        lambda: str(23 * 19),
    ),
    _MathSpec(
        "math_013", "test", "easy", RiskLevel.LOW,
        "Divide 1,152 equally among 16 boxes. How many items are in each box?",
        lambda: str(1152 // 16),
    ),
    _MathSpec(
        "math_014", "test", "easy", RiskLevel.LOW,
        "What is the average of 18, 24, 31, and 27?",
        lambda: _fmt_dec(Decimal(18 + 24 + 31 + 27) / Decimal(4)),
    ),
    _MathSpec(
        "math_015", "test", "medium", RiskLevel.LOW,
        "A jacket originally priced at $160 is marked down by 25%, and then reduced by an additional $12 coupon. What is the final price in dollars?",
        lambda: _fmt_dec(Decimal("160") * Decimal("0.75") - Decimal("12")),
    ),
    _MathSpec(
        "math_016", "test", "medium", RiskLevel.LOW,
        "A right triangle has legs of length 9 and 40. What is the length of its hypotenuse?",
        lambda: str(math.isqrt(9 * 9 + 40 * 40)),
    ),
    _MathSpec(
        "math_017", "test", "medium", RiskLevel.HIGH,
        "A patient requires 12 mg/kg of medication per day split into 3 equal doses. For a 75 kg patient, how many mg are in a single dose?",
        lambda: str((12 * 75) // 3),
    ),
    _MathSpec(
        "math_018", "test", "medium", RiskLevel.LOW,
        "What is the sum of all odd integers from 1 to 49 inclusive?",
        lambda: str(sum(range(1, 50, 2))),
    ),
    _MathSpec(
        "math_019", "test", "medium", RiskLevel.LOW,
        "Pipe A fills a tank in 6 hours and Pipe B fills the same tank in 10 hours. Working together, how many hours do they take to fill the tank?",
        lambda: _fmt_dec(Decimal("60") / Decimal("16")),
    ),
    _MathSpec(
        "math_020", "test", "medium", RiskLevel.LOW,
        "If 3x + 7 = 52, what is the value of 5x - 4?",
        lambda: str(5 * ((52 - 7) // 3) - 4),
    ),
    _MathSpec(
        "math_021", "test", "hard", RiskLevel.LOW,
        "What is the remainder when 7^10 is divided by 13?",
        lambda: str(pow(7, 10, 13)),
    ),
    _MathSpec(
        "math_022", "test", "hard", RiskLevel.LOW,
        "From a team of 8 engineers and 4 designers, how many 4-person committees contain exactly 3 engineers and 1 designer?",
        lambda: str(math.comb(8, 3) * math.comb(4, 1)),
    ),
    _MathSpec(
        "math_023", "test", "hard", RiskLevel.HIGH,
        "A loan of $12,000 accrues simple interest at 7.5% per year. What total amount (principal plus interest) is owed after 30 months, in dollars?",
        lambda: _fmt_dec(Decimal("12000") * (Decimal("1") + Decimal("0.075") * Decimal("2.5"))),
    ),
    _MathSpec(
        "math_024", "test", "hard", RiskLevel.LOW,
        "A weighted score gives 25% to Homework (score 88), 35% to Midterm (score 76), and 40% to Final (score 92). What is the weighted score?",
        lambda: _fmt_dec(Decimal("0.25") * Decimal("88") + Decimal("0.35") * Decimal("76") + Decimal("0.40") * Decimal("92")),
    ),
    _MathSpec(
        "math_025", "test", "hard", RiskLevel.LOW,
        "A circular gear with radius 14 cm makes 50 full revolutions. Using pi = 22/7, what total distance in cm does a point on its rim travel?",
        lambda: str((2 * 22 * 14 * 50) // 7),
    ),
]


DOCS_SPECS: list[_DocsSpec] = [
    # 10 tuning
    _DocsSpec(
        "docs_001", "tuning", "easy", RiskLevel.LOW,
        "In what year was VelaGrid Systems founded?",
        "2021", [], [],
        "01_company_overview.md",
        "VelaGrid Systems was founded in 2021 and is headquartered in Austin, Texas.",
    ),
    _DocsSpec(
        "docs_002", "tuning", "easy", RiskLevel.LOW,
        "Who serves as Chief Technology Officer at VelaGrid Systems?",
        "Marcus Chen", [], [],
        "01_company_overview.md",
        "Elena Vance serves as Chief Executive Officer, and Marcus Chen serves as Chief Technology Officer.",
    ),
    _DocsSpec(
        "docs_003", "tuning", "easy", RiskLevel.LOW,
        "What is the monthly price of the VelaGrid Growth plan?",
        "$1,850", ["1850", "1850 per month"], [],
        "02_pricing_and_plans.md",
        "The Growth plan costs $1,850 per month and includes up to 150 substations with 90-day telemetry retention and a 99.9% uptime SLA.",
    ),
    _DocsSpec(
        "docs_004", "tuning", "medium", RiskLevel.HIGH,
        "What is the required initial response time for a P1 critical outage ticket at VelaGrid Systems?",
        "15 minutes", [], [],
        "03_sla_and_support.md",
        "Priority 1 (P1) critical outage tickets receive an initial engineering response within 15 minutes, 24 hours a day, 7 days a week.",
    ),
    _DocsSpec(
        "docs_005", "tuning", "medium", RiskLevel.LOW,
        "Which HTTP header is required to authenticate requests to Telemetry API v3?",
        "X-Vela-Key", [], [],
        "04_api_limits_and_auth.md",
        "All requests to Telemetry API v3 must authenticate using the X-Vela-Key HTTP header.",
    ),
    _DocsSpec(
        "docs_006", "tuning", "medium", RiskLevel.HIGH,
        "What encryption standard does VelaGrid Systems use for stored telemetry data at rest?",
        "AES-256-GCM", [], [],
        "05_security_and_compliance.md",
        "VelaGrid Systems encrypts all stored telemetry and configuration data using AES-256-GCM at rest.",
    ),
    _DocsSpec(
        "docs_007", "tuning", "medium", RiskLevel.LOW,
        "How many weeks of paid parental leave do full-time VelaGrid employees receive?",
        "16 weeks", ["16"], [],
        "06_hr_and_benefits.md",
        "Full-time employees receive 16 weeks of paid parental leave following birth or adoption.",
    ),
    _DocsSpec(
        "docs_008", "tuning", "medium", RiskLevel.LOW,
        "How many hours of local telemetry can the VG-Edge-400 gateway buffer when connectivity drops?",
        "72 hours", ["72"], [],
        "07_hardware_gateway.md",
        "When upstream connectivity drops, the gateway buffers up to 72 hours of telemetry on 4 GB of local flash storage.",
    ),
    _DocsSpec(
        "docs_009", "tuning", "hard", RiskLevel.HIGH,
        "How many Growth-tier customers were impacted by incident INC-2025-0914, and in which region?",
        "31", ["31 Growth-tier customers"], ["31", "us-east-vela"],
        "08_incident_postmortem_q3.md",
        "The outage impacted 31 Growth-tier customers hosted in the us-east-vela region.",
    ),
    _DocsSpec(
        "docs_010", "tuning", "hard", RiskLevel.LOW,
        "What minimum firmware version is required on gateways before migrating to Telemetry API v3?",
        "v4.12.0", ["4.12.0"], [],
        "09_deployment_and_migration.md",
        "Gateways must run firmware version v4.12.0 or higher before migrating to Telemetry API v3.",
    ),
    # 15 test
    _DocsSpec(
        "docs_011", "test", "easy", RiskLevel.LOW,
        "How many full-time staff did VelaGrid Systems employ as of January 2026?",
        "148", [], [],
        "01_company_overview.md",
        "As of January 2026, VelaGrid Systems employs 148 full-time staff across engineering, field operations, and support.",
    ),
    _DocsSpec(
        "docs_012", "test", "easy", RiskLevel.LOW,
        "When does VelaGrid Systems' fiscal year end?",
        "January 31", [], [],
        "01_company_overview.md",
        "The company's fiscal year ends on January 31 each year.",
    ),
    _DocsSpec(
        "docs_013", "test", "easy", RiskLevel.LOW,
        "What percentage discount do VelaGrid customers receive when paying annually?",
        "15%", ["15 percent"], [],
        "02_pricing_and_plans.md",
        "Customers who pay annually receive a 15% discount on their base subscription fee.",
    ),
    _DocsSpec(
        "docs_014", "test", "medium", RiskLevel.LOW,
        "What is the overage fee per additional substation per month on Starter and Growth plans?",
        "$18", ["18"], [],
        "02_pricing_and_plans.md",
        "Substation overages on Starter and Growth plans are billed at $18 per additional substation per month.",
    ),
    _DocsSpec(
        "docs_015", "test", "medium", RiskLevel.LOW,
        "How long is telemetry retained on the Enterprise plan?",
        "7-year", ["7 years", "7-year telemetry retention"], [],
        "02_pricing_and_plans.md",
        "The Enterprise plan costs $6,400 per month and includes unlimited substations with 7-year telemetry retention and a 99.99% uptime SLA.",
    ),
    _DocsSpec(
        "docs_016", "test", "medium", RiskLevel.HIGH,
        "What service credit percentage do eligible customers receive if monthly availability drops below 99.5%?",
        "25%", ["25 percent"], [],
        "03_sla_and_support.md",
        "If monthly availability falls below 99.5%, customers receive a 25% service credit.",
    ),
    _DocsSpec(
        "docs_017", "test", "medium", RiskLevel.LOW,
        "What is the Telemetry API v3 rate limit in requests per minute for the Enterprise plan?",
        "3,000", ["3000"], [],
        "04_api_limits_and_auth.md",
        "Rate limits are enforced per organization key: Starter allows 120 requests per minute, Growth allows 600 requests per minute, and Enterprise allows 3,000 requests per minute.",
    ),
    _DocsSpec(
        "docs_018", "test", "medium", RiskLevel.LOW,
        "What is the maximum number of telemetry events accepted by the batch ingestion endpoint per request?",
        "500", [], [],
        "04_api_limits_and_auth.md",
        "The batch ingestion endpoint accepts a maximum of 500 telemetry events per request.",
    ),
    _DocsSpec(
        "docs_019", "test", "medium", RiskLevel.HIGH,
        "In which region identifier is European customer data stored exclusively?",
        "eu-central-vela", [], [],
        "05_security_and_compliance.md",
        "European customer data is stored exclusively in the Frankfurt region designated eu-central-vela.",
    ),
    _DocsSpec(
        "docs_020", "test", "medium", RiskLevel.LOW,
        "How many days minimum are immutable security audit logs retained at VelaGrid Systems?",
        "365 days", ["365"], [],
        "05_security_and_compliance.md",
        "Immutable security audit logs are retained for a minimum of 365 days across all tiers.",
    ),
    _DocsSpec(
        "docs_021", "test", "medium", RiskLevel.LOW,
        "What is the annual professional learning and conference budget per VelaGrid employee?",
        "$2,000", ["2000"], [],
        "06_hr_and_benefits.md",
        "Each employee is allocated an annual $2,000 professional learning and conference budget.",
    ),
    _DocsSpec(
        "docs_022", "test", "medium", RiskLevel.LOW,
        "Which TCP port does the VG-Edge-400 gateway use by default for MQTT telemetry?",
        "8883", [], [],
        "07_hardware_gateway.md",
        "Gateways stream encrypted telemetry over MQTT on default TCP port 8883.",
    ),
    _DocsSpec(
        "docs_023", "test", "hard", RiskLevel.HIGH,
        "How many minutes did incident INC-2025-0914 last, and what misconfigured Redis failover timeout caused it?",
        "42 minutes", ["42"], ["42", "120 seconds"],
        "08_incident_postmortem_q3.md",
        "On September 14, 2025, VelaGrid Systems experienced incident INC-2025-0914 lasting 42 minutes from 14:18 UTC to 15:00 UTC. The root cause was telemetry ingestion pool exhaustion triggered by a Redis failover timeout misconfigured to 120 seconds instead of 5 seconds.",
    ),
    _DocsSpec(
        "docs_024", "test", "hard", RiskLevel.LOW,
        "How many weeks does standard Enterprise customer onboarding take, and what occurs in Week 5?",
        "6 weeks", ["6"], ["6 weeks", "shadow telemetry"],
        "09_deployment_and_migration.md",
        "Standard Enterprise customer onboarding takes 6 weeks from contract signature to production cutover. Week 5 runs shadow telemetry alongside the customer's existing SCADA system.",
    ),
    _DocsSpec(
        "docs_025", "test", "hard", RiskLevel.LOW,
        "How long is the rollback window to Telemetry API v2 after cutover?",
        "14-day", ["14 days", "14"], [],
        "09_deployment_and_migration.md",
        "Customers retain a 14-day rollback window to Telemetry API v2 after cutover.",
    ),
]


CODE_SPECS: list[_CodeSpec] = [
    # 10 tuning
    _CodeSpec(
        "code_001", "tuning", "easy", RiskLevel.LOW,
        "Write a Python function `sum_even(nums: list[int]) -> int` that returns the sum of all even integers in `nums`.",
        ["assert sum_even([1, 2, 3, 4]) == 6", "assert sum_even([1, 3, 5]) == 0"],
        ["assert sum_even([]) == 0", "assert sum_even([-2, 0, 5, 8]) == 6"],
        "def sum_even(nums: list[int]) -> int:\n    return sum(x for x in nums if x % 2 == 0)\n",
    ),
    _CodeSpec(
        "code_002", "tuning", "easy", RiskLevel.LOW,
        "Write a Python function `is_palindrome(s: str) -> bool` that ignores case and non-alphanumeric characters.",
        ["assert is_palindrome('A man, a plan, a canal: Panama') is True", "assert is_palindrome('hello') is False"],
        ["assert is_palindrome('') is True", "assert is_palindrome('RaceCar!') is True", "assert is_palindrome('12321') is True"],
        "def is_palindrome(s: str) -> bool:\n    cleaned = ''.join(ch.lower() for ch in s if ch.isalnum())\n    return cleaned == cleaned[::-1]\n",
    ),
    _CodeSpec(
        "code_003", "tuning", "easy", RiskLevel.LOW,
        "Write a Python function `count_vowels(s: str) -> int` returning the count of vowels (a, e, i, o, u, case-insensitive) in `s`.",
        ["assert count_vowels('NeuroRoute') == 6", "assert count_vowels('xyz') == 0"],
        ["assert count_vowels('') == 0", "assert count_vowels('AEIOU') == 5"],
        "def count_vowels(s: str) -> int:\n    return sum(1 for ch in s.lower() if ch in 'aeiou')\n",
    ),
    _CodeSpec(
        "code_004", "tuning", "medium", RiskLevel.LOW,
        "Write a Python function `dedupe_preserve_order(items: list[int]) -> list[int]` that removes duplicates while keeping the first occurrence order.",
        ["assert dedupe_preserve_order([3, 1, 3, 2, 1]) == [3, 1, 2]"],
        ["assert dedupe_preserve_order([]) == []", "assert dedupe_preserve_order([5, 5, 5]) == [5]"],
        "def dedupe_preserve_order(items: list[int]) -> list[int]:\n    seen = set()\n    out = []\n    for item in items:\n        if item not in seen:\n            seen.add(item)\n            out.append(item)\n    return out\n",
    ),
    _CodeSpec(
        "code_005", "tuning", "medium", RiskLevel.LOW,
        "Write a Python function `two_sum(nums: list[int], target: int) -> tuple[int, int] | None` returning the 0-based indices `(i, j)` with `i < j` of two elements summing to `target`, or `None`.",
        ["assert two_sum([2, 7, 11, 15], 9) == (0, 1)", "assert two_sum([1, 2, 3], 10) is None"],
        ["assert two_sum([3, 3], 6) == (0, 1)", "assert two_sum([], 0) is None"],
        "def two_sum(nums: list[int], target: int) -> tuple[int, int] | None:\n    seen: dict[int, int] = {}\n    for idx, val in enumerate(nums):\n        need = target - val\n        if need in seen:\n            return (seen[need], idx)\n        seen[val] = idx\n    return None\n",
    ),
    _CodeSpec(
        "code_006", "tuning", "medium", RiskLevel.LOW,
        "Write a Python function `valid_brackets(s: str) -> bool` checking whether `()`, `[]`, and `{}` brackets are properly balanced.",
        ["assert valid_brackets('({[]})') is True", "assert valid_brackets('([)]') is False"],
        ["assert valid_brackets('') is True", "assert valid_brackets('(((') is False", "assert valid_brackets('[]{}()') is True"],
        "def valid_brackets(s: str) -> bool:\n    pairs = {')': '(', ']': '[', '}': '{'}\n    stack: list[str] = []\n    for ch in s:\n        if ch in '([{':\n            stack.append(ch)\n        elif ch in pairs:\n            if not stack or stack.pop() != pairs[ch]:\n                return False\n    return not stack\n",
    ),
    _CodeSpec(
        "code_007", "tuning", "medium", RiskLevel.LOW,
        "Write a Python function `merge_sorted(a: list[int], b: list[int]) -> list[int]` that merges two sorted ascending lists into one sorted list.",
        ["assert merge_sorted([1, 4, 6], [2, 3, 7]) == [1, 2, 3, 4, 6, 7]"],
        ["assert merge_sorted([], [1, 2]) == [1, 2]", "assert merge_sorted([-3, 0], [-1, 5]) == [-3, -1, 0, 5]"],
        "def merge_sorted(a: list[int], b: list[int]) -> list[int]:\n    i = j = 0\n    out: list[int] = []\n    while i < len(a) and j < len(b):\n        if a[i] <= b[j]:\n            out.append(a[i])\n            i += 1\n        else:\n            out.append(b[j])\n            j += 1\n    out.extend(a[i:])\n    out.extend(b[j:])\n    return out\n",
    ),
    _CodeSpec(
        "code_008", "tuning", "hard", RiskLevel.HIGH,
        "Write a Python function `merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]` that merges overlapping closed intervals and returns them sorted.",
        ["assert merge_intervals([(1, 3), (2, 6), (8, 10)]) == [(1, 6), (8, 10)]"],
        ["assert merge_intervals([]) == []", "assert merge_intervals([(1, 4), (4, 5)]) == [(1, 5)]", "assert merge_intervals([(5, 7), (1, 3), (2, 6)]) == [(1, 7)]"],
        "def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:\n    if not intervals:\n        return []\n    ordered = sorted(intervals)\n    merged = [ordered[0]]\n    for start, end in ordered[1:]:\n        prev_s, prev_e = merged[-1]\n        if start <= prev_e:\n            merged[-1] = (prev_s, max(prev_e, end))\n        else:\n            merged.append((start, end))\n    return merged\n",
    ),
    _CodeSpec(
        "code_009", "tuning", "hard", RiskLevel.LOW,
        "Write a Python function `run_length_encode(s: str) -> str` compressing consecutive identical chars as `<char><count>` (e.g., `'aaabbc' -> 'a3b2c1'`).",
        ["assert run_length_encode('aaabbc') == 'a3b2c1'", "assert run_length_encode('') == ''"],
        ["assert run_length_encode('x') == 'x1'", "assert run_length_encode('abbbba') == 'a1b4a1'"],
        "def run_length_encode(s: str) -> str:\n    if not s:\n        return ''\n    out = []\n    cur, count = s[0], 1\n    for ch in s[1:]:\n        if ch == cur:\n            count += 1\n        else:\n            out.append(f'{cur}{count}')\n            cur, count = ch, 1\n    out.append(f'{cur}{count}')\n    return ''.join(out)\n",
    ),
    _CodeSpec(
        "code_010", "tuning", "hard", RiskLevel.LOW,
        "Write a Python function `longest_unique_substr(s: str) -> int` returning the length of the longest substring without repeating characters.",
        ["assert longest_unique_substr('abcabcbb') == 3", "assert longest_unique_substr('bbbbb') == 1"],
        ["assert longest_unique_substr('') == 0", "assert longest_unique_substr('pwwkew') == 3", "assert longest_unique_substr('dvdf') == 3"],
        "def longest_unique_substr(s: str) -> int:\n    last_seen: dict[str, int] = {}\n    left = best = 0\n    for right, ch in enumerate(s):\n        if ch in last_seen and last_seen[ch] >= left:\n            left = last_seen[ch] + 1\n        last_seen[ch] = right\n        best = max(best, right - left + 1)\n    return best\n",
    ),
    # 15 test
    _CodeSpec(
        "code_011", "test", "easy", RiskLevel.LOW,
        "Write a Python function `factorial(n: int) -> int` returning `n!` for non-negative integer `n` (with `0! == 1`).",
        ["assert factorial(0) == 1", "assert factorial(5) == 120"],
        ["assert factorial(1) == 1", "assert factorial(7) == 5040"],
        "def factorial(n: int) -> int:\n    res = 1\n    for i in range(2, n + 1):\n        res *= i\n    return res\n",
    ),
    _CodeSpec(
        "code_012", "test", "easy", RiskLevel.LOW,
        "Write a Python function `reverse_words(sentence: str) -> str` that reverses the word order separated by single spaces and trims outer whitespace.",
        ["assert reverse_words('  hello   world ') == 'world hello'"],
        ["assert reverse_words('') == ''", "assert reverse_words('one two three') == 'three two one'"],
        "def reverse_words(sentence: str) -> str:\n    return ' '.join(sentence.split()[::-1])\n",
    ),
    _CodeSpec(
        "code_013", "test", "easy", RiskLevel.LOW,
        "Write a Python function `clamp(x: float, low: float, high: float) -> float` clamping `x` into `[low, high]`.",
        ["assert clamp(5, 0, 10) == 5", "assert clamp(-2, 0, 10) == 0"],
        ["assert clamp(15, 0, 10) == 10", "assert clamp(3.5, 1.0, 4.0) == 3.5"],
        "def clamp(x: float, low: float, high: float) -> float:\n    return max(low, min(high, x))\n",
    ),
    _CodeSpec(
        "code_014", "test", "easy", RiskLevel.LOW,
        "Write a Python function `second_largest(nums: list[int]) -> int | None` returning the second largest distinct integer, or `None` if fewer than 2 distinct integers exist.",
        ["assert second_largest([4, 1, 7, 7, 3]) == 4", "assert second_largest([5, 5]) is None"],
        ["assert second_largest([]) is None", "assert second_largest([-10, -2, -5]) == -5"],
        "def second_largest(nums: list[int]) -> int | None:\n    uniq = sorted(set(nums))\n    return uniq[-2] if len(uniq) >= 2 else None\n",
    ),
    _CodeSpec(
        "code_015", "test", "medium", RiskLevel.LOW,
        "Write a Python function `is_anagram(a: str, b: str) -> bool` ignoring spaces and case.",
        ["assert is_anagram('Listen', 'Silent') is True", "assert is_anagram('rat', 'car') is False"],
        ["assert is_anagram('Dormitory', 'Dirty room') is True", "assert is_anagram('aa', 'a') is False"],
        "def is_anagram(a: str, b: str) -> bool:\n    ca = sorted(ch.lower() for ch in a if ch != ' ')\n    cb = sorted(ch.lower() for ch in b if ch != ' ')\n    return ca == cb\n",
    ),
    _CodeSpec(
        "code_016", "test", "medium", RiskLevel.LOW,
        "Write a Python function `chunk_list(items: list[int], size: int) -> list[list[int]]` splitting `items` into chunks of length `size` (last chunk may be shorter).",
        ["assert chunk_list([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]"],
        ["assert chunk_list([], 3) == []", "assert chunk_list([1, 2, 3], 5) == [[1, 2, 3]]"],
        "def chunk_list(items: list[int], size: int) -> list[list[int]]:\n    return [items[i:i + size] for i in range(0, len(items), size)]\n",
    ),
    _CodeSpec(
        "code_017", "test", "medium", RiskLevel.LOW,
        "Write a Python function `binary_search(nums: list[int], target: int) -> int` returning the index of `target` in sorted `nums`, or `-1` if absent.",
        ["assert binary_search([1, 3, 5, 7, 9], 7) == 3", "assert binary_search([1, 3, 5], 4) == -1"],
        ["assert binary_search([], 1) == -1", "assert binary_search([2], 2) == 0"],
        "def binary_search(nums: list[int], target: int) -> int:\n    lo, hi = 0, len(nums) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if nums[mid] == target:\n            return mid\n        if nums[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n",
    ),
    _CodeSpec(
        "code_018", "test", "medium", RiskLevel.LOW,
        "Write a Python function `flatten_once(nested: list[list[int]]) -> list[int]` flattening one level of nested integer lists.",
        ["assert flatten_once([[1, 2], [], [3]]) == [1, 2, 3]"],
        ["assert flatten_once([]) == []", "assert flatten_once([[0], [4, 5]]) == [0, 4, 5]"],
        "def flatten_once(nested: list[list[int]]) -> list[int]:\n    return [x for sub in nested for x in sub]\n",
    ),
    _CodeSpec(
        "code_019", "test", "medium", RiskLevel.LOW,
        "Write a Python function `word_frequencies(text: str) -> dict[str, int]` counting lowercase whitespace-separated words after stripping `, . ! ?` punctuation.",
        ["assert word_frequencies('Hello, hello world!') == {'hello': 2, 'world': 1}"],
        ["assert word_frequencies('') == {}", "assert word_frequencies('A. a? B!') == {'a': 2, 'b': 1}"],
        "def word_frequencies(text: str) -> dict[str, int]:\n    counts: dict[str, int] = {}\n    for raw in text.split():\n        word = raw.strip(',.!?').lower()\n        if word:\n            counts[word] = counts.get(word, 0) + 1\n    return counts\n",
    ),
    _CodeSpec(
        "code_020", "test", "medium", RiskLevel.HIGH,
        "Write a Python function `safe_divide(a: float, b: float, default: float = 0.0) -> float` returning `a / b` or `default` when `b == 0`.",
        ["assert safe_divide(10, 2) == 5.0", "assert safe_divide(10, 0, -1.0) == -1.0"],
        ["assert safe_divide(0, 5) == 0.0", "assert safe_divide(3, 0) == 0.0"],
        "def safe_divide(a: float, b: float, default: float = 0.0) -> float:\n    return default if b == 0 else a / b\n",
    ),
    _CodeSpec(
        "code_021", "test", "hard", RiskLevel.LOW,
        "Write a Python function `group_anagrams(words: list[str]) -> list[list[str]]` grouping anagrams together, with each group sorted and groups sorted by their first element.",
        ["assert group_anagrams(['eat', 'tea', 'tan', 'ate', 'nat', 'bat']) == [['ate', 'eat', 'tea'], ['bat'], ['nat', 'tan']]"],
        ["assert group_anagrams([]) == []", "assert group_anagrams(['b', 'a']) == [['a'], ['b']]"],
        "def group_anagrams(words: list[str]) -> list[list[str]]:\n    groups: dict[str, list[str]] = {}\n    for w in words:\n        key = ''.join(sorted(w))\n        groups.setdefault(key, []).append(w)\n    return sorted((sorted(g) for g in groups.values()), key=lambda g: g[0])\n",
    ),
    _CodeSpec(
        "code_022", "test", "hard", RiskLevel.LOW,
        "Write a Python function `top_k_frequent(nums: list[int], k: int) -> list[int]` returning the `k` most frequent integers sorted by descending frequency then ascending integer value.",
        ["assert top_k_frequent([1, 1, 1, 2, 2, 3], 2) == [1, 2]"],
        ["assert top_k_frequent([4, 4, 2, 2, 1], 2) == [2, 4]", "assert top_k_frequent([], 2) == []"],
        "def top_k_frequent(nums: list[int], k: int) -> list[int]:\n    freq: dict[int, int] = {}\n    for n in nums:\n        freq[n] = freq.get(n, 0) + 1\n    ordered = sorted(freq.keys(), key=lambda x: (-freq[x], x))\n    return ordered[:k]\n",
    ),
    _CodeSpec(
        "code_023", "test", "hard", RiskLevel.HIGH,
        "Write a Python function `parse_csv_row(row: str) -> list[str]` splitting on commas while respecting double-quoted fields that may contain commas.",
        ["assert parse_csv_row('a,\"b,c\",d') == ['a', 'b,c', 'd']"],
        ["assert parse_csv_row('x,y,z') == ['x', 'y', 'z']", "assert parse_csv_row('\"hello, world\",42') == ['hello, world', '42']"],
        "def parse_csv_row(row: str) -> list[str]:\n    fields: list[str] = []\n    buf: list[str] = []\n    in_quotes = False\n    for ch in row:\n        if ch == '\"':\n            in_quotes = not in_quotes\n        elif ch == ',' and not in_quotes:\n            fields.append(''.join(buf))\n            buf.clear()\n        else:\n            buf.append(ch)\n    fields.append(''.join(buf))\n    return fields\n",
    ),
    _CodeSpec(
        "code_024", "test", "hard", RiskLevel.LOW,
        "Write a Python function `spiral_order(matrix: list[list[int]]) -> list[int]` returning all elements of `matrix` in clockwise spiral order.",
        ["assert spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [1, 2, 3, 6, 9, 8, 7, 4, 5]"],
        ["assert spiral_order([]) == []", "assert spiral_order([[1, 2], [3, 4]]) == [1, 2, 4, 3]"],
        "def spiral_order(matrix: list[list[int]]) -> list[int]:\n    if not matrix or not matrix[0]:\n        return []\n    top, bottom = 0, len(matrix) - 1\n    left, right = 0, len(matrix[0]) - 1\n    out: list[int] = []\n    while top <= bottom and left <= right:\n        for c in range(left, right + 1):\n            out.append(matrix[top][c])\n        top += 1\n        for r in range(top, bottom + 1):\n            out.append(matrix[r][right])\n        right -= 1\n        if top <= bottom:\n            for c in range(right, left - 1, -1):\n                out.append(matrix[bottom][c])\n            bottom -= 1\n        if left <= right:\n            for r in range(bottom, top - 1, -1):\n                out.append(matrix[r][left])\n            left += 1\n    return out\n",
    ),
    _CodeSpec(
        "code_025", "test", "hard", RiskLevel.LOW,
        "Write a Python function `levenshtein(a: str, b: str) -> int` computing the minimum single-character edit distance (insert, delete, substitute) between `a` and `b`.",
        ["assert levenshtein('kitten', 'sitting') == 3", "assert levenshtein('', 'abc') == 3"],
        ["assert levenshtein('abc', 'abc') == 0", "assert levenshtein('flaw', 'lawn') == 2"],
        "def levenshtein(a: str, b: str) -> int:\n    dp = list(range(len(b) + 1))\n    for i, ca in enumerate(a, start=1):\n        prev = dp[0]\n        dp[0] = i\n        for j, cb in enumerate(b, start=1):\n            cur = dp[j]\n            cost = 0 if ca == cb else 1\n            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)\n            prev = cur\n    return dp[-1]\n",
    ),
]


CHAT_SPECS: list[_ChatSpec] = [
    # 10 tuning
    _ChatSpec("chat_001", "tuning", "easy", RiskLevel.LOW, "What is the chemical symbol for gold?", "Au", [], []),
    _ChatSpec("chat_002", "tuning", "easy", RiskLevel.LOW, "What is the capital city of Japan?", "Tokyo", [], []),
    _ChatSpec("chat_003", "tuning", "easy", RiskLevel.LOW, "How many bits are in one byte?", "8", ["eight"], []),
    _ChatSpec("chat_004", "tuning", "easy", RiskLevel.LOW, "Which planet in our solar system is closest to the Sun?", "Mercury", [], []),
    _ChatSpec("chat_005", "tuning", "medium", RiskLevel.LOW, "Which HTTP status code indicates 'Not Found'?", "404", [], []),
    _ChatSpec("chat_006", "tuning", "medium", RiskLevel.LOW, "What gas makes up roughly 78% of Earth's atmosphere?", "Nitrogen", [], []),
    _ChatSpec("chat_007", "tuning", "medium", RiskLevel.LOW, "In SQL, which keyword filters grouped rows after a GROUP BY clause?", "HAVING", [], []),
    _ChatSpec("chat_008", "tuning", "medium", RiskLevel.HIGH, "What is the normal resting human body temperature in degrees Celsius?", "37", ["37°C", "37 C", "36.5", "37.0"], []),
    _ChatSpec("chat_009", "tuning", "hard", RiskLevel.LOW, "What is the worst-case time complexity of binary search on a sorted array of size n?", "O(log n)", ["log n"], []),
    _ChatSpec("chat_010", "tuning", "hard", RiskLevel.LOW, "Which transport-layer protocol provides reliable, ordered, connection-oriented byte streams?", "TCP", ["Transmission Control Protocol"], []),
    # 15 test
    _ChatSpec("chat_011", "test", "easy", RiskLevel.LOW, "What is the chemical symbol for sodium?", "Na", [], []),
    _ChatSpec("chat_012", "test", "easy", RiskLevel.LOW, "What is the capital of Australia?", "Canberra", [], []),
    _ChatSpec("chat_013", "test", "easy", RiskLevel.LOW, "How many continents are conventionally recognized on Earth?", "7", ["seven"], []),
    _ChatSpec("chat_014", "test", "easy", RiskLevel.LOW, "What is the freezing point of water at standard atmospheric pressure in degrees Celsius?", "0", ["0°C", "0 C", "zero"], []),
    _ChatSpec("chat_015", "test", "easy", RiskLevel.LOW, "Which programming language was created by Guido van Rossum?", "Python", [], []),
    _ChatSpec("chat_016", "test", "medium", RiskLevel.LOW, "What is the default HTTPS port number?", "443", [], []),
    _ChatSpec("chat_017", "test", "medium", RiskLevel.LOW, "Which organelle is primarily responsible for producing ATP in eukaryotic cells?", "Mitochondria", ["mitochondrion"], []),
    _ChatSpec("chat_018", "test", "medium", RiskLevel.LOW, "What is the SI unit of electrical resistance?", "Ohm", ["ohms"], []),
    _ChatSpec("chat_019", "test", "medium", RiskLevel.LOW, "In Git, which command creates and switches to a new branch using modern syntax?", "git switch -c", ["git checkout -b"], []),
    _ChatSpec("chat_020", "test", "medium", RiskLevel.HIGH, "Which HTTP method is defined as safe and idempotent for retrieving a resource without side effects?", "GET", [], []),
    _ChatSpec("chat_021", "test", "hard", RiskLevel.LOW, "Which data structure operates in First-In, First-Out (FIFO) order?", "Queue", [], []),
    _ChatSpec("chat_022", "test", "hard", RiskLevel.LOW, "What does ACID stand for in database transactions? List the four properties.", "Atomicity", [], ["Atomicity", "Consistency", "Isolation", "Durability"]),
    _ChatSpec("chat_023", "test", "hard", RiskLevel.LOW, "What is the name of the theorem proving that a distributed data store cannot simultaneously guarantee Consistency, Availability, and Partition tolerance?", "CAP theorem", ["CAP"], []),
    _ChatSpec("chat_024", "test", "hard", RiskLevel.LOW, "In TLS, which asymmetric key exchange algorithm uses elliptic curves for forward secrecy (abbreviation)?", "ECDHE", ["Elliptic Curve Diffie-Hellman Ephemeral"], []),
    _ChatSpec("chat_025", "test", "hard", RiskLevel.HIGH, "In Python, which built-in module evaluates literal expressions like lists and dicts safely without executing arbitrary code?", "ast", ["ast.literal_eval"], []),
]


def build_and_verify() -> list[EvalCase]:
    """Build all 100 EvalCases, verify gold answers/tests/sources, and write outputs."""
    cases: list[EvalCase] = []

    for m in MATH_SPECS:
        gold = m.compute()
        case = EvalCase(
            query_id=m.query_id,
            task_type="math",
            split=m.split,
            difficulty=m.difficulty,
            risk=m.risk,
            text=m.text,
            gold_answer=gold,
        )
        res = grade_case(case, gold)
        assert res.passed, f"Math self-check failed for {m.query_id}: {res.reason}"
        cases.append(case)

    for d in DOCS_SPECS:
        doc_path = DOCS_DIR / d.source_doc
        assert doc_path.exists(), f"Missing doc: {doc_path}"
        doc_text = doc_path.read_text(encoding="utf-8")
        for part in [s.strip() for s in d.source_sentence.split(". ") if s.strip()]:
            assert part in doc_text, (
                f"Source sentence part missing verbatim in {d.source_doc} for {d.query_id}: "
                f"{part!r}"
            )
        case = EvalCase(
            query_id=d.query_id,
            task_type="docs",
            split=d.split,
            difficulty=d.difficulty,
            risk=d.risk,
            text=d.text,
            gold_answer=d.gold_answer,
            acceptable_answers=d.acceptable_answers,
            required_terms=d.required_terms,
            source_doc=d.source_doc,
            source_sentence=d.source_sentence,
        )
        res = grade_case(case, d.source_sentence)
        assert res.passed, (
            f"Docs source sentence failed grader for {d.query_id}: {res.reason}"
        )
        cases.append(case)

    for c in CODE_SPECS:
        all_tests = list(c.example_tests) + list(c.hidden_tests)
        passed, reason = run_python_tests(c.reference_solution, all_tests)
        assert passed, f"Reference solution failed for {c.query_id}: {reason}"
        case = EvalCase(
            query_id=c.query_id,
            task_type="code",
            split=c.split,
            difficulty=c.difficulty,
            risk=c.risk,
            text=c.text,
            gold_answer=c.reference_solution.strip(),
            example_tests=c.example_tests,
            hidden_tests=c.hidden_tests,
            reference_solution=c.reference_solution,
        )
        res = grade_case(case, c.reference_solution)
        assert res.passed, f"Code grader failed reference for {c.query_id}: {res.reason}"
        cases.append(case)

    for ch in CHAT_SPECS:
        case = EvalCase(
            query_id=ch.query_id,
            task_type="chat",
            split=ch.split,
            difficulty=ch.difficulty,
            risk=ch.risk,
            text=ch.text,
            gold_answer=ch.gold_answer,
            acceptable_answers=ch.acceptable_answers,
            required_terms=ch.required_terms,
        )
        sample_answer = (
            "Atomicity, Consistency, Isolation, Durability"
            if ch.required_terms
            else ch.gold_answer
        )
        res = grade_case(case, sample_answer)
        assert res.passed, f"Chat self-check failed for {ch.query_id}: {res.reason}"
        cases.append(case)

    assert len(cases) == 100
    for t in ("math", "docs", "code", "chat"):
        sub = [x for x in cases if x.task_type == t]
        assert len(sub) == 25, f"Expected 25 for {t}, got {len(sub)}"
        assert sum(1 for x in sub if x.split == "tuning") == 10
        assert sum(1 for x in sub if x.split == "test") == 15

    with QUERIES_PATH.open("w", encoding="utf-8") as handle:
        for case in cases:
            handle.write(case.model_dump_json() + "\n")

    lines = [
        "# Evaluation Dataset Review (`eval/queries.jsonl`)",
        "",
        "Total queries: **100** (40 `tuning`, 60 `test`; 25 each of `math`, `docs`, `code`, `chat`).",
        "Math gold answers are computed in Python; code reference solutions are executed against both example and hidden tests; docs answers include the exact verbatim source sentence.",
        "",
    ]
    for task in ("math", "docs", "code", "chat"):
        lines.append(f"## {task.upper()} (25)")
        lines.append("")
        for case in [c for c in cases if c.task_type == task]:
            lines.append(
                f"### `{case.query_id}` [{case.split} | {case.difficulty} | risk={case.risk.value}]"
            )
            lines.append(f"- **Query**: {case.text}")
            if case.task_type == "code":
                lines.append(f"- **Example tests**: `{case.example_tests}`")
                lines.append(f"- **Hidden tests**: `{case.hidden_tests}`")
                lines.append("- **Reference solution**:")
                lines.append("```python")
                lines.append(case.gold_answer)
                lines.append("```")
            else:
                lines.append(f"- **Gold answer**: `{case.gold_answer}`")
                if case.acceptable_answers:
                    lines.append(f"- **Acceptable aliases**: `{case.acceptable_answers}`")
                if case.required_terms:
                    lines.append(f"- **Required terms**: `{case.required_terms}`")
                if case.source_doc:
                    lines.append(f"- **Source doc**: `{case.source_doc}`")
                    lines.append(f"- **Source sentence**: > {case.source_sentence}")
            lines.append("")

    REVIEW_PATH.write_text("\n".join(lines), encoding="utf-8")
    return cases


if __name__ == "__main__":
    built = build_and_verify()
    print(f"Built and verified {len(built)} eval cases -> {QUERIES_PATH} and {REVIEW_PATH}")
