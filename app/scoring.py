"""ICP lead scoring: pure functions, no database, easy to unit-test.

Score out of 100:
    title          30   (decision-maker seniority)
    company size   30   (big enough to pay, not so big we are invisible)
    industry       25   (target industries)
    hiring signal  15   (hiring for sales = budget + growth pain)
Route: score >= 70 -> "sales", else "nurture".
"""

from dataclasses import dataclass, field

TARGET_INDUSTRIES = {"saas", "software", "technology", "fintech", "it services"}
ADJACENT_INDUSTRIES = {"marketing", "agency", "ecommerce", "e-commerce", "hr tech", "edtech"}

SENIOR_WORDS = ("founder", "ceo", "chief", "vp", "vice president", "head", "owner", "partner")
MID_WORDS = ("director", "manager", "lead")


@dataclass
class ScoreResult:
    total: int
    route: str
    breakdown: dict = field(default_factory=dict)
    reasons: list = field(default_factory=list)


def title_points(title: str) -> tuple[int, str]:
    t = (title or "").lower()
    if any(word in t for word in SENIOR_WORDS):
        return 30, "Senior decision-maker title (+30)"
    if any(word in t for word in MID_WORDS):
        return 20, "Mid-level title (+20)"
    return 5, "Junior/unknown title (+5)"


def company_size_points(size: int) -> tuple[int, str]:
    if 51 <= size <= 1000:
        return 30, "Company size 51-1000, ideal ICP (+30)"
    if 11 <= size <= 50:
        return 20, "Company size 11-50 (+20)"
    if 2 <= size <= 10:
        return 10, "Company size 2-10, small (+10)"
    if size > 1000:
        return 15, "Company size 1000+, enterprise slow cycle (+15)"
    return 5, "Company size unknown/tiny (+5)"


def industry_points(industry: str) -> tuple[int, str]:
    i = (industry or "").strip().lower()
    if i in TARGET_INDUSTRIES:
        return 25, f"Target industry '{industry}' (+25)"
    if i in ADJACENT_INDUSTRIES:
        return 15, f"Adjacent industry '{industry}' (+15)"
    if i:
        return 5, f"Non-target industry '{industry}' (+5)"
    return 0, "Industry unknown (+0)"


def hiring_points(hiring_signal: bool) -> tuple[int, str]:
    if hiring_signal:
        return 15, "Hiring signal present (+15)"
    return 0, "No hiring signal (+0)"


def score_lead(title: str, company_size: int, industry: str, hiring_signal: bool) -> ScoreResult:
    parts = {
        "title": title_points(title),
        "company_size": company_size_points(company_size),
        "industry": industry_points(industry),
        "hiring_signal": hiring_points(hiring_signal),
    }
    total = min(100, sum(points for points, _ in parts.values()))
    return ScoreResult(
        total=total,
        route="sales" if total >= 70 else "nurture",
        breakdown={name: points for name, (points, _) in parts.items()},
        reasons=[reason for _, reason in parts.values()],
    )
