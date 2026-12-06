import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { yieldValue } from '../data'

type Yield = { label: string; value: number | null; color: string }

export default function YieldChart({ yields }: { yields: Yield[] }) {
  return <div className="chart" role="group" aria-label="Bar chart comparing trend, model estimate and observed yield in tonnes per hectare">
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={yields} margin={{ left: 0, right: 6, top: 22 }}>
        <CartesianGrid vertical={false} stroke="#dce5e0" />
        <XAxis dataKey="label" tick={{ fontSize: 10 }} interval={0} />
        <YAxis width={56} tick={{ fontSize: 11 }} label={{ value: 'Yield (t/ha)', angle: -90, position: 'insideLeft', fontSize: 11 }} />
        <Tooltip formatter={value => [`${value} t/ha`, 'Yield']} />
        <Bar dataKey="value" maxBarSize={54} isAnimationActive={false}>
          <LabelList dataKey="value" position="top" formatter={value => typeof value === 'number' ? yieldValue(value) : ''} />
          {yields.map(row => <Cell key={row.label} fill={row.color} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  </div>
}
