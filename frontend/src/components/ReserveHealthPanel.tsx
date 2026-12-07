import { useState } from 'react'
import type {
  FundingBand,
  ReserveHealth,
  ReserveTextEvidence,
  UpcomingReserveComponent,
  YearlyReserveProjection,
} from '../api/types'
import { formatCount, formatPageList, formatUsd } from '../lib/format'
import { StatusLabel, type Tone } from './StatusLabel'
import './ReserveHealthPanel.css'

const BAND_META: Record<FundingBand, { label: string; range: string; tone: Tone }> = {
  weak: { label: 'Weak funding', range: '0–30%', tone: 'error' },
  fair: { label: 'Fair funding', range: '31–69%', tone: 'attention' },
  strong: { label: 'Strong funding', range: '70%+', tone: 'ok' },
}

const DEFAULT_UPCOMING_LIMIT = 6

interface ReserveHealthPanelProps {
  health: ReserveHealth
  headingId?: string
}

export function ReserveHealthPanel({
  health,
  headingId = 'reserve-health-title',
}: ReserveHealthPanelProps) {
  const [showAllUpcoming, setShowAllUpcoming] = useState(false)

  if (health.component_count === 0) {
    return null
  }

  const band = health.funding_band ? BAND_META[health.funding_band] : null
  const percentNumber = health.percent_funded ? Number(health.percent_funded) : null
  const barWidth =
    percentNumber !== null && Number.isFinite(percentNumber)
      ? Math.min(100, Math.max(0, percentNumber))
      : 0

  const gapNumber = health.monthly_contribution_gap
    ? Number(health.monthly_contribution_gap)
    : null
  const hasShortfall = gapNumber !== null && gapNumber > 0
  const hasSurplus = gapNumber !== null && gapNumber < 0

  const visibleUpcoming = showAllUpcoming
    ? health.upcoming_components
    : health.upcoming_components.slice(0, DEFAULT_UPCOMING_LIMIT)
  const hiddenUpcomingCount = Math.max(0, health.upcoming_components.length - visibleUpcoming.length)

  return (
    <section className="panel reserve-health" aria-labelledby={headingId}>
      <div className="panel__header">
        <div>
          <h2 id={headingId} className="panel__title">
            Reserve funding health
          </h2>
          <p className="panel__note">
            Source: <code className="endpoint">GET /documents/{health.document_id}/reserve-health</code>
          </p>
        </div>
        {band && (
          <StatusLabel tone={band.tone}>
            {band.label} ({band.range})
          </StatusLabel>
        )}
      </div>

      <div className="reserve-health__hero">
        <div className="reserve-health__ratio">
          <p className="reserve-health__eyebrow">Calculated percent funded</p>
          <p className="reserve-health__percent">
            {health.percent_funded !== null ? `${health.percent_funded}%` : 'Unavailable'}
          </p>
          <div className="funding-meter" aria-hidden="true">
            <div className="funding-meter__track">
              <div
                className={`funding-meter__fill funding-meter__fill--${health.funding_band ?? 'neutral'}`}
                style={{ width: `${barWidth}%` }}
              />
              <span className="funding-meter__mark" style={{ left: '30%' }} />
              <span className="funding-meter__mark" style={{ left: '70%' }} />
            </div>
            <div className="funding-meter__scale">
              <span>0%</span>
              <span>30% Weak</span>
              <span>70% Strong</span>
              <span>100%</span>
            </div>
          </div>
          <p className="reserve-health__caption">
            Calculated from {formatCount(health.parsed_balance_count, 'component row')} on{' '}
            {pageLabel(health.source_pages)}:{' '}
            <strong>{formatUsd(health.total_current_fund_balance)}</strong> current vs.{' '}
            <strong>{formatUsd(health.total_ideal_balance)}</strong> ideal balance.
            {health.skipped_balance_count > 0 && (
              <> ({formatCount(health.skipped_balance_count, 'row')} skipped for unparsed balances.)</>
            )}
          </p>
        </div>

        <div className="reserve-health__evidence-box">
          <p className="reserve-health__eyebrow">Study summary cross-check</p>
          {health.reported_percent_funded ? (
            <EvidenceFact
              label="Reported percent funded"
              evidence={health.reported_percent_funded}
            />
          ) : (
            <p className="reserve-health__muted">
              No summary “Percent funded” line was detected in the extracted page text.
            </p>
          )}
        </div>
      </div>

      <div className="reserve-health__cards">
        <article className="health-stat">
          <p className="health-stat__label">Current vs. ideal balance</p>
          <p className="health-stat__value">{formatUsd(health.total_current_fund_balance)}</p>
          <p className="health-stat__sub">
            Ideal: {formatUsd(health.total_ideal_balance)} · Replacement cost across{' '}
            {formatCount(health.component_count, 'component')}:{' '}
            {formatUsd(health.total_current_cost)}
          </p>
        </article>

        <article className="health-stat">
          <p className="health-stat__label">Monthly reserve contribution</p>
          {health.monthly_contribution_gap !== null && health.budgeted_monthly_contribution ? (
            <>
              <p
                className={`health-stat__value ${
                  hasShortfall
                    ? 'health-stat__value--attention'
                    : hasSurplus
                      ? 'health-stat__value--ok'
                      : ''
                }`}
              >
                {hasShortfall
                  ? `${formatUsd(health.monthly_contribution_gap)}/mo shortfall`
                  : hasSurplus
                    ? `${formatUsd(health.monthly_contribution_gap.replace(/^-/, ''))}/mo surplus`
                    : 'On target ($0 gap)'}
              </p>
              <p className="health-stat__sub">
                Budgeted{' '}
                <strong>{formatUsd(health.budgeted_monthly_contribution.value)}</strong> (p.{' '}
                {health.budgeted_monthly_contribution.page_number}) vs. recommended{' '}
                <strong>
                  {formatUsd(
                    health.recommended_monthly_contribution?.value ??
                      health.total_monthly_contribution,
                  )}
                </strong>
                {health.recommended_monthly_contribution
                  ? ` (p. ${health.recommended_monthly_contribution.page_number})`
                  : ' (component sum)'}
                {health.annual_contribution_gap && hasShortfall
                  ? ` · ${formatUsd(health.annual_contribution_gap)}/yr gap`
                  : ''}
              </p>
            </>
          ) : (
            <>
              <p className="health-stat__value">{formatUsd(health.total_monthly_contribution)}/mo</p>
              <p className="health-stat__sub">
                Sum of component monthly allocations. No budgeted contribution line found in PDF
                text.
              </p>
            </>
          )}
        </article>

        <article className="health-stat">
          <p className="health-stat__label">
            Due within {health.upcoming_horizon_years} fiscal years (RUL 0–
            {health.upcoming_horizon_years - 1})
          </p>
          <p className="health-stat__value">{formatUsd(health.upcoming_current_cost_total)}</p>
          <p className="health-stat__sub">
            {formatCount(health.upcoming_component_count, 'component')} in window
            {health.upcoming_nonzero_cost_count < health.upcoming_component_count
              ? ` (${health.upcoming_nonzero_cost_count} with reserve cost > $0)`
              : ''}
            .
            {health.yearly_projection_5yr_expenses !== null &&
              health.yearly_projection_page_number !== null && (
                <>
                  {' '}
                  Study yearly projection (p. {health.yearly_projection_page_number}):{' '}
                  <strong>{formatUsd(health.yearly_projection_5yr_expenses)}</strong>.
                </>
              )}
          </p>
        </article>
      </div>

      {(health.budgeted_monthly_contribution || health.recommended_monthly_contribution) && (
        <div className="reserve-health__quotes">
          {health.budgeted_monthly_contribution && (
            <EvidenceFact
              label="Budgeted evidence"
              evidence={health.budgeted_monthly_contribution}
            />
          )}
          {health.recommended_monthly_contribution && (
            <EvidenceFact
              label="Recommended evidence"
              evidence={health.recommended_monthly_contribution}
            />
          )}
        </div>
      )}

      {health.upcoming_components.length > 0 && (
        <div className="reserve-health__section">
          <div className="reserve-health__section-head">
            <div>
              <h3 className="reserve-health__subheading">
                Upcoming replacements (RUL 0–{health.upcoming_horizon_years - 1} years)
              </h3>
              <p className="reserve-health__muted">
                Today&apos;s estimated replacement cost from component rows. Rows with RUL 0 are due
                in the study&apos;s starting fiscal year.
                {health.upcoming_unparsed_rul_count > 0 && (
                  <>
                    {' '}
                    ({formatCount(health.upcoming_unparsed_rul_count, 'row')} had a non-numeric
                    RUL.)
                  </>
                )}
              </p>
            </div>
          </div>

          <div className="table-wrap">
            <table className="table upcoming-table">
              <caption className="sr-only">
                Components with remaining useful life between 0 and{' '}
                {health.upcoming_horizon_years - 1} years
              </caption>
              <thead>
                <tr>
                  <th scope="col">ID</th>
                  <th scope="col">Component</th>
                  <th scope="col">RUL</th>
                  <th scope="col" className="num">
                    Current cost
                  </th>
                  <th scope="col" className="num">
                    Current / Ideal balance
                  </th>
                  <th scope="col" className="num">
                    Source
                  </th>
                </tr>
              </thead>
              <tbody>
                {visibleUpcoming.map((item) => (
                  <UpcomingRow key={`${item.page_number}-${item.table_number}-${item.table_row_number}`} item={item} />
                ))}
              </tbody>
            </table>
          </div>

          {(hiddenUpcomingCount > 0 || showAllUpcoming) && (
            <div className="reserve-health__more">
              <button
                type="button"
                className="btn btn--secondary btn--sm"
                onClick={() => setShowAllUpcoming((prev) => !prev)}
              >
                {showAllUpcoming
                  ? 'Show fewer'
                  : `Show all ${health.upcoming_components.length} upcoming components`}
              </button>
            </div>
          )}
        </div>
      )}

      {health.yearly_projections.length >= 2 && health.yearly_projection_page_number !== null && (
        <CapitalPlanChart
          projections={health.yearly_projections}
          pageNumber={health.yearly_projection_page_number}
        />
      )}
    </section>
  )
}

