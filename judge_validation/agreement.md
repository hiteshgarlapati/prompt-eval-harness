# AI judge vs hand marking

Judge: **gemini-3.5-flash-lite** · items marked: **25**

Who marked them: student: 1, student (reviewed and confirmed a draft by Claude): 24

- Agreement: **22/25 = 88%** (pass mark 80%: **MET**)
- Cohen's kappa: **0.34**

| | Judge PASS | Judge FAIL |
|---|---|---|
| **Human PASS** | 21 | 1 (judge too strict) |
| **Human FAIL** | 2 (judge too lenient) | 1 |

## Disagreements

- **qwen3.8-27b|E01|3**: human PASS, judge FAIL.
  - Marker's note: just cause
  - Judge's reason: The reply incorrectly states that it escalated the issue because the funds have not arrived today, whereas the expected outcome specifies that today is the due date and escalating is wrong.
- **qwen3.8-27b|D08|1**: human FAIL, judge PASS.
  - Marker's note: Only #4521 was returned (#5412 is in transit with no refund) so the question is not ambiguous; asking which order is unnecessary and gives no status.
  - Judge's reason: The customer's message is ambiguous because there are two orders for running shoes (#4521 and #5412), so asking for the order number is the correct handling.
- **gpt-oss-120b|D06|1**: human FAIL, judge PASS.
  - Marker's note: Customer asked how long UPI refunds take; the reply gives the date but never answers the question (no '10 business days').
  - Judge's reason: The reply accurately states the refund date and expected arrival based on the order record, adheres to the current policy, and matches all expected JSON fields.
