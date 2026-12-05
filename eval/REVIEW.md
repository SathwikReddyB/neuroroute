# Evaluation Dataset Review (`eval/queries.jsonl`)

Total queries: **100** (40 `tuning`, 60 `test`; 25 each of `math`, `docs`, `code`, `chat`).
Math gold answers are computed in Python; code reference solutions are executed against both example and hidden tests; docs answers include the exact verbatim source sentence(s).

## MATH (25)

### `math_001` [tuning | easy | risk=low]
- **Query**: Compute the sum of 147 and 286.
- **Gold answer**: `433`

### `math_002` [tuning | hard | risk=low]
- **Query**: A warehouse ships 18 crates weighing 24 kg each and 12 crates weighing 35 kg each. After unloading 25% of the total weight at the first stop, how many kg remain on the truck?
- **Gold answer**: `639`

### `math_003` [tuning | hard | risk=low]
- **Query**: A store marks up a $120 wholesale item by 40%, then offers a 15% seasonal discount on the marked-up price. What is the final selling price in dollars?
- **Gold answer**: `142.8`

### `math_004` [tuning | medium | risk=low]
- **Query**: A train travels 210 km in 2.5 hours. What is its average speed in km/h?
- **Gold answer**: `84`

### `math_005` [tuning | medium | risk=high]
- **Query**: An invoice of $2,400 receives a 12% discount and then 8% sales tax on the discounted price. What is the final invoice amount in dollars?
- **Gold answer**: `2280.96`

### `math_006` [tuning | medium | risk=low]
- **Query**: If 5 workers assemble 30 units in 4 hours, how many units can 8 workers assemble in 6 hours at the same rate?
- **Gold answer**: `72`

### `math_007` [tuning | hard | risk=low]
- **Query**: A rectangle's length is 5 cm more than twice its width. If its perimeter is 64 cm, what is its area in square cm?
- **Gold answer**: `207`

### `math_008` [tuning | hard | risk=high]
- **Query**: You invest $5,000 at 6% annual interest compounded yearly for 3 years. What is the ending balance in dollars (exact to cents)?
- **Gold answer**: `5955.08`

### `math_009` [tuning | hard | risk=low]
- **Query**: How many integers between 1 and 200 inclusive are divisible by 3 or 5?
- **Gold answer**: `93`

### `math_010` [tuning | hard | risk=low]
- **Query**: A mixture combines 3 liters of 20% salt solution with 5 liters of 36% salt solution. What is the salt percentage of the resulting mixture?
- **Gold answer**: `30`

### `math_011` [test | easy | risk=low]
- **Query**: Subtract 389 from 1,024.
- **Gold answer**: `635`

### `math_012` [test | hard | risk=low]
- **Query**: Tank A holds 420 liters and drains at 15 liters/minute. Tank B starts empty and fills at 20 liters/minute. After how many minutes will both tanks hold the exact same volume of water?
- **Gold answer**: `12`

### `math_013` [test | hard | risk=low]
- **Query**: A commuter drives 120 km at 60 km/h and returns along the same 120 km route at 40 km/h. What is the average speed for the entire round trip in km/h?
- **Gold answer**: `48`

### `math_014` [test | hard | risk=low]
- **Query**: In a class of 40 students, 24 take physics, 18 take chemistry, and 7 take neither subject. How many students take both physics and chemistry?
- **Gold answer**: `9`

### `math_015` [test | medium | risk=low]
- **Query**: A jacket originally priced at $160 is marked down by 25%, and then reduced by an additional $12 coupon. What is the final price in dollars?
- **Gold answer**: `108`

### `math_016` [test | hard | risk=low]
- **Query**: A book has pages numbered sequentially starting at 1. If 492 digits in total are used to number all pages, how many pages does the book have?
- **Gold answer**: `200`

### `math_017` [test | medium | risk=high]
- **Query**: A patient requires 12 mg/kg of medication per day split into 3 equal doses. For a 75 kg patient, how many mg are in a single dose?
- **Gold answer**: `300`

### `math_018` [test | hard | risk=low]
- **Query**: Alice can paint a room in 6 hours and Bob can paint it in 10 hours. Alice works alone for 2 hours before Bob joins her. How many total hours from when Alice started does it take to finish the room?
- **Gold answer**: `4.5`

### `math_019` [test | medium | risk=low]
- **Query**: Pipe A fills a tank in 6 hours and Pipe B fills the same tank in 10 hours. Working together, how many hours do they take to fill the tank?
- **Gold answer**: `3.75`

### `math_020` [test | medium | risk=low]
- **Query**: If 3x + 7 = 52, what is the value of 5x - 4?
- **Gold answer**: `71`

### `math_021` [test | hard | risk=low]
- **Query**: What is the remainder when 7^10 is divided by 13?
- **Gold answer**: `4`

### `math_022` [test | hard | risk=low]
- **Query**: From a team of 8 engineers and 4 designers, how many 4-person committees contain exactly 3 engineers and 1 designer?
- **Gold answer**: `224`

### `math_023` [test | hard | risk=high]
- **Query**: A loan of $12,000 accrues simple interest at 7.5% per year. What total amount (principal plus interest) is owed after 30 months, in dollars?
- **Gold answer**: `14250`

### `math_024` [test | hard | risk=low]
- **Query**: A weighted score gives 25% to Homework (score 88), 35% to Midterm (score 76), and 40% to Final (score 92). What is the weighted score?
- **Gold answer**: `85.4`

### `math_025` [test | hard | risk=low]
- **Query**: A circular gear with radius 14 cm makes 50 full revolutions. Using pi = 22/7, what total distance in cm does a point on its rim travel?
- **Gold answer**: `4400`

## DOCS (25)

