import React, { useState } from "react";
import { createRoot } from "react-dom/client";

type Row = {
  id: number;
  variant: string;
  claim: string;
  evidence: string;
  flag: string;
  verdict: string;
};
const example = {
  source: "Returns are accepted within 30 days. Shipping is not free.",
  a: "Returns are accepted within 60 days. Shipping is free.",
  b: "Returns are accepted within 30 days. Shipping is not free.",
};

function App() {
  const [inputs, setInputs] = useState(example);
  const [rows, setRows] = useState<Row[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [history, setHistory] = useState(false);
  async function run(url: string, method: string, body?: unknown) {
    setBusy(true);
    setError("");
    try {
      const response = await fetch(url, {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!response.ok)
        throw Error(
          "Request failed. Check input length and server availability.",
        );
      const data = await response.json();
      if (method === "PATCH")
        setRows(
          rows.map((r) => (url === "/claims/" + r.id ? { ...r, ...data } : r)),
        );
      else {
        setHistory(method === "GET");
        setRows(data);
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  const field = (k: keyof typeof example, name: string) => (
    <label>
      {name}
      <textarea
        rows={3}
        maxLength={k === "source" ? 12000 : 3000}
        value={inputs[k]}
        disabled={busy}
        onChange={(e) => {
          setInputs({ ...inputs, [k]: e.target.value });
          setRows([]);
        }}
      />
    </label>
  );
  return (
    <>
      <header>
        ◈ InsightGuard AI
        <button disabled={busy} onClick={() => run("/claims", "GET")}>
          Recent reviews
        </button>
      </header>
      <h1>Compare two AI answers</h1>
      <p>
        Paste a source and two responses. Check each claim against the closest
        sentence.
      </p>
      {field("source", "Reference text")}
      <section>
        {field("a", "Response A")}
        {field("b", "Response B")}
      </section>
      <button
        disabled={busy || Object.values(inputs).some((x) => !x.trim())}
        onClick={() => run("/compare", "POST", inputs)}
      >
        Compare answers →
      </button>
      <small>
        Local demo · Claims and evidence are saved on this server. Use
        non-sensitive text. Flags indicate wording differences, not factual
        accuracy.
      </small>
      <p role="status">
        {error || (history && !rows.length ? "No recent reviews." : "")}
      </p>
      {!!rows.length && (
        <section>
          {["a", "b"].map((v) => {
            const group = rows.filter((r) => r.variant === v);
            return (
              <label key={v}>
                <h2>
                  {history ? "Recent " : ""}Response {v.toUpperCase()}
                </h2>
                <small>
                  {group.filter((r) => r.verdict === "supported").length}{" "}
                  supported ·{" "}
                  {group.filter((r) => r.verdict === "pending").length} pending
                  of {group.length}
                </small>
                {group.map((r) => (
                  <article key={r.id}>
                    <b>{r.flag}</b>
                    <div>{r.claim}</div>
                    <small>Source · {r.evidence}</small>
                    <select
                      aria-label={"Review claim " + r.id}
                      disabled={busy}
                      value={r.verdict}
                      onChange={(e) =>
                        run("/claims/" + r.id, "PATCH", {
                          verdict: e.target.value,
                        })
                      }
                    >
                      <option disabled value="pending">
                        Review claim
                      </option>
                      <option value="supported">Supported</option>
                      <option value="unsupported">Unsupported</option>
                      <option value="unclear">Unclear</option>
                    </select>
                  </article>
                ))}
              </label>
            );
          })}
        </section>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
