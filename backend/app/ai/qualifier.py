from app.schemas.ai import ExtractedRequirements, QualificationResult


def qualify_lead(
    req: ExtractedRequirements,
    hot_threshold: int = 70,
    warm_threshold: int = 40,
) -> QualificationResult:
    """Calculate a transparent 0-100 lead score and Hot/Warm/Cold classification."""
    score = 0
    reasons: list[str] = []

    # 1. Service clarity (up to 20 pts)
    if req.service_type != "unknown":
        score += 20
        reasons.append(f"Clear service category identified ({req.service_type})")
    else:
        reasons.append("Service type not yet specified")

    # 2. Budget clarity & fit (up to 35 pts)
    if req.budget_inr is not None:
        if req.budget_inr >= 150_000:
            score += 35
            reasons.append(f"Strong project budget (₹{req.budget_inr:,.0f})")
        elif req.budget_inr >= 75_000:
            score += 25
            reasons.append(f"Viable MVP budget (₹{req.budget_inr:,.0f})")
        else:
            score += 12
            reasons.append(f"Limited budget stated (₹{req.budget_inr:,.0f})")
    else:
        reasons.append("Budget not yet provided")

    # 3. Timeline urgency (up to 15 pts)
    if req.timeline_weeks is not None:
        if req.timeline_weeks <= 12:
            score += 15
            reasons.append(f"Near-term launch timeline ({req.timeline})")
        else:
            score += 10
            reasons.append(f"Planned timeline provided ({req.timeline})")
    elif req.timeline:
        score += 10
        reasons.append(f"Timeline mentioned ({req.timeline})")
    else:
        reasons.append("Timeline not yet confirmed")

    # 4. Requirement specificity (up to 15 pts)
    feature_pts = min(15, len(req.key_features) * 5 + len(req.platform_targets) * 3)
    if feature_pts > 0:
        score += feature_pts
        reasons.append(f"Specific features/platforms listed ({len(req.key_features)} features)")

    # 5. Contact & decision readiness (up to 15 pts)
    contact_pts = 0
    if req.contact_email:
        contact_pts += 8
    if req.contact_phone:
        contact_pts += 7
    if req.contact_name and contact_pts == 0:
        contact_pts += 5
    if contact_pts > 0:
        score += min(15, contact_pts)
        reasons.append("Contact details provided for follow-up/booking")
    else:
        reasons.append("Contact details not yet captured")

    score = max(0, min(100, score))

    if score >= hot_threshold:
        temperature = "hot"
    elif score >= warm_threshold:
        temperature = "warm"
    else:
        temperature = "cold"

    if temperature == "hot":
        next_action = "offer_consultation" if (req.contact_email or req.contact_phone) else "ask_contact"
    elif req.budget_inr is None:
        next_action = "ask_budget"
    elif req.service_type == "unknown" or not req.key_features:
        next_action = "ask_requirements"
    elif not (req.contact_email or req.contact_phone):
        next_action = "ask_contact"
    else:
        next_action = "nurture_followup"

    return QualificationResult(
        score=score,
        temperature=temperature,
        reasons=reasons,
        score_reason="; ".join(reasons),
        next_best_action=next_action,
    )