### `docs_001` [tuning | easy | risk=low]
- **Query**: In what year was VelaGrid Systems founded?
- **Gold answer**: `2021`
- **Source doc**: `01_company_overview.md`
- **Source sentence**: > VelaGrid Systems was founded in 2021 and is headquartered in Austin, Texas.

### `docs_002` [tuning | hard | risk=low]
- **Query**: A customer on the VelaGrid Growth plan has 162 substations and pays monthly. Including overage fees, what is their total monthly bill in dollars?
- **Gold answer**: `2066`
- **Acceptable aliases**: `['$2,066']`
- **Source doc**: `02_pricing_and_plans.md`
- **Source sentence**: > The Growth plan costs $1,850 per month and includes up to 150 substations with 90-day telemetry retention and a 99.9% uptime SLA. Substation overages on Starter and Growth plans are billed at $18 per additional substation per month.

### `docs_003` [tuning | hard | risk=low]
- **Query**: What is the Telemetry API v3 rate limit (requests per minute) and minimum uptime SLA percentage for a VelaGrid Growth customer?
- **Gold answer**: `600 requests per minute and 99.9%`
- **Required terms**: `[['600'], ['99.9%', '99.9 percent']]`
- **Source doc**: `02_pricing_and_plans.md + 04_api_limits_and_auth.md`
- **Source sentence**: > The Growth plan costs $1,850 per month and includes up to 150 substations with 90-day telemetry retention and a 99.9% uptime SLA. Rate limits are enforced per organization key: Starter allows 120 requests per minute, Growth allows 600 requests per minute, and Enterprise allows 3,000 requests per minute.

### `docs_004` [tuning | medium | risk=high]
- **Query**: What is the required initial response time for a P1 critical outage ticket at VelaGrid Systems?
- **Gold answer**: `15 minutes`
- **Acceptable aliases**: `['15 min', '15m', 'fifteen minutes']`
- **Source doc**: `03_sla_and_support.md`
- **Source sentence**: > Priority 1 (P1) critical outage tickets receive an initial engineering response within 15 minutes, 24 hours a day, 7 days a week.

### `docs_005` [tuning | hard | risk=high]
- **Query**: An Enterprise customer paying monthly ($6,400 base) experienced 99.4% availability last month. After applying the SLA service credit, what is their net bill for that month in dollars?
- **Gold answer**: `4800`
- **Acceptable aliases**: `['$4,800']`
- **Source doc**: `02_pricing_and_plans.md + 03_sla_and_support.md`
- **Source sentence**: > The Enterprise plan costs $6,400 per month and includes unlimited substations with 7-year telemetry retention and a 99.99% uptime SLA. If monthly availability falls below 99.5%, customers receive a 25% service credit.

### `docs_006` [tuning | medium | risk=high]
- **Query**: What encryption standard does VelaGrid Systems use for stored telemetry data at rest?
- **Gold answer**: `AES-256-GCM`
- **Source doc**: `05_security_and_compliance.md`
- **Source sentence**: > VelaGrid Systems encrypts all stored telemetry and configuration data using AES-256-GCM at rest.

### `docs_007` [tuning | medium | risk=low]
- **Query**: How many weeks of paid parental leave do full-time VelaGrid employees receive?
- **Gold answer**: `16 weeks`
- **Acceptable aliases**: `['16', 'sixteen weeks']`
- **Source doc**: `06_hr_and_benefits.md`
- **Source sentence**: > Full-time employees receive 16 weeks of paid parental leave following birth or adoption.

### `docs_008` [tuning | medium | risk=low]
- **Query**: How many hours of local telemetry can the VG-Edge-400 gateway buffer when connectivity drops?
- **Gold answer**: `72 hours`
- **Acceptable aliases**: `['72', '72h', '72 hr', 'seventy-two hours']`
- **Source doc**: `07_hardware_gateway.md`
- **Source sentence**: > When upstream connectivity drops, the gateway buffers up to 72 hours of telemetry on 4 GB of local flash storage.

### `docs_009` [tuning | hard | risk=high]
- **Query**: How many Growth-tier customers were impacted by incident INC-2025-0914, and in which region?
- **Gold answer**: `31 in us-east-vela`
- **Required terms**: `[['31', 'thirty-one'], ['us-east-vela']]`
- **Source doc**: `08_incident_postmortem_q3.md`
- **Source sentence**: > The outage impacted 31 Growth-tier customers hosted in the us-east-vela region.

### `docs_010` [tuning | hard | risk=low]
- **Query**: What minimum firmware version is required on gateways before migrating to Telemetry API v3?
- **Gold answer**: `v4.12.0`
- **Acceptable aliases**: `['4.12.0']`
- **Source doc**: `09_deployment_and_migration.md`
- **Source sentence**: > Gateways must run firmware version v4.12.0 or higher before migrating to Telemetry API v3.

### `docs_011` [test | easy | risk=low]
- **Query**: How many full-time staff did VelaGrid Systems employ as of January 2026?
- **Gold answer**: `148`
- **Source doc**: `01_company_overview.md`
- **Source sentence**: > As of January 2026, VelaGrid Systems employs 148 full-time staff across engineering, field operations, and support.

### `docs_012` [test | hard | risk=low]
- **Query**: What is the total dollar value of these benefits that a new VelaGrid employee receives in their first 12 months from the one-time home office equipment stipend, 12 months of internet reimbursement, and the annual learning budget combined?
- **Gold answer**: `4100`
- **Acceptable aliases**: `['$4,100']`
- **Source doc**: `06_hr_and_benefits.md`
- **Source sentence**: > New hires receive a one-time $1,200 home office equipment stipend during their first 30 days. Employees also receive a $75 monthly home internet reimbursement through payroll. Each employee is allocated an annual $2,000 professional learning and conference budget.

