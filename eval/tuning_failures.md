# Tuning Split Failures & Docs-Without-Retrieval Inspection

Run on the 40-query `tuning` split only (never `test`).

## Model: `small` (`qwen2.5:1.5b`) — 28/40

### Summary of Failures & Docs Guessability
- **All 12 failures are model errors (0 grader errors).**
- **Passed `docs` without retrieval (`docs_007`) — guessable:** `16 weeks` is a common US tech-industry parental leave norm (`small` guessed `16 weeks`, while `medium` guessed `12 weeks`). None of the company-specific VelaGrid facts were guessed.

### Passed `docs` Without Retrieval (1)
- **`docs_007`**: How many weeks of paid parental leave do full-time VelaGrid employees receive?
  - Gold: `16 weeks` | Reason: `Matched '16 weeks'`
  - Guessability: **Guessable** from industry HR priors (`16 weeks` vs `12 weeks`).
  - Raw output: 'Full-time VelaGrid employees receive 16 weeks of paid parental leave.'

### Failed Queries (12)

#### `math_006` (math, medium)
- **Query**: If 5 workers assemble 30 units in 4 hours, how many units can 8 workers assemble in 6 hours at the same rate?
- **Gold answer**: `72`
- **Extracted final**: `First, calculate the rate at which the workers assemble units: 30 units / 4 hours = 7.5 units per hour. Then, calculate the total units 8 workers can assemble in 6 hours: 8 workers * 6 hours * 7.5 units/hour = 360 units. Thus, 8 workers can assemble 360 units in 6 hours.`
- **Grader reason**: `Expected 72.0, got 6.0`
- **Classification**: `model error` (computed `8 * 6 * 7.5 = 360` instead of dividing by 5 workers to get `72`; also omitted `FINAL:` line)
- **Raw output**:
```text
First, calculate the rate at which the workers assemble units: 30 units / 4 hours = 7.5 units per hour. Then, calculate the total units 8 workers can assemble in 6 hours: 8 workers * 6 hours * 7.5 units/hour = 360 units. Thus, 8 workers can assemble 360 units in 6 hours.
```

#### `math_008` (math, hard)
- **Query**: You invest $5,000 at 6% annual interest compounded yearly for 3 years. What is the ending balance in dollars (exact to cents)?
- **Gold answer**: `5955.08`
- **Extracted final**: `The ending balance is $5,882.50.`
- **Grader reason**: `Expected 5955.08, got 5882.5`
- **Classification**: `model error` (wrong compound interest arithmetic: `$5,882.50` vs `5955.08`)
- **Raw output**:
```text
The ending balance is $5,882.50.
```

#### `docs_001` (docs, easy)
- **Query**: In what year was VelaGrid Systems founded?
- **Gold answer**: `2021`
- **Extracted final**: `VelaGrid Systems was founded in 1996.`
- **Grader reason**: `Missing expected answer '2021'`
- **Classification**: `model error` (hallucinated `1996` without retrieval)
- **Raw output**:
```text
VelaGrid Systems was founded in 1996.
```

#### `docs_002` (docs, hard)
- **Query**: A customer on the VelaGrid Growth plan has 162 substations and pays monthly. Including overage fees, what is their total monthly bill in dollars?
- **Gold answer**: `2066`
- **Extracted final**: `The total monthly bill for a customer on the VelaGrid Growth plan with 162 substations, including overage fees, is $1,206.`
- **Grader reason**: `Missing expected answer '2066'`
- **Classification**: `model error` (hallucinated `$1,206` without retrieval)
- **Raw output**:
```text
The total monthly bill for a customer on the VelaGrid Growth plan with 162 substations, including overage fees, is $1,206.
```

#### `docs_003` (docs, hard)
- **Query**: What is the Telemetry API v3 rate limit (requests per minute) and minimum uptime SLA percentage for a VelaGrid Growth customer?
- **Gold answer**: `600 requests per minute and 99.9%`
- **Extracted final**: `Telemetry API v3 rate limit is 100 requests per minute, and the minimum uptime SLA percentage is 99.9%.`
- **Grader reason**: `Missing required terms: [['600']]`
- **Classification**: `model error` (hallucinated `100` req/min without retrieval)
- **Raw output**:
```text
Telemetry API v3 rate limit is 100 requests per minute, and the minimum uptime SLA percentage is 99.9%.
```

