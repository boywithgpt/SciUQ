# SciUQ

**Scientific Uncertainty Quantification | 科学计算不确定性量化**

A mathematics-driven, verifiable and reproducible framework for scientific uncertainty quantification.

> Status: research planning (Phase 0). No numerical algorithms have been implemented or qualified yet.

## Project objective / 研究目标

Develop a general-purpose, independently executable framework for quantifying uncertainty in scientific simulation outputs, understanding the limits of numerical and statistical estimates, and assessing their credibility using explicit assumptions and independent evidence.

SciUQ treats mathematics, numerical methods and documented evidence as the basis of scientific decisions. AI agents may assist literature research, software development and review, but are not part of the trusted numerical runtime.

## Core principles / 核心原则

- **Mathematics first:** define estimands, assumptions and error measures before computation.
- **Evidence based:** distinguish observations, assumptions, estimates and validated claims.
- **AI independent:** no LLM calls or agent decisions in the numerical core.
- **Reproducible:** record input provenance, configuration, random seed, code and environment versions.
- **Verification before release:** use analytical benchmarks, independent references and predeclared acceptance criteria.
- **Human accountability:** scientific assumptions and release decisions require human approval.

## Research scope / 研究范围

| Module | Scope | Status |
| --- | --- | --- |
| UQ-01 | Probability and uncertainty representation | Planned |
| UQ-02 | Forward uncertainty propagation | Planned |
| UQ-03 | Global sensitivity analysis | Planned |
| UQ-04 | Bayesian inference and diagnostics | Planned |
| UQ-05 | Surrogate models and numerical efficiency | Planned |
| UQ-06 | Verification, validation and credibility assessment | Planned |

A single deterministic result is not sufficient to establish its predictive uncertainty. Any probability statement is conditional on the stated model, evidence and input assumptions.

## Repository guide

- [Research roadmap](ROADMAP.md)
- [System architecture](docs/ARCHITECTURE.md)
- [Mathematical research protocol](docs/RESEARCH_PROTOCOL.md)
- [Algorithm verification record template](docs/ALGORITHM_RECORD.md)
- [AI research rules](AGENTS.md)
- [Contribution and review](CONTRIBUTING.md)
- [Data security](SECURITY.md)

## Current milestone

Establish mathematical requirements and a public, synthetic benchmark suite before implementing the numerical engine. The initial research scope is general-purpose mathematics and statistics. No proprietary data, restricted technical information or real-world safety claims are included.

## License

No license has been selected. Public visibility does not grant permission to reuse the code or documents beyond applicable law and platform terms.