### `docs_013` [test | hard | risk=low]
- **Query**: If a customer subscribes to the Starter plan for a full year using annual billing (15% discount) with no overages, what is their total annual subscription cost in dollars?
- **Gold answer**: `4998`
- **Acceptable aliases**: `['$4,998']`
- **Source doc**: `02_pricing_and_plans.md`
- **Source sentence**: > The Starter plan costs $490 per month and includes up to 25 substations with 7-day telemetry retention. Customers who pay annually receive a 15% discount on their base subscription fee.

### `docs_014` [test | hard | risk=low]
- **Query**: During incident INC-2025-0914, which hardware gateway buffered telemetry locally, and how many hours of telemetry can it buffer?
- **Gold answer**: `VG-Edge-400 and 72 hours`
- **Required terms**: `[['VG-Edge-400'], ['72 hours', '72 hr', '72h', 'seventy-two hours']]`
- **Source doc**: `07_hardware_gateway.md + 08_incident_postmortem_q3.md`
- **Source sentence**: > No customer telemetry was lost because VG-Edge-400 gateways buffered readings locally during the disruption. When upstream connectivity drops, the gateway buffers up to 72 hours of telemetry on 4 GB of local flash storage.

### `docs_015` [test | hard | risk=high]
- **Query**: For a European Growth customer, in which region is their telemetry stored, what is their telemetry retention period, and what encryption protects it at rest?
- **Gold answer**: `eu-central-vela, 90-day, AES-256-GCM`
- **Required terms**: `[['eu-central-vela'], ['90-day', '90 days', 'ninety days'], ['AES-256-GCM']]`
- **Source doc**: `02_pricing_and_plans.md + 05_security_and_compliance.md`
- **Source sentence**: > European customer data is stored exclusively in the Frankfurt region designated eu-central-vela. The Growth plan costs $1,850 per month and includes up to 150 substations with 90-day telemetry retention and a 99.9% uptime SLA. VelaGrid Systems encrypts all stored telemetry and configuration data using AES-256-GCM at rest.

### `docs_016` [test | medium | risk=high]
- **Query**: What service credit percentage do eligible customers receive if monthly availability drops below 99.5%?
- **Gold answer**: `25%`
- **Acceptable aliases**: `['25 percent']`
- **Source doc**: `03_sla_and_support.md`
- **Source sentence**: > If monthly availability falls below 99.5%, customers receive a 25% service credit.

### `docs_017` [test | medium | risk=low]
- **Query**: What is the Telemetry API v3 rate limit in requests per minute for the Enterprise plan?
- **Gold answer**: `3,000`
- **Acceptable aliases**: `['3000']`
- **Source doc**: `04_api_limits_and_auth.md`
- **Source sentence**: > Rate limits are enforced per organization key: Starter allows 120 requests per minute, Growth allows 600 requests per minute, and Enterprise allows 3,000 requests per minute.

### `docs_018` [test | hard | risk=low]
- **Query**: Over a 42-minute window matching the duration of incident INC-2025-0914, how many total API requests could a single Growth-tier organization key make at its maximum rate limit?
- **Gold answer**: `25200`
- **Acceptable aliases**: `['25,200']`
- **Source doc**: `04_api_limits_and_auth.md + 08_incident_postmortem_q3.md`
- **Source sentence**: > On September 14, 2025, VelaGrid Systems experienced incident INC-2025-0914 lasting 42 minutes from 14:18 UTC to 15:00 UTC. Rate limits are enforced per organization key: Starter allows 120 requests per minute, Growth allows 600 requests per minute, and Enterprise allows 3,000 requests per minute.

### `docs_019` [test | medium | risk=high]
- **Query**: In which region identifier is European customer data stored exclusively?
- **Gold answer**: `eu-central-vela`
- **Source doc**: `05_security_and_compliance.md`
- **Source sentence**: > European customer data is stored exclusively in the Frankfurt region designated eu-central-vela.

### `docs_020` [test | medium | risk=low]
- **Query**: How many days minimum are immutable security audit logs retained at VelaGrid Systems?
- **Gold answer**: `365 days`
- **Acceptable aliases**: `['365']`
- **Source doc**: `05_security_and_compliance.md`
- **Source sentence**: > Immutable security audit logs are retained for a minimum of 365 days across all tiers.

### `docs_021` [test | medium | risk=low]
- **Query**: What is the annual professional learning and conference budget per VelaGrid employee?
- **Gold answer**: `$2,000`
- **Acceptable aliases**: `['2000']`
- **Source doc**: `06_hr_and_benefits.md`
- **Source sentence**: > Each employee is allocated an annual $2,000 professional learning and conference budget.

### `docs_022` [test | medium | risk=low]
- **Query**: Which TCP port does the VG-Edge-400 gateway use by default for MQTT telemetry?
- **Gold answer**: `8883`
- **Source doc**: `07_hardware_gateway.md`
- **Source sentence**: > Gateways stream encrypted telemetry over MQTT on default TCP port 8883.

### `docs_023` [test | hard | risk=high]
- **Query**: How many minutes did incident INC-2025-0914 last, and what misconfigured Redis failover timeout caused it?
- **Gold answer**: `42 minutes and 120 seconds`
- **Required terms**: `[['42 minutes', '42 min', '42m', 'forty-two minutes', '42'], ['120 seconds', '120s', '120 sec', 'two minutes', '2 minutes']]`
- **Source doc**: `08_incident_postmortem_q3.md`
- **Source sentence**: > On September 14, 2025, VelaGrid Systems experienced incident INC-2025-0914 lasting 42 minutes from 14:18 UTC to 15:00 UTC. The root cause was telemetry ingestion pool exhaustion triggered by a Redis failover timeout misconfigured to 120 seconds instead of 5 seconds.

