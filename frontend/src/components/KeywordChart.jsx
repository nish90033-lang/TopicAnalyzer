import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Cell } from 'recharts';

export default function KeywordChart({ keywords }) {
  const data = [...keywords]
    .sort((a, b) => b.score - a.score)
    .slice(0, 10)
    .map((k) => ({ term: k.term, score: Math.round(k.score * 10) / 10 }));

  return (
    <div style={{ width: '100%', height: 280 }}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ left: 0, right: 16, top: 0, bottom: 0 }}>
          <XAxis type="number" hide />
          <YAxis
            type="category"
            dataKey="term"
            width={90}
            axisLine={false}
            tickLine={false}
            tick={{ fontSize: 12, fill: '#4b5563' }}
          />
          <Bar dataKey="score" radius={[0, 3, 3, 0]} barSize={14}>
            {data.map((_, index) => (
              <Cell key={index} fill="#111827" fillOpacity={1 - index * 0.06} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}