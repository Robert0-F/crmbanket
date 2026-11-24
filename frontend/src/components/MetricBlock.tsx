interface MetricBlockProps {
  label: string
  value: string
  delta?: string
  tone?: 'default' | 'positive' | 'negative'
  hint?: string
}

export function MetricBlock({ label, value, delta, tone = 'default', hint }: MetricBlockProps) {
  const valueClass =
    tone === 'positive'
      ? 'value positive tabular'
      : tone === 'negative'
        ? 'value negative tabular'
        : 'value tabular'

  return (
    <div className="metric-block" title={hint}>
      <div className="label">{label}</div>
      <div className={valueClass}>{value}</div>
      {delta ? <div className="delta">{delta}</div> : null}
    </div>
  )
}
