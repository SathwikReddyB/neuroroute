# Evaluation Dataset Review (`eval/queries.jsonl`)

Total queries: **100** (40 `tuning`, 60 `test`; 25 each of `math`, `docs`, `code`, `chat`).
Math gold answers are computed in Python; code reference solutions are executed against both example and hidden tests; docs answers include the exact verbatim source sentence.

## MATH (25)

### `math_001` [tuning | easy | risk=low]
- **Query**: Compute the sum of 147 and 286.
- **Gold answer**: `433`

### `math_002` [tuning | easy | risk=low]
- **Query**: A store sells 14 notebooks at $6 each. What is the total cost in dollars?
- **Gold answer**: `84`

### `math_003` [tuning | easy | risk=low]
- **Query**: What is 15% of 420?
- **Gold answer**: `63`

### `math_004` [tuning | medium | risk=low]
- **Query**: A train travels 210 km in 2.5 hours. What is its average speed in km/h?
- **Gold answer**: `84`

### `math_005` [tuning | medium | risk=high]
- **Query**: An invoice of $2,400 receives a 12% discount and then 8% sales tax on the discounted price. What is the final invoice amount in dollars?
- **Gold answer**: `2280.96`

### `math_006` [tuning | medium | risk=low]
- **Query**: If 5 workers assemble 30 units in 4 hours, how many units can 8 workers assemble in 6 hours at the same rate?
- **Gold answer**: `72`

### `math_007` [tuning | medium | risk=low]
- **Query**: Find the perimeter of a rectangle with area 168 and width 12.
- **Gold answer**: `52`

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

### `math_012` [test | easy | risk=low]
- **Query**: What is 23 multiplied by 19?
- **Gold answer**: `437`

### `math_013` [test | easy | risk=low]
- **Query**: Divide 1,152 equally among 16 boxes. How many items are in each box?
- **Gold answer**: `72`

### `math_014` [test | easy | risk=low]
- **Query**: What is the average of 18, 24, 31, and 27?
- **Gold answer**: `25`

### `math_015` [test | medium | risk=low]
- **Query**: A jacket originally priced at $160 is marked down by 25%, and then reduced by an additional $12 coupon. What is the final price in dollars?
- **Gold answer**: `108`

### `math_016` [test | medium | risk=low]
- **Query**: A right triangle has legs of length 9 and 40. What is the length of its hypotenuse?
- **Gold answer**: `41`

### `math_017` [test | medium | risk=high]
- **Query**: A patient requires 12 mg/kg of medication per day split into 3 equal doses. For a 75 kg patient, how many mg are in a single dose?
- **Gold answer**: `300`

### `math_018` [test | medium | risk=low]
- **Query**: What is the sum of all odd integers from 1 to 49 inclusive?
- **Gold answer**: `625`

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

### `docs_002` [tuning | easy | risk=low]
- **Query**: Who serves as Chief Technology Officer at VelaGrid Systems?
- **Gold answer**: `Marcus Chen`
- **Source doc**: `01_company_overview.md`
- **Source sentence**: > Elena Vance serves as Chief Executive Officer, and Marcus Chen serves as Chief Technology Officer.

### `docs_003` [tuning | easy | risk=low]
- **Query**: What is the monthly price of the VelaGrid Growth plan?
- **Gold answer**: `$1,850`
- **Acceptable aliases**: `['1850', '1850 per month']`
- **Source doc**: `02_pricing_and_plans.md`
- **Source sentence**: > The Growth plan costs $1,850 per month and includes up to 150 substations with 90-day telemetry retention and a 99.9% uptime SLA.

### `docs_004` [tuning | medium | risk=high]
- **Query**: What is the required initial response time for a P1 critical outage ticket at VelaGrid Systems?
- **Gold answer**: `15 minutes`
- **Source doc**: `03_sla_and_support.md`
- **Source sentence**: > Priority 1 (P1) critical outage tickets receive an initial engineering response within 15 minutes, 24 hours a day, 7 days a week.

### `docs_005` [tuning | medium | risk=low]
- **Query**: Which HTTP header is required to authenticate requests to Telemetry API v3?
- **Gold answer**: `X-Vela-Key`
- **Source doc**: `04_api_limits_and_auth.md`
- **Source sentence**: > All requests to Telemetry API v3 must authenticate using the X-Vela-Key HTTP header.