function pageLabel(pages: number[]): string {
  if (pages.length === 0) return 'extracted pages'
  const prefix = pages.length === 1 ? 'page' : 'pages'
  return `${prefix} ${formatPageList(pages)}`
}

function EvidenceFact({
  label,
  evidence,
}: {
  label: string
  evidence: ReserveTextEvidence
}) {
  return (
    <div className="evidence-fact">
      <div className="evidence-fact__top">
        <span className="evidence-fact__label">{label}</span>
        <span className="evidence-fact__page">Page {evidence.page_number}</span>
      </div>
      <code className="evidence-fact__quote">{evidence.evidence_snippet}</code>
    </div>
  )
}

function UpcomingRow({ item }: { item: UpcomingReserveComponent }) {
  return (
    <tr>
      <td className="literal">{item.component_id}</td>
      <td className="upcoming-table__name">{item.component_name}</td>
      <td>
        <span className={item.rul_years === 0 ? 'rul-pill rul-pill--now' : 'rul-pill'}>
          {item.rul_years === 0 ? '0 yrs (Current FY)' : `${item.rul_years} yrs`}
        </span>
      </td>
      <td className="num literal">{formatUsd(item.current_cost_normalized)}</td>
      <td className="num">
        {item.current_fund_balance_normalized !== null && item.ideal_balance_normalized !== null ? (
          <>
            {formatUsd(item.current_fund_balance_normalized)}{' '}
            <span className="muted">/ {formatUsd(item.ideal_balance_normalized)}</span>
          </>
        ) : (
          <span className="muted">Not parsed</span>
        )}
      </td>
      <td className="num muted">
        p. {item.page_number}, row {item.table_row_number}
      </td>
    </tr>
  )
}