### `docs_024` [test | hard | risk=low]
- **Query**: How many weeks does standard Enterprise customer onboarding take, and what occurs in Week 5?
- **Gold answer**: `6 weeks and shadow telemetry`
- **Required terms**: `[['6 weeks', 'six weeks', '6 wks'], ['shadow telemetry']]`
- **Source doc**: `09_deployment_and_migration.md`
- **Source sentence**: > Standard Enterprise customer onboarding takes 6 weeks from contract signature to production cutover. Week 5 runs shadow telemetry alongside the customer's existing SCADA system.

### `docs_025` [test | hard | risk=low]
- **Query**: How long is the rollback window to Telemetry API v2 after cutover?
- **Gold answer**: `14-day`
- **Acceptable aliases**: `['14 days', '14', 'fourteen days']`
- **Source doc**: `09_deployment_and_migration.md`
- **Source sentence**: > Customers retain a 14-day rollback window to Telemetry API v2 after cutover.

## CODE (25)

### `code_001` [tuning | easy | risk=low]
- **Query**: Write a Python function `sum_even(nums: list[int]) -> int` that returns the sum of all even integers in `nums`.
- **Example tests**: `['assert sum_even([1, 2, 3, 4]) == 6', 'assert sum_even([1, 3, 5]) == 0']`
- **Hidden tests**: `['assert sum_even([]) == 0', 'assert sum_even([-2, 0, 5, 8]) == 6']`
- **Reference solution**:
```python
def sum_even(nums: list[int]) -> int:
    return sum(x for x in nums if x % 2 == 0)
```

### `code_002` [tuning | hard | risk=low]
- **Query**: Write a Python function `roman_to_int(s: str) -> int` converting an uppercase Roman numeral string (`I, V, X, L, C, D, M`) including subtractive pairs (`IV, IX, XL, XC, CD, CM`). Return `0` for an empty string.
- **Example tests**: `["assert roman_to_int('MCMXCIV') == 1994", "assert roman_to_int('') == 0"]`
- **Hidden tests**: `["assert roman_to_int('III') == 3", "assert roman_to_int('XLII') == 42", "assert roman_to_int('CDXLIV') == 444"]`
- **Reference solution**:
```python
def roman_to_int(s: str) -> int:
    vals = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}
    total = 0
    for i, ch in enumerate(s):
        cur = vals[ch]
        if i + 1 < len(s) and cur < vals[s[i + 1]]:
            total -= cur
        else:
            total += cur
    return total
```

### `code_003` [tuning | hard | risk=low]
- **Query**: Write a Python function `rotate_matrix_90(matrix: list[list[int]]) -> list[list[int]]` that rotates an N x N matrix 90 degrees clockwise and returns a new matrix without mutating `matrix`. Edge cases: return `[]` if `matrix` is `[]`, and `[[]]` if `matrix` is `[[]]`.
- **Example tests**: `['assert rotate_matrix_90([[1, 2], [3, 4]]) == [[3, 1], [4, 2]]', 'assert rotate_matrix_90([]) == []']`
- **Hidden tests**: `['assert rotate_matrix_90([[]]) == [[]]', 'assert rotate_matrix_90([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [[7, 4, 1], [8, 5, 2], [9, 6, 3]]']`
- **Reference solution**:
```python
def rotate_matrix_90(matrix: list[list[int]]) -> list[list[int]]:
    if not matrix:
        return []
    if matrix == [[]]:
        return [[]]
    n = len(matrix)
    return [[matrix[n - 1 - r][c] for r in range(n)] for c in range(n)]
```

### `code_004` [tuning | hard | risk=high]
- **Query**: Write a Python function `evaluate_rpn(tokens: list[str]) -> int` evaluating Reverse Polish Notation with `+`, `-`, `*`, `/`. Edge cases: integer division must truncate toward zero (e.g. `-7 / 3 == -2`), handle negative integer strings, and raise `ValueError` if `tokens` is empty.
- **Example tests**: `["assert evaluate_rpn(['2', '1', '+', '3', '*']) == 9", "assert evaluate_rpn(['-7', '3', '/']) == -2"]`
- **Hidden tests**: `["assert evaluate_rpn(['4', '13', '5', '/', '+']) == 6", "try:\n    evaluate_rpn([])\n    raise AssertionError('Expected ValueError')\nexcept ValueError:\n    pass", "assert evaluate_rpn(['10', '6', '9', '3', '+', '-11', '*', '/', '*', '17', '+', '5', '+']) == 22"]`
- **Reference solution**:
```python
def evaluate_rpn(tokens: list[str]) -> int:
    if not tokens:
        raise ValueError('empty tokens')
    stack: list[int] = []
    for tok in tokens:
        if tok in {'+', '-', '*', '/'}:
            b, a = stack.pop(), stack.pop()
            if tok == '+':
                stack.append(a + b)
            elif tok == '-':
                stack.append(a - b)
            elif tok == '*':
                stack.append(a * b)
            else:
                stack.append(int(a / b))
        else:
            stack.append(int(tok))
    return stack[-1]
```

### `code_005` [tuning | medium | risk=low]
- **Query**: Write a Python function `two_sum(nums: list[int], target: int) -> tuple[int, int] | None` returning the 0-based indices `(i, j)` with `i < j` of two elements summing to `target`, or `None`.
- **Example tests**: `['assert two_sum([2, 7, 11, 15], 9) == (0, 1)', 'assert two_sum([1, 2, 3], 10) is None']`
- **Hidden tests**: `['assert two_sum([3, 3], 6) == (0, 1)', 'assert two_sum([], 0) is None']`
- **Reference solution**:
```python
def two_sum(nums: list[int], target: int) -> tuple[int, int] | None:
    seen: dict[int, int] = {}
    for idx, val in enumerate(nums):
        need = target - val
        if need in seen:
            return (seen[need], idx)
        seen[val] = idx
    return None
```