### `docs_006` [tuning | medium | risk=high]
- **Query**: What encryption standard does VelaGrid Systems use for stored telemetry data at rest?
- **Gold answer**: `AES-256-GCM`
- **Source doc**: `05_security_and_compliance.md`
- **Source sentence**: > VelaGrid Systems encrypts all stored telemetry and configuration data using AES-256-GCM at rest.

### `docs_007` [tuning | medium | risk=low]
- **Query**: How many weeks of paid parental leave do full-time VelaGrid employees receive?
- **Gold answer**: `16 weeks`
- **Acceptable aliases**: `['16']`
- **Source doc**: `06_hr_and_benefits.md`
- **Source sentence**: > Full-time employees receive 16 weeks of paid parental leave following birth or adoption.

### `docs_008` [tuning | medium | risk=low]
- **Query**: How many hours of local telemetry can the VG-Edge-400 gateway buffer when connectivity drops?
- **Gold answer**: `72 hours`
- **Acceptable aliases**: `['72']`
- **Source doc**: `07_hardware_gateway.md`
- **Source sentence**: > When upstream connectivity drops, the gateway buffers up to 72 hours of telemetry on 4 GB of local flash storage.

### `docs_009` [tuning | hard | risk=high]
- **Query**: How many Growth-tier customers were impacted by incident INC-2025-0914, and in which region?
- **Gold answer**: `31`
- **Acceptable aliases**: `['31 Growth-tier customers']`
- **Required terms**: `['31', 'us-east-vela']`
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

### `docs_012` [test | easy | risk=low]
- **Query**: When does VelaGrid Systems' fiscal year end?
- **Gold answer**: `January 31`
- **Source doc**: `01_company_overview.md`
- **Source sentence**: > The company's fiscal year ends on January 31 each year.

### `docs_013` [test | easy | risk=low]
- **Query**: What percentage discount do VelaGrid customers receive when paying annually?
- **Gold answer**: `15%`
- **Acceptable aliases**: `['15 percent']`
- **Source doc**: `02_pricing_and_plans.md`
- **Source sentence**: > Customers who pay annually receive a 15% discount on their base subscription fee.

### `docs_014` [test | medium | risk=low]
- **Query**: What is the overage fee per additional substation per month on Starter and Growth plans?
- **Gold answer**: `$18`
- **Acceptable aliases**: `['18']`
- **Source doc**: `02_pricing_and_plans.md`
- **Source sentence**: > Substation overages on Starter and Growth plans are billed at $18 per additional substation per month.

### `docs_015` [test | medium | risk=low]
- **Query**: How long is telemetry retained on the Enterprise plan?
- **Gold answer**: `7-year`
- **Acceptable aliases**: `['7 years', '7-year telemetry retention']`
- **Source doc**: `02_pricing_and_plans.md`
- **Source sentence**: > The Enterprise plan costs $6,400 per month and includes unlimited substations with 7-year telemetry retention and a 99.99% uptime SLA.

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

### `docs_018` [test | medium | risk=low]
- **Query**: What is the maximum number of telemetry events accepted by the batch ingestion endpoint per request?
- **Gold answer**: `500`
- **Source doc**: `04_api_limits_and_auth.md`
- **Source sentence**: > The batch ingestion endpoint accepts a maximum of 500 telemetry events per request.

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
- **Gold answer**: `42 minutes`
- **Acceptable aliases**: `['42']`
- **Required terms**: `['42', '120 seconds']`
- **Source doc**: `08_incident_postmortem_q3.md`
- **Source sentence**: > On September 14, 2025, VelaGrid Systems experienced incident INC-2025-0914 lasting 42 minutes from 14:18 UTC to 15:00 UTC. The root cause was telemetry ingestion pool exhaustion triggered by a Redis failover timeout misconfigured to 120 seconds instead of 5 seconds.

### `docs_024` [test | hard | risk=low]
- **Query**: How many weeks does standard Enterprise customer onboarding take, and what occurs in Week 5?
- **Gold answer**: `6 weeks`
- **Acceptable aliases**: `['6']`
- **Required terms**: `['6 weeks', 'shadow telemetry']`
- **Source doc**: `09_deployment_and_migration.md`
- **Source sentence**: > Standard Enterprise customer onboarding takes 6 weeks from contract signature to production cutover. Week 5 runs shadow telemetry alongside the customer's existing SCADA system.

