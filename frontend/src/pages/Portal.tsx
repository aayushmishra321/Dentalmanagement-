import { Link, useNavigate, useParams } from "react-router-dom";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  CalendarDays,
  ClipboardList,
  Wallet,
  Bell,
  Stethoscope,
  MapPin,
} from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { api, web, rest, send, rows, type Row } from "@/api/client";
import { useAuth } from "@/api/auth";
import { Button } from "@/components/ui/button";
import { Card, Badge } from "@/components/ui/card";
import {
  Heading,
  Loading,
  ErrorMessage,
  Table,
  Empty,
  Form,
  FormPage,
  options,
  type Column,
  type Field,
} from "@/components/Shared";
const today = () => new Date().toLocaleDateString("en-CA");
const enc = encodeURIComponent;
export const bookingCols: Column[] = [
  { key: "doctorname", label: "Dentist" },
  { key: "username", label: "Patient" },
  { key: "appdate", label: "Date" },
  { key: "apptime", label: "Time" },
  {
    key: "consultationfee",
    label: "Fee",
    render: (r) => "₹" + r.consultationfee,
  },
];
export function Dashboard() {
  const user = useAuth().session?.user,
    q = useQuery({
      queryKey: ["dashboard"],
      queryFn: () => api(web("dashboard/")),
    }),
    chart = useQuery({
      queryKey: ["revenue-chart"],
      queryFn: () => api("/api/revenue-analytics/?days=14"),
      enabled: user?.role === "admin",
    }),
    performance = useQuery({
      queryKey: ["doctor-performance"],
      queryFn: () => api("/api/doctor-performance/"),
      enabled: user?.role === "admin",
    });
  const icons = [CalendarDays, ClipboardList, Wallet, Bell];
  return (
    <div className="stack">
      <Heading
        title={
          user?.role === "admin"
            ? "Clinic overview"
            : `Welcome, ${user?.name || ""}`
        }
        description={
          user?.role === "admin"
            ? "Monitor actual clinic activity and verified revenue."
            : user?.role === "doctor"
              ? "Manage your daily schedule and patient care."
              : "Your dental care at a glance."
        }
        action={
          <Button asChild>
            <Link
              to={
                user?.role === "patient"
                  ? "/patient/find-dentist"
                  : user?.role === "doctor"
                    ? "/doctor/schedule"
                    : "/administrator/reports"
              }
            >
              {user?.role === "patient"
                ? "Book appointment"
                : user?.role === "doctor"
                  ? "Open schedule"
                  : "Reports"}
            </Link>
          </Button>
        }
      />
      <ErrorMessage error={q.error} />
      {q.isLoading ? (
        <Loading />
      ) : (
        q.data && (
          <>
            <div className="metric-grid">
              {Object.entries(q.data.metrics || {}).map(([label, value], i) => {
                const Icon = icons[i % icons.length];
                return (
                  <Card key={label}>
                    <div className="metric-icon">
                      <Icon size={20} />
                    </div>
                    <p className="metric-value">
                      {/revenue|payments/i.test(label) ? "₹" : ""}
                      {String(value)}
                    </p>
                    <p className="muted text-sm">{label}</p>
                  </Card>
                );
              })}
            </div>
            {user?.role === "admin" && (
              <div className="columns">
                <Card>
                  <h2 className="section-title">Verified revenue · 14 days</h2>
                  <ErrorMessage error={chart.error} />
                  <div className="chart-box">
                    <ResponsiveContainer>
                      <AreaChart data={chart.data?.daily_revenue || []}>
                        <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                        <YAxis />
                        <Tooltip />
                        <Area
                          dataKey="revenue"
                          fill="#70c9c3"
                          stroke="#087d79"
                          strokeWidth={2}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
                <Card>
                  <h2 className="section-title mb-4">Doctor performance</h2>
                  <ErrorMessage error={performance.error} />
                  <Table
                    data={performance.data?.doctors || []}
                    columns={[
                      { key: "name", label: "Doctor" },
                      { key: "appointments", label: "Completed" },
                      { key: "revenue", label: "Revenue" },
                    ]}
                  />
                </Card>
              </div>
            )}
            <div className="columns">
              <Card>
                <h2 className="section-title mb-4">Upcoming appointments</h2>
                <Table
                  data={q.data.upcoming || []}
                  columns={bookingCols.filter((c) =>
                    user?.role === "patient" ? c.key !== "username" : true,
                  )}
                />
              </Card>
              <Card>
                <h2 className="section-title mb-4">Recent completed visits</h2>
                <Table
                  data={q.data.history || []}
                  columns={bookingCols.filter(
                    (c) => c.key !== "consultationfee" && c.key !== "username",
                  )}
                />
              </Card>
            </div>
          </>
        )
      )}
    </div>
  );
}
export function DoctorDirectory({
  emergency = false,
}: {
  emergency?: boolean;
}) {
  const [term, setTerm] = useState(""),
    q = useQuery({
      queryKey: ["doctors", term],
      queryFn: () => api<Row[]>(web("public/doctors/?q=" + enc(term))),
    });
  return (
    <div className="stack">
      <Heading
        title={emergency ? "Emergency appointment" : "Find a dentist"}
        description="Search registered clinic profiles by name or city."
      />
      <input
        aria-label="Search dentists"
        placeholder="Search by dentist name, clinic or city"
        value={term}
        onChange={(e) => setTerm(e.target.value)}
      />
      <ErrorMessage error={q.error} />
      {q.isLoading ? (
        <Loading />
      ) : !q.data?.length ? (
        <Empty message="No dentists match your search." />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {q.data.map((d) => (
            <Card key={d.email}>
              <div className="metric-icon mb-4">
                <Stethoscope size={20} />
              </div>
              <h2 className="section-title">Dr. {d.name}</h2>
              <p className="muted mt-2">
                {d.clinicname} · <MapPin size={14} className="inline" />{" "}
                {d.city}
              </p>
              <p className="muted">{d.experience} experience</p>
              <p className="mt-4 text-xl font-bold">₹{d.consultationfee}</p>
              <div className="flex flex-wrap gap-2 mt-5">
                <Button asChild>
                  <Link
                    to={
                      (emergency
                        ? "/patient/emergency/book/"
                        : "/patient/book/") + enc(d.email)
                    }
                  >
                    Book visit
                  </Link>
                </Button>
                <Button asChild variant="outline">
                  <Link to={"/doctors/" + enc(d.email)}>Profile</Link>
                </Button>
                <Button asChild variant="ghost">
                  <Link to={"/patient/recurring/" + enc(d.email)}>
                    Recurring
                  </Link>
                </Button>
                <Button variant="ghost" asChild>
                  <Link to={"/patient/waitlist/" + enc(d.email)}>Waitlist</Link>
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
export function DoctorProfile() {
  const { doctor } = useParams(),
    user = useAuth().session?.user,
    q = useQuery({
      queryKey: ["doctor", doctor],
      queryFn: () => api(web("public/doctors/" + enc(doctor || "") + "/")),
    });
  return (
    <div className="stack">
      <ErrorMessage error={q.error} />
      {q.isLoading ? (
        <Loading />
      ) : (
        q.data && (
          <>
            <Heading
              title={"Dr. " + q.data.name}
              description={q.data.clinicname + " · " + q.data.city}
            />
            <Card>
              <p className="muted">Consultation fee</p>
              <p className="metric-value">₹{q.data.consultationfee}</p>
              <p className="muted">{q.data.experience} experience</p>
              {user?.role === "patient" && (
                <div className="flex gap-3 mt-5">
                  <Button asChild>
                    <Link to={"/patient/book/" + enc(q.data.email)}>
                      Book visit
                    </Link>
                  </Button>
                  <Button variant="outline" asChild>
                    <Link to={"/patient/review/" + enc(q.data.email)}>
                      Write a review
                    </Link>
                  </Button>
                </div>
              )}
            </Card>
            <Card>
              <h2 className="section-title mb-4">Verified visit reviews</h2>
              <Table
                data={q.data.reviews || []}
                columns={[
                  { key: "rating", label: "Rating" },
                  { key: "review", label: "Review" },
                  { key: "created_at", label: "Submitted" },
                ]}
              />
            </Card>
          </>
        )
      )}
    </div>
  );
}
export function BookVisit({ emergency = false }: { emergency?: boolean }) {
  const { doctor } = useParams(),
    [day, setDay] = useState(today()),
    navigate = useNavigate(),
    q = useQuery({
      queryKey: ["slots", doctor, day],
      queryFn: () =>
        api(web("availability/" + enc(doctor || "") + "/?date=" + day)),
    });
  return (
    <div className="stack max-w-2xl">
      <Heading
        title={emergency ? "Book emergency appointment" : "Book an appointment"}
        description={
          emergency
            ? "Same-day booking with the existing emergency fee."
            : "Choose an available appointment slot."
        }
      />
      <Card>
        <label htmlFor="date">
          Date
          <input
            id="date"
            type="date"
            value={day}
            min={today()}
            disabled={emergency}
            onChange={(e) => setDay(e.target.value)}
          />
        </label>
        <ErrorMessage error={q.error} />
        {q.isLoading ? (
          <Loading />
        ) : (
          q.data && (
            <div className="mt-5">
              <h2 className="section-title mb-4">Dr. {q.data.doctor.name}</h2>
              {q.data.slots?.length ? (
                <Form
                  key={day}
                  fields={[
                    {
                      name: "time",
                      label: "Available time",
                      options: options(q.data.slots),
                    },
                    {
                      name: "payment",
                      label: "Payment preference",
                      options: options(["Online Payment", "Offline Payment"]),
                    },
                  ]}
                  submitLabel="Confirm appointment"
                  onSubmit={async (d) => {
                    await send(web("book/"), {
                      doctor,
                      date: day,
                      emergency,
                      ...d,
                    });
                    navigate("/patient/appointments");
                  }}
                />
              ) : (
                <Empty message="No remaining slots for this date." />
              )}
            </div>
          )
        )}
      </Card>
    </div>
  );
}
export function ResourcePage({
  title,
  description,
  endpoint,
  columns,
  actions,
}: {
  title: string;
  description?: string;
  endpoint: string;
  columns: Column[];
  actions?: (item: Row, reload: () => void) => React.ReactNode;
}) {
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["resource", endpoint, page],
    queryFn: () =>
      api(endpoint + (endpoint.includes("?") ? "&" : "?") + "page=" + page),
  });
  return (
    <div className="stack">
      <Heading title={title} description={description} />
      <ErrorMessage error={q.error} />
      {q.isLoading ? (
        <Loading />
      ) : (
        <Card>
          <Table
            data={rows(q.data)}
            columns={columns}
            actions={
              actions
                ? (item) =>
                    actions(item, () => {
                      void q.refetch();
                    })
                : undefined
            }
          />
          {(q.data?.count || 0) > 20 && (
            <div className="flex justify-between items-center mt-4">
              <Button
                variant="outline"
                disabled={!q.data?.previous}
                onClick={() => setPage((p) => p - 1)}
              >
                Previous
              </Button>
              <small>Page {page}</small>
              <Button
                variant="outline"
                disabled={!q.data?.next}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
export function AppointmentsPage({
  doctor = false,
  history = false,
}: {
  doctor?: boolean;
  history?: boolean;
}) {
  const [error, setError] = useState<unknown>(null),
    [filter, setFilter] = useState(doctor ? "today" : "all"),
    endpoint = rest(
      (history ? "appointment-history/" : "appointments/") +
        (doctor && !history && filter === "today" ? "?appdate=" + today() : ""),
    );
  return (
    <div className="stack">
      {doctor && !history && (
        <div className="flex gap-2">
          <Button
            variant={filter === "today" ? "default" : "outline"}
            onClick={() => setFilter("today")}
          >
            Today
          </Button>
          <Button
            variant={filter === "all" ? "default" : "outline"}
            onClick={() => setFilter("all")}
          >
            All visits
          </Button>
        </div>
      )}
      <ErrorMessage error={error} />
      <ResourcePage
        key={endpoint}
        title={
          history
            ? "Visit history"
            : doctor
              ? "Appointment schedule"
              : "My appointments"
        }
        endpoint={endpoint}
        columns={
          history
            ? [
                ...bookingCols.filter((c) => c.key !== "username" || doctor),
                { key: "prescription", label: "Prescription" },
              ]
            : bookingCols.filter((c) => c.key !== "username" || doctor)
        }
        actions={(a, reload) =>
          history ? (
            doctor ? null : (
              <Button asChild size="sm" variant="outline">
                <Link to={"/patient/review/" + enc(a.doctoremail)}>Review</Link>
              </Button>
            )
          ) : doctor ? (
            <>
              <Button asChild variant="outline" size="sm">
                <Link to={"/doctor/prescription/" + a.id}>Prescription</Link>
              </Button>
              <Button asChild variant="outline" size="sm">
                <Link
                  to={"/doctor/medical-records/" + enc(a.useremail) + "/new"}
                >
                  Record
                </Link>
              </Button>
              <Button asChild variant="outline" size="sm">
                <Link
                  to={"/doctor/treatment-plans/" + enc(a.useremail) + "/new"}
                >
                  Plan
                </Link>
              </Button>
              <Button asChild variant="outline" size="sm">
                <Link to={"/doctor/no-show/" + a.id}>No-show</Link>
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={async () => {
                  if (!confirm("Cancel this appointment?")) return;
                  try {
                    await send(web("appointment-actions/" + a.id + "/"), {
                      action: "cancel",
                    });
                    reload();
                  } catch (e) {
                    setError(e);
                  }
                }}
              >
                Cancel
              </Button>
              <Button asChild variant="ghost" size="sm">
                <Link to={"/ai/summary/" + enc(a.useremail)}>Summary</Link>
              </Button>
            </>
          ) : (
            <>
              <Button asChild size="sm" variant="outline">
                <Link to={"/patient/appointments/" + a.id + "/reschedule"}>
                  Reschedule
                </Link>
              </Button>
              <Button asChild size="sm" variant="outline">
                <Link to={"/patient/payment/" + a.id}>Payment</Link>
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={async () => {
                  if (!confirm("Cancel this appointment?")) return;
                  try {
                    await api(rest("appointments/" + a.id + "/"), {
                      method: "DELETE",
                    });
                    reload();
                  } catch (e) {
                    setError(e);
                  }
                }}
              >
                Cancel
              </Button>
            </>
          )
        }
      />
      {!doctor && !history && (
        <div className="flex gap-3">
          <Button asChild>
            <Link to="/patient/find-dentist">Book appointment</Link>
          </Button>
          <Button asChild variant="outline">
            <Link to="/patient/emergency">Emergency appointment</Link>
          </Button>
        </div>
      )}
    </div>
  );
}
export function Reschedule() {
  const { id } = useParams(),
    navigate = useNavigate(),
    q = useQuery({
      queryKey: ["appointment", id],
      queryFn: () => api(rest("appointments/" + id + "/")),
    }),
    [day, setDay] = useState(today());
  const slots = useQuery({
    queryKey: ["reschedule-slots", q.data?.doctoremail, day],
    queryFn: () =>
      api(web("availability/" + enc(q.data!.doctoremail) + "/?date=" + day)),
    enabled: !!q.data,
  });
  return (
    <div className="stack max-w-2xl">
      <Heading title="Reschedule appointment" />
      <ErrorMessage error={q.error || slots.error} />
      {q.data && (
        <Card>
          <p className="muted mb-4">
            Current visit: {q.data.appdate} · {q.data.apptime}
          </p>
          <label>
            Date
            <input
              type="date"
              min={today()}
              value={day}
              onChange={(e) => setDay(e.target.value)}
            />
          </label>
          <div className="mt-5">
            {slots.data?.slots?.length ? (
              <Form
                key={day}
                fields={[
                  {
                    name: "apptime",
                    label: "Time",
                    options: options(slots.data.slots),
                  },
                  {
                    name: "reason",
                    label: "Reason",
                    type: "textarea",
                    required: false,
                  },
                ]}
                submitLabel="Confirm new time"
                onSubmit={async (d) => {
                  await send(
                    rest("appointments/" + id + "/"),
                    { appdate: day, ...d },
                    "PATCH",
                  );
                  navigate("/patient/appointments");
                }}
              />
            ) : (
              <Empty message="No available times on this date." />
            )}
          </div>
        </Card>
      )}
    </div>
  );
}
export function ExtraAppointment({ waitlist = false }: { waitlist?: boolean }) {
  const { doctor } = useParams(),
    navigate = useNavigate(),
    slots = options([
      "09:00 AM",
      "10:00 AM",
      "11:00 AM",
      "12:00 PM",
      "01:00 PM",
      "02:00 PM",
      "03:00 PM",
      "04:00 PM",
      "05:00 PM",
    ]);
  const fields: Field[] = waitlist
    ? [
        {
          name: "preferred_date",
          label: "Preferred date",
          type: "date",
          min: today(),
        },
        {
          name: "preferred_time",
          label: "Preferred time",
          options: slots,
          required: false,
        },
        { name: "notes", label: "Notes", type: "textarea", required: false },
      ]
    : [
        {
          name: "frequency",
          label: "Frequency",
          options: options(["weekly", "biweekly", "monthly", "quarterly"]),
        },
        { name: "start_date", label: "Start date", type: "date", min: today() },
        { name: "end_date", label: "End date", type: "date", required: false },
        { name: "time", label: "Time", options: slots },
      ];
  return (
    <FormPage
      title={
        waitlist
          ? "Join appointment waiting list"
          : "Create recurring appointment"
      }
      description={
        waitlist
          ? "Record your preferred appointment date."
          : "Save a recurring visit preference."
      }
      fields={fields}
      submitLabel={waitlist ? "Join waitlist" : "Save recurring appointment"}
      onSubmit={async (data) => {
        await send(web(waitlist ? "waitlist/" : "recurring/"), {
          doctor,
          ...Object.fromEntries(
            Object.entries(data).filter(([, v]) => v !== ""),
          ),
        });
        navigate(waitlist ? "/patient/waitlists" : "/patient/recurring");
      }}
    />
  );
}
export function Review() {
  const { doctor } = useParams(),
    navigate = useNavigate();
  return (
    <FormPage
      title="Review your dentist"
      fields={[
        {
          name: "rating",
          label: "Rating",
          options: options(["1", "2", "3", "4", "5"]),
        },
        {
          name: "review",
          label: "Feedback",
          type: "textarea",
          required: false,
        },
        {
          name: "publish",
          label: "Allow anonymous publication after approval?",
          options: [
            { value: "yes", label: "Yes" },
            { value: "no", label: "No" },
          ],
          default: "no",
        },
      ]}
      submitLabel="Submit review"
      onSubmit={async (d) => {
        await send(web("reviews/" + enc(doctor || "") + "/"), {
          ...d,
          rating: Number(d.rating),
          publish: d.publish === "yes",
        });
        navigate("/patient/history");
      }}
    />
  );
}
export function DoctorAction({ noShow = false }: { noShow?: boolean }) {
  const { id } = useParams(),
    navigate = useNavigate();
  return (
    <FormPage
      title={
        noShow
          ? "Mark appointment as no-show"
          : "Complete consultation & prescription"
      }
      fields={[
        {
          name: noShow ? "notes" : "prescription",
          label: noShow ? "Notes" : "Prescription and consultation notes",
          type: "textarea",
          required: !noShow,
        },
      ]}
      submitLabel={noShow ? "Confirm no-show" : "Complete appointment"}
      onSubmit={async (d) => {
        await send(web("appointment-actions/" + id + "/"), {
          ...d,
          action: noShow ? "no-show" : "complete",
        });
        navigate("/doctor/schedule");
      }}
    />
  );
}
export function Profile() {
  const auth = useAuth(),
    q = useQuery({
      queryKey: ["profile"],
      queryFn: () => api(web("profile/")),
    }),
    [notice, setNotice] = useState(""),
    doctor = auth.session?.user?.role === "doctor",
    names = doctor
      ? [
          "name",
          "contact",
          "experience",
          "clinicname",
          "city",
          "consultationfee",
        ]
      : ["name", "contact", "dateofbirth", "gender", "address", "pincode"];
  return (
    <div className="stack max-w-2xl">
      <Heading
        title="My profile"
        description="Update your personal information."
      />
      <ErrorMessage error={q.error} />
      {q.data && (
        <Card>
          <p className="muted mb-5">{q.data.email}</p>
          {notice && <p className="notice mb-4">{notice}</p>}
          <Form
            fields={names.map((name) => ({
              name,
              label: name.replace(/^./, (c) => c.toUpperCase()),
              type: name === "dateofbirth" ? "date" : "text",
              default: String(q.data?.[name] ?? ""),
            }))}
            onSubmit={async (data) => {
              await send(web("profile/"), data, "PATCH");
              setNotice("Profile updated.");
              void auth.refresh();
            }}
          />
        </Card>
      )}
    </div>
  );
}
export function Security() {
  const q = useQuery({
    queryKey: ["security"],
    queryFn: () => api(web("security/two-factor/")),
  });
  return (
    <div className="stack max-w-xl">
      <Heading
        title="Account security"
        description="Manage two-factor authentication."
      />
      <ErrorMessage error={q.error} />
      {q.data && (
        <Card>
          <Badge>{q.data.enabled ? "Enabled" : "Disabled"}</Badge>
          <div className="mt-5">
            <Form
              key={String(q.data.enabled)}
              fields={[
                {
                  name: "password",
                  label: "Confirm current password",
                  type: "password",
                },
              ]}
              submitLabel={
                q.data.enabled
                  ? "Disable two-factor authentication"
                  : "Enable two-factor authentication"
              }
              onSubmit={async (d) => {
                await send(web("security/two-factor/"), {
                  ...d,
                  enabled: !q.data?.enabled,
                });
                await q.refetch();
              }}
            />
          </div>
        </Card>
      )}
    </div>
  );
}