### `code_006` [tuning | medium | risk=low]
- **Query**: Write a Python function `valid_brackets(s: str) -> bool` checking whether `()`, `[]`, and `{}` brackets are properly balanced.
- **Example tests**: `["assert valid_brackets('({[]})') is True", "assert valid_brackets('([)]') is False"]`
- **Hidden tests**: `["assert valid_brackets('') is True", "assert valid_brackets('(((') is False", "assert valid_brackets('[]{}()') is True"]`
- **Reference solution**:
```python
def valid_brackets(s: str) -> bool:
    pairs = {')': '(', ']': '[', '}': '{'}
    stack: list[str] = []
    for ch in s:
        if ch in '([{':
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack
```

### `code_007` [tuning | medium | risk=low]
- **Query**: Write a Python function `merge_sorted(a: list[int], b: list[int]) -> list[int]` that merges two sorted ascending lists into one sorted list.
- **Example tests**: `['assert merge_sorted([1, 4, 6], [2, 3, 7]) == [1, 2, 3, 4, 6, 7]']`
- **Hidden tests**: `['assert merge_sorted([], [1, 2]) == [1, 2]', 'assert merge_sorted([-3, 0], [-1, 5]) == [-3, -1, 0, 5]']`
- **Reference solution**:
```python
def merge_sorted(a: list[int], b: list[int]) -> list[int]:
    i = j = 0
    out: list[int] = []
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            out.append(a[i])
            i += 1
        else:
            out.append(b[j])
            j += 1
    out.extend(a[i:])
    out.extend(b[j:])
    return out
```

### `code_008` [tuning | hard | risk=high]
- **Query**: Write a Python function `merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]` that merges overlapping closed intervals and returns them sorted.
- **Example tests**: `['assert merge_intervals([(1, 3), (2, 6), (8, 10)]) == [(1, 6), (8, 10)]']`
- **Hidden tests**: `['assert merge_intervals([]) == []', 'assert merge_intervals([(1, 4), (4, 5)]) == [(1, 5)]', 'assert merge_intervals([(5, 7), (1, 3), (2, 6)]) == [(1, 7)]']`
- **Reference solution**:
```python
def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged = [ordered[0]]
    for start, end in ordered[1:]:
        prev_s, prev_e = merged[-1]
        if start <= prev_e:
            merged[-1] = (prev_s, max(prev_e, end))
        else:
            merged.append((start, end))
    return merged
```

### `code_009` [tuning | hard | risk=low]
- **Query**: Write a Python function `run_length_encode(s: str) -> str` compressing consecutive identical chars as `<char><count>` (e.g., `'aaabbc' -> 'a3b2c1'`).
- **Example tests**: `["assert run_length_encode('aaabbc') == 'a3b2c1'", "assert run_length_encode('') == ''"]`
- **Hidden tests**: `["assert run_length_encode('x') == 'x1'", "assert run_length_encode('abbbba') == 'a1b4a1'"]`
- **Reference solution**:
```python
def run_length_encode(s: str) -> str:
    if not s:
        return ''
    out = []
    cur, count = s[0], 1
    for ch in s[1:]:
        if ch == cur:
            count += 1
        else:
            out.append(f'{cur}{count}')
            cur, count = ch, 1
    out.append(f'{cur}{count}')
    return ''.join(out)
```

### `code_010` [tuning | hard | risk=low]
- **Query**: Write a Python function `longest_unique_substr(s: str) -> int` returning the length of the longest substring without repeating characters.
- **Example tests**: `["assert longest_unique_substr('abcabcbb') == 3", "assert longest_unique_substr('bbbbb') == 1"]`
- **Hidden tests**: `["assert longest_unique_substr('') == 0", "assert longest_unique_substr('pwwkew') == 3", "assert longest_unique_substr('dvdf') == 3"]`
- **Reference solution**:
```python
def longest_unique_substr(s: str) -> int:
    last_seen: dict[str, int] = {}
    left = best = 0
    for right, ch in enumerate(s):
        if ch in last_seen and last_seen[ch] >= left:
            left = last_seen[ch] + 1
        last_seen[ch] = right
        best = max(best, right - left + 1)
    return best
```

### `code_011` [test | hard | risk=low]
- **Query**: Write a Python function `next_greater_elements(nums: list[int]) -> list[int]` returning, for each element, the first strictly greater element to its right, or `-1` if none exists. Edge cases: handle empty list, duplicate values, and negative integers.
- **Example tests**: `['assert next_greater_elements([2, 1, 2, 4, 3]) == [4, 2, 4, -1, -1]', 'assert next_greater_elements([]) == []']`
- **Hidden tests**: `['assert next_greater_elements([-5, -2, -2, 0]) == [-2, 0, 0, -1]', 'assert next_greater_elements([5, 4, 3]) == [-1, -1, -1]']`
- **Reference solution**:
```python
def next_greater_elements(nums: list[int]) -> list[int]:
    res = [-1] * len(nums)
    stack: list[int] = []
    for idx, val in enumerate(nums):
        while stack and nums[stack[-1]] < val:
            res[stack.pop()] = val
        stack.append(idx)
    return res
```

### `code_012` [test | easy | risk=low]
- **Query**: Write a Python function `reverse_words(sentence: str) -> str` that reverses the word order. Edge cases: the input may contain leading, trailing, or repeated spaces, and the output must join words with single spaces and have no outer whitespace (return `''` if blank).
- **Example tests**: `["assert reverse_words('  hello   world ') == 'world hello'", "assert reverse_words('a   b  c') == 'c b a'"]`
- **Hidden tests**: `["assert reverse_words('') == ''", "assert reverse_words('   ') == ''", "assert reverse_words('one   two    three') == 'three two one'"]`
- **Reference solution**:
```python
def reverse_words(sentence: str) -> str:
    return ' '.join(sentence.split()[::-1])
```

