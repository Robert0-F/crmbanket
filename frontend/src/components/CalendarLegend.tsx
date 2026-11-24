/** Status legend shown beside the month calendar. */
export function CalendarLegend() {
  return (
    <aside className="calendar-legend" aria-label="Обозначения календаря">
      <h3 className="calendar-legend-title">Как читать календарь</h3>
      <ul className="calendar-legend-list">
        <li>
          <span className="calendar-legend-swatch calendar-legend-swatch-booked" aria-hidden />
          <div>
            <strong>Зелёный</strong>
            <span>Подтверждено — событие закреплено</span>
          </div>
        </li>
        <li>
          <span className="calendar-legend-swatch calendar-legend-swatch-hold" aria-hidden />
          <div>
            <strong>Серый</strong>
            <span>Бронь — предварительный холд</span>
          </div>
        </li>
        <li>
          <span className="calendar-legend-swatch calendar-legend-swatch-free" aria-hidden />
          <div>
            <strong>Светлый</strong>
            <span>День свободен</span>
          </div>
        </li>
      </ul>
    </aside>
  )
}