#### `docs_004` (docs, medium)
- **Query**: What is the required initial response time for a P1 critical outage ticket at VelaGrid Systems?
- **Gold answer**: `15 minutes`
- **Extracted final**: `The required initial response time for a P1 critical outage ticket at VelaGrid Systems is within 30 minutes.`
- **Grader reason**: `Missing expected answer '15 minutes'`
- **Classification**: `model error` (hallucinated `30 minutes` without retrieval)
- **Raw output**:
```text
The required initial response time for a P1 critical outage ticket at VelaGrid Systems is within 30 minutes.
```

#### `docs_005` (docs, hard)
- **Query**: An Enterprise customer paying monthly ($6,400 base) experienced 99.4% availability last month. After applying the SLA service credit, what is their net bill for that month in dollars?
- **Gold answer**: `4800`
- **Extracted final**: `$6,304`
- **Grader reason**: `Missing expected answer '4800'`
- **Classification**: `model error` (hallucinated `$6,304` without retrieval)
- **Raw output**:
```text
The net bill for the Enterprise customer after applying the SLA service credit is $6,304. Final: $6,304
```

#### `docs_006` (docs, medium)
- **Query**: What encryption standard does VelaGrid Systems use for stored telemetry data at rest?
- **Gold answer**: `AES-256-GCM`
- **Extracted final**: `VelaGrid Systems uses AES-256 encryption for stored telemetry data at rest.`
- **Grader reason**: `Missing expected answer 'AES-256-GCM'`
- **Classification**: `model error` (guessed generic `AES-256`, missing `-GCM` without retrieval)
- **Raw output**:
```text
VelaGrid Systems uses AES-256 encryption for stored telemetry data at rest.
```

#### `docs_008` (docs, medium)
- **Query**: How many hours of local telemetry can the VG-Edge-400 gateway buffer when connectivity drops?
- **Gold answer**: `72 hours`
- **Extracted final**: `The VG-Edge-400 gateway can buffer up to 24 hours of local telemetry when connectivity drops.`
- **Grader reason**: `Missing expected answer '72 hours'`
- **Classification**: `model error` (hallucinated `24 hours` without retrieval)
- **Raw output**:
```text
The VG-Edge-400 gateway can buffer up to 24 hours of local telemetry when connectivity drops.
```

#### `docs_009` (docs, hard)
- **Query**: How many Growth-tier customers were impacted by incident INC-2025-0914, and in which region?
- **Gold answer**: `31 in us-east-vela`
- **Extracted final**: `The incident affected 100 Growth-tier customers across the United States.`
- **Grader reason**: `Missing required terms: [['31', 'thirty-one'], ['us-east-vela']]`
- **Classification**: `model error` (hallucinated `100` customers and `United States` without retrieval)
- **Raw output**:
```text
The incident affected 100 Growth-tier customers across the United States.
```

#### `docs_010` (docs, hard)
- **Query**: What minimum firmware version is required on gateways before migrating to Telemetry API v3?
- **Gold answer**: `v4.12.0`
- **Extracted final**: `The minimum firmware version required for migrating to Telemetry API v3 on gateways is 1.1.1.`
- **Grader reason**: `Missing expected answer 'v4.12.0'`
- **Classification**: `model error` (hallucinated `1.1.1` without retrieval)
- **Raw output**:
```text
The minimum firmware version required for migrating to Telemetry API v3 on gateways is 1.1.1.
```

#### `code_004` (code, hard)
- **Query**: Write a Python function `evaluate_rpn(tokens: list[str]) -> int` evaluating Reverse Polish Notation with `+`, `-`, `*`, `/`. Edge cases: integer division must truncate toward zero (e.g. `-7 / 3 == -2`), handle negative integer strings, and raise `ValueError` if `tokens` is empty.
- **Gold answer**: `def evaluate_rpn(tokens: list[str]) -> int:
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
    return stack[-1]`
