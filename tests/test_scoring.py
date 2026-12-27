"""Scoring unit tests - bina server/database ke, sirf pure functions."""

from app.scoring import (
    company_size_points,
    hiring_points,
    industry_points,
    score_lead,
    title_points,
)


def test_title_points():
    assert title_points("Founder & CEO")[0] == 30
    assert title_points("VP Sales")[0] == 30
    assert title_points("Head of Growth")[0] == 30
    assert title_points("Sales Manager")[0] == 20
    assert title_points("Team Lead")[0] == 20
    assert title_points("Intern")[0] == 5
    assert title_points("")[0] == 5


def test_company_size_points():
    assert company_size_points(120)[0] == 30
    assert company_size_points(51)[0] == 30
    assert company_size_points(1000)[0] == 30
    assert company_size_points(50)[0] == 20
    assert company_size_points(5)[0] == 10
    assert company_size_points(5000)[0] == 15
    assert company_size_points(0)[0] == 5


def test_industry_points():
    assert industry_points("SaaS")[0] == 25
    assert industry_points(" fintech ")[0] == 25
    assert industry_points("Marketing")[0] == 15
    assert industry_points("Retail")[0] == 5
    assert industry_points("")[0] == 0


def test_hiring_points():
    assert hiring_points(True)[0] == 15
    assert hiring_points(False)[0] == 0


def test_score_lead_route_boundary():
    # 20 (manager) + 30 (size) + 5 (retail) + 15 (hiring) = 70 -> sales
    boundary = score_lead("Sales Manager", 100, "Retail", True)
    assert boundary.total == 70
    assert boundary.route == "sales"
    # Ek point kam hota to nurture - yahan hiring hata do: 55 -> nurture
    below = score_lead("Sales Manager", 100, "Retail", False)
    assert below.total == 55
    assert below.route == "nurture"
