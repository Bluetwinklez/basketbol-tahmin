# US college basketball (men), retrospective

Protocol: docs/us-college.md. Run on 2027-01-01, 85 API calls.

- Serve bar: **passed** (enough games: yes, log loss beats baseline: yes, picks not below always home: yes)
- List bar: **passed** (completed picks: yes, recent picks: yes)
- Log loss, model minus baseline: -0.1212 [-0.1265, -0.1161]

| Games | n | Accuracy | Always home | Log loss | Baseline | Picks at 75% |
|---|---:|---:|---:|---:|---:|---:|
| Completed seasons | 28280 | 72.4% | 64.1% | 0.5318 | 0.6529 | 10451/12080 (86.5%) |
| 2020-21 | 3459 | 71.0% | 61.4% | 0.5536 | 0.6695 | 1332/1589 (83.8%) |
| 2021-22 | 4787 | 72.7% | 63.6% | 0.5275 | 0.6557 | 1777/2030 (87.5%) |
| 2022-23 | 4951 | 72.3% | 64.7% | 0.5386 | 0.6493 | 1774/2060 (86.1%) |
| 2023-24 | 4985 | 72.6% | 64.9% | 0.5352 | 0.6480 | 1803/2093 (86.1%) |
| 2024-25 | 5025 | 73.2% | 64.7% | 0.5188 | 0.6491 | 1830/2076 (88.2%) |
| 2025-26 | 5073 | 72.3% | 64.4% | 0.5237 | 0.6512 | 1935/2232 (86.7%) |
| 2026-27 | 2019 | 77.6% | 73.6% | 0.4467 | 0.5957 | 1081/1223 (88.4%) |
| december | 5444 | 74.8% | 69.8% | 0.4867 | 0.6179 | 2489/2796 (89.0%) |
| february | 8047 | 69.6% | 59.0% | 0.5707 | 0.6835 | 2353/2789 (84.4%) |
| january | 8340 | 69.7% | 58.6% | 0.5735 | 0.6869 | 2436/2913 (83.6%) |
| march and later | 2030 | 72.7% | 62.8% | 0.5433 | 0.6607 | 628/714 (88.0%) |
| november and earlier | 4419 | 79.8% | 77.5% | 0.4324 | 0.5728 | 2545/2868 (88.7%) |

| Minimum probability, completed seasons | Picks | Correct | 95% interval |
|---|---:|---:|---:|
| 75.0% | 12080 | 86.5% | 85.9% to 87.1% |
| 80.0% | 9149 | 89.8% | 89.2% to 90.4% |
| 85.0% | 6506 | 92.5% | 91.9% to 93.1% |

| Home probability | Games | Mean | Home wins |
|---|---:|---:|---:|
| 0.0% to 10.0% | 187 | 6.9% | 8.6% |
| 10.0% to 20.0% | 780 | 15.7% | 13.2% |
| 20.0% to 30.0% | 1537 | 25.5% | 25.9% |
| 30.0% to 40.0% | 2214 | 35.2% | 35.3% |
| 40.0% to 50.0% | 2988 | 45.2% | 46.1% |
| 50.0% to 60.0% | 3784 | 55.1% | 55.9% |
| 60.0% to 70.0% | 4236 | 65.0% | 64.1% |
| 70.0% to 80.0% | 4372 | 75.1% | 74.3% |
| 80.0% to 90.0% | 4208 | 84.9% | 85.4% |
| 90.0% to 100.0% | 3974 | 95.1% | 95.1% |

On 26728 games with both moneylines: model 72.0%, log loss 0.5387; market 73.0%, 0.5242. The lines are possibly closing lines, which flatters the market.

Neutral games not scored: 4461.