- **Extracted final**: `(code block)`
- **Grader reason**: `IndexError: list index out of range`
- **Classification**: `model error` (`evaluate_rpn` crashed on empty `tokens` instead of raising `ValueError`)
- **Raw output**:
```text
```python
def evaluate_rpn(tokens: list[str]) -> int:
    """
    Evaluates Reverse Polish Notation (RPN) using the provided tokens.
    Supports addition (+), subtraction (-), multiplication (*), and division (/).
    Truncates division toward zero for negative integers.
    """
    def apply_operation(a, b, op):
        if op == '+':
            return a + b
        elif op == '-':
            return a - b
        elif op == '*':
            return a * b
        elif op == '/':
            return int(a / b)

    stack = []
    for token in tokens:
        if token in '+-*/':
            b = stack.pop()
            a = stack.pop()
            result = apply_operation(a, b, token)
            stack.append(result)
        else:
            stack.append(int(token))
    return stack[0]
```
```

## Model: `medium` (`qwen2.5-coder:7b`) — 28/40

### Summary of Failures & Docs Guessability
- **All 12 failures are model errors (0 grader errors).**
- **`medium` `chat` accuracy is 10/10 (100%).** (On the earlier run before fixing LaTeX fraction parsing, `chat_003` failed due to a grader error on `\(\frac{1}{6}\)`; that grader error is fixed.)
- **Passed `docs` without retrieval (`docs_004`) — guessable:** `15 minutes` is a standard SaaS P1 critical incident response SLA (`medium` guessed `15 minutes`, while `small` guessed `30 minutes`). None of the company-specific VelaGrid facts were guessed.

### Passed `docs` Without Retrieval (1)
- **`docs_004`**: What is the required initial response time for a P1 critical outage ticket at VelaGrid Systems?
  - Gold: `15 minutes` | Reason: `Matched '15 minutes'`
  - Guessability: **Guessable** from industry SaaS P1 SLA priors (`15 minutes`).
  - Raw output: 'FINAL: The required initial response time for a P1 critical outage ticket at VelaGrid Systems is 15 minutes.'

### Failed Queries (12)

#### `docs_001` (docs, easy)
- **Query**: In what year was VelaGrid Systems founded?
- **Gold answer**: `2021`
- **Extracted final**: `2000`
- **Grader reason**: `Missing expected answer '2021'`
- **Classification**: `model error` (hallucinated `2000` without retrieval)
- **Raw output**:
```text
VelaGrid Systems was founded in 2000.

FINAL: 2000
```

#### `docs_002` (docs, hard)
- **Query**: A customer on the VelaGrid Growth plan has 162 substations and pays monthly. Including overage fees, what is their total monthly bill in dollars?
- **Gold answer**: `2066`
- **Extracted final**: `<answer>`
- **Grader reason**: `Missing expected answer '2066'`
- **Classification**: `model error` (correctly noted missing pricing facts and emitted placeholder `FINAL: <answer>`)
- **Raw output**:
```text
To calculate the total monthly bill for a customer on the VelaGrid Growth plan with 162 substations, we need to know the base monthly fee and the overage fee per substation. However, since these details are not provided, I'll outline the steps to calculate it:

1. Identify the base monthly fee for the Growth plan.
2. Determine the overage fee per substation.
3. Calculate the total overage fee by multiplying the number of substations by the overage fee per substation.
4. Add the base monthly fee to the total overage fee to get the total monthly bill.

Without specific numbers for the base fee and overage fee, I cannot provide a numerical answer. If you provide those details, I can calculate the exact total monthly bill.

FINAL: <answer>
```

#### `docs_003` (docs, hard)
- **Query**: What is the Telemetry API v3 rate limit (requests per minute) and minimum uptime SLA percentage for a VelaGrid Growth customer?
- **Gold answer**: `600 requests per minute and 99.9%`
- **Extracted final**: `The Telemetry API v3 rate limit for a VelaGrid Growth customer is 100 requests per minute, and the minimum uptime SLA percentage is 99.9%.`
- **Grader reason**: `Missing required terms: [['600']]`
- **Classification**: `model error` (hallucinated `100` req/min without retrieval)
- **Raw output**:
```text
The Telemetry API v3 rate limit for a VelaGrid Growth customer is 100 requests per minute, and the minimum uptime SLA percentage is 99.9%.
```