function CapitalPlanChart({
  projections,
  pageNumber,
}: {
  projections: YearlyReserveProjection[]
  pageNumber: number
}) {
  const [horizon, setHorizon] = useState<'10' | 'all'>(projections.length > 12 ? '10' : 'all')
  const [selectedIndex, setSelectedIndex] = useState(0)

  const slice = horizon === '10' ? projections.slice(0, 10) : projections
  const safeIndex = Math.min(selectedIndex, slice.length - 1)
  const active = slice[safeIndex]

  const expenses = slice.map((row) => Number(row.reserve_expenses) || 0)
  const peakExpense = Math.max(...expenses, 0)
  const maxExpense = Math.max(peakExpense, 1)
  const maxPct = Math.max(...slice.map((row) => row.beginning_percent_funded), 100)

  const chartWidth = 680
  const chartHeight = 190
  const padLeft = 10
  const padRight = 10
  const padTop = 16
  const padBottom = 28
  const plotWidth = chartWidth - padLeft - padRight
  const plotHeight = chartHeight - padTop - padBottom
  const slotWidth = plotWidth / slice.length
  const barWidth = Math.max(6, Math.min(34, slotWidth * 0.62))

  const linePoints = slice
    .map((row, idx) => {
      const x = padLeft + idx * slotWidth + slotWidth / 2
      const y = padTop + plotHeight - (row.beginning_percent_funded / maxPct) * plotHeight
      return `${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(' ')

  const strongThresholdY = padTop + plotHeight - (70 / maxPct) * plotHeight
  const labelStride = slice.length <= 12 ? 1 : 5

  return (
    <div className="reserve-health__section">
      <div className="reserve-health__section-head">
        <div>
          <h3 className="reserve-health__subheading">Projected reserve plan</h3>
          <p className="reserve-health__muted">
            Annual projected reserve expenses (bars) and starting % funded (line) from the study&apos;s
            Yearly Summary on page {pageNumber}.
          </p>
        </div>
        {projections.length > 10 && (
          <div className="chart-toggle" role="group" aria-label="Projection horizon">
            <button
              type="button"
              className={`btn btn--sm ${horizon === '10' ? 'btn--primary' : 'btn--secondary'}`}
              onClick={() => {
                setHorizon('10')
                setSelectedIndex(0)
              }}
            >
              First 10 years
            </button>
            <button
              type="button"
              className={`btn btn--sm ${horizon === 'all' ? 'btn--primary' : 'btn--secondary'}`}
              onClick={() => {
                setHorizon('all')
                setSelectedIndex(0)
              }}
            >
              All {projections.length} years
            </button>
          </div>
        )}
      </div>

      {active && (
        <dl className="chart-readout">
          <div className="chart-readout__item">
            <dt>Fiscal year</dt>
            <dd>{active.year}</dd>
          </div>
          <div className="chart-readout__item">
            <dt>Starting % funded</dt>
            <dd>{active.beginning_percent_funded}%</dd>
          </div>
          <div className="chart-readout__item">
            <dt>Reserve expenses</dt>
            <dd>{formatUsd(active.reserve_expenses)}</dd>
          </div>
          <div className="chart-readout__item">
            <dt>Annual contributions</dt>
            <dd>{formatUsd(active.reserve_contributions)}</dd>
          </div>
          <div className="chart-readout__item">
            <dt>Ending reserve balance</dt>
            <dd>{formatUsd(active.ending_reserve_balance)}</dd>
          </div>
        </dl>
      )}

      <div className="chart-wrap">
        <svg
          className="capital-chart"
          viewBox={`0 0 ${chartWidth} ${chartHeight}`}
          role="img"
          aria-label={`Projected reserve expenses and percent funded from ${slice[0]?.year} to ${slice[slice.length - 1]?.year}`}
        >
          <line
            x1={padLeft}
            y1={padTop + plotHeight}
            x2={chartWidth - padRight}
            y2={padTop + plotHeight}
            className="capital-chart__axis"
          />
          <line
            x1={padLeft}
            y1={strongThresholdY}
            x2={chartWidth - padRight}
            y2={strongThresholdY}
            className="capital-chart__threshold"
          />
          <text x={chartWidth - padRight} y={strongThresholdY - 4} textAnchor="end" className="capital-chart__threshold-label">
            70% funded
          </text>

          {slice.map((row, idx) => {
            const expense = Number(row.reserve_expenses) || 0
            const barHeight = expense > 0 ? Math.max(3, (expense / maxExpense) * plotHeight) : 0
            const x = padLeft + idx * slotWidth + (slotWidth - barWidth) / 2
            const y = padTop + plotHeight - barHeight
            const isSelected = idx === safeIndex
            const showLabel = idx % labelStride === 0 || idx === slice.length - 1

            return (
              <g
                key={row.year}
                className={isSelected ? 'capital-chart__group is-selected' : 'capital-chart__group'}
                tabIndex={0}
                onMouseEnter={() => setSelectedIndex(idx)}
                onFocus={() => setSelectedIndex(idx)}
                onClick={() => setSelectedIndex(idx)}
              >
                <rect
                  x={padLeft + idx * slotWidth}
                  y={padTop}
                  width={slotWidth}
                  height={plotHeight}
                  className="capital-chart__hit"
                />
                {barHeight > 0 && (
                  <rect
                    x={x}
                    y={y}
                    width={barWidth}
                    height={barHeight}
                    rx={2}
                    className="capital-chart__bar"
                  />
                )}
                {showLabel && (
                  <text
                    x={padLeft + idx * slotWidth + slotWidth / 2}
                    y={chartHeight - 8}
                    textAnchor="middle"
                    className="capital-chart__label"
                  >
                    {row.year}
                  </text>
                )}
              </g>
            )
          })}

          <polyline points={linePoints} className="capital-chart__line" />
          {slice.map((row, idx) => {
            const x = padLeft + idx * slotWidth + slotWidth / 2
            const y = padTop + plotHeight - (row.beginning_percent_funded / maxPct) * plotHeight
            return (
              <circle
                key={`pt-${row.year}`}
                cx={x}
                cy={y}
                r={idx === safeIndex ? 4 : 2.2}
                className={idx === safeIndex ? 'capital-chart__dot is-selected' : 'capital-chart__dot'}
              />
            )
          })}
        </svg>
      </div>
      <p className="chart-legend">
        <span className="chart-legend__item">
          <span className="chart-legend__swatch chart-legend__swatch--bar" aria-hidden="true" />
          Projected reserve expenses (peak {formatUsd(String(peakExpense))})
        </span>
        <span className="chart-legend__item">
          <span className="chart-legend__swatch chart-legend__swatch--line" aria-hidden="true" />
          Starting % funded (hover or select a year to inspect)
        </span>
      </p>
    </div>
  )
}