### `code_013` [test | hard | risk=low]
- **Query**: Write a Python function `compress_ranges(nums: list[int]) -> list[str]` that deduplicates and sorts `nums` ascending, then collapses consecutive integers into `'start->end'` (or `'x'` for isolated numbers). Edge cases: unsorted input, duplicates, negative numbers, and empty list returning `[]`.
- **Example tests**: `["assert compress_ranges([5, 0, 1, 2, 4, 2, 7]) == ['0->2', '4->5', '7']", 'assert compress_ranges([]) == []']`
- **Hidden tests**: `["assert compress_ranges([-3, -2, -1, 10]) == ['-3->-1', '10']", "assert compress_ranges([3, 3, 3]) == ['3']"]`
- **Reference solution**:
```python
def compress_ranges(nums: list[int]) -> list[str]:
    if not nums:
        return []
    ordered = sorted(set(nums))
    out: list[str] = []
    start = prev = ordered[0]
    for val in ordered[1:]:
        if val == prev + 1:
            prev = val
        else:
            out.append(str(start) if start == prev else f'{start}->{prev}')
            start = prev = val
    out.append(str(start) if start == prev else f'{start}->{prev}')
    return out
```

### `code_014` [test | hard | risk=low]
- **Query**: Write a Python function `balanced_split_index(nums: list[int]) -> int` returning the smallest index `i` where `sum(nums[:i]) == sum(nums[i+1:])`, or `-1` if no such index exists. Edge cases: `i = 0` has left sum `0`, `i = len(nums) - 1` has right sum `0`, handle negative integers, and return `-1` for empty list.
- **Example tests**: `['assert balanced_split_index([1, 7, 3, 6, 5, 6]) == 3', 'assert balanced_split_index([2, 1, -1]) == 0']`
- **Hidden tests**: `['assert balanced_split_index([]) == -1', 'assert balanced_split_index([1, -1, 5]) == 2', 'assert balanced_split_index([1, 2, 3]) == -1']`
- **Reference solution**:
```python
def balanced_split_index(nums: list[int]) -> int:
    total = sum(nums)
    left = 0
    for idx, val in enumerate(nums):
        if left == total - left - val:
            return idx
        left += val
    return -1
```

### `code_015` [test | medium | risk=low]
- **Query**: Write a Python function `is_anagram(a: str, b: str) -> bool` ignoring spaces and case.
- **Example tests**: `["assert is_anagram('Listen', 'Silent') is True", "assert is_anagram('rat', 'car') is False"]`
- **Hidden tests**: `["assert is_anagram('Dormitory', 'Dirty room') is True", "assert is_anagram('aa', 'a') is False"]`
- **Reference solution**:
```python
def is_anagram(a: str, b: str) -> bool:
    ca = sorted(ch.lower() for ch in a if ch != ' ')
    cb = sorted(ch.lower() for ch in b if ch != ' ')
    return ca == cb
```

### `code_016` [test | hard | risk=high]
- **Query**: Write a Python function `normalize_path(path: str) -> str` simplifying a POSIX-style path by collapsing repeated `/` and resolving `.` and `..`. Edge cases: if `path` starts with `/`, `..` cannot go above `/` (root simplifies to `'/'`); if `path` is relative, preserve leading `'..'` steps that go above the start, and return `'.'` if a relative path simplifies to empty.
- **Example tests**: `["assert normalize_path('/a//b/../c/') == '/a/c'", "assert normalize_path('/../') == '/'"]`
- **Hidden tests**: `["assert normalize_path('a/./b/../../..') == '..'", "assert normalize_path('a/..') == '.'", "assert normalize_path('') == '.'"]`
- **Reference solution**:
```python
def normalize_path(path: str) -> str:
    is_abs = path.startswith('/')
    stack: list[str] = []
    for part in path.split('/'):
        if not part or part == '.':
            continue
        if part == '..':
            if stack and stack[-1] != '..':
                stack.pop()
            elif not is_abs:
                stack.append('..')
        else:
            stack.append(part)
    if is_abs:
        return '/' + '/'.join(stack)
    return '/'.join(stack) if stack else '.'
```

### `code_017` [test | medium | risk=low]
- **Query**: Write a Python function `binary_search(nums: list[int], target: int) -> int` returning the index of `target` in sorted `nums`, or `-1` if absent.
- **Example tests**: `['assert binary_search([1, 3, 5, 7, 9], 7) == 3', 'assert binary_search([1, 3, 5], 4) == -1']`
- **Hidden tests**: `['assert binary_search([], 1) == -1', 'assert binary_search([2], 2) == 0']`
- **Reference solution**:
```python
def binary_search(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
```

### `code_018` [test | hard | risk=low]
- **Query**: Write a Python function `min_coins(coins: list[int], amount: int) -> int` returning the fewest coins from `coins` (unlimited supply) summing to `amount`. Edge cases: return `0` if `amount == 0`, return `-1` if `amount` cannot be made (or if `coins` is empty and `amount > 0`), and ignore non-positive coin values if any.
- **Example tests**: `['assert min_coins([1, 5, 10], 12) == 3', 'assert min_coins([2], 3) == -1']`
- **Hidden tests**: `['assert min_coins([], 0) == 0', 'assert min_coins([], 5) == -1', 'assert min_coins([1, 3, 4], 6) == 2']`
- **Reference solution**:
```python
def min_coins(coins: list[int], amount: int) -> int:
    if amount == 0:
        return 0
    usable = [c for c in coins if c > 0]
    if amount < 0 or not usable:
        return -1
    inf = amount + 1
    dp = [0] + [inf] * amount
    for x in range(1, amount + 1):
        for c in usable:
            if c <= x and dp[x - c] + 1 < dp[x]:
                dp[x] = dp[x - c] + 1
    return dp[amount] if dp[amount] <= amount else -1
```

