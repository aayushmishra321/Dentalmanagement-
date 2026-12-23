import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, web, rest, send, rows, legacy, type Row } from "@/api/client";
import { useAuth } from "@/api/auth";
import { Card, Badge } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Heading,
  ErrorMessage,
  Loading,
  Table,
  Empty,
  Form,
  FormPage,
  options,
  Status,
  type Field,
} from "@/components/Shared";
import { ResourcePage } from "./Portal";
const enc = encodeURIComponent;
export function MedicalRecords() {
  const auth = useAuth(),
    q = useQuery({
      queryKey: ["records"],
      queryFn: () => api(rest("medical-records/")),
    }),
    allergies = useQuery({
      queryKey: ["allergies"],
      queryFn: () => api(rest("allergies/")),
    });
  return (
    <div className="stack">
      <Heading
        title="Medical records"
        description="Authorized clinical records and recorded allergies."
        action={
          auth.session?.user?.role === "doctor" ? (
            <Button asChild>
              <Link to="/doctor/schedule">Select patient from schedule</Link>
            </Button>
          ) : undefined
        }
      />
      <ErrorMessage error={q.error || allergies.error} />
      {q.isLoading ? (
        <Loading />
      ) : (
        <div className="stack">
          {rows(q.data).map((r) => (
            <Card key={r.id}>
              <div className="flex flex-wrap justify-between gap-3">
                <h2 className="section-title">
                  {r.procedure_type || "Clinical record"}
                </h2>
                <Badge>{String(r.created_at).slice(0, 10)}</Badge>
              </div>
              <p className="muted mt-2">
                Dr. {r.doctor_name} · {r.patient_name}
              </p>
              <div className="columns mt-5">
                {[
                  ["Diagnosis", r.diagnosis],
                  ["Treatment", r.treatment_provided],
                  ["Medications", r.medications],
                  ["Notes", r.notes],
                  ["Follow-up", r.follow_up_date],
                ]
                  .filter(([, v]) => v)
                  .map(([k, v]) => (
                    <div key={String(k)}>
                      <strong className="text-sm">{k}</strong>
                      <p className="muted whitespace-pre-line mt-1">{v}</p>
                    </div>
                  ))}
              </div>
              {r.images?.length > 0 && (
                <div className="flex flex-wrap gap-2 mt-5">
                  {r.images.map((image: Row) => (
                    <Button key={image.id} asChild variant="outline" size="sm">
                      <a href={image.image} target="_blank" rel="noreferrer">
                        View attachment {image.id}
                      </a>
                    </Button>
                  ))}
                </div>
              )}
            </Card>
          ))}
          {!rows(q.data).length && (
            <Card>
              <Empty message="No medical records yet." />
            </Card>
          )}
        </div>
      )}
      <Card>
        <h2 className="section-title mb-4">Patient allergies</h2>
        <Table
          data={rows(allergies.data)}
          columns={[
            { key: "allergy_name", label: "Allergy" },
            { key: "severity", label: "Severity" },
            { key: "notes", label: "Notes" },
          ]}
        />
        {auth.session?.user?.role === "patient" && (
          <div className="max-w-md mt-5">
            <Form
              fields={[
                { name: "allergy_name", label: "Allergy" },
                {
                  name: "severity",
                  label: "Severity",
                  options: options(["mild", "moderate", "severe"]),
                },
                {
                  name: "notes",
                  label: "Notes",
                  type: "textarea",
                  required: false,
                },
              ]}
              submitLabel="Add allergy"
              onSubmit={async (data) => {
                await send(rest("allergies/"), data);
                void allergies.refetch();
              }}
            />
          </div>
        )}
      </Card>
    </div>
  );
}
export function AddRecord() {
  const { patient } = useParams(),
    navigate = useNavigate(),
    [files, setFiles] = useState<File[]>([]);
  return (
    <div className="stack max-w-2xl">
      <Heading
        title="Add medical record"
        description="Attach clinical images and document findings for the selected patient."
      />
      <Card>
        <Form
          fields={[
            { name: "diagnosis", label: "Diagnosis", type: "textarea" },
            {
              name: "treatment_provided",
              label: "Treatment provided",
              type: "textarea",
            },
            {
              name: "medications",
              label: "Medications",
              type: "textarea",
              required: false,
            },
            {
              name: "notes",
              label: "Clinical notes",
              type: "textarea",
              required: false,
            },
            { name: "teeth_treated", label: "Teeth treated", required: false },
            {
              name: "procedure_type",
              label: "Procedure type",
              required: false,
            },
            {
              name: "follow_up_date",
              label: "Follow-up date",
              type: "date",
              required: false,
            },
          ]}
          submitLabel="Save medical record"
          onSubmit={async (d) => {
            const body = new FormData();
            Object.entries(d).forEach(([k, v]) => body.append(k, v));
            body.append("follow_up_required", String(!!d.follow_up_date));
            files.forEach((f) => body.append("images", f));
            await api(web("medical-record/" + enc(patient || "") + "/"), {
              method: "POST",
              body,
            });
            navigate("/doctor/medical-records");
          }}
        >
          <label>
            Medical images (up to 5)
            <input
              type="file"
              accept="image/*"
              multiple
              onChange={(e) => setFiles(Array.from(e.target.files || []))}
            />
          </label>
        </Form>
      </Card>
    </div>
  );
}
export function Treatments() {
  return (
    <ResourcePage
      title="Treatment plans"
      description="Track sessions and progress."
      endpoint={rest("treatment-plans/")}
      columns={[
        { key: "title", label: "Plan" },
        { key: "patient_name", label: "Patient" },
        { key: "doctor_name", label: "Dentist" },
        {
          key: "progress_percentage",
          label: "Progress",
          render: (r) => <span>{Math.round(r.progress_percentage || 0)}%</span>,
        },
        { key: "total_cost", label: "Total cost" },
      ]}
      actions={(r) => (
        <Button asChild variant="outline" size="sm">
          <Link to={"/treatment-plans/" + r.id}>View plan</Link>
        </Button>
      )}
    />
  );
}
export function NewTreatment() {
  const { patient } = useParams(),
    navigate = useNavigate();
  return (
    <FormPage
      title="Create treatment plan"
      fields={[
        { name: "title", label: "Title" },
        {
          name: "description",
          label: "Treatment description",
          type: "textarea",
        },
        {
          name: "total_sessions",
          label: "Total sessions",
          type: "number",
          min: "1",
          max: "100",
        },
        { name: "start_date", label: "Start date", type: "date" },
        {
          name: "estimated_end_date",
          label: "Estimated end date",
          type: "date",
        },
        {
          name: "total_cost",
          label: "Total cost (₹)",
          type: "number",
          min: "0",
        },
      ]}
      submitLabel="Create plan"
      onSubmit={async (data) => {
        const res = await send(
          web("treatment-plan/" + enc(patient || "") + "/"),
          data,
        );
        navigate("/treatment-plans/" + res.id);
      }}
    />
  );
}
export function TreatmentDetail() {
  const { id } = useParams(),
    user = useAuth().session?.user,
    q = useQuery({
      queryKey: ["treatment-plan", id],
      queryFn: () => api(rest("treatment-plans/" + id + "/")),
    }),
    [error, setError] = useState<unknown>(null);
  return (
    <div className="stack">
      <ErrorMessage error={error || q.error} />
      {q.data && (
        <>
          <Heading title={q.data.title} description={q.data.description} />
          <Card>
            <p className="muted">
              {q.data.completed_sessions} of {q.data.total_sessions} sessions
            </p>
            <progress
              className="w-full mt-3"
              value={q.data.completed_sessions}
              max={q.data.total_sessions}
            />
            <p className="mt-3 font-semibold">
              ₹{q.data.total_cost} total · ₹{q.data.paid_amount} paid
            </p>
          </Card>
          <Card>
            <h2 className="section-title mb-4">Sessions</h2>
            <Table
              data={q.data.sessions || []}
              columns={[
                { key: "session_number", label: "Session" },
                { key: "scheduled_date", label: "Date" },
                { key: "scheduled_time", label: "Time" },
                {
                  key: "status",
                  label: "Status",
                  render: (r) => <Status value={r.status} />,
                },
                { key: "notes", label: "Notes" },
              ]}
              actions={
                user?.role === "doctor"
                  ? (r) => (
                      <Button asChild variant="outline" size="sm">
                        <Link to={"/doctor/treatment-session/" + r.id}>
                          Edit session
                        </Link>
                      </Button>
                    )
                  : undefined
              }
            />
          </Card>
        </>
      )}
    </div>
  );
}
export function EditSession() {
  const { id } = useParams(),
    navigate = useNavigate(),
    q = useQuery({
      queryKey: ["treatment-session", id],
      queryFn: () => api(rest("treatment-sessions/" + id + "/")),
    });
  return (
    <div className="stack">
      <ErrorMessage error={q.error} />
      {q.data && (
        <FormPage
          title={"Edit session " + q.data.session_number}
          fields={[
            {
              name: "status",
              label: "Status",
              options: options([
                "pending",
                "scheduled",
                "completed",
                "cancelled",
              ]),
              default: q.data.status,
            },
            {
              name: "scheduled_date",
              label: "Date",
              type: "date",
              default: q.data.scheduled_date || "",
              required: false,
            },
            {
              name: "scheduled_time",
              label: "Time",
              default: q.data.scheduled_time || "",
              required: false,
            },
            {
              name: "notes",
              label: "Notes",
              type: "textarea",
              default: q.data.notes || "",
              required: false,
            },
          ]}
          onSubmit={async (data) => {
            await send(
              web("treatment-session/" + id + "/"),
              {
                ...data,
                scheduled_date: data.scheduled_date || null,
                scheduled_time: data.scheduled_time || null,
              },
              "PATCH",
            );
            navigate("/treatment-plans/" + q.data?.treatment_plan);
          }}
        />
      )}
    </div>
  );
}
export function PaymentPage() {
  const { appointment } = useParams(),
    navigate = useNavigate(),
    q = useQuery({
      queryKey: ["payment-appointment", appointment],
      queryFn: () => api(rest("appointments/" + appointment + "/")),
    });
  return (
    <div className="stack max-w-xl">
      <Heading
        title="Payment"
        description="Payment confirmation is verified by the backend."
      />
      <ErrorMessage error={q.error} />
      {q.data && (
        <Card>
          <p className="muted">
            Dr. {q.data.doctorname} · {q.data.appdate}
          </p>
          <p className="metric-value">₹{q.data.consultationfee}</p>
          <Form
            fields={[
              {
                name: "method",
                label: "Payment method",
                options: [
                  { value: "cash", label: "Cash at clinic" },
                  { value: "online", label: "Stripe secure checkout" },
                ],
              },
            ]}
            submitLabel="Continue to payment"
            onSubmit={async (data) => {
              const res = await send(
                web("checkout/" + appointment + "/"),
                data,
              );
              if (res.checkout_url) location.assign(res.checkout_url);
              else navigate("/patient/payment-status/" + res.payment.id);
            }}
          />
        </Card>
      )}
    </div>
  );
}
export function PaymentStatus() {
  const { payment } = useParams(),
    q = useQuery({
      queryKey: ["payment", payment],
      queryFn: () => api(rest("payments/" + payment + "/")),
      refetchInterval: 4000,
    });
  return (
    <div className="stack max-w-xl">
      <Heading title="Payment status" />
      <ErrorMessage error={q.error} />
      {q.data && (
        <Card>
          <Status value={q.data.payment_status} />
          <p className="metric-value">₹{q.data.amount}</p>
          <p className="muted">
            {q.data.verified_at
              ? "Verified by the clinic or payment provider."
              : "Awaiting payment verification."}
          </p>
          {q.data.verified_at && q.data.payment_status === "completed" && (
            <Button className="mt-4" asChild>
              <a href={legacy("/download-invoice/" + payment + "/")}>
                Download invoice
              </a>
            </Button>
          )}
          <Button className="mt-4" variant="outline" asChild>
            <Link to="/payments">Payment history</Link>
          </Button>
        </Card>
      )}
    </div>
  );
}
export function Payments() {
  const user = useAuth().session?.user;
  return (
    <ResourcePage
      title="Payment history"
      description="Recorded payments with server-verified status."
      endpoint={rest("payments/")}
      columns={[
        { key: "doctor_name", label: "Dentist" },
        { key: "patient_name", label: "Patient" },
        { key: "amount", label: "Amount", render: (r) => "₹" + r.amount },
        {
          key: "payment_status",
          label: "Status",
          render: (r) => (
            <Status
              value={
                r.payment_status === "completed" && !r.verified_at
                  ? "Requires verification"
                  : r.payment_status
              }
            />
          ),
        },
        { key: "payment_date", label: "Date" },
      ]}
      actions={(r) =>
        user?.role === "patient" &&
        r.verified_at &&
        r.payment_status === "completed" ? (
          <Button size="sm" variant="outline" asChild>
            <a href={legacy("/download-invoice/" + r.id + "/")}>Invoice</a>
          </Button>
        ) : null
      }
    />
  );
}
export function Notifications() {
  const q = useQuery({
      queryKey: ["notifications"],
      queryFn: () => api(rest("notifications/")),
    }),
    [error, setError] = useState<unknown>(null);
  async function mark(id: number) {
    try {
      await send(rest("notifications/" + id + "/"), { is_read: true }, "PATCH");
      void q.refetch();
    } catch (e) {
      setError(e);
    }
  }
  return (
    <div className="stack">
      <Heading
        title="Notifications"
        description="Clinic updates and reminders."
        action={
          <Button
            variant="outline"
            disabled={!rows(q.data).some((n) => !n.is_read)}
            onClick={async () => {
              for (const item of rows(q.data).filter((n) => !n.is_read))
                await mark(item.id);
            }}
          >
            Mark all read
          </Button>
        }
      />
      <ErrorMessage error={q.error || error} />
      <Card>
        <Table
          data={rows(q.data)}
          columns={[
            { key: "title", label: "Notification" },
            { key: "message", label: "Message" },
            { key: "created_at", label: "Date" },
            {
              key: "is_read",
              label: "Status",
              render: (r) => <Status value={r.is_read ? "Read" : "Unread"} />,
            },
          ]}
          actions={(r) =>
            !r.is_read && (
              <Button variant="outline" size="sm" onClick={() => mark(r.id)}>
                Mark read
              </Button>
            )
          }
        />
      </Card>
    </div>
  );
}
export function Search() {
  const [result, setResult] = useState<Row | null>(null),
    q = useQuery({
      queryKey: ["search-history"],
      queryFn: () => api(web("search-history/")),
    });
  return (
    <div className="stack">
      <Heading
        title="Advanced search"
        description="Search records you are authorized to access."
      />
      <Card>
        <Form
          fields={[
            { name: "q", label: "Search keywords" },
            {
              name: "type",
              label: "Search type",
              options: options([
                "all",
                "doctors",
                "appointments",
                "medical_records",
              ]),
              default: "all",
            },
          ]}
          submitLabel="Search"
          onSubmit={async (data) => {
            setResult(
              await api(
                rest("search/?q=" + enc(data.q) + "&type=" + enc(data.type)),
              ),
            );
            void q.refetch();
          }}
        />
      </Card>
      {result &&
        Object.entries(result).map(([key, value]) => (
          <Card key={key}>
            <h2 className="section-title mb-4">{key.replace("_", " ")}</h2>
            <Table
              data={Array.isArray(value) ? value : []}
              columns={
                key === "doctors"
                  ? [
                      { key: "name", label: "Doctor" },
                      { key: "city", label: "City" },
                      { key: "clinicname", label: "Clinic" },
                    ]
                  : key === "medical_records"
                    ? [
                        { key: "diagnosis", label: "Diagnosis" },
                        { key: "treatment_provided", label: "Treatment" },
                      ]
                    : [
                        { key: "doctorname", label: "Doctor" },
                        { key: "appdate", label: "Date" },
                        { key: "apptime", label: "Time" },
                      ]
              }
            />
          </Card>
        ))}
      <Card>
        <h2 className="section-title mb-4">Recent searches</h2>
        <Table
          data={rows(q.data)}
          columns={[
            { key: "search_query", label: "Query" },
            { key: "search_type", label: "Type" },
            { key: "results_count", label: "Results" },
          ]}
        />
      </Card>
    </div>
  );
}
export function Reports() {
  return (
    <div className="stack">
      <ResourcePage
        title="Reports"
        description="Private reports generated from real clinic data."
        endpoint={web("reports/")}
        columns={[
          { key: "title", label: "Report" },
          { key: "file_format", label: "Format" },
          { key: "status", label: "Status" },
          { key: "generated_at", label: "Date" },
        ]}
        actions={(r) =>
          r.status === "completed" ? (
            <Button asChild variant="outline" size="sm">
              <a href={legacy("/private-report/" + r.id + "/")}>Download</a>
            </Button>
          ) : null
        }
      />
      <div className="flex gap-3">
        <Button asChild>
          <Link to="/administrator/reports/new">Generate report</Link>
        </Button>
        <Button variant="outline" asChild>
          <Link to="/administrator/report-schedules">Report schedules</Link>
        </Button>
      </div>
    </div>
  );
}
const reportTypes = options([
  "daily_appointments",
  "monthly_revenue",
  "patient_statistics",
  "doctor_performance",
  "appointment_trends",
  "payment_summary",
]);
export function GenerateReport() {
  const navigate = useNavigate();
  return (
    <FormPage
      title="Generate report"
      fields={[
        { name: "report_type", label: "Report type", options: reportTypes },
        {
          name: "file_format",
          label: "Format",
          options: options(["pdf", "csv"]),
        },
        {
          name: "start_date",
          label: "Start date",
          type: "date",
          required: false,
        },
        { name: "end_date", label: "End date", type: "date", required: false },
      ]}
      submitLabel="Generate report"
      onSubmit={async (data) => {
        await send(web("reports/"), data);
        navigate("/administrator/reports");
      }}
    />
  );
}
export function ReportSchedulePage() {
  const q = useQuery({
    queryKey: ["schedules"],
    queryFn: () => api(web("report-schedules/")),
  });
  return (
    <div className="stack">
      <Heading title="Report schedules" />
      <Card>
        <Form
          fields={[
            { name: "report_type", label: "Report", options: reportTypes },
            {
              name: "frequency",
              label: "Frequency",
              options: options(["daily", "weekly", "monthly"]),
            },
            {
              name: "recipients",
              label: "Authorized recipients (comma-separated emails)",
            },
          ]}
          submitLabel="Create schedule"
          onSubmit={async (data) => {
            await send(web("report-schedules/"), data);
            void q.refetch();
          }}
        />
      </Card>
      <Card>
        <Table
          data={rows(q.data)}
          columns={[
            { key: "report_type", label: "Type" },
            { key: "frequency", label: "Frequency" },
            { key: "is_active", label: "Active" },
            { key: "last_run", label: "Last run" },
            { key: "next_run", label: "Next run" },
          ]}
        />
      </Card>
    </div>
  );
}
export function Exports() {
  return (
    <div className="stack">
      <Heading
        title="Export data"
        description="Download authorized reports in CSV format."
      />
      <div className="columns">
        {["appointments", "payments", "medical-records"].map((name) => (
          <Card key={name}>
            <h2 className="section-title mb-4">{name.replace("-", " ")}</h2>
            <Button asChild>
              <a href={legacy("/export-" + name + "-csv/")}>Download CSV</a>
            </Button>
          </Card>
        ))}
      </div>
    </div>
  );
}
