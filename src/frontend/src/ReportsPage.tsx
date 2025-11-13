
import React, { useEffect, useState } from 'react';
function ChannelTable({data}){
  if(!data) return <div>Loading...</div>;
  return (
    <table className="min-w-full">
      <thead><tr><th>Channel</th><th>Total Sales</th><th>Total Revenue</th></tr></thead>
      <tbody>
        {data.map((r,i)=>(<tr key={i}><td>{r.channel}</td><td>{r.total_sales}</td><td>{r.total_revenue}</td></tr>))}
      </tbody>
    </table>
  );
}
export default function ReportsPage(){
  const [date,setDate] = useState('2025-09-12');
  const [daily,setDaily] = useState(null);
  useEffect(()=>{
    fetch(`http://localhost:4000/reports/daily?date=${date}`).then(r=>r.json()).then(setDaily).catch(console.error);
  },[date]);
  return (
    <div className="p-6">
      <h1 className="text-2xl mb-4">Daily Sales Report</h1>
      <input type="date" value={date} onChange={e=>setDate(e.target.value)} className="mb-4 p-2 border" />
      <ChannelTable data={daily} />
    </div>
  );
}