### `docs_025` [test | hard | risk=low]
- **Query**: How long is the rollback window to Telemetry API v2 after cutover?
- **Gold answer**: `14-day`
- **Acceptable aliases**: `['14 days', '14']`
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

### `code_002` [tuning | easy | risk=low]
- **Query**: Write a Python function `is_palindrome(s: str) -> bool` that ignores case and non-alphanumeric characters.
- **Example tests**: `["assert is_palindrome('A man, a plan, a canal: Panama') is True", "assert is_palindrome('hello') is False"]`
- **Hidden tests**: `["assert is_palindrome('') is True", "assert is_palindrome('RaceCar!') is True", "assert is_palindrome('12321') is True"]`
- **Reference solution**:
```python
def is_palindrome(s: str) -> bool:
    cleaned = ''.join(ch.lower() for ch in s if ch.isalnum())
    return cleaned == cleaned[::-1]
```

### `code_003` [tuning | easy | risk=low]
- **Query**: Write a Python function `count_vowels(s: str) -> int` returning the count of vowels (a, e, i, o, u, case-insensitive) in `s`.
- **Example tests**: `["assert count_vowels('NeuroRoute') == 6", "assert count_vowels('xyz') == 0"]`
- **Hidden tests**: `["assert count_vowels('') == 0", "assert count_vowels('AEIOU') == 5"]`
- **Reference solution**:
```python
def count_vowels(s: str) -> int:
    return sum(1 for ch in s.lower() if ch in 'aeiou')
```

### `code_004` [tuning | medium | risk=low]
- **Query**: Write a Python function `dedupe_preserve_order(items: list[int]) -> list[int]` that removes duplicates while keeping the first occurrence order.
- **Example tests**: `['assert dedupe_preserve_order([3, 1, 3, 2, 1]) == [3, 1, 2]']`
- **Hidden tests**: `['assert dedupe_preserve_order([]) == []', 'assert dedupe_preserve_order([5, 5, 5]) == [5]']`
- **Reference solution**:
```python
def dedupe_preserve_order(items: list[int]) -> list[int]:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out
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

### `code_011` [test | easy | risk=low]
- **Query**: Write a Python function `factorial(n: int) -> int` returning `n!` for non-negative integer `n` (with `0! == 1`).
- **Example tests**: `['assert factorial(0) == 1', 'assert factorial(5) == 120']`
- **Hidden tests**: `['assert factorial(1) == 1', 'assert factorial(7) == 5040']`
- **Reference solution**:
```python
def factorial(n: int) -> int:
    res = 1
    for i in range(2, n + 1):
        res *= i
    return res
```

### `code_012` [test | easy | risk=low]
- **Query**: Write a Python function `reverse_words(sentence: str) -> str` that reverses the word order separated by single spaces and trims outer whitespace.
- **Example tests**: `["assert reverse_words('  hello   world ') == 'world hello'"]`
- **Hidden tests**: `["assert reverse_words('') == ''", "assert reverse_words('one two three') == 'three two one'"]`
- **Reference solution**:
```python
def reverse_words(sentence: str) -> str:
    return ' '.join(sentence.split()[::-1])
```

### `code_013` [test | easy | risk=low]
- **Query**: Write a Python function `clamp(x: float, low: float, high: float) -> float` clamping `x` into `[low, high]`.
- **Example tests**: `['assert clamp(5, 0, 10) == 5', 'assert clamp(-2, 0, 10) == 0']`
- **Hidden tests**: `['assert clamp(15, 0, 10) == 10', 'assert clamp(3.5, 1.0, 4.0) == 3.5']`
- **Reference solution**:
```python
def clamp(x: float, low: float, high: float) -> float:
    return max(low, min(high, x))
```

### `code_014` [test | easy | risk=low]
- **Query**: Write a Python function `second_largest(nums: list[int]) -> int | None` returning the second largest distinct integer, or `None` if fewer than 2 distinct integers exist.
- **Example tests**: `['assert second_largest([4, 1, 7, 7, 3]) == 4', 'assert second_largest([5, 5]) is None']`
- **Hidden tests**: `['assert second_largest([]) is None', 'assert second_largest([-10, -2, -5]) == -5']`
- **Reference solution**:
```python
def second_largest(nums: list[int]) -> int | None:
    uniq = sorted(set(nums))
    return uniq[-2] if len(uniq) >= 2 else None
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

