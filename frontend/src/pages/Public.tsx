import { Link, useNavigate } from "react-router-dom";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  CalendarDays,
  MessageCircle,
  ShieldCheck,
  Stethoscope,
  MapPin,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { api, send, web, rest, type Row } from "@/api/client";
import { useAuth } from "@/api/auth";
import {
  Form,
  options,
  Heading,
  ErrorMessage,
  Empty,
} from "@/components/Shared";

export function Home() {
  const doctors = useQuery({
    queryKey: ["public-doctors"],
    queryFn: () => api<Row[]>(web("public/doctors/")),
  });
  return (
    <>
      <section className="hero">
        <div>
          <div className="eyebrow">DENTAL CARE, SIMPLIFIED</div>
          <h1>
            Healthy smiles.
            <br />
            Connected care.
          </h1>
          <p>
            Find a dentist, organize your visits and manage your treatment
            records in a single, secure patient workspace.
          </p>
          <div className="flex flex-wrap gap-3 mt-7">
            <Button asChild size="lg">
              <Link to="/register">
                Create account <ArrowRight size={17} />
              </Link>
            </Button>
            <Button asChild variant="outline" size="lg">
              <Link to="/login">Sign in</Link>
            </Button>
          </div>
          <p className="mt-5 text-sm!">
            For dental professionals?{" "}
            <Link
              className="underline text-[var(--accent-text)]"
              to="/for-doctors"
            >
              Explore the doctor portal
            </Link>
          </p>
        </div>
        <img
          src="/clinic-hero.png"
          alt="Illustrative dental care team in a modern white and teal clinic"
        />
      </section>
      <section className="landing-section">
        <h2>A better patient experience</h2>
        <p className="muted">Manage your care on your schedule.</p>
        <div className="landing-grid">
          {[
            [
              CalendarDays,
              "Appointment booking",
              "Browse registered dentists and available clinic slots.",
              "/login",
            ],
            [
              ShieldCheck,
              "Personal health records",
              "Find visit history, treatment plans and payment records in one place.",
              "/login",
            ],
            [
              MessageCircle,
              "Clinic support",
              "Use the knowledge-based assistant for clinic information and appointment guidance.",
              "/login",
            ],
          ].map(([Icon, title, desc, url]) => {
            const I = Icon as typeof CalendarDays;
            return (
              <Card key={String(title)}>
                <div className="metric-icon mb-4">
                  <I size={20} />
                </div>
                <h3 className="section-title">{String(title)}</h3>
                <p className="muted mt-2 leading-relaxed">{String(desc)}</p>
                <Link
                  to={String(url)}
                  className="inline-flex gap-1 mt-5 text-sm font-semibold text-[var(--accent-text)]"
                >
                  Get started <ArrowRight size={16} />
                </Link>
              </Card>
            );
          })}
        </div>
      </section>
      <section className="landing-section">
        <h2>Explore registered dentists</h2>
        <p className="muted">
          Clinic names and consultation fees come from the directory.
        </p>
        <ErrorMessage error={doctors.error} />
        {doctors.isLoading && (
          <div className="landing-grid">
            <div className="skeleton" />
            <div className="skeleton" />
            <div className="skeleton" />
          </div>
        )}
        <div className="landing-grid">
          {doctors.data?.slice(0, 6).map((d) => (
            <Card key={d.email}>
              <div className="metric-icon mb-3">
                <Stethoscope size={20} />
              </div>
              <h3 className="section-title">Dr. {d.name}</h3>
              <p className="muted mt-2">
                {d.clinicname} · <MapPin size={13} className="inline" />{" "}
                {d.city}
              </p>
              <p className="mt-3 text-lg font-semibold">₹{d.consultationfee}</p>
              <Button className="mt-4" asChild variant="outline">
                <Link to={"/doctors/" + encodeURIComponent(d.email)}>
                  View profile
                </Link>
              </Button>
            </Card>
          ))}
        </div>
        {!doctors.isLoading && !doctors.error && !doctors.data?.length && (
          <Empty message="The clinic directory has no dentists yet." />
        )}
      </section>
      <section className="landing-section">
        <h2>Dental services information</h2>
        <p className="muted">
          Ask your registered dentist about available examinations, preventive
          care and restorative treatment at their clinic.
        </p>
        <div className="landing-grid">
          {[
            "Dental examinations",
            "Preventive care",
            "Restorative dentistry",
          ].map((name) => (
            <Card key={name}>
              <h3 className="section-title">{name}</h3>
              <p className="muted mt-2">
                Discuss suitability, availability and fees with your dental
                professional.
              </p>
              <Link
                to="/login"
                className="inline-flex mt-4 font-semibold text-sm text-[var(--accent-text)]"
              >
                Find a dentist →
              </Link>
            </Card>
          ))}
        </div>
      </section>
      <section className="landing-section">
        <Card>
          <h2>Frequently asked questions</h2>
          {[
            [
              "How can I book an appointment?",
              "Sign in to your patient account and choose a registered dentist and available slot.",
            ],
            [
              "Can I reschedule a visit?",
              "Yes. Open your appointments and select reschedule.",
            ],
            [
              "Where can I find my invoice?",
              "Open Payments after your payment has been verified.",
            ],
          ].map(([q, a]) => (
            <details key={q} className="py-4 border-b border-[var(--line)]">
              <summary className="font-semibold cursor-pointer">{q}</summary>
              <p className="muted mt-3">{a}</p>
            </details>
          ))}
          <Button asChild className="mt-5">
            <Link to="/contact">Contact us</Link>
          </Button>
        </Card>
      </section>
    </>
  );
}
export function About() {
  return (
    <section className="landing-section py-16">
      <Heading
        title="About DentalCare"
        description="A simpler way for patients, dentists and clinic administrators to coordinate dental care."
      />
      <div className="landing-grid">
        {[
          "Appointment management",
          "Patient records",
          "Clinic administration",
        ].map((title) => (
          <Card key={title}>
            <h3 className="section-title">{title}</h3>
            <p className="muted mt-3">
              Access the tools and information appropriate to your account.
            </p>
          </Card>
        ))}
      </div>
      <Button asChild className="mt-6">
        <Link to="/contact">Contact us</Link>
      </Button>
    </section>
  );
}
export function Contact({ doctor = false }: { doctor?: boolean }) {
  const [sent, setSent] = useState(false);
  return (
    <section className="landing-section max-w-3xl py-16">
      <Heading
        title={doctor ? "Doctor enquiry" : "Contact us"}
        description={
          doctor
            ? "Send a clinic or professional enquiry to the administrator."
            : "Send the clinic a message."
        }
      />
      <Card className="mt-7">
        {sent ? (
          <div className="notice">Your enquiry has been received.</div>
        ) : (
          <Form
            fields={[
              { name: "name", label: "Full name" },
              { name: "email", label: "Email", type: "email" },
              { name: "contact", label: "Phone number" },
              { name: "message", label: "Message", type: "textarea" },
            ]}
            submitLabel="Send enquiry"
            onSubmit={async (data) => {
              await send(
                web(doctor ? "public/doctor-enquiry/" : "public/contact/"),
                data,
              );
              setSent(true);
            }}
          />
        )}
        {doctor && (
          <Button asChild variant="outline" className="mt-5">
            <Link to="/login?role=doctor">Doctor sign in</Link>
          </Button>
        )}
      </Card>
    </section>
  );
}
const roles = options(["patient", "doctor", "admin"]);
export function AuthPage({
  kind,
}: {
  kind: "login" | "register" | "reset" | "verify";
}) {
  const auth = useAuth(),
    navigate = useNavigate();
  const [stage, setStage] = useState(false),
    [notice, setNotice] = useState(""),
    [resetIdentity, setResetIdentity] = useState("");
  const roleChoice =
    new URLSearchParams(location.search).get("role") || "patient";
  const loginFields = [
    {
      name: "role",
      label: "Account type",
      options: roles,
      default: roleChoice,
    },
    { name: "email", label: "Email or admin username" },
    { name: "password", label: "Password", type: "password" },
  ];
  const registerFields = [
    { name: "name", label: "Full name" },
    { name: "email", label: "Email", type: "email" },
    { name: "contact", label: "Phone" },
    { name: "dateofbirth", label: "Date of birth", type: "date" },
    {
      name: "gender",
      label: "Gender",
      options: options(["Male", "Female", "Other"]),
    },
    { name: "address", label: "Address" },
    { name: "pincode", label: "Postal code" },
    { name: "password", label: "Password", type: "password" },
    { name: "confirm_password", label: "Confirm password", type: "password" },
  ];
  function go(user: any) {
    navigate(
      user?.role === "admin"
        ? "/administrator/dashboard"
        : user?.role === "doctor"
          ? "/doctor/dashboard"
          : "/patient/dashboard",
    );
  }
  const title =
    kind === "login"
      ? "Welcome back"
      : kind === "register"
        ? "Create your account"
        : kind === "verify"
          ? "Verify your identity"
          : stage
            ? "Choose a new password"
            : "Reset your password";
  return (
    <div className="auth-grid">
      <div className="auth-image">
        <div>
          <div className="eyebrow">DENTALCARE</div>
          <h2 className="mt-4">Your health, in your hands.</h2>
          <p className="muted mt-3">
            A dedicated workspace for your clinic visits and care.
          </p>
        </div>
        <img src="/clinic-hero.png" alt="Illustrative dental care team" />
      </div>
      <Card className="auth-card">
        <Heading
          title={title}
          description="Secure access to your DentalCare workspace."
        />
        <div className="mt-5">
          {notice && <p className="notice mb-4">{notice}</p>}
          {kind === "login" ? (
            <Form
              fields={loginFields}
              submitLabel="Sign in"
              onSubmit={async (data) => {
                const result = await auth.login(data);
                result.requires_2fa ? navigate("/verify-2fa") : go(result.user);
              }}
            />
          ) : kind === "verify" ? (
            <Form
              fields={[{ name: "otp", label: "Verification code" }]}
              submitLabel="Verify"
              onSubmit={async (data) => {
                go((await auth.login(data, true)).user);
              }}
            />
          ) : kind === "register" ? (
            <Form
              fields={registerFields}
              submitLabel="Create account"
              onSubmit={async (data) => {
                await send(rest("auth/register/"), data);
                go(
                  (
                    await auth.login({
                      role: "patient",
                      email: data.email,
                      password: data.password,
                    })
                  ).user,
                );
              }}
            />
          ) : !stage ? (
            <Form
              fields={[
                {
                  name: "role",
                  label: "Account type",
                  options: options(["patient", "doctor"]),
                  default: "patient",
                },
                { name: "email", label: "Email address", type: "email" },
              ]}
              submitLabel="Request code"
              onSubmit={async (data) => {
                await send(web("reset/request/"), data);
                setResetIdentity(data.email);
                setNotice("If your account exists, a code has been sent.");
                setStage(true);
              }}
            />
          ) : (
            <Form
              key="reset-confirm"
              fields={[
                { name: "otp", label: "Verification code" },
                { name: "password", label: "New password", type: "password" },
                {
                  name: "confirm_password",
                  label: "Confirm password",
                  type: "password",
                },
              ]}
              submitLabel="Reset password"
              onSubmit={async (data) => {
                await send(web("reset/confirm/"), data);
                navigate("/login");
              }}
            />
          )}
        </div>
        <div className="flex flex-wrap gap-4 mt-5 text-sm text-[var(--accent-text)]">
          {kind === "login" ? (
            <>
              <Link to="/forgot-password">Forgot password?</Link>
              <Link to="/register">Create an account</Link>
            </>
          ) : (
            <Link to="/login">Back to sign in</Link>
          )}
          {resetIdentity && <small>Reset requested for your account.</small>}
        </div>
      </Card>
    </div>
  );
}
