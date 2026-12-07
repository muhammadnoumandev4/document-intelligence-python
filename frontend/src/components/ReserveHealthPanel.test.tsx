import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import type { ReserveHealth } from '../api/types'
import { ReserveHealthPanel } from './ReserveHealthPanel'

const sampleHealth: ReserveHealth = {
  document_id: 12,
  component_count: 25,
  parsed_balance_count: 25,
  skipped_balance_count: 0,
  source_pages: [10],
  total_current_cost: '12220876.00',
  total_ideal_balance: '6651449.00',
  total_current_fund_balance: '2833538.00',
  total_monthly_contribution: '53000.00',
  percent_funded: '42.6',
  funding_band: 'fair',
  reported_percent_funded: {
    value: '43',
    raw_value: '43%',
    page_number: 3,
    evidence_snippet: 'Percent Funded as of 7/1/2025 43%',
  },
  budgeted_monthly_contribution: {
    value: '22780.00',
    raw_value: '$22,780',
    page_number: 8,
    evidence_snippet: 'Budgeted Monthly Reserve Contribution $22,780',
  },
  recommended_monthly_contribution: {
    value: '53000.00',
    raw_value: '$53,000',
    page_number: 8,
    evidence_snippet: 'Recommended Monthly Reserve Contribution $53,000',
  },
  recommended_source: 'summary_text',
  monthly_contribution_gap: '30220.00',
  annual_contribution_gap: '362640.00',
  upcoming_horizon_years: 5,
  upcoming_component_count: 1,
  upcoming_nonzero_cost_count: 1,
  upcoming_current_cost_total: '290000.00',
  upcoming_unparsed_rul_count: 0,
  upcoming_components: [
    {
      component_id: '202',
      component_name: 'Building Trim - Repaint',
      ul_raw: '6',
      rul_years: 0,
      current_cost_raw: '$290,000',
      current_cost_normalized: '290000.00',
      ideal_balance_normalized: '290000.00',
      current_fund_balance_normalized: '290000.00',
      monthly_contribution_normalized: '6139.74',
      page_number: 10,
      table_number: 1,
      table_row_number: 6,
    },
  ],
  yearly_projection_page_number: 11,
  yearly_projection_5yr_expenses: '1126715.00',
  yearly_projections: [
    {
      year: 2026,
      beginning_fully_funded_balance: '6651449.00',
      beginning_reserve_balance: '2833538.00',
      beginning_percent_funded: 43,
      reserve_contributions: '636000.00',
      interest_income: '26916.00',
      reserve_expenses: '944425.00',
      ending_reserve_balance: '2552029.00',
      ending_fully_funded_balance: '6307979.00',
      page_number: 11,
      evidence_snippet: '2026 ...',
    },
    {
      year: 2027,
      beginning_fully_funded_balance: '6307979.00',
      beginning_reserve_balance: '2552029.00',
      beginning_percent_funded: 40,
      reserve_contributions: '663030.00',
      interest_income: '28968.00',
      reserve_expenses: '0.00',
      ending_reserve_balance: '3244027.00',
      ending_fully_funded_balance: '6939855.00',
      page_number: 11,
      evidence_snippet: '2027 ...',
    },
  ],
}

describe('ReserveHealthPanel', () => {
  it('renders percent funded, band label, contribution gap and evidence citations', () => {
    const html = renderToStaticMarkup(<ReserveHealthPanel health={sampleHealth} />)

    expect(html).toContain('42.6%')
    expect(html).toContain('Fair funding (31–69%)')
    expect(html).toContain('Percent Funded as of 7/1/2025 43%')
    expect(html).toContain('$30,220/mo shortfall')
    expect(html).toContain('$362,640/yr gap')
    expect(html).toContain('Building Trim - Repaint')
    expect(html).toContain('$1,126,715')
    expect(html).toContain('Projected reserve plan')
  })

  it('renders nothing when the document has no reserve components', () => {
    const html = renderToStaticMarkup(
      <ReserveHealthPanel
        health={{
          ...sampleHealth,
          component_count: 0,
          upcoming_components: [],
          yearly_projections: [],
        }}
      />,
    )
    expect(html).toBe('')
  })
})