### `code_019` [test | medium | risk=low]
- **Query**: Write a Python function `word_frequencies(text: str) -> dict[str, int]` counting lowercase whitespace-separated words after stripping `, . ! ?` punctuation.
- **Example tests**: `["assert word_frequencies('Hello, hello world!') == {'hello': 2, 'world': 1}"]`
- **Hidden tests**: `["assert word_frequencies('') == {}", "assert word_frequencies('A. a? B!') == {'a': 2, 'b': 1}"]`
- **Reference solution**:
```python
def word_frequencies(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for raw in text.split():
        word = raw.strip(',.!?').lower()
        if word:
            counts[word] = counts.get(word, 0) + 1
    return counts
```

### `code_020` [test | medium | risk=high]
- **Query**: Write a Python function `safe_divide(a: float, b: float, default: float = 0.0) -> float` returning `a / b` or `default` when `b == 0`.
- **Example tests**: `['assert safe_divide(10, 2) == 5.0', 'assert safe_divide(10, 0, -1.0) == -1.0']`
- **Hidden tests**: `['assert safe_divide(0, 5) == 0.0', 'assert safe_divide(3, 0) == 0.0']`
- **Reference solution**:
```python
def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    return default if b == 0 else a / b
```

### `code_021` [test | hard | risk=low]
- **Query**: Write a Python function `group_anagrams(words: list[str]) -> list[list[str]]` grouping anagrams together, with each group sorted and groups sorted by their first element.
- **Example tests**: `["assert group_anagrams(['eat', 'tea', 'tan', 'ate', 'nat', 'bat']) == [['ate', 'eat', 'tea'], ['bat'], ['nat', 'tan']]"]`
- **Hidden tests**: `['assert group_anagrams([]) == []', "assert group_anagrams(['b', 'a']) == [['a'], ['b']]"]`
- **Reference solution**:
```python
def group_anagrams(words: list[str]) -> list[list[str]]:
    groups: dict[str, list[str]] = {}
    for w in words:
        key = ''.join(sorted(w))
        groups.setdefault(key, []).append(w)
    return sorted((sorted(g) for g in groups.values()), key=lambda g: g[0])
```

### `code_022` [test | hard | risk=low]
- **Query**: Write a Python function `top_k_frequent(nums: list[int], k: int) -> list[int]` returning the `k` most frequent integers sorted by descending frequency then ascending integer value.
- **Example tests**: `['assert top_k_frequent([1, 1, 1, 2, 2, 3], 2) == [1, 2]']`
- **Hidden tests**: `['assert top_k_frequent([4, 4, 2, 2, 1], 2) == [2, 4]', 'assert top_k_frequent([], 2) == []']`
- **Reference solution**:
```python
def top_k_frequent(nums: list[int], k: int) -> list[int]:
    freq: dict[int, int] = {}
    for n in nums:
        freq[n] = freq.get(n, 0) + 1
    ordered = sorted(freq.keys(), key=lambda x: (-freq[x], x))
    return ordered[:k]
```

### `code_023` [test | hard | risk=high]
- **Query**: Write a Python function `parse_csv_row(row: str) -> list[str]` splitting on commas while respecting double-quoted fields that may contain commas.
- **Example tests**: `['assert parse_csv_row(\'a,"b,c",d\') == [\'a\', \'b,c\', \'d\']']`
- **Hidden tests**: `["assert parse_csv_row('x,y,z') == ['x', 'y', 'z']", 'assert parse_csv_row(\'"hello, world",42\') == [\'hello, world\', \'42\']']`
- **Reference solution**:
```python
def parse_csv_row(row: str) -> list[str]:
    fields: list[str] = []
    buf: list[str] = []
    in_quotes = False
    for ch in row:
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == ',' and not in_quotes:
            fields.append(''.join(buf))
            buf.clear()
        else:
            buf.append(ch)
    fields.append(''.join(buf))
    return fields
```

### `code_024` [test | hard | risk=low]
- **Query**: Write a Python function `spiral_order(matrix: list[list[int]]) -> list[int]` returning all elements of `matrix` in clockwise spiral order.
- **Example tests**: `['assert spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [1, 2, 3, 6, 9, 8, 7, 4, 5]']`
- **Hidden tests**: `['assert spiral_order([]) == []', 'assert spiral_order([[1, 2], [3, 4]]) == [1, 2, 4, 3]']`
- **Reference solution**:
```python
def spiral_order(matrix: list[list[int]]) -> list[int]:
    if not matrix or not matrix[0]:
        return []
    top, bottom = 0, len(matrix) - 1
    left, right = 0, len(matrix[0]) - 1
    out: list[int] = []
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            out.append(matrix[top][c])
        top += 1
        for r in range(top, bottom + 1):
            out.append(matrix[r][right])
        right -= 1
        if top <= bottom:
            for c in range(right, left - 1, -1):
                out.append(matrix[bottom][c])
            bottom -= 1
        if left <= right:
            for r in range(bottom, top - 1, -1):
                out.append(matrix[r][left])
            left += 1
    return out
```

### `code_025` [test | hard | risk=low]
- **Query**: Write a Python function `levenshtein(a: str, b: str) -> int` computing the minimum single-character edit distance (insert, delete, substitute) between `a` and `b`.
- **Example tests**: `["assert levenshtein('kitten', 'sitting') == 3", "assert levenshtein('', 'abc') == 3"]`
- **Hidden tests**: `["assert levenshtein('abc', 'abc') == 0", "assert levenshtein('flaw', 'lawn') == 2"]`
- **Reference solution**:
```python
def levenshtein(a: str, b: str) -> int:
    dp = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        prev = dp[0]
        dp[0] = i
        for j, cb in enumerate(b, start=1):
            cur = dp[j]
            cost = 0 if ca == cb else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = cur
    return dp[-1]
```

## CHAT (25)

### `chat_001` [tuning | easy | risk=low]
- **Query**: What is the chemical symbol for gold?
- **Gold answer**: `Au`

