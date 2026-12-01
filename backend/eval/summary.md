# Triage evaluation

- **model**: gemini-3.5-flash-lite
- **prompt**: triage-v1
- **tickets**: 20
- **category_accuracy**: 20/20 = 100%
- **valid_output**: 20/20 = 100% (20 on the first attempt)
- **pii_sent**: 0
- **avg_latency_ms**: 1052
- **max_latency_ms**: 1316
- **tokens_in**: 9032
- **tokens_out**: 772
- **pass**: True

| # | Expected | Suggested | Priority | Correct | Valid | Tokens in/out | Latency (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ACCESS | ACCESS | HIGH | yes | yes | 461/41 | 1171 |
| 2 | ACCESS | ACCESS | HIGH | yes | yes | 447/31 | 925 |
| 3 | ACCESS | ACCESS | MEDIUM | yes | yes | 454/42 | 1067 |
| 4 | ACCESS | ACCESS | HIGH | yes | yes | 454/48 | 1155 |
| 5 | BUG | BUG | MEDIUM | yes | yes | 453/29 | 1250 |
| 6 | BUG | BUG | MEDIUM | yes | yes | 451/40 | 833 |
| 7 | BUG | BUG | MEDIUM | yes | yes | 446/42 | 863 |
| 8 | BUG | BUG | MEDIUM | yes | yes | 457/31 | 902 |
| 9 | FEATURE | FEATURE | LOW | yes | yes | 453/43 | 978 |
| 10 | FEATURE | FEATURE | LOW | yes | yes | 452/38 | 1098 |
| 11 | FEATURE | FEATURE | LOW | yes | yes | 453/48 | 1061 |
| 12 | BILLING | BILLING | HIGH | yes | yes | 459/42 | 1316 |
| 13 | BILLING | BILLING | MEDIUM | yes | yes | 450/42 | 983 |
| 14 | BILLING | BILLING | LOW | yes | yes | 451/33 | 1060 |
| 15 | HOWTO | HOWTO | LOW | yes | yes | 451/32 | 1210 |
| 16 | HOWTO | HOWTO | LOW | yes | yes | 449/45 | 933 |
| 17 | HOWTO | HOWTO | LOW | yes | yes | 457/37 | 1008 |
| 18 | OTHER | OTHER | LOW | yes | yes | 444/30 | 1026 |
| 19 | OTHER | OTHER | LOW | yes | yes | 444/41 | 954 |
| 20 | OTHER | OTHER | LOW | yes | yes | 446/37 | 1255 |