#### `docs_005` (docs, hard)
- **Query**: An Enterprise customer paying monthly ($6,400 base) experienced 99.4% availability last month. After applying the SLA service credit, what is their net bill for that month in dollars?
- **Gold answer**: `4800`
- **Extracted final**: `$6,336`
- **Grader reason**: `Missing expected answer '4800'`
- **Classification**: `model error` (assumed fake 1% SLA credit -> `$6,336` without retrieval)
- **Raw output**:
```text
To calculate the net bill after applying the SLA service credit, we need to know the credit rate. However, since it's not provided, I'll assume a common SLA credit rate of 1% for availability below 99.9%.

1. Calculate the credit amount:
   Credit rate = 1% = 0.01
   Credit amount = $6,400 * 0.01 = $64

2. Subtract the credit from the base amount:
   Net bill = $6,400 - $64 = $6,336

FINAL: $6,336
```

#### `docs_006` (docs, medium)
- **Query**: What encryption standard does VelaGrid Systems use for stored telemetry data at rest?
- **Gold answer**: `AES-256-GCM`
- **Extracted final**: `VelaGrid Systems uses AES-256 for stored telemetry data at rest.`
- **Grader reason**: `Missing expected answer 'AES-256-GCM'`
- **Classification**: `model error` (guessed generic `AES-256`, missing `-GCM` without retrieval)
- **Raw output**:
```text
VelaGrid Systems uses AES-256 for stored telemetry data at rest.
```

#### `docs_007` (docs, medium)
- **Query**: How many weeks of paid parental leave do full-time VelaGrid employees receive?
- **Gold answer**: `16 weeks`
- **Extracted final**: `12 weeks`
- **Grader reason**: `Missing expected answer '16 weeks'`
- **Classification**: `model error` (hallucinated `12 weeks` without retrieval)
- **Raw output**:
```text
FINAL: 12 weeks
```

#### `docs_008` (docs, medium)
- **Query**: How many hours of local telemetry can the VG-Edge-400 gateway buffer when connectivity drops?
- **Gold answer**: `72 hours`
- **Extracted final**: `24 hours`
- **Grader reason**: `Missing expected answer '72 hours'`
- **Classification**: `model error` (hallucinated `24 hours` without retrieval)
- **Raw output**:
```text
The VG-Edge-400 gateway can buffer up to 24 hours of local telemetry when connectivity drops.

FINAL: 24 hours
```

#### `docs_009` (docs, hard)
- **Query**: How many Growth-tier customers were impacted by incident INC-2025-0914, and in which region?
- **Gold answer**: `31 in us-east-vela`
- **Extracted final**: `The exact number of Growth-tier customers impacted and the region can only be determined by querying our incident management system.`
- **Grader reason**: `Missing required terms: [['31', 'thirty-one'], ['us-east-vela']]`
- **Classification**: `model error` (cannot answer without retrieval; stated incident system query needed)
- **Raw output**:
```text
To determine the number of Growth-tier customers impacted by incident INC-2025-0914 and the region they were in, I would need to query our incident management system for the specific details of that incident, including the customer tier and region affected. 

FINAL: The exact number of Growth-tier customers impacted and the region can only be determined by querying our incident management system.
```

#### `docs_010` (docs, hard)
- **Query**: What minimum firmware version is required on gateways before migrating to Telemetry API v3?
- **Gold answer**: `v4.12.0`
- **Extracted final**: `1.5.0`
- **Grader reason**: `Missing expected answer 'v4.12.0'`
- **Classification**: `model error` (hallucinated `1.5.0` without retrieval)
- **Raw output**:
```text
The minimum firmware version required on gateways before migrating to Telemetry API v3 is 1.5.0.

FINAL: 1.5.0
```

