import { PieChart, Pie, Cell, ResponsiveContainer } from 'recharts';

const COLORS = {
  Positive: '#059669',   
  Negative: '#dc2626',   
  Neutral: '#9ca3af',    
};

export default function SentimentChart({ positivePct, negativePct, neutralPct }) {
  const data = [
    { name: 'Positive', value: Math.round(positivePct) },
    { name: 'Negative', value: Math.round(negativePct) },
    { name: 'Neutral', value: Math.round(neutralPct) },
  ];

  return (
    <div className="flex items-center gap-8">
      <div style={{ width: 140, height: 140 }}>
        <ResponsiveContainer>
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              innerRadius={45}
              outerRadius={65}
              paddingAngle={2}
              stroke="none"
            >
              {data.map((entry) => (
                <Cell key={entry.name} fill={COLORS[entry.name]} />
              ))}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
      </div>

      <div className="space-y-2">
        {data.map((entry) => (
          <div key={entry.name} className="flex items-center gap-2 text-sm">
            <span
              className="w-2.5 h-2.5 rounded-full"
              style={{ backgroundColor: COLORS[entry.name] }}
            />
            <span className="text-gray-600">{entry.name}</span>
            <span className="font-medium text-gray-900">{entry.value}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}