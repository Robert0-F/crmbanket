interface MetricBlockProps {
  label: string
  value: string
  delta?: string
  tone?: 'default' | 'positive' | 'negative'
}

export function MetricBlock({ label, value, delta, tone = 'default' }: MetricBlockProps) {
  const valueClass =
    tone === 'positive' ? 'value positive tabular' : tone === 'negative' ? 'value negative tabular' : 'value tabular'

  return (
    <div className="metric-block">
      <div className="label">{label}</div>
      <div className={valueClass}>{value}</div>
      {delta ? <div className="delta">{delta}</div> : null}
    </div>
  )
}
