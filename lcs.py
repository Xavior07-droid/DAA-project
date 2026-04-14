"""
Algorithm 1 — Longest Common Subsequence (LCS)
================================================
Purpose : Compute textual similarity between a resume and a job description.
Approach: Classic bottom-up DP.  We tokenise both texts into word lists,
          compute LCS length, then express it as a percentage of the longer
          sequence length (so shorter resumes aren't unfairly penalised).

Time  : O(m × n)   where m, n are token counts
Space : O(m × n)
"""

from __future__ import annotations
import re


# ─── helpers ────────────────────────────────────────────────────────────────

def _tokenise(text: str) -> list[str]:
    """
    Lower-case, strip punctuation, split into words.
    Returns a deduplicated *ordered* list so repeated filler words
    don't inflate the score.
    """
    words = re.findall(r'[a-zA-Z0-9#+.]+', text.lower())
    # keep order but remove exact duplicates
    seen, unique = set(), []
    for w in words:
        if w not in seen and len(w) > 2:   # skip tiny stop-words
            seen.add(w)
            unique.append(w)
    return unique


# ─── core DP ────────────────────────────────────────────────────────────────

def lcs_length(seq_a: list[str], seq_b: list[str]) -> int:
    """
    Standard bottom-up LCS DP.
    Returns the length of the longest common subsequence.
    """
    m, n = len(seq_a), len(seq_b)
    # dp[i][j] = LCS length of seq_a[:i] and seq_b[:j]
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if seq_a[i - 1] == seq_b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1       # extend common subseq
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])  # best of skip

    return dp[m][n]


def lcs_matched_tokens(seq_a: list[str], seq_b: list[str]) -> list[str]:
    """
    Backtrack through the DP table to recover the actual matched tokens.
    Used for keyword highlighting in the frontend.
    """
    m, n = len(seq_a), len(seq_b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if seq_a[i - 1] == seq_b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

    # backtrack
    matched, i, j = [], m, n
    while i > 0 and j > 0:
        if seq_a[i - 1] == seq_b[j - 1]:
            matched.append(seq_a[i - 1])
            i -= 1
            j -= 1
        elif dp[i - 1][j] > dp[i][j - 1]:
            i -= 1
        else:
            j -= 1

    return list(reversed(matched))


# ─── public API ─────────────────────────────────────────────────────────────

def compute_lcs_score(resume_text: str, job_description: str) -> dict:
    """
    Main entry point called by the analysis pipeline.

    Returns
    -------
    {
        "score"           : float   # 0–100 percentage
        "matched_keywords": list[str]
        "lcs_length"      : int
    }
    """
    resume_tokens = _tokenise(resume_text)
    jd_tokens     = _tokenise(job_description)

    if not resume_tokens or not jd_tokens:
        return {"score": 0.0, "matched_keywords": [], "lcs_length": 0}

    length  = lcs_length(resume_tokens, jd_tokens)
    matched = lcs_matched_tokens(resume_tokens, jd_tokens)

    # normalise against the JD length (what fraction of the JD does the resume cover?)
    score = round((length / max(len(jd_tokens), 1)) * 100, 2)
    score = min(score, 100.0)   # cap at 100

    return {
        "score"           : score,
        "matched_keywords": matched[:30],   # top 30 for display
        "lcs_length"      : length,
    }
