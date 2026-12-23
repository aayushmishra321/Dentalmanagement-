import { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { MessageSquare, Sparkles, Send, ShieldCheck } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import { api, ai, send, type Row } from "@/api/client";
import { Card, Badge } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Heading,
  ErrorMessage,
  Table,
  Empty,
  Form,
  options,
} from "@/components/Shared";
function Ask({
  onAsk,
  label = "Ask assistant",
}: {
  onAsk: (question: string) => Promise<void>;
  label?: string;
}) {
  const [question, setQuestion] = useState(""),
    [consent, setConsent] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>(null);
  return (
    <form
      className="form-grid"
      onSubmit={async (e) => {
        e.preventDefault();
        if (!consent || !question.trim()) return;
        setBusy(true);
        setError(null);
        try {
          await onAsk(question);
          setQuestion("");
        } catch (e) {
          setError(e);
        } finally {
          setBusy(false);
        }
      }}
    >
      <ErrorMessage error={error} />
      <label>
        Your question
        <textarea
          value={question}
          maxLength={1200}
          rows={3}
          placeholder="Type your question here…"
          required
          onChange={(e) => setQuestion(e.target.value)}
        />
      </label>
      <label className="flex! items-start gap-2 font-normal!">
        <input
          type="checkbox"
          required
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
        />
        I confirm my question contains no personal medical or identifying
        information.
      </label>
      <Button disabled={busy || !question.trim() || !consent} type="submit">
        <Send size={16} />
        {busy ? "Working…" : label}
      </Button>
    </form>
  );
}
export function Chat() {
  const q = useQuery({ queryKey: ["chat"], queryFn: () => api(ai("chat/")) });
  return (
    <div className="stack max-w-4xl">
      <Heading
        title="Clinic support"
        description="Ask questions about approved clinic knowledge. This assistant does not diagnose or prescribe."
      />
      <Card>
        <ErrorMessage error={q.error} />
        <div className="stack mb-5">
          {q.data?.history?.length ? (
            q.data.history.map((m: Row) => (
              <article key={m.id} className={"chat-message " + m.role}>
                <div className="flex items-center gap-2 font-semibold mb-2 text-sm">
                  {m.role === "assistant" ? (
                    <Sparkles size={16} />
                  ) : (
                    <MessageSquare size={16} />
                  )}{" "}
                  {m.role === "assistant" ? "Clinic assistant" : "You"}
                </div>
                <p>{m.content}</p>
                {m.citations?.length > 0 && (
                  <details className="mt-3 text-sm">
                    <summary className="cursor-pointer font-semibold">
                      Sources ({m.citations.length})
                    </summary>
                    <ul className="mt-2">
                      {m.citations.map((c: Row, i: number) => (
                        <li key={i} className="muted">
                          {c.source || c.title || JSON.stringify(c)}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </article>
            ))
          ) : (
            <Empty message="Ask about clinic hours, services, or appointment policies." />
          )}
        </div>
        <Ask
          onAsk={async (question) => {
            await send(ai("chat/"), { question, consent: true });
            await q.refetch();
          }}
          label="Send message"
        />
      </Card>
    </div>
  );
}
export function BookingAssistant() {
  const q = useQuery({
      queryKey: ["ai-upcoming"],
      queryFn: () => api(ai("appointments/")),
    }),
    [result, setResult] = useState<Row | null>(null),
    [error, setError] = useState<unknown>(null),
    [busy, setBusy] = useState(false);
  const client = useQueryClient();
  return (
    <div className="stack max-w-4xl">
      <Heading
        title="Appointment assistant"
        description="Search actual dentist data or propose a booking, reschedule or cancellation."
      />
      <Card>
        <Ask
          label="Ask scheduling assistant"
          onAsk={async (question) => {
            const res = await send(ai("appointments/"), {
              question,
              consent: true,
            });
            setResult(res.result);
          }}
        />
        {result && (
          <div className="notice mt-5">
            <p>{result.message}</p>
            {result.doctors && (
              <Table
                data={result.doctors}
                columns={[
                  { key: "doctor", label: "Dentist" },
                  { key: "identifier", label: "Identifier" },
                  { key: "fee", label: "Fee" },
                  {
                    key: "slots",
                    label: "Available slots",
                    render: (r) =>
                      Array.isArray(r.slots)
                        ? r.slots.join(", ")
                        : String(r.slots || ""),
                  },
                ]}
              />
            )}{" "}
            {result.appointments && (
              <Table
                data={result.appointments}
                columns={[
                  { key: "id", label: "Appointment" },
                  { key: "doctorname", label: "Doctor" },
                  { key: "appdate", label: "Date" },
                  { key: "apptime", label: "Time" },
                ]}
              />
            )}{" "}
            {result.proposal && (
              <div className="mt-4 flex gap-2">
                <Button
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      const res = await send(
                        ai("confirm/" + result.proposal + "/"),
                        { confirm: true },
                      );
                      setResult({ message: res.message });
                      await q.refetch();
                      await client.invalidateQueries({
                        queryKey: ["dashboard"],
                      });
                    } catch (e) {
                      setError(e);
                    } finally {
                      setBusy(false);
                    }
                  }}
                >
                  <ShieldCheck size={17} />
                  Confirm proposed action
                </Button>
                <Button variant="outline" onClick={() => setResult(null)}>
                  Decline
                </Button>
              </div>
            )}
          </div>
        )}
        <ErrorMessage error={error} />
      </Card>
      <Card>
        <h2 className="section-title mb-4">Your upcoming appointments</h2>
        <ErrorMessage error={q.error} />
        <Table
          data={q.data?.upcoming || []}
          columns={[
            { key: "id", label: "ID" },
            { key: "doctorname", label: "Dentist" },
            { key: "appdate", label: "Date" },
            { key: "apptime", label: "Time" },
          ]}
        />
      </Card>
    </div>
  );
}
export function Insights() {
  const q = useQuery({
      queryKey: ["ai-insights"],
      queryFn: () => api(ai("insights/")),
    }),
    [result, setResult] = useState<Row | null>(null),
    [risk, setRisk] = useState<Row | null>(null);
  const data = result || q.data?.result;
  return (
    <div className="stack">
      <Heading
        title="Clinic intelligence"
        description="Run approved analytics operations using recorded clinic data."
      />
      <ErrorMessage error={q.error} />
      <div className="columns">
        <Card>
          <h2 className="section-title mb-4">Analytics operation</h2>
          <Form
            fields={[
              {
                name: "operation",
                label: "Select report",
                options: [
                  ...Object.entries(q.data?.operations || {}).map(
                    ([value, label]) => ({ value, label: String(label) }),
                  ),
                  { value: "predict", label: "No-show risk evaluation" },
                ],
              },
            ]}
            submitLabel="Run analytics"
            onSubmit={async (d) => {
              const res = await send(ai("insights/"), d);
              setResult(res.result);
              setRisk(res.risk);
            }}
          />
        </Card>
        <Card>
          <h2 className="section-title mb-4">Ask a business question</h2>
          <Ask
            onAsk={async (question) => {
              const res = await send(ai("insights/"), {
                operation: "ask",
                question,
                consent: true,
              });
              setResult(res.result);
              setRisk(null);
            }}
          />
        </Card>
      </div>
      {data && (
        <Card>
          <h2 className="section-title">{data.title}</h2>
          <p className="muted mt-2">{data.note}</p>
          <div className="chart-box">
            <ResponsiveContainer>
              <BarChart data={data.rows || []}>
                <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#087d79" radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <Table
            data={data.rows || []}
            columns={[
              { key: "label", label: "Category" },
              { key: "value", label: "Recorded value" },
            ]}
          />
        </Card>
      )}
      {risk && (
        <Card>
          <h2 className="section-title">No-show prediction</h2>
          <p className="muted my-3">{risk.note}</p>
          <Table
            data={risk.rows || []}
            columns={[
              { key: "label", label: "Appointment" },
              { key: "value", label: "Estimated risk (%)" },
            ]}
          />
          {risk.metrics && (
            <pre className="overflow-auto text-xs mt-4">
              {JSON.stringify(risk.metrics, null, 2)}
            </pre>
          )}
        </Card>
      )}
    </div>
  );
}
export function Summary() {
  const { patient } = useParams(),
    q = useQuery({
      queryKey: ["summary", patient],
      queryFn: () =>
        api(ai("summary/" + encodeURIComponent(patient || "") + "/")),
    }),
    [synthetic, setSynthetic] = useState(false),
    [error, setError] = useState<unknown>(null),
    [busy, setBusy] = useState(false);
  return (
    <div className="stack max-w-4xl">
      <Heading
        title="Medical record summary"
        description="Review and confirm all generated content against the original records."
      />
      <ErrorMessage error={q.error || error} />
      {q.data && (
        <>
          <Card>
            <h2 className="section-title mb-4">{q.data.patient}</h2>
            {q.data.synthetic_enabled && (
              <label className="flex! gap-2 items-center mb-4">
                <input
                  type="checkbox"
                  checked={synthetic}
                  onChange={(e) => setSynthetic(e.target.checked)}
                />
                This patient is synthetic; allow Gemini generation.
              </label>
            )}
            <Button
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  await send(
                    ai("summary/" + encodeURIComponent(patient || "") + "/"),
                    { action: "generate", synthetic },
                  );
                  await q.refetch();
                } catch (e) {
                  setError(e);
                } finally {
                  setBusy(false);
                }
              }}
            >
              Generate draft
            </Button>
          </Card>
          {q.data.summaries?.map((s: Row) => (
            <Card key={s.id}>
              <Badge>
                {s.reviewed_at ? "Doctor-reviewed summary" : "Unreviewed draft"}
              </Badge>
              <p className="muted mt-2">{s.created_at}</p>
              {s.reviewed_at ? (
                <div className="whitespace-pre-wrap mt-4">{s.content}</div>
              ) : (
                <div className="mt-4">
                  <Form
                    fields={[
                      {
                        name: "content",
                        label: "Review and edit summary",
                        type: "textarea",
                        default: s.content,
                      },
                    ]}
                    submitLabel="Confirm doctor review"
                    onSubmit={async (data) => {
                      if (
                        !confirm(
                          "I confirm I have reviewed the draft against the original clinical records.",
                        )
                      )
                        return;
                      await send(
                        ai(
                          "summary/" + encodeURIComponent(patient || "") + "/",
                        ),
                        {
                          action: "review",
                          summary_id: s.id,
                          confirm: true,
                          ...data,
                        },
                      );
                      await q.refetch();
                    }}
                  />
                </div>
              )}
            </Card>
          ))}
        </>
      )}
    </div>
  );
}
