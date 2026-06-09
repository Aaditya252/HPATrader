import { useEffect, useState } from "react";

type RadarRow = {
  instrument_id: string;
  symbol: string;
  prs: number;
  phase: string;
  p_pump: number;
  tier: string;
  timing_phase: string;
  enter_long: boolean;
  safety_pass: boolean;
  liquidity_usd: number;
};

type Portfolio = {
  cash_usd: number;
  equity_usd: number;
  realized_pnl_usd: number;
  positions: number;
};

const API = import.meta.env.DEV ? "http://127.0.0.1:8080" : "";

export default function App() {
  const [rows, setRows] = useState<RadarRow[]>([]);
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [status, setStatus] = useState("Connecting…");
  const [live, setLive] = useState(false);

  useEffect(() => {
    const es = new EventSource(`${API}/radar/stream`);
    es.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        if (Array.isArray(data)) {
          setRows(data);
        } else if (data.radar) {
          setRows(data.radar);
          if (data.portfolio) setPortfolio(data.portfolio);
        }
        setLive(true);
        setStatus(`Live · ${new Date().toLocaleTimeString()}`);
      } catch {
        /* ignore */
      }
    };
    es.onerror = () => {
      setLive(false);
      fetch(`${API}/radar`)
        .then((r) => r.json())
        .then(setRows);
      fetch(`${API}/portfolio`)
        .then((r) => r.json())
        .then(setPortfolio);
      setStatus("Polling fallback");
    };
    fetch(`${API}/health`).then((r) => r.json()).then((h) => {
      setStatus(`Kafka: ${h.kafka} · Store: ${h.store}`);
    });
    return () => es.close();
  }, []);

  const startFeed = () =>
    fetch(`${API}/feed/start?source=dexscreener`, { method: "POST" }).then(() =>
      setStatus("Feed started")
    );

  return (
    <>
      <header>
        <h1>Pump Radar <span className="live">{live ? "● LIVE" : ""}</span></h1>
        <div className="stats">
          {portfolio && (
            <>
              <span>Equity <strong>${portfolio.equity_usd?.toLocaleString()}</strong></span>
              <span>Cash ${portfolio.cash_usd?.toLocaleString()}</span>
              <span>PnL <strong>${portfolio.realized_pnl_usd?.toLocaleString()}</strong></span>
              <span>Positions {portfolio.positions}</span>
            </>
          )}
          <span>{status}</span>
        </div>
        <button onClick={startFeed}>Start Dex Feed</button>
      </header>
      <div className="wrap">
        <table>
          <thead>
            <tr>
              <th>Symbol</th>
              <th>PRS</th>
              <th>Phase</th>
              <th>P(pump)</th>
              <th>Tier</th>
              <th>Timing</th>
              <th>Enter</th>
              <th>Safety</th>
              <th>Liquidity</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.instrument_id} className={r.tier === "T1" ? "tier1" : ""}>
                <td>{r.symbol}</td>
                <td className="hot">{r.prs.toFixed(1)}</td>
                <td>{r.phase}</td>
                <td>{(r.p_pump * 100).toFixed(1)}%</td>
                <td>{r.tier}</td>
                <td>{r.timing_phase}</td>
                <td className={r.enter_long ? "enter" : ""}>{r.enter_long ? "YES" : "—"}</td>
                <td className={r.safety_pass ? "" : "bad"}>{r.safety_pass ? "OK" : "FAIL"}</td>
                <td>${Math.round(r.liquidity_usd).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p style={{ color: "#8b949e" }}>Waiting for data… run feed/start</p>}
      </div>
    </>
  );
}
