# Template Variable Mapping

HTML 模板中所有 `{{placeholder}}` 与 JSON 字段的对应关系。
`fill_template.py` 依据本文件逻辑展平嵌套 JSON。

---

## 顶层字段

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{title}}` | `data.title` |
| `{{subtitle}}` | `data.subtitle` |

---

## meta

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{date}}` | `data.meta.date` |
| `{{platform}}` | `data.meta.platform` |
| `{{sources}}` | `data.meta.sources` |
| `{{version}}` | `data.meta.version` |
| `{{agent_name}}` | `data.meta.agent_name` |
| `{{report_type}}` | `data.meta.report_type` |

---

## executive_summary

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{executive_summary}}` | `data.executive_summary.summary` |
| `{{opportunity}}` | `data.executive_summary.opportunity` |
| `{{risk}}` | `data.executive_summary.risk` |
| `{{action}}` | `data.executive_summary.action` |

---

## market_overview — metrics（数组，最多4条）

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{metric_1_name}}` | `data.market_overview.metrics[0].name` |
| `{{metric_1_value}}` | `data.market_overview.metrics[0].value` |
| `{{metric_1_desc}}` | `data.market_overview.metrics[0].desc` |
| `{{metric_2_name}}` | `data.market_overview.metrics[1].name` |
| `{{metric_2_value}}` | `data.market_overview.metrics[1].value` |
| `{{metric_2_desc}}` | `data.market_overview.metrics[1].desc` |
| `{{metric_3_name}}` | `data.market_overview.metrics[2].name` |
| `{{metric_3_value}}` | `data.market_overview.metrics[2].value` |
| `{{metric_3_desc}}` | `data.market_overview.metrics[2].desc` |
| `{{metric_4_name}}` | `data.market_overview.metrics[3].name` |
| `{{metric_4_value}}` | `data.market_overview.metrics[3].value` |
| `{{metric_4_desc}}` | `data.market_overview.metrics[3].desc` |

## market_overview — trend & implications

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{trend_summary}}` | `data.market_overview.trend_summary` |
| `{{marketing_implication_1}}` | `data.market_overview.marketing_implications[0]` |
| `{{marketing_implication_2}}` | `data.market_overview.marketing_implications[1]` |
| `{{marketing_implication_3}}` | `data.market_overview.marketing_implications[2]` |

---

## personas（数组，固定3张）

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{persona_1_name}}` | `data.personas[0].name` |
| `{{persona_1_profile}}` | `data.personas[0].profile` |
| `{{persona_1_pain}}` | `data.personas[0].pain` |
| `{{persona_1_content}}` | `data.personas[0].content_preference` |
| `{{persona_1_platform}}` | `data.personas[0].platform_preference` |
| `{{persona_1_scene}}` | `data.personas[0].trigger_scene` |
| `{{persona_1_strategy}}` | `data.personas[0].strategy` |
| `{{persona_2_name}}` | `data.personas[1].name` |
| `{{persona_2_profile}}` | `data.personas[1].profile` |
| `{{persona_2_pain}}` | `data.personas[1].pain` |
| `{{persona_2_content}}` | `data.personas[1].content_preference` |
| `{{persona_2_platform}}` | `data.personas[1].platform_preference` |
| `{{persona_2_scene}}` | `data.personas[1].trigger_scene` |
| `{{persona_2_strategy}}` | `data.personas[1].strategy` |
| `{{persona_3_name}}` | `data.personas[2].name` |
| `{{persona_3_profile}}` | `data.personas[2].profile` |
| `{{persona_3_pain}}` | `data.personas[2].pain` |
| `{{persona_3_content}}` | `data.personas[2].content_preference` |
| `{{persona_3_platform}}` | `data.personas[2].platform_preference` |
| `{{persona_3_scene}}` | `data.personas[2].trigger_scene` |
| `{{persona_3_strategy}}` | `data.personas[2].strategy` |

---

