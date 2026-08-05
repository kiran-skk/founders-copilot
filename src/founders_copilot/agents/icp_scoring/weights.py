from typing import Final

from founders_copilot.agents.icp_scoring.schemas import DIMENSIONS

# docs/icp_scoring.md §3. Ordered by how directly each dimension is evidenced by
# upstream agent output — Willingness-to-Pay Proxy is weighted lowest *because*
# it's the least grounded (Pricing, the source of real WTP data, runs after ICP).
ICP_WEIGHTS: Final[dict[str, float]] = {
    "pain_intensity": 0.30,
    "product_fit": 0.25,
    "market_accessibility": 0.20,
    "competitive_whitespace": 0.15,
    "willingness_to_pay_proxy": 0.10,
}

assert set(ICP_WEIGHTS) == set(DIMENSIONS), "ICP_WEIGHTS must cover exactly the defined dimensions"
assert abs(sum(ICP_WEIGHTS.values()) - 1.0) < 1e-9, "ICP_WEIGHTS must sum to 1.0"