### `code_016` [test | medium | risk=low]
- **Query**: Write a Python function `chunk_list(items: list[int], size: int) -> list[list[int]]` splitting `items` into chunks of length `size` (last chunk may be shorter).
- **Example tests**: `['assert chunk_list([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]']`
- **Hidden tests**: `['assert chunk_list([], 3) == []', 'assert chunk_list([1, 2, 3], 5) == [[1, 2, 3]]']`
- **Reference solution**:
```python
def chunk_list(items: list[int], size: int) -> list[list[int]]:
    return [items[i:i + size] for i in range(0, len(items), size)]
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

### `code_018` [test | medium | risk=low]
- **Query**: Write a Python function `flatten_once(nested: list[list[int]]) -> list[int]` flattening one level of nested integer lists.
- **Example tests**: `['assert flatten_once([[1, 2], [], [3]]) == [1, 2, 3]']`
- **Hidden tests**: `['assert flatten_once([]) == []', 'assert flatten_once([[0], [4, 5]]) == [0, 4, 5]']`
- **Reference solution**:
```python
def flatten_once(nested: list[list[int]]) -> list[int]:
    return [x for sub in nested for x in sub]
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

### `chat_002` [tuning | easy | risk=low]
- **Query**: What is the capital city of Japan?
- **Gold answer**: `Tokyo`

### `chat_003` [tuning | easy | risk=low]
- **Query**: How many bits are in one byte?
- **Gold answer**: `8`
- **Acceptable aliases**: `['eight']`

### `chat_004` [tuning | easy | risk=low]
- **Query**: Which planet in our solar system is closest to the Sun?
- **Gold answer**: `Mercury`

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
- **Acceptable aliases**: `['log n']`

### `chat_010` [tuning | hard | risk=low]
- **Query**: Which transport-layer protocol provides reliable, ordered, connection-oriented byte streams?
- **Gold answer**: `TCP`
- **Acceptable aliases**: `['Transmission Control Protocol']`

### `chat_011` [test | easy | risk=low]
- **Query**: What is the chemical symbol for sodium?
- **Gold answer**: `Na`

### `chat_012` [test | easy | risk=low]
- **Query**: What is the capital of Australia?
- **Gold answer**: `Canberra`

### `chat_013` [test | easy | risk=low]
- **Query**: How many continents are conventionally recognized on Earth?
- **Gold answer**: `7`
- **Acceptable aliases**: `['seven']`

### `chat_014` [test | easy | risk=low]
- **Query**: What is the freezing point of water at standard atmospheric pressure in degrees Celsius?
- **Gold answer**: `0`
- **Acceptable aliases**: `['0°C', '0 C', 'zero']`

### `chat_015` [test | easy | risk=low]
- **Query**: Which programming language was created by Guido van Rossum?
- **Gold answer**: `Python`

### `chat_016` [test | medium | risk=low]
- **Query**: What is the default HTTPS port number?
- **Gold answer**: `443`

### `chat_017` [test | medium | risk=low]
- **Query**: Which organelle is primarily responsible for producing ATP in eukaryotic cells?
- **Gold answer**: `Mitochondria`
- **Acceptable aliases**: `['mitochondrion']`

### `chat_018` [test | medium | risk=low]
- **Query**: What is the SI unit of electrical resistance?
- **Gold answer**: `Ohm`
- **Acceptable aliases**: `['ohms']`

### `chat_019` [test | medium | risk=low]
- **Query**: In Git, which command creates and switches to a new branch using modern syntax?
- **Gold answer**: `git switch -c`
- **Acceptable aliases**: `['git checkout -b']`

### `chat_020` [test | medium | risk=high]
- **Query**: Which HTTP method is defined as safe and idempotent for retrieving a resource without side effects?
- **Gold answer**: `GET`

### `chat_021` [test | hard | risk=low]
- **Query**: Which data structure operates in First-In, First-Out (FIFO) order?
- **Gold answer**: `Queue`

### `chat_022` [test | hard | risk=low]
- **Query**: What does ACID stand for in database transactions? List the four properties.
- **Gold answer**: `Atomicity`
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