## content_opportunities — themes（数组，固定3条）

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{theme_1}}` | `data.content_opportunities.themes[0].theme` |
| `{{theme_1_need}}` | `data.content_opportunities.themes[0].need` |
| `{{theme_1_platform}}` | `data.content_opportunities.themes[0].platform` |
| `{{theme_1_format}}` | `data.content_opportunities.themes[0].format` |
| `{{theme_2}}` | `data.content_opportunities.themes[1].theme` |
| `{{theme_2_need}}` | `data.content_opportunities.themes[1].need` |
| `{{theme_2_platform}}` | `data.content_opportunities.themes[1].platform` |
| `{{theme_2_format}}` | `data.content_opportunities.themes[1].format` |
| `{{theme_3}}` | `data.content_opportunities.themes[2].theme` |
| `{{theme_3_need}}` | `data.content_opportunities.themes[2].need` |
| `{{theme_3_platform}}` | `data.content_opportunities.themes[2].platform` |
| `{{theme_3_format}}` | `data.content_opportunities.themes[2].format` |

## content_opportunities — viral_patterns & blue_ocean

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{viral_title_formula}}` | `data.content_opportunities.viral_patterns.high_click_title` |
| `{{save_formula}}` | `data.content_opportunities.viral_patterns.high_save_structure` |
| `{{conversion_formula}}` | `data.content_opportunities.viral_patterns.high_conversion_structure` |
| `{{blue_ocean_1}}` | `data.content_opportunities.blue_ocean_angles[0]` |
| `{{blue_ocean_2}}` | `data.content_opportunities.blue_ocean_angles[1]` |
| `{{blue_ocean_3}}` | `data.content_opportunities.blue_ocean_angles[2]` |

---

## competitor_marketing（数组，固定3条）

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{brand_1}}` | `data.competitor_marketing[0].brand` |
| `{{brand_1_platform}}` | `data.competitor_marketing[0].platform` |
| `{{brand_1_strategy}}` | `data.competitor_marketing[0].strategy` |
| `{{brand_1_effective}}` | `data.competitor_marketing[0].effective_move` |
| `{{brand_1_avoid}}` | `data.competitor_marketing[0].avoid_copying` |
| `{{brand_2}}` | `data.competitor_marketing[1].brand` |
| `{{brand_2_platform}}` | `data.competitor_marketing[1].platform` |
| `{{brand_2_strategy}}` | `data.competitor_marketing[1].strategy` |
| `{{brand_2_effective}}` | `data.competitor_marketing[1].effective_move` |
| `{{brand_2_avoid}}` | `data.competitor_marketing[1].avoid_copying` |
| `{{brand_3}}` | `data.competitor_marketing[2].brand` |
| `{{brand_3_platform}}` | `data.competitor_marketing[2].platform` |
| `{{brand_3_strategy}}` | `data.competitor_marketing[2].strategy` |
| `{{brand_3_effective}}` | `data.competitor_marketing[2].effective_move` |
| `{{brand_3_avoid}}` | `data.competitor_marketing[2].avoid_copying` |
| `{{competitor_marketing_conclusion}}` | `data.competitor_conclusion` |

---

## creator_strategy — rows（数组，固定3行）

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{creator_type_1}}` | `data.creator_strategy.rows[0].type` |
| `{{creator_size_1}}` | `data.creator_strategy.rows[0].size` |
| `{{creator_goal_1}}` | `data.creator_strategy.rows[0].goal` |
| `{{creator_way_1}}` | `data.creator_strategy.rows[0].cooperation` |
| `{{creator_budget_1}}` | `data.creator_strategy.rows[0].budget` |
| `{{creator_type_2}}` | `data.creator_strategy.rows[1].type` |
| `{{creator_size_2}}` | `data.creator_strategy.rows[1].size` |
| `{{creator_goal_2}}` | `data.creator_strategy.rows[1].goal` |
| `{{creator_way_2}}` | `data.creator_strategy.rows[1].cooperation` |
| `{{creator_budget_2}}` | `data.creator_strategy.rows[1].budget` |
| `{{creator_type_3}}` | `data.creator_strategy.rows[2].type` |
| `{{creator_size_3}}` | `data.creator_strategy.rows[2].size` |
| `{{creator_goal_3}}` | `data.creator_strategy.rows[2].goal` |
| `{{creator_way_3}}` | `data.creator_strategy.rows[2].cooperation` |
| `{{creator_budget_3}}` | `data.creator_strategy.rows[2].budget` |
| `{{creator_suggestion_1}}` | `data.creator_strategy.suggestions[0]` |
| `{{creator_suggestion_2}}` | `data.creator_strategy.suggestions[1]` |
| `{{creator_suggestion_3}}` | `data.creator_strategy.suggestions[2]` |