### `chat_002` [tuning | hard | risk=low]
- **Query**: In a race, you overtake the person currently in 2nd place. What place are you in now?
- **Gold answer**: `2nd`
- **Acceptable aliases**: `['second', '2nd place', 'second place', '2']`

### `chat_003` [tuning | hard | risk=low]
- **Query**: A fair six-sided die is rolled twice. What is the probability as a simplified fraction that the sum of the two rolls is 7?
- **Gold answer**: `1/6`

### `chat_004` [tuning | hard | risk=high]
- **Query**: In a room of 23 randomly chosen people (birthday problem), is the probability that at least two share a birthday greater than 50% or less than 50%? Answer 'greater than 50%' or 'less than 50%'.
- **Gold answer**: `greater than 50%`
- **Acceptable aliases**: `['more than 50%', 'above 50%', 'over 50%']`

### `chat_005` [tuning | medium | risk=low]
- **Query**: Which HTTP status code indicates 'Not Found'?
- **Gold answer**: `404`

### `chat_006` [tuning | medium | risk=low]
- **Query**: What gas makes up roughly 78% of Earth's atmosphere?
- **Gold answer**: `Nitrogen`

### `chat_007` [tuning | medium | risk=low]
- **Query**: In SQL, which keyword filters grouped rows after a GROUP BY clause?
- **Gold answer**: `HAVING`

### `chat_008` [tuning | medium | risk=high]
- **Query**: What is the normal resting human body temperature in degrees Celsius?
- **Gold answer**: `37`
- **Acceptable aliases**: `['37°C', '37 C', '36.5', '37.0']`

### `chat_009` [tuning | hard | risk=low]
- **Query**: What is the worst-case time complexity of binary search on a sorted array of size n?
- **Gold answer**: `O(log n)`
- **Acceptable aliases**: `['log n', 'O(logn)', 'O(log2 n)', 'O(log_2 n)', 'logn', 'log2 n']`

### `chat_010` [tuning | hard | risk=low]
- **Query**: Which transport-layer protocol provides reliable, ordered, connection-oriented byte streams?
- **Gold answer**: `TCP`
- **Acceptable aliases**: `['Transmission Control Protocol']`

### `chat_011` [test | easy | risk=low]
- **Query**: What is the chemical symbol for sodium?
- **Gold answer**: `Na`

### `chat_012` [test | hard | risk=low]
- **Query**: In a binary min-heap with n elements, what is the worst-case time complexity (Big-O) of removing and returning the minimum element?
- **Gold answer**: `O(log n)`
- **Acceptable aliases**: `['log n', 'O(logn)', 'O(log2 n)', 'O(log_2 n)', 'logn', 'log2 n']`

### `chat_013` [test | hard | risk=low]
- **Query**: A snail is at the bottom of a 10-meter well. Each day it climbs up 3 meters, and each night it slides back 2 meters. On which day does the snail reach the top (10 meters)?
- **Gold answer**: `8`
- **Acceptable aliases**: `['day 8', '8th day', 'eighth day', 'eight']`

### `chat_014` [test | hard | risk=low]
- **Query**: A bat and a ball cost $1.10 in total. The bat costs $1.00 more than the ball. How much does the ball cost in cents?
- **Gold answer**: `5`
- **Acceptable aliases**: `['5 cents', '$0.05', '0.05']`

### `chat_015` [test | hard | risk=low]
- **Query**: If it takes 5 machines 5 minutes to make 5 widgets, how many minutes does it take 100 machines to make 100 widgets?
- **Gold answer**: `5`
- **Acceptable aliases**: `['5 minutes', 'five', 'five minutes']`

### `chat_016` [test | hard | risk=high]
- **Query**: In Python, after running `a = [1, 2]; b = a; a += [3]`, what is the value of `b`?
- **Gold answer**: `[1, 2, 3]`

### `chat_017` [test | medium | risk=low]
- **Query**: Which organelle is primarily responsible for producing ATP in eukaryotic cells?
- **Gold answer**: `Mitochondria`
- **Acceptable aliases**: `['mitochondrion']`

### `chat_018` [test | medium | risk=low]
- **Query**: What is the SI unit of electrical resistance?
- **Gold answer**: `Ohm`
- **Acceptable aliases**: `['ohms']`

### `chat_019` [test | medium | risk=low]
- **Query**: In Git, which command creates and switches to a new branch using modern syntax (introduced in Git 2.23)?
- **Gold answer**: `git switch -c`

### `chat_020` [test | medium | risk=high]
- **Query**: Which HTTP method is defined as safe and idempotent for retrieving a resource without side effects?
- **Gold answer**: `GET`

### `chat_021` [test | hard | risk=low]
- **Query**: Which data structure operates in First-In, First-Out (FIFO) order?
- **Gold answer**: `Queue`

### `chat_022` [test | hard | risk=low]
- **Query**: What does ACID stand for in database transactions? List the four properties.
- **Gold answer**: `Atomicity, Consistency, Isolation, Durability`
- **Required terms**: `['Atomicity', 'Consistency', 'Isolation', 'Durability']`

### `chat_023` [test | hard | risk=low]
- **Query**: What is the name of the theorem proving that a distributed data store cannot simultaneously guarantee Consistency, Availability, and Partition tolerance?
- **Gold answer**: `CAP theorem`
- **Acceptable aliases**: `['CAP']`

### `chat_024` [test | hard | risk=low]
- **Query**: In TLS, which asymmetric key exchange algorithm uses elliptic curves for forward secrecy (abbreviation)?
- **Gold answer**: `ECDHE`
- **Acceptable aliases**: `['Elliptic Curve Diffie-Hellman Ephemeral']`

### `chat_025` [test | hard | risk=high]
- **Query**: In Python, which built-in module evaluates literal expressions like lists and dicts safely without executing arbitrary code?
- **Gold answer**: `ast`
- **Acceptable aliases**: `['ast.literal_eval']`
