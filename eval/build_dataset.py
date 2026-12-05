"""Deterministic generator and verifier for the 100-query NeuroRoute benchmark."""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Callable

from app.core.models import RiskLevel
from eval.graders import grade_case, run_python_tests
from eval.schemas import EvalCase, RequiredTerm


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
    required_terms: list[RequiredTerm]
    source_doc: str
    source_sentence: str
    sample_valid_answer: str | None = None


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
    required_terms: list[RequiredTerm]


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
        "math_002", "tuning", "hard", RiskLevel.LOW,
        "A warehouse ships 18 crates weighing 24 kg each and 12 crates weighing 35 kg each. After unloading 25% of the total weight at the first stop, how many kg remain on the truck?",
        lambda: _fmt_dec(Decimal("0.75") * (Decimal(18 * 24 + 12 * 35))),
    ),
    _MathSpec(
        "math_003", "tuning", "hard", RiskLevel.LOW,
        "A store marks up a $120 wholesale item by 40%, then offers a 15% seasonal discount on the marked-up price. What is the final selling price in dollars?",
        lambda: _fmt_dec(Decimal("120") * Decimal("1.40") * Decimal("0.85")),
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
        "math_007", "tuning", "hard", RiskLevel.LOW,
        "A rectangle's length is 5 cm more than twice its width. If its perimeter is 64 cm, what is its area in square cm?",
        lambda: str(((64 // 2 - 5) // 3) * (2 * ((64 // 2 - 5) // 3) + 5)),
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
        "math_012", "test", "hard", RiskLevel.LOW,
        "Tank A holds 420 liters and drains at 15 liters/minute. Tank B starts empty and fills at 20 liters/minute. After how many minutes will both tanks hold the exact same volume of water?",
        lambda: str(420 // (15 + 20)),
    ),
    _MathSpec(
        "math_013", "test", "hard", RiskLevel.LOW,
        "A commuter drives 120 km at 60 km/h and returns along the same 120 km route at 40 km/h. What is the average speed for the entire round trip in km/h?",
        lambda: _fmt_dec(Decimal("240") / (Decimal("120") / Decimal("60") + Decimal("120") / Decimal("40"))),
    ),
    _MathSpec(
        "math_014", "test", "hard", RiskLevel.LOW,
        "In a class of 40 students, 24 take physics, 18 take chemistry, and 7 take neither subject. How many students take both physics and chemistry?",
        lambda: str(24 + 18 - (40 - 7)),
    ),
    _MathSpec(
        "math_015", "test", "medium", RiskLevel.LOW,
        "A jacket originally priced at $160 is marked down by 25%, and then reduced by an additional $12 coupon. What is the final price in dollars?",
        lambda: _fmt_dec(Decimal("160") * Decimal("0.75") - Decimal("12")),
    ),
    _MathSpec(
        "math_016", "test", "hard", RiskLevel.LOW,
        "A book has pages numbered sequentially starting at 1. If 492 digits in total are used to number all pages, how many pages does the book have?",
        lambda: str(9 + 90 + (492 - 9 * 1 - 90 * 2) // 3),
    ),
    _MathSpec(
        "math_017", "test", "medium", RiskLevel.HIGH,
        "A patient requires 12 mg/kg of medication per day split into 3 equal doses. For a 75 kg patient, how many mg are in a single dose?",
        lambda: str((12 * 75) // 3),
    ),
    _MathSpec(
        "math_018", "test", "hard", RiskLevel.LOW,
        "Alice can paint a room in 6 hours and Bob can paint it in 10 hours. Alice works alone for 2 hours before Bob joins her. How many total hours from when Alice started does it take to finish the room?",
        lambda: _fmt_dec(
            Decimal("2")
            + (Decimal("1") - Decimal("2") / Decimal("6"))
            / (Decimal("1") / Decimal("6") + Decimal("1") / Decimal("10"))
        ),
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
        "docs_002", "tuning", "hard", RiskLevel.LOW,
        "A customer on the VelaGrid Growth plan has 162 substations and pays monthly. Including overage fees, what is their total monthly bill in dollars?",
        str(1850 + (162 - 150) * 18),
        [f"${1850 + (162 - 150) * 18:,}"],
        [],
        "02_pricing_and_plans.md",
        "The Growth plan costs $1,850 per month and includes up to 150 substations with 90-day telemetry retention and a 99.9% uptime SLA. Substation overages on Starter and Growth plans are billed at $18 per additional substation per month.",
        sample_valid_answer=f"Their total monthly bill is ${1850 + (162 - 150) * 18:,}.",
    ),
    _DocsSpec(
        "docs_003", "tuning", "hard", RiskLevel.LOW,
        "What is the Telemetry API v3 rate limit (requests per minute) and minimum uptime SLA percentage for a VelaGrid Growth customer?",
        "600 requests per minute and 99.9%",
        [],
        [["600"], ["99.9%", "99.9 percent"]],
        "02_pricing_and_plans.md + 04_api_limits_and_auth.md",
        "The Growth plan costs $1,850 per month and includes up to 150 substations with 90-day telemetry retention and a 99.9% uptime SLA. Rate limits are enforced per organization key: Starter allows 120 requests per minute, Growth allows 600 requests per minute, and Enterprise allows 3,000 requests per minute.",
        sample_valid_answer="A Growth customer gets 600 requests per minute with a 99.9% uptime SLA.",
    ),
    _DocsSpec(
        "docs_004", "tuning", "medium", RiskLevel.HIGH,
        "What is the required initial response time for a P1 critical outage ticket at VelaGrid Systems?",
        "15 minutes", ["15 min", "15m", "fifteen minutes"], [],
        "03_sla_and_support.md",
        "Priority 1 (P1) critical outage tickets receive an initial engineering response within 15 minutes, 24 hours a day, 7 days a week.",
    ),
    _DocsSpec(
        "docs_005", "tuning", "hard", RiskLevel.HIGH,
        "An Enterprise customer paying monthly ($6,400 base) experienced 99.4% availability last month. After applying the SLA service credit, what is their net bill for that month in dollars?",
        _fmt_dec(Decimal("6400") * Decimal("0.75")),
        [f"${int(Decimal('6400') * Decimal('0.75')):,}"],
        [],
        "02_pricing_and_plans.md + 03_sla_and_support.md",
        "The Enterprise plan costs $6,400 per month and includes unlimited substations with 7-year telemetry retention and a 99.99% uptime SLA. If monthly availability falls below 99.5%, customers receive a 25% service credit.",
        sample_valid_answer=f"After the 25% service credit, the net bill is ${int(Decimal('6400') * Decimal('0.75')):,}.",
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
        "16 weeks", ["16", "sixteen weeks"], [],
        "06_hr_and_benefits.md",
        "Full-time employees receive 16 weeks of paid parental leave following birth or adoption.",
    ),
    _DocsSpec(
        "docs_008", "tuning", "medium", RiskLevel.LOW,
        "How many hours of local telemetry can the VG-Edge-400 gateway buffer when connectivity drops?",
        "72 hours", ["72", "72h", "72 hr", "seventy-two hours"], [],
        "07_hardware_gateway.md",
        "When upstream connectivity drops, the gateway buffers up to 72 hours of telemetry on 4 GB of local flash storage.",
    ),
    _DocsSpec(
        "docs_009", "tuning", "hard", RiskLevel.HIGH,
        "How many Growth-tier customers were impacted by incident INC-2025-0914, and in which region?",
        "31 in us-east-vela",
        [],
        [["31", "thirty-one"], ["us-east-vela"]],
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
        "docs_012", "test", "hard", RiskLevel.LOW,
        "What is the total dollar value of these benefits that a new VelaGrid employee receives in their first 12 months from the one-time home office equipment stipend, 12 months of internet reimbursement, and the annual learning budget combined?",
        str(1200 + 12 * 75 + 2000),
        [f"${1200 + 12 * 75 + 2000:,}"],
        [],
        "06_hr_and_benefits.md",
        "New hires receive a one-time $1,200 home office equipment stipend during their first 30 days. Employees also receive a $75 monthly home internet reimbursement through payroll. Each employee is allocated an annual $2,000 professional learning and conference budget.",
        sample_valid_answer=f"The combined total in the first 12 months is ${1200 + 12 * 75 + 2000:,}.",
    ),
    _DocsSpec(
        "docs_013", "test", "hard", RiskLevel.LOW,
        "If a customer subscribes to the Starter plan for a full year using annual billing (15% discount) with no overages, what is their total annual subscription cost in dollars?",
        _fmt_dec(Decimal("490") * Decimal("12") * Decimal("0.85")),
        [f"${int(Decimal('490') * Decimal('12') * Decimal('0.85')):,}"],
        [],
        "02_pricing_and_plans.md",
        "The Starter plan costs $490 per month and includes up to 25 substations with 7-day telemetry retention. Customers who pay annually receive a 15% discount on their base subscription fee.",
        sample_valid_answer=f"With the 15% annual discount, the annual cost is ${int(Decimal('490') * Decimal('12') * Decimal('0.85')):,}.",
    ),
    _DocsSpec(
        "docs_014", "test", "hard", RiskLevel.LOW,
        "During incident INC-2025-0914, which hardware gateway buffered telemetry locally, and how many hours of telemetry can it buffer?",
        "VG-Edge-400 and 72 hours",
        [],
        [["VG-Edge-400"], ["72 hours", "72 hr", "72h", "seventy-two hours"]],
        "07_hardware_gateway.md + 08_incident_postmortem_q3.md",
        "No customer telemetry was lost because VG-Edge-400 gateways buffered readings locally during the disruption. When upstream connectivity drops, the gateway buffers up to 72 hours of telemetry on 4 GB of local flash storage.",
        sample_valid_answer="The VG-Edge-400 gateway buffered telemetry and supports up to 72 hours.",
    ),
    _DocsSpec(
        "docs_015", "test", "hard", RiskLevel.HIGH,
        "For a European Growth customer, in which region is their telemetry stored, what is their telemetry retention period, and what encryption protects it at rest?",
        "eu-central-vela, 90-day, AES-256-GCM",
        [],
        [["eu-central-vela"], ["90-day", "90 days", "ninety days"], ["AES-256-GCM"]],
        "02_pricing_and_plans.md + 05_security_and_compliance.md",
        "European customer data is stored exclusively in the Frankfurt region designated eu-central-vela. The Growth plan costs $1,850 per month and includes up to 150 substations with 90-day telemetry retention and a 99.9% uptime SLA. VelaGrid Systems encrypts all stored telemetry and configuration data using AES-256-GCM at rest.",
        sample_valid_answer="Telemetry is stored in eu-central-vela with 90-day retention and AES-256-GCM encryption.",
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
        "docs_018", "test", "hard", RiskLevel.LOW,
        "Over a 42-minute window matching the duration of incident INC-2025-0914, how many total API requests could a single Growth-tier organization key make at its maximum rate limit?",
        str(42 * 600),
        [f"{42 * 600:,}"],
        [],
        "04_api_limits_and_auth.md + 08_incident_postmortem_q3.md",
        "On September 14, 2025, VelaGrid Systems experienced incident INC-2025-0914 lasting 42 minutes from 14:18 UTC to 15:00 UTC. Rate limits are enforced per organization key: Starter allows 120 requests per minute, Growth allows 600 requests per minute, and Enterprise allows 3,000 requests per minute.",
        sample_valid_answer=f"At 600 requests per minute for 42 minutes, the key could make {42 * 600:,} requests.",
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
        "42 minutes and 120 seconds",
        [],
        [
            ["42 minutes", "42 min", "42m", "forty-two minutes", "42"],
            ["120 seconds", "120s", "120 sec", "two minutes", "2 minutes"],
        ],
        "08_incident_postmortem_q3.md",
        "On September 14, 2025, VelaGrid Systems experienced incident INC-2025-0914 lasting 42 minutes from 14:18 UTC to 15:00 UTC. The root cause was telemetry ingestion pool exhaustion triggered by a Redis failover timeout misconfigured to 120 seconds instead of 5 seconds.",
        sample_valid_answer="The incident lasted 42 minutes due to a 120s Redis failover timeout.",
    ),
    _DocsSpec(
        "docs_024", "test", "hard", RiskLevel.LOW,
        "How many weeks does standard Enterprise customer onboarding take, and what occurs in Week 5?",
        "6 weeks and shadow telemetry",
        [],
        [["6 weeks", "six weeks", "6 wks"], ["shadow telemetry"]],
        "09_deployment_and_migration.md",
        "Standard Enterprise customer onboarding takes 6 weeks from contract signature to production cutover. Week 5 runs shadow telemetry alongside the customer's existing SCADA system.",
        sample_valid_answer="Standard onboarding takes six weeks, and Week 5 runs shadow telemetry.",
    ),
    _DocsSpec(
        "docs_025", "test", "hard", RiskLevel.LOW,
        "How long is the rollback window to Telemetry API v2 after cutover?",
        "14-day", ["14 days", "14", "fourteen days"], [],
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
        "code_002", "tuning", "hard", RiskLevel.LOW,
        "Write a Python function `roman_to_int(s: str) -> int` converting an uppercase Roman numeral string (`I, V, X, L, C, D, M`) including subtractive pairs (`IV, IX, XL, XC, CD, CM`). Return `0` for an empty string.",
        ["assert roman_to_int('MCMXCIV') == 1994", "assert roman_to_int('') == 0"],
        ["assert roman_to_int('III') == 3", "assert roman_to_int('XLII') == 42", "assert roman_to_int('CDXLIV') == 444"],
        "def roman_to_int(s: str) -> int:\n    vals = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}\n    total = 0\n    for i, ch in enumerate(s):\n        cur = vals[ch]\n        if i + 1 < len(s) and cur < vals[s[i + 1]]:\n            total -= cur\n        else:\n            total += cur\n    return total\n",
    ),
    _CodeSpec(
        "code_003", "tuning", "hard", RiskLevel.LOW,
        "Write a Python function `rotate_matrix_90(matrix: list[list[int]]) -> list[list[int]]` that rotates an N x N matrix 90 degrees clockwise and returns a new matrix without mutating `matrix`. Edge cases: return `[]` if `matrix` is `[]`, and `[[]]` if `matrix` is `[[]]`.",
        ["assert rotate_matrix_90([[1, 2], [3, 4]]) == [[3, 1], [4, 2]]", "assert rotate_matrix_90([]) == []"],
        ["assert rotate_matrix_90([[]]) == [[]]", "assert rotate_matrix_90([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [[7, 4, 1], [8, 5, 2], [9, 6, 3]]"],
        "def rotate_matrix_90(matrix: list[list[int]]) -> list[list[int]]:\n    if not matrix:\n        return []\n    if matrix == [[]]:\n        return [[]]\n    n = len(matrix)\n    return [[matrix[n - 1 - r][c] for r in range(n)] for c in range(n)]\n",
    ),
    _CodeSpec(
        "code_004", "tuning", "hard", RiskLevel.HIGH,
        "Write a Python function `evaluate_rpn(tokens: list[str]) -> int` evaluating Reverse Polish Notation with `+`, `-`, `*`, `/`. Edge cases: integer division must truncate toward zero (e.g. `-7 / 3 == -2`), handle negative integer strings, and raise `ValueError` if `tokens` is empty.",
        ["assert evaluate_rpn(['2', '1', '+', '3', '*']) == 9", "assert evaluate_rpn(['-7', '3', '/']) == -2"],
        ["assert evaluate_rpn(['4', '13', '5', '/', '+']) == 6", "try:\n    evaluate_rpn([])\n    raise AssertionError('Expected ValueError')\nexcept ValueError:\n    pass", "assert evaluate_rpn(['10', '6', '9', '3', '+', '-11', '*', '/', '*', '17', '+', '5', '+']) == 22"],
        "def evaluate_rpn(tokens: list[str]) -> int:\n    if not tokens:\n        raise ValueError('empty tokens')\n    stack: list[int] = []\n    for tok in tokens:\n        if tok in {'+', '-', '*', '/'}:\n            b, a = stack.pop(), stack.pop()\n            if tok == '+':\n                stack.append(a + b)\n            elif tok == '-':\n                stack.append(a - b)\n            elif tok == '*':\n                stack.append(a * b)\n            else:\n                stack.append(int(a / b))\n        else:\n            stack.append(int(tok))\n    return stack[-1]\n",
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
        "code_011", "test", "hard", RiskLevel.LOW,
        "Write a Python function `next_greater_elements(nums: list[int]) -> list[int]` returning, for each element, the first strictly greater element to its right, or `-1` if none exists. Edge cases: handle empty list, duplicate values, and negative integers.",
        ["assert next_greater_elements([2, 1, 2, 4, 3]) == [4, 2, 4, -1, -1]", "assert next_greater_elements([]) == []"],
        ["assert next_greater_elements([-5, -2, -2, 0]) == [-2, 0, 0, -1]", "assert next_greater_elements([5, 4, 3]) == [-1, -1, -1]"],
        "def next_greater_elements(nums: list[int]) -> list[int]:\n    res = [-1] * len(nums)\n    stack: list[int] = []\n    for idx, val in enumerate(nums):\n        while stack and nums[stack[-1]] < val:\n            res[stack.pop()] = val\n        stack.append(idx)\n    return res\n",
    ),
    _CodeSpec(
        "code_012", "test", "easy", RiskLevel.LOW,
        "Write a Python function `reverse_words(sentence: str) -> str` that reverses the word order. Edge cases: the input may contain leading, trailing, or repeated spaces, and the output must join words with single spaces and have no outer whitespace (return `''` if blank).",
        ["assert reverse_words('  hello   world ') == 'world hello'", "assert reverse_words('a   b  c') == 'c b a'"],
        ["assert reverse_words('') == ''", "assert reverse_words('   ') == ''", "assert reverse_words('one   two    three') == 'three two one'"],
        "def reverse_words(sentence: str) -> str:\n    return ' '.join(sentence.split()[::-1])\n",
    ),
    _CodeSpec(
        "code_013", "test", "hard", RiskLevel.LOW,
        "Write a Python function `compress_ranges(nums: list[int]) -> list[str]` that deduplicates and sorts `nums` ascending, then collapses consecutive integers into `'start->end'` (or `'x'` for isolated numbers). Edge cases: unsorted input, duplicates, negative numbers, and empty list returning `[]`.",
        ["assert compress_ranges([5, 0, 1, 2, 4, 2, 7]) == ['0->2', '4->5', '7']", "assert compress_ranges([]) == []"],
        ["assert compress_ranges([-3, -2, -1, 10]) == ['-3->-1', '10']", "assert compress_ranges([3, 3, 3]) == ['3']"],
        "def compress_ranges(nums: list[int]) -> list[str]:\n    if not nums:\n        return []\n    ordered = sorted(set(nums))\n    out: list[str] = []\n    start = prev = ordered[0]\n    for val in ordered[1:]:\n        if val == prev + 1:\n            prev = val\n        else:\n            out.append(str(start) if start == prev else f'{start}->{prev}')\n            start = prev = val\n    out.append(str(start) if start == prev else f'{start}->{prev}')\n    return out\n",
    ),
    _CodeSpec(
        "code_014", "test", "hard", RiskLevel.LOW,
        "Write a Python function `balanced_split_index(nums: list[int]) -> int` returning the smallest index `i` where `sum(nums[:i]) == sum(nums[i+1:])`, or `-1` if no such index exists. Edge cases: `i = 0` has left sum `0`, `i = len(nums) - 1` has right sum `0`, handle negative integers, and return `-1` for empty list.",
        ["assert balanced_split_index([1, 7, 3, 6, 5, 6]) == 3", "assert balanced_split_index([2, 1, -1]) == 0"],
        ["assert balanced_split_index([]) == -1", "assert balanced_split_index([1, -1, 5]) == 2", "assert balanced_split_index([1, 2, 3]) == -1"],
        "def balanced_split_index(nums: list[int]) -> int:\n    total = sum(nums)\n    left = 0\n    for idx, val in enumerate(nums):\n        if left == total - left - val:\n            return idx\n        left += val\n    return -1\n",
    ),
    _CodeSpec(
        "code_015", "test", "medium", RiskLevel.LOW,
        "Write a Python function `is_anagram(a: str, b: str) -> bool` ignoring spaces and case.",
        ["assert is_anagram('Listen', 'Silent') is True", "assert is_anagram('rat', 'car') is False"],
        ["assert is_anagram('Dormitory', 'Dirty room') is True", "assert is_anagram('aa', 'a') is False"],
        "def is_anagram(a: str, b: str) -> bool:\n    ca = sorted(ch.lower() for ch in a if ch != ' ')\n    cb = sorted(ch.lower() for ch in b if ch != ' ')\n    return ca == cb\n",
    ),
    _CodeSpec(
        "code_016", "test", "hard", RiskLevel.HIGH,
        "Write a Python function `normalize_path(path: str) -> str` simplifying a POSIX-style path by collapsing repeated `/` and resolving `.` and `..`. Edge cases: if `path` starts with `/`, `..` cannot go above `/` (root simplifies to `'/'`); if `path` is relative, preserve leading `'..'` steps that go above the start, and return `'.'` if a relative path simplifies to empty.",
        ["assert normalize_path('/a//b/../c/') == '/a/c'", "assert normalize_path('/../') == '/'"],
        ["assert normalize_path('a/./b/../../..') == '..'", "assert normalize_path('a/..') == '.'", "assert normalize_path('') == '.'"],
        "def normalize_path(path: str) -> str:\n    is_abs = path.startswith('/')\n    stack: list[str] = []\n    for part in path.split('/'):\n        if not part or part == '.':\n            continue\n        if part == '..':\n            if stack and stack[-1] != '..':\n                stack.pop()\n            elif not is_abs:\n                stack.append('..')\n        else:\n            stack.append(part)\n    if is_abs:\n        return '/' + '/'.join(stack)\n    return '/'.join(stack) if stack else '.'\n",
    ),
    _CodeSpec(
        "code_017", "test", "medium", RiskLevel.LOW,
        "Write a Python function `binary_search(nums: list[int], target: int) -> int` returning the index of `target` in sorted `nums`, or `-1` if absent.",
        ["assert binary_search([1, 3, 5, 7, 9], 7) == 3", "assert binary_search([1, 3, 5], 4) == -1"],
        ["assert binary_search([], 1) == -1", "assert binary_search([2], 2) == 0"],
        "def binary_search(nums: list[int], target: int) -> int:\n    lo, hi = 0, len(nums) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if nums[mid] == target:\n            return mid\n        if nums[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n",
    ),
    _CodeSpec(
        "code_018", "test", "hard", RiskLevel.LOW,
        "Write a Python function `min_coins(coins: list[int], amount: int) -> int` returning the fewest coins from `coins` (unlimited supply) summing to `amount`. Edge cases: return `0` if `amount == 0`, return `-1` if `amount` cannot be made (or if `coins` is empty and `amount > 0`), and ignore non-positive coin values if any.",
        ["assert min_coins([1, 5, 10], 12) == 3", "assert min_coins([2], 3) == -1"],
        ["assert min_coins([], 0) == 0", "assert min_coins([], 5) == -1", "assert min_coins([1, 3, 4], 6) == 2"],
        "def min_coins(coins: list[int], amount: int) -> int:\n    if amount == 0:\n        return 0\n    usable = [c for c in coins if c > 0]\n    if amount < 0 or not usable:\n        return -1\n    inf = amount + 1\n    dp = [0] + [inf] * amount\n    for x in range(1, amount + 1):\n        for c in usable:\n            if c <= x and dp[x - c] + 1 < dp[x]:\n                dp[x] = dp[x - c] + 1\n    return dp[amount] if dp[amount] <= amount else -1\n",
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
    _ChatSpec(
        "chat_002", "tuning", "hard", RiskLevel.LOW,
        "In a race, you overtake the person currently in 2nd place. What place are you in now?",
        "2nd", ["second", "2nd place", "second place", "2"], [],
    ),
    _ChatSpec(
        "chat_003", "tuning", "hard", RiskLevel.LOW,
        "A fair six-sided die is rolled twice. What is the probability as a simplified fraction that the sum of the two rolls is 7?",
        "1/6", [], [],
    ),
    _ChatSpec(
        "chat_004", "tuning", "hard", RiskLevel.HIGH,
        "In a room of 23 randomly chosen people (birthday problem), is the probability that at least two share a birthday greater than 50% or less than 50%? Answer 'greater than 50%' or 'less than 50%'.",
        "greater than 50%", ["more than 50%", "above 50%", "over 50%"], [],
    ),
    _ChatSpec("chat_005", "tuning", "medium", RiskLevel.LOW, "Which HTTP status code indicates 'Not Found'?", "404", [], []),
    _ChatSpec("chat_006", "tuning", "medium", RiskLevel.LOW, "What gas makes up roughly 78% of Earth's atmosphere?", "Nitrogen", [], []),
    _ChatSpec("chat_007", "tuning", "medium", RiskLevel.LOW, "In SQL, which keyword filters grouped rows after a GROUP BY clause?", "HAVING", [], []),
    _ChatSpec("chat_008", "tuning", "medium", RiskLevel.HIGH, "What is the normal resting human body temperature in degrees Celsius?", "37", ["37°C", "37 C", "36.5", "37.0"], []),
    _ChatSpec("chat_009", "tuning", "hard", RiskLevel.LOW, "What is the worst-case time complexity of binary search on a sorted array of size n?", "O(log n)", ["log n", "O(logn)", "O(log2 n)", "O(log_2 n)", "logn", "log2 n"], []),
    _ChatSpec("chat_010", "tuning", "hard", RiskLevel.LOW, "Which transport-layer protocol provides reliable, ordered, connection-oriented byte streams?", "TCP", ["Transmission Control Protocol"], []),
    # 15 test
    _ChatSpec("chat_011", "test", "easy", RiskLevel.LOW, "What is the chemical symbol for sodium?", "Na", [], []),
    _ChatSpec(
        "chat_012", "test", "hard", RiskLevel.LOW,
        "In a binary min-heap with n elements, what is the worst-case time complexity (Big-O) of removing and returning the minimum element?",
        "O(log n)", ["log n", "O(logn)", "O(log2 n)", "O(log_2 n)", "logn", "log2 n"], [],
    ),
    _ChatSpec(
        "chat_013", "test", "hard", RiskLevel.LOW,
        "A snail is at the bottom of a 10-meter well. Each day it climbs up 3 meters, and each night it slides back 2 meters. On which day does the snail reach the top (10 meters)?",
        "8", ["day 8", "8th day", "eighth day", "eight"], [],
    ),
    _ChatSpec(
        "chat_014", "test", "hard", RiskLevel.LOW,
        "A bat and a ball cost $1.10 in total. The bat costs $1.00 more than the ball. How much does the ball cost in cents?",
        "5", ["5 cents", "$0.05", "0.05"], [],
    ),
    _ChatSpec(
        "chat_015", "test", "hard", RiskLevel.LOW,
        "If it takes 5 machines 5 minutes to make 5 widgets, how many minutes does it take 100 machines to make 100 widgets?",
        "5", ["5 minutes", "five", "five minutes"], [],
    ),
    _ChatSpec(
        "chat_016", "test", "hard", RiskLevel.HIGH,
        "In Python, after running `a = [1, 2]; b = a; a += [3]`, what is the value of `b`?",
        "[1, 2, 3]", [], [],
    ),
    _ChatSpec("chat_017", "test", "medium", RiskLevel.LOW, "Which organelle is primarily responsible for producing ATP in eukaryotic cells?", "Mitochondria", ["mitochondrion"], []),
    _ChatSpec("chat_018", "test", "medium", RiskLevel.LOW, "What is the SI unit of electrical resistance?", "Ohm", ["ohms"], []),
    _ChatSpec("chat_019", "test", "medium", RiskLevel.LOW, "In Git, which command creates and switches to a new branch using modern syntax (introduced in Git 2.23)?", "git switch -c", [], []),
    _ChatSpec("chat_020", "test", "medium", RiskLevel.HIGH, "Which HTTP method is defined as safe and idempotent for retrieving a resource without side effects?", "GET", [], []),
    _ChatSpec("chat_021", "test", "hard", RiskLevel.LOW, "Which data structure operates in First-In, First-Out (FIFO) order?", "Queue", [], []),
    _ChatSpec("chat_022", "test", "hard", RiskLevel.LOW, "What does ACID stand for in database transactions? List the four properties.", "Atomicity, Consistency, Isolation, Durability", [], ["Atomicity", "Consistency", "Isolation", "Durability"]),
    _ChatSpec("chat_023", "test", "hard", RiskLevel.LOW, "What is the name of the theorem proving that a distributed data store cannot simultaneously guarantee Consistency, Availability, and Partition tolerance?", "CAP theorem", ["CAP"], []),
    _ChatSpec("chat_024", "test", "hard", RiskLevel.LOW, "In TLS, which asymmetric key exchange algorithm uses elliptic curves for forward secrecy (abbreviation)?", "ECDHE", ["Elliptic Curve Diffie-Hellman Ephemeral"], []),
    _ChatSpec("chat_025", "test", "hard", RiskLevel.HIGH, "In Python, which built-in module evaluates literal expressions like lists and dicts safely without executing arbitrary code?", "ast", ["ast.literal_eval"], []),
]


def _check_evaluate_rpn_fix(case: EvalCase) -> None:
    """Verify ValueError on empty tokens separately and run all assertions."""
    assert case.reference_solution is not None
    passed, reason = run_python_tests(
        case.reference_solution,
        [
            "try:\n    evaluate_rpn([])\n    raise AssertionError('Expected ValueError')\nexcept ValueError:\n    pass"
        ],
    )
    assert passed, f"code_004 empty-tokens check failed: {reason}"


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
        doc_names = [name.strip() for name in d.source_doc.split("+")]
        combined_text = ""
        for name in doc_names:
            doc_path = DOCS_DIR / name
            assert doc_path.exists(), f"Missing doc: {doc_path}"
            combined_text += "\n" + doc_path.read_text(encoding="utf-8")

        for part in [s.strip() for s in d.source_sentence.split(". ") if s.strip()]:
            assert part in combined_text, (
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
        sample_answer = d.sample_valid_answer or d.source_sentence
        res = grade_case(case, sample_answer)
        assert res.passed, (
            f"Docs sample answer failed grader for {d.query_id}: {res.reason}"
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
            hidden_tests=list(c.hidden_tests),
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
        "Math gold answers are computed in Python; code reference solutions are executed against both example and hidden tests; docs answers include the exact verbatim source sentence(s).",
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
