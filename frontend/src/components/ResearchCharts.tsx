import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { SkillRow } from '../api'
import { interval, skill } from '../data'

export function LinePlot({ label, data, xKey, xLabel, unit, series, reference }: {
  label: string
  data: Record<string, number | null>[]
  xKey: string
  xLabel: string
  unit: string
  series: { key: string; label: string; color?: string }[]
  reference?: { value: number; label: string }
}) {
  return <div className="chart" role="group" aria-label={label}>
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={data} margin={{ top: 24, right: 18, bottom: 22, left: 6 }}>
        <CartesianGrid vertical={false} stroke="#dce5e0" />
        <XAxis type="number" dataKey={xKey} domain={['dataMin', 'dataMax']} tick={{ fontSize: 11 }} allowDecimals={!xKey.includes('year')}
          label={{ value: xLabel, position: 'insideBottom', offset: -12 }} />
        <YAxis width={58} unit={unit ? ` ${unit}` : undefined} tick={{ fontSize: 11 }} />
        <Tooltip formatter={(value, name) => [unit ? `${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 3 })} ${unit}` : value, name]} />
        {series.length > 1 && <Legend verticalAlign="top" />}
        {reference && <ReferenceLine y={reference.value} stroke="#6b7c73" strokeDasharray="5 5" ifOverflow="extendDomain"
          label={{ value: reference.label, position: 'insideTopRight', fontSize: 11 }} />}
        {series.map(line => <Line key={line.key} type="linear" dataKey={line.key} name={line.label}
          stroke={line.color ?? '#2469a2'} strokeWidth={2} dot={false} activeDot={{ r: 4 }} isAnimationActive={false} />)}
      </LineChart>
    </ResponsiveContainer>
  </div>
}

export function SkillTable({ rows }: { rows: (SkillRow & { label: string })[] }) {
  if (!rows.length) return <p className="muted">No skill estimates are available.</p>
  const values = rows.flatMap(row => [row.skill, ...(row.ci ?? [])]).filter((value): value is number => value != null)
  const min = Math.min(0, ...values)
  const max = Math.max(0, ...values)
  const position = (value: number) => 4 + 92 * (max === min ? 0.5 : (value - min) / (max - min))
  const zero = position(0)
  return <div className="table-scroll"><table>
    <thead><tr><th scope="col">Group</th><th scope="col">Skill plot</th><th scope="col">Skill</th><th scope="col">95% CI</th></tr></thead>
    <tbody>{rows.map(row => <tr key={row.label}>
      <th scope="row">{row.label}</th>
      <td><div className="skill-track" aria-hidden="true">
        <span className="skill-zero" style={{ left: `${zero}%` }} />
        {row.skill != null && <span className="skill-bar"
          style={{ left: `${Math.min(zero, position(row.skill))}%`, width: `${Math.abs(position(row.skill) - zero)}%` }} />}
        {row.ci?.[0] != null && row.ci[1] != null && <span className="skill-ci"
          style={{ left: `${position(row.ci[0])}%`, width: `${position(row.ci[1]) - position(row.ci[0])}%` }} />}
      </div></td>
      <td>{skill(row.skill)}</td><td>{interval(row.ci)}</td>
    </tr>)}</tbody>
  </table></div>
}
