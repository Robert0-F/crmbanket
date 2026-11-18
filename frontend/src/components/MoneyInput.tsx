interface MoneyInputProps {
  id?: string
  value: string
  onChange: (value: string) => void
  invalid?: boolean
  placeholder?: string
  disabled?: boolean
}

export function MoneyInput({
  id,
  value,
  onChange,
  invalid,
  placeholder = '0',
  disabled,
}: MoneyInputProps) {
  return (
    <div className={invalid ? 'field invalid' : 'field'}>
      <div style={{ position: 'relative' }}>
        <input
          id={id}
          className="tabular"
          inputMode="decimal"
          value={value}
          placeholder={placeholder}
          disabled={disabled}
          onChange={(e) => onChange(e.target.value.replace(/[^\d.,]/g, ''))}
          style={{ width: '100%', paddingRight: 28 }}
        />
        <span
          style={{
            position: 'absolute',
            right: 10,
            top: '50%',
            transform: 'translateY(-50%)',
            color: 'var(--color-ink-faint)',
            fontSize: 'var(--text-sm)',
          }}
        >
          ₽
        </span>
      </div>
    </div>
  )
}
