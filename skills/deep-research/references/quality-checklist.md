# Quality Checklist — Agent C (审查)

Run this checklist against every report before delivery.
Mark each item: ✅ Pass | ❌ Fail (fix required) | ⚠️ Partial (note issue)

## Section Completeness

- [ ] Section 1: TL;DR has 3-5 sentences + conclusion table
- [ ] Section 2: Research angles defined, ≥3 angles listed
- [ ] Section 3: Market size with number + source; growth rate present
- [ ] Section 4: ≥3 named competitors (real products, not categories)
- [ ] Section 5: ≥2 personas, each with age/identity/pain/platform
- [ ] Section 6: ≥2 platforms covered; ≥3 content trends
- [ ] Section 7: ≥5 keywords; includes blue-ocean topics
- [ ] Section 8: 90-day action plan present; KOL matrix present
- [ ] Section 9: ≥5 sources listed with URLs; gaps documented

## Data Quality

- [ ] Every statistic has inline citation (来源：X)
- [ ] No placeholder data left unfilled (check for {KEYWORD} etc.)
- [ ] No made-up numbers (verify plausibility against known benchmarks)
- [ ] Competitor data includes pricing (even if approximate)
- [ ] At least 1 primary source (not just Wikipedia/general knowledge)

## Actionability

- [ ] Section 8 recommendations are specific (who does what, when)
- [ ] 90-day plan has measurable goals per phase
- [ ] KOC budget range is concrete ($X–$Y per creator)
- [ ] At least 1 "can implement this week" action identified

## China-Specific (if applicable)

- [ ] 小红书 or 抖音 mentioned if target market is China
- [ ] Chinese competitors included if market is China
- [ ] Regulatory risks mentioned if relevant (AIGC, healthcare, finance, etc.)

## Format

- [ ] All 9 sections present (even if marked 数据待补充)
- [ ] Tables are properly formatted (no broken markdown)
- [ ] Sources section is deduplicated
- [ ] Report has header with date, scope, version

## Auto-Fix Rules

If check fails:
1. **Missing statistic**: Search `{topic} statistics {year}` → add if found
2. **Missing competitor**: Search `{keyword} alternatives competitors` → add top result
3. **Missing persona**: Derive from competitor user descriptions in Section 4
4. **Vague recommendation**: Add "具体行动：[verb] [object] by [deadline]"
5. **Missing source**: Document as gap in Section 9, mark `[数据待补充]`
