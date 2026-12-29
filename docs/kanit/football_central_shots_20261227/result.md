# Lagged central shot pace: completed historical pilot

Source: [Wyscout Events](https://doi.org/10.6084/m9.figshare.7770599) and [Pappalardo et al. 2019](https://doi.org/10.1038/s41597-019-0247-7), CC BY 4.0. Direct official download refused; public independent mirror commit bdf35deec5e62de68f55e96cf6d3a0954d24645a. All five actual SHA256 match LFS pointer. Geometric shot proxy, not xG. Source all 1826 ordered fixtures, dates and actual scores match archive; all 3652 team event observations valid. 761 / 909 training rows have three prior matches, all 917 holdouts eligible. Preregistered commit a2a56276d2e253f81ed37fa701c54fece75c0a8e before outcome calculation. No same-day or target event inputs.

| League | Variant | Correct/n | Accuracy | Brier | Log loss | Draw hits / actual |
|---|---|---:|---:|---:|---:|---:|
| all | raw | 496/917 | 54.09% | 0.579762 | 0.975114 | 0/226 |
| all | control | 489/917 | 53.33% | 0.582606 | 0.977941 | 1/226 |
| all | central_shots | 486/917 | 53.00% | 0.581448 | 0.976449 | 3/226 |
| EN1 | raw | 93/171 | 54.39% | 0.577854 | 0.972212 | 0/43 |
| EN1 | control | 91/171 | 53.22% | 0.580068 | 0.974389 | 0/43 |
| EN1 | central_shots | 94/171 | 54.97% | 0.576703 | 0.967891 | 1/43 |
| DE1 | raw | 76/153 | 49.67% | 0.599820 | 1.006990 | 0/38 |
| DE1 | control | 76/153 | 49.67% | 0.606910 | 1.016688 | 1/38 |
| DE1 | central_shots | 75/153 | 49.02% | 0.610343 | 1.022058 | 2/38 |
| ES1 | raw | 119/211 | 56.40% | 0.574174 | 0.965005 | 0/48 |
| ES1 | control | 118/211 | 55.92% | 0.572468 | 0.962565 | 0/48 |
| ES1 | central_shots | 117/211 | 55.45% | 0.571478 | 0.962434 | 0/48 |
| IT1 | raw | 110/192 | 57.29% | 0.558146 | 0.945967 | 0/43 |
| IT1 | control | 109/192 | 56.77% | 0.563061 | 0.950457 | 0/43 |
| IT1 | central_shots | 106/192 | 55.21% | 0.558529 | 0.945490 | 0/43 |
| FR1 | raw | 98/190 | 51.58% | 0.593378 | 0.992738 | 0/54 |
| FR1 | control | 95/190 | 50.00% | 0.596326 | 0.994787 | 0/54 |
| FR1 | central_shots | 94/190 | 49.47% | 0.596682 | 0.994273 | 0/54 |

Pooled paired day-block differences:
- accuracy: -0.003272, 95% interval -0.013275 to +0.007086.
- log_loss: -0.001493, 95% interval -0.006769 to +0.003569.
- brier: -0.001158, 95% interval -0.004397 to +0.001969.

The candidate loses three correct picks overall vs matched stack control (489→486/917); raw reference 496/917 is better still. Probabilities improve slightly vs control, but all intervals cross zero. England 94/171 vs control 91/171 and raw 93/171; only 1 of 43 draws picked correctly; no consistent cross-league gain. No promotion, no live-card or registered forecast changes. No claim of achieved 70%.

SHA256 result: 4b16d546e59b9883f1fdd34c174dfdca63171dd03d3d932d7a165c4c4c99f8ec; row hash 28d3e2e1498089398a5e7da054c2cb5d5ef42d4067fdbdf1a0b2d8edddef0d6d.