---

## priority_matrix（数组，固定4行）

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{action_1}}` | `data.priority_matrix[0].action` |
| `{{action_1_impact}}` | `data.priority_matrix[0].impact` |
| `{{action_1_difficulty}}` | `data.priority_matrix[0].difficulty` |
| `{{action_1_budget}}` | `data.priority_matrix[0].budget` |
| `{{action_1_note}}` | `data.priority_matrix[0].note` |
| `{{action_2}}` | `data.priority_matrix[1].action` |
| `{{action_2_impact}}` | `data.priority_matrix[1].impact` |
| `{{action_2_difficulty}}` | `data.priority_matrix[1].difficulty` |
| `{{action_2_budget}}` | `data.priority_matrix[1].budget` |
| `{{action_2_note}}` | `data.priority_matrix[1].note` |
| `{{action_3}}` | `data.priority_matrix[2].action` |
| `{{action_3_impact}}` | `data.priority_matrix[2].impact` |
| `{{action_3_difficulty}}` | `data.priority_matrix[2].difficulty` |
| `{{action_3_budget}}` | `data.priority_matrix[2].budget` |
| `{{action_3_note}}` | `data.priority_matrix[2].note` |
| `{{action_4}}` | `data.priority_matrix[3].action` |
| `{{action_4_impact}}` | `data.priority_matrix[3].impact` |
| `{{action_4_difficulty}}` | `data.priority_matrix[3].difficulty` |
| `{{action_4_budget}}` | `data.priority_matrix[3].budget` |
| `{{action_4_note}}` | `data.priority_matrix[3].note` |

> `priority` 字段（P1/P2/P3）由 `fill_template.py` 自动渲染为彩色 badge，无需模板变量。

---

## execution_plan

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{day_1_3_a}}` | `data.execution_plan.day_1_3[0]` |
| `{{day_1_3_b}}` | `data.execution_plan.day_1_3[1]` |
| `{{day_1_3_c}}` | `data.execution_plan.day_1_3[2]` |
| `{{day_4_7_a}}` | `data.execution_plan.day_4_7[0]` |
| `{{day_4_7_b}}` | `data.execution_plan.day_4_7[1]` |
| `{{day_4_7_c}}` | `data.execution_plan.day_4_7[2]` |
| `{{ongoing_a}}` | `data.execution_plan.ongoing[0]` |
| `{{ongoing_b}}` | `data.execution_plan.ongoing[1]` |
| `{{ongoing_c}}` | `data.execution_plan.ongoing[2]` |

---

## kpis（数组，固定3条）

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{kpi_1_name}}` | `data.kpis[0].name` |
| `{{kpi_1_def}}` | `data.kpis[0].definition` |
| `{{kpi_1_target}}` | `data.kpis[0].target` |
| `{{kpi_1_cycle}}` | `data.kpis[0].cycle` |
| `{{kpi_1_adjust}}` | `data.kpis[0].adjustment` |
| `{{kpi_2_name}}` | `data.kpis[1].name` |
| `{{kpi_2_def}}` | `data.kpis[1].definition` |
| `{{kpi_2_target}}` | `data.kpis[1].target` |
| `{{kpi_2_cycle}}` | `data.kpis[1].cycle` |
| `{{kpi_2_adjust}}` | `data.kpis[1].adjustment` |
| `{{kpi_3_name}}` | `data.kpis[2].name` |
| `{{kpi_3_def}}` | `data.kpis[2].definition` |
| `{{kpi_3_target}}` | `data.kpis[2].target` |
| `{{kpi_3_cycle}}` | `data.kpis[2].cycle` |
| `{{kpi_3_adjust}}` | `data.kpis[2].adjustment` |

---

## final_conclusion

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{final_top_1}}` | `data.final_conclusion.top_1` |
| `{{final_top_2}}` | `data.final_conclusion.top_2` |
| `{{final_top_3}}` | `data.final_conclusion.top_3` |
| `{{final_avoid_1}}` | `data.final_conclusion.avoid_1` |
| `{{final_avoid_2}}` | `data.final_conclusion.avoid_2` |
