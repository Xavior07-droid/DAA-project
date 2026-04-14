"""
Algorithm 2 — Fractional Knapsack (Greedy)
===========================================
Purpose : Select the BEST subset of candidates that maximises overall
          "hiring value" given a fixed interview-slot budget (capacity).

Analogy : Each candidate is an "item":
            weight  = 1 interview slot consumed
            value   = composite hiring score (LCS + experience + CGPA)
          The "knapsack" holds at most `capacity` interview slots.

Why Fractional Knapsack?
  In the classic 0/1 variant we must take or leave an item whole.
  The fractional variant lets us take a "fraction" of an item — here we
  use it to break ties gracefully and produce a continuous ranking score
  rather than a binary in/out decision.

Greedy rule : Sort candidates by value-to-weight ratio (= composite score,
              since weight = 1 for all).  Pick greedily until capacity full.

Time : O(n log n)  due to sort
"""

from __future__ import annotations


# ─── value function ──────────────────────────────────────────────────────────

def _composite_score(
    lcs_score: float,
    experience_years: float,
    cgpa: float,
    *,
    w_lcs: float = 0.55,
    w_exp: float = 0.30,
    w_cgpa: float = 0.15,
) -> float:
    """
    Compute a normalised composite score in [0, 100].

    Weights (tunable):
        LCS match    55 % — primary signal (keyword / skill overlap)
        Experience   30 % — years normalised to [0,10] → [0,100]
        CGPA         15 % — normalised to [0,4.0] → [0,100]
    """
    exp_norm  = min(experience_years / 10.0, 1.0) * 100
    cgpa_norm = min(cgpa / 4.0, 1.0) * 100

    return round(
        w_lcs  * lcs_score
        + w_exp  * exp_norm
        + w_cgpa * cgpa_norm,
        2,
    )


# ─── knapsack ────────────────────────────────────────────────────────────────

def fractional_knapsack(
    candidates: list[dict],
    capacity: int,
) -> list[dict]:
    """
    Select top candidates using the Fractional Knapsack greedy strategy.

    Parameters
    ----------
    candidates : list of dicts, each containing:
        {
          "candidate_id"  : int,
          "name"          : str,
          "lcs_score"     : float,   # 0-100
          "experience"    : float,   # years
          "cgpa"          : float,   # 0-4.0
        }
    capacity   : int — maximum number of candidates to select (interview slots)

    Returns
    -------
    Sorted list of dicts, each enriched with:
        "composite_score" : float
        "knapsack_value"  : float   (== composite_score since weight=1)
        "selected"        : bool
        "rank"            : int
    """
    if not candidates:
        return []

    # Step 1 — compute composite score for each candidate
    enriched = []
    for c in candidates:
        score = _composite_score(
            lcs_score        = c.get("lcs_score", 0),
            experience_years = c.get("experience", 0),
            cgpa             = c.get("cgpa", 0),
        )
        enriched.append({**c, "composite_score": score, "knapsack_value": score})

    # Step 2 — sort by value/weight ratio descending (weight=1, so sort by score)
    enriched.sort(key=lambda x: x["composite_score"], reverse=True)

    # Step 3 — greedy fill: each candidate costs 1 slot
    selected_count = 0
    result = []
    for rank, candidate in enumerate(enriched, start=1):
        if selected_count < capacity:
            candidate["selected"] = True
            selected_count += 1
        else:
            candidate["selected"] = False
        candidate["rank"] = rank
        result.append(candidate)

    return result


# ─── public API ──────────────────────────────────────────────────────────────

def select_top_candidates(candidates: list[dict], top_n: int = 5) -> list[dict]:
    """
    Convenience wrapper used by the analysis pipeline.
    Returns ALL candidates ranked, with 'selected' flag set for top_n.
    """
    return fractional_knapsack(candidates, capacity=top_n)