#### `code_002` (code, hard)
- **Query**: Write a Python function `roman_to_int(s: str) -> int` converting an uppercase Roman numeral string (`I, V, X, L, C, D, M`) including subtractive pairs (`IV, IX, XL, XC, CD, CM`). Return `0` for an empty string.
- **Gold answer**: `def roman_to_int(s: str) -> int:
    vals = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}
    total = 0
    for i, ch in enumerate(s):
        cur = vals[ch]
        if i + 1 < len(s) and cur < vals[s[i + 1]]:
            total -= cur
        else:
            total += cur
    return total`
- **Extracted final**: `(code block)`
- **Grader reason**: `AssertionError`
- **Classification**: `model error` (`roman_to_int` inverted subtraction condition in backward loop, failing `MCMXCIV == 1994`)
- **Raw output**:
```text
```python
def roman_to_int(s: str) -> int:
    # Dictionary to map Roman numerals to integers
    roman_map = {
        'I': 1, 'V': 5, 'X': 10, 'L': 50,
        'C': 100, 'D': 500, 'M': 1000
    }
    # Initialize the result integer
    result = 0
    # Iterate over the string from the end to the beginning
    for i in range(len(s) - 1, -1, -1):
        # Get the value of the current Roman numeral
        value = roman_map[s[i]]
        # If the current value is less than the value of the next numeral, subtract it
        if i > 0 and roman_map[s[i - 1]] < value:
            result -= value
        else:
            # Otherwise, add it to the result
            result += value
    return result

# Test cases
assert roman_to_int('MCMXCIV') == 1994
assert roman_to_int('') == 0
```
```

#### `code_003` (code, hard)
- **Query**: Write a Python function `rotate_matrix_90(matrix: list[list[int]]) -> list[list[int]]` that rotates an N x N matrix 90 degrees clockwise and returns a new matrix without mutating `matrix`. Edge cases: return `[]` if `matrix` is `[]`, and `[[]]` if `matrix` is `[[]]`.
- **Gold answer**: `def rotate_matrix_90(matrix: list[list[int]]) -> list[list[int]]:
    if not matrix:
        return []
    if matrix == [[]]:
        return [[]]
    n = len(matrix)
    return [[matrix[n - 1 - r][c] for r in range(n)] for c in range(n)]`
- **Extracted final**: `(code block)`
- **Grader reason**: `AssertionError`
- **Classification**: `model error` (`rotate_matrix_90` returned `[]` instead of `[[]]` for `[[]]`)
- **Raw output**:
```text
```python
def rotate_matrix_90(matrix: list[list[int]]) -> list[list[int]]:
    # Check for edge cases
    if not matrix or not matrix[0]:
        return []
    
    N = len(matrix)
    # Create a new matrix with the same dimensions
    rotated = [[0] * N for _ in range(N)]
    
    # Rotate the matrix 90 degrees clockwise
    for i in range(N):
        for j in range(N):
            rotated[j][N - 1 - i] = matrix[i][j]
    
    return rotated
```
```

#### `code_009` (code, hard)
- **Query**: Write a Python function `run_length_encode(s: str) -> str` compressing consecutive identical chars as `<char><count>` (e.g., `'aaabbc' -> 'a3b2c1'`).
- **Gold answer**: `def run_length_encode(s: str) -> str:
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
    return ''.join(out)`
- **Extracted final**: `(code block)`
- **Grader reason**: `IndexError: string index out of range`
- **Classification**: `model error` (`run_length_encode` omitted empty-string guard, crashing on `s[-1]`)
- **Raw output**:
```text
```python
def run_length_encode(s: str) -> str:
    # Initialize an empty list to store the encoded characters
    encoded_chars = []
    # Initialize the count of the current character
    count = 1
    
    # Iterate over the string starting from the second character
    for i in range(1, len(s)):
        # If the current character is the same as the previous one, increment the count
        if s[i] == s[i - 1]:
            count += 1
        else:
            # Otherwise, append the previous character and its count to the list
            encoded_chars.append(s[i - 1] + str(count))
            # Reset the count to 1 for the new character
            count = 1
    
    # Append the last character and its count to the list
    encoded_chars.append(s[-1] + str(count))
    
    # Join the list into a string and return it
    return ''.join(encoded_chars)
```
```
