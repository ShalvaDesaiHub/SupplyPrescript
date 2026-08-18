import { useEffect, useMemo, useState } from "react";
import {
  analyzeShipment,
  evaluate,
  executeDecision,
  getDecisions,
  getModelInfo,
  getROI,
  getShipments,
  retrain
} from "./api";
import {
  BarChart,
  Bar,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

function money(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0
  }).format(value || 0);
}

function riskLabel(probability) {
  if (probability >= 0.7) return "HIGH";
  if (probability >= 0.4) return "MEDIUM";
  return "LOW";
}

export default function App() {
  const [shipments, setShipments] = useState([]);
  const [selectedId, setSelectedId] = useState(1);
  const [analysis, setAnalysis] = useState(null);
  const [decisions, setDecisions] = useState([]);
  const [roi, setRoi] = useState(null);
  const [model, setModel] = useState(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  async function refresh() {
    const [s, d, r, m] = await Promise.all([
      getShipments(),
      getDecisions(),
      getROI(),
      getModelInfo()
    ]);
    setShipments(s);
    setDecisions(d);
    setRoi(r);
    setModel(m);
  }

  useEffect(() => {
    refresh().catch((e) => setMessage(e.message));
  }, []);

  const selectedShipment = useMemo(
    () => shipments.find((s) => s.id === Number(selectedId)),
    [shipments, selectedId]
  );

  async function runAnalysis() {
    setLoading(true);
    setMessage("");
    try {
      setAnalysis(await analyzeShipment(selectedId));
      await refresh();
    } catch (e) {
      setMessage(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function execute(action) {
    const predicted = analysis.recommendations.find((r) => r.action === action);
    const actualCost = Number(
      prompt(
        `Actual cost for ${action} (leave blank to use predicted ${money(predicted.predicted_cost)}):`,
        predicted.predicted_cost
      )
    );
    const actualDelay = Number(
      prompt(
        `Actual delay days (leave blank to use predicted ${predicted.predicted_delay_days}):`,
        predicted.predicted_delay_days
      )
    );

    try {
      await executeDecision(selectedId, {
        action,
        actual_cost: Number.isFinite(actualCost) ? actualCost : predicted.predicted_cost,
        actual_delay_days: Number.isFinite(actualDelay) ? actualDelay : predicted.predicted_delay_days
      });
      setMessage(`Decision executed: ${action}`);
      await refresh();
    } catch (e) {
      setMessage(e.message);
    }
  }

  async function runEvaluation() {
    try {
      const result = await evaluate();
      setMessage(
        `${result.evaluated_decisions.length} decision(s) evaluated` +
        (result.retrained ? " and model retrained." : ".")
      );
      await refresh();
    } catch (e) {
      setMessage(e.message);
    }
  }

  async function runRetrain() {
    try {
      const result = await retrain();
      setModel(result);
      setMessage("XGBoost model retrained successfully.");
    } catch (e) {
      setMessage(e.message);
    }
  }

  const chartData = analysis?.recommendations?.map((r) => ({
    name: r.action.replace(" ", "\n"),
    Cost: Math.round(r.predicted_cost),
    Delay: Number(r.predicted_delay_days.toFixed(1))
  })) || [];

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <div className="eyebrow">CLOSED-LOOP PRESCRIPTIVE ANALYTICS</div>
          <h1>Supply<span>Prescript</span></h1>
          <p>Predict risk. Prescribe action. Measure outcomes. Learn.</p>
        </div>
        <div className="model-pill">
          <span className="dot" />
          XGBoost {model?.accuracy ? `${(model.accuracy * 100).toFixed(1)}%` : "ready"}
        </div>
      </header>

      <main>
        {message && <div className="notice">{message}</div>}

        <section className="kpis">
          <div className="kpi"><small>SHIPMENTS</small><strong>{shipments.length}</strong><span>Operational queue</span></div>
          <div className="kpi"><small>EXECUTED</small><strong>{roi?.executed_decisions || 0}</strong><span>Write-back decisions</span></div>
          <div className="kpi"><small>SUCCESS RATE</small><strong>{roi?.success_rate || 0}%</strong><span>Positive outcomes</span></div>
          <div className="kpi"><small>AVG ROI</small><strong>{roi?.average_roi || 0}</strong><span>Closed-loop score</span></div>
        </section>

        <section className="workspace">
          <aside className="panel shipment-list">
            <div className="panel-title">
              <div><small>OPERATIONS</small><h2>Shipment Queue</h2></div>
            </div>
            <select value={selectedId} onChange={(e) => setSelectedId(e.target.value)}>
              {shipments.map((s) => (
                <option key={s.id} value={s.id}>
                  #{s.id} · {s.product} · {s.supplier}
                </option>
              ))}
            </select>

            {selectedShipment && (
              <div className="shipment-card">
                <div className="row"><span>Product</span><b>{selectedShipment.product}</b></div>
                <div className="row"><span>Supplier</span><b>{selectedShipment.supplier}</b></div>
                <div className="row"><span>Route</span><b>{selectedShipment.origin} → {selectedShipment.destination}</b></div>
                <div className="row"><span>Lead time</span><b>{selectedShipment.lead_time_days} days</b></div>
                <div className="row"><span>Inventory cover</span><b>{selectedShipment.inventory_days} days</b></div>
                <div className="row"><span>Criticality</span><b>{(selectedShipment.criticality * 100).toFixed(0)}%</b></div>
                <button className="primary" onClick={runAnalysis} disabled={loading}>
                  {loading ? "Analyzing..." : "Analyze Risk →"}
                </button>
              </div>
            )}
          </aside>

          <section className="panel main-panel">
            <div className="panel-title">
              <div><small>AI DECISION ENGINE</small><h2>Risk & Prescriptions</h2></div>
              {analysis && (
                <span className={`risk ${riskLabel(analysis.risk_probability).toLowerCase()}`}>
                  {riskLabel(analysis.risk_probability)} RISK
                </span>
              )}
            </div>

            {!analysis ? (
              <div className="empty">
                <div className="empty-icon">◎</div>
                <h3>Ready for analysis</h3>
                <p>Select a shipment and run the predictive + optimization pipeline.</p>
              </div>
            ) : (
              <>
                <div className="risk-summary">
                  <div><small>DELAY PROBABILITY</small><strong>{(analysis.risk_probability * 100).toFixed(1)}%</strong></div>
                  <div><small>EXPECTED DELAY</small><strong>{analysis.predicted_delay_days} days</strong></div>
                  <div><small>BASE SHIPMENT COST</small><strong>{money(selectedShipment.shipment_cost)}</strong></div>
                </div>

                <div className="recommendations">
                  {analysis.recommendations.map((r) => (
                    <article className={`recommendation ${r.rank === 1 ? "best" : ""}`} key={r.action}>
                      <div className="rec-head">
                        <span className="rank">0{r.rank}</span>
                        <div><small>OPTION {r.rank}</small><h3>{r.action}</h3></div>
                        {r.rank === 1 && <span className="best-tag">RECOMMENDED</span>}
                      </div>
                      <div className="rec-metrics">
                        <div><small>COST</small><b>{money(r.predicted_cost)}</b></div>
                        <div><small>DELAY</small><b>{r.predicted_delay_days}d</b></div>
                        <div><small>SCORE</small><b>{r.predicted_score}</b></div>
                      </div>
                      <p>{r.rationale}</p>
                      <button className="execute" onClick={() => execute(r.action)}>Execute Decision</button>
                    </article>
                  ))}
                </div>

                <div className="chart-panel">
                  <div><small>COST VS. SPEED TRADE-OFF</small><h3>Optimization Frontier</h3></div>
                  <ResponsiveContainer width="100%" height={260}>
                    <BarChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="Cost" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </>
            )}
          </section>
        </section>

        <section className="bottom-grid">
          <div className="panel">
            <div className="panel-title"><div><small>CLOSED LOOP</small><h2>Decision ROI</h2></div></div>
            <div className="roi-grid">
              <div><span>Evaluated</span><b>{roi?.evaluated_decisions || 0}</b></div>
              <div><span>Successful</span><b>{roi?.successful_decisions || 0}</b></div>
              <div><span>Predicted Cost</span><b>{money(roi?.total_predicted_cost)}</b></div>
              <div><span>Actual Cost</span><b>{money(roi?.total_actual_cost)}</b></div>
            </div>
            <button className="secondary" onClick={runEvaluation}>Evaluate Outcomes</button>
            <button className="ghost" onClick={runRetrain}>Retrain Model</button>
          </div>

          <div className="panel">
            <div className="panel-title"><div><small>AUDIT TRAIL</small><h2>Recent Decisions</h2></div></div>
            <div className="decision-table">
              {decisions.length === 0 ? <p className="muted">No decisions yet.</p> :
                decisions.slice(0, 6).map((d) => (
                  <div className="decision-row" key={d.id}>
                    <span>#{d.shipment_id}</span>
                    <b>{d.action}</b>
                    <span>{money(d.predicted_cost)}</span>
                    <span className={d.roi_score == null ? "pending" : d.roi_score >= 0.5 ? "positive" : "neutral"}>
                      {d.roi_score == null ? "Pending" : d.outcome}
                    </span>
                  </div>
                ))
              }
            </div>
          </div>
        </section>
      </main>

      <footer>
        <span>SupplyPrescript · Closed-loop Operations Research</span>
        <span>Local portfolio implementation</span>
      </footer>
    </div>
  );
}
