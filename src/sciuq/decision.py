"""One prospective label, two exhaustive hypotheses, three reporting actions."""

from .discrete import Record, _population, exact, probability, two_groups


def _report(p, ranks, losses):
    if losses is None:
        return None
    correct, wrong, defer = losses
    risks = {}
    for action in ("between", "within"):
        risks[action] = sum(mass * (correct if action == rank else wrong)
                            for mass, rank in zip((p, 1 - p), ranks, strict=True))
    risks["defer"] = defer
    risk = min(risks.values())
    winners = [action for action, value in risks.items() if value == risk]
    if len(winners) > 1 and "defer" not in winners:
        raise ValueError("ties between reports alone are outside decision D")
    return dict(risks=risks, risk=risk, action="defer" if "defer" in winners else winners[0])


def decision(question: str, a: Record, b: Record, *, weights, prior=None,
             likelihood=None, losses=None, cost=None) -> dict:
    """Compare only. No default prior, likelihood, loss or acquisition cost.

    weights: w under H1, H2. prior: P(H1). likelihood: P(label A|Hi).
    losses: correct, wrong, defer. Labels use the two input condition IDs.
    """
    w1, w2 = map(probability, weights)
    base = two_groups(question, a, b)
    if losses is not None:
        losses = tuple(map(exact, losses))
        if len(losses) != 3 or min(losses) < 0:
            raise ValueError("expected three nonnegative losses")
    if cost is not None and exact(cost) < 0:
        raise ValueError("negative cost")
    if likelihood is not None:
        l1, l2 = map(probability, likelihood)
        likelihood = (l1, l2)
    inputs = dict(weights=(w1, w2), prior=prior, likelihood=likelihood, losses=losses, cost=cost)
    result = dict(question=question, conditional=base, hypotheses=None, inputs=inputs,
                  missing=tuple(k for k, v in inputs.items() if v is None),
                  prior_mean_between=None, mean_weight=None, between_at_mean=None,
                  current=None, labels=None, expected_risk=None, evsi=None,
                  net=None, consider=None)
    if base["sensitivity"] is None:
        return dict(result, status=base["status"])
    cases = tuple(_population(base, w) for w in (w1, w2))
    ranks = tuple(case["rank"] for case in cases)
    result["hypotheses"] = cases
    if set(ranks) != {"between", "within"}:
        return dict(result, status="outside_decision_D")
    result["status"] = "missing_evidence" if result["missing"] else "ok"
    if prior is None:
        return result
    p = probability(prior)
    mean_w = p * w1 + (1 - p) * w2
    plug_in = _population(base, mean_w)
    result.update(prior_mean_between=p * cases[0]["between"] + (1 - p) * cases[1]["between"],
                  mean_weight=mean_w, between_at_mean=plug_in["between"],
                  current=_report(p, ranks, losses))
    if likelihood is None:
        return result

    labels = {}
    expected = 0
    for label, q1, q2 in ((a.condition, l1, l2), (b.condition, 1 - l1, 1 - l2)):
        mass = p * q1 + (1 - p) * q2
        posterior = p * q1 / mass if mass else None
        report = _report(posterior, ranks, losses) if mass else None
        labels[label] = dict(probability=mass, posterior_h1=posterior, report=report)
        if report is not None:
            expected += mass * report["risk"]
    result["labels"] = labels
    if losses is not None:
        evsi = result["current"]["risk"] - expected
        result.update(expected_risk=expected, evsi=evsi)
        if cost is not None:
            net = evsi - cost
            result.update(net=net, consider=net > 0)
    return result
