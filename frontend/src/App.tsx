import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  Outlet,
  useLocation,
  Link,
} from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { useAuth } from "@/api/auth";
import type { Role } from "@/api/client";
import { rest, web } from "@/api/client";
import { AppShell, PublicShell } from "@/layouts/Shell";
import { Loading, ErrorMessage, Heading } from "@/components/Shared";
import { Button } from "@/components/ui/button";
import { Home, About, Contact, AuthPage } from "@/pages/Public";
import {
  Dashboard,
  DoctorDirectory,
  DoctorProfile,
  BookVisit,
  AppointmentsPage,
  ResourcePage,
  Reschedule,
  ExtraAppointment,
  Review,
  DoctorAction,
  Profile,
  Security,
  bookingCols,
} from "@/pages/Portal";
import {
  MedicalRecords,
  AddRecord,
  Treatments,
  NewTreatment,
  TreatmentDetail,
  EditSession,
  PaymentPage,
  PaymentStatus,
  Payments,
  Notifications,
  Search,
  Reports,
  GenerateReport,
  ReportSchedulePage,
  Exports,
} from "@/pages/Clinical";
import { Chat, BookingAssistant, Insights, Summary } from "@/pages/AI";
function Protected({ roles }: { roles?: Role[] }) {
  const auth = useAuth();
  if (auth.loading)
    return (
      <div className="p-8">
        <Loading />
      </div>
    );
  if (auth.error)
    return (
      <div className="p-8">
        <ErrorMessage error={auth.error} />
        <Button onClick={() => location.reload()}>Retry</Button>
      </div>
    );
  if (!auth.session?.user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(auth.session.user.role))
    return (
      <div className="p-8">
        <Heading
          title="Access restricted"
          description="This workspace requires a different account role."
        />
        <Button asChild className="mt-4">
          <Link to="/">Return home</Link>
        </Button>
      </div>
    );
  return <Outlet />;
}
function Workspace() {
  const loc = useLocation();
  return (
    <AppShell>
      <AnimatePresence mode="wait">
        <motion.div
          key={loc.pathname}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.15 }}
        >
          <Outlet />
        </motion.div>
      </AnimatePresence>
    </AppShell>
  );
}
function Public() {
  return (
    <PublicShell>
      <Outlet />
    </PublicShell>
  );
}
function Root() {
  const auth = useAuth();
  const role = auth.session?.user?.role;
  if (role)
    return (
      <Navigate
        to={
          role === "patient"
            ? "/patient/dashboard"
            : role === "doctor"
              ? "/doctor/dashboard"
              : "/administrator/dashboard"
        }
        replace
      />
    );
  return <Home />;
}
function NotFound() {
  return (
    <div className="landing-section">
      <Heading
        title="Page not found"
        description="This address does not exist in the React workspace."
      />
      <Button asChild className="mt-5">
        <Link to="/">Return home</Link>
      </Button>
    </div>
  );
}
export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Public />}>
          <Route index element={<Root />} />
          <Route path="about" element={<About />} />
          <Route path="contact" element={<Contact />} />
          <Route path="for-doctors" element={<Contact doctor />} />
          <Route path="login" element={<AuthPage kind="login" />} />
          <Route path="register" element={<AuthPage kind="register" />} />
          <Route path="forgot-password" element={<AuthPage kind="reset" />} />
          <Route path="verify-2fa" element={<AuthPage kind="verify" />} />
          <Route path="doctors/:doctor" element={<DoctorProfile />} />
          <Route
            path="offline"
            element={
              <Heading
                title="You're offline"
                description="Reconnect to access your appointments and medical records."
              />
            }
          />
        </Route>
        <Route element={<Protected />}>
          <Route element={<Workspace />}>
            <Route path="payments" element={<Payments />} />
            <Route path="notifications" element={<Notifications />} />
            <Route path="search" element={<Search />} />
            <Route path="treatment-plans" element={<Treatments />} />
            <Route path="treatment-plans/:id" element={<TreatmentDetail />} />
            <Route path="security" element={<Security />} />
            <Route element={<Protected roles={["patient"]} />}>
              <Route
                path="patient"
                element={<Navigate to="/patient/dashboard" replace />}
              />
              <Route path="patient/dashboard" element={<Dashboard />} />
              <Route path="patient/profile" element={<Profile />} />
              <Route
                path="patient/history"
                element={<AppointmentsPage history />}
              />
              <Route
                path="patient/find-dentist"
                element={<DoctorDirectory />}
              />
              <Route
                path="patient/emergency"
                element={<DoctorDirectory emergency />}
              />
              <Route path="patient/book/:doctor" element={<BookVisit />} />
              <Route
                path="patient/emergency/book/:doctor"
                element={<BookVisit emergency />}
              />
              <Route
                path="patient/appointments"
                element={<AppointmentsPage />}
              />
              <Route
                path="patient/appointments/:id/reschedule"
                element={<Reschedule />}
              />
              <Route
                path="patient/recurring/:doctor"
                element={<ExtraAppointment />}
              />
              <Route
                path="patient/waitlist/:doctor"
                element={<ExtraAppointment waitlist />}
              />
              <Route
                path="patient/recurring"
                element={
                  <ResourcePage
                    title="Recurring appointments"
                    endpoint={rest("recurring-appointments/")}
                    columns={[
                      { key: "doctor_name", label: "Dentist" },
                      { key: "frequency", label: "Frequency" },
                      { key: "start_date", label: "Start" },
                      { key: "time", label: "Time" },
                      { key: "is_active", label: "Active" },
                    ]}
                  />
                }
              />
              <Route
                path="patient/waitlists"
                element={
                  <ResourcePage
                    title="Waiting list"
                    endpoint={rest("waitlist/")}
                    columns={[
                      { key: "doctor_name", label: "Dentist" },
                      { key: "preferred_date", label: "Date" },
                      { key: "preferred_time", label: "Time" },
                      { key: "notified", label: "Notified" },
                    ]}
                  />
                }
              />
              <Route path="patient/review/:doctor" element={<Review />} />
              <Route
                path="patient/medical-records"
                element={<MedicalRecords />}
              />
              <Route
                path="patient/payment/:appointment"
                element={<PaymentPage />}
              />
              <Route
                path="patient/payment-status/:payment"
                element={<PaymentStatus />}
              />
              <Route
                path="payment-success/:payment"
                element={<PaymentStatus />}
              />
              <Route path="ai/chat" element={<Chat />} />
              <Route path="ai/appointments" element={<BookingAssistant />} />
            </Route>
            <Route element={<Protected roles={["doctor"]} />}>
              <Route path="doctor/dashboard" element={<Dashboard />} />
              <Route path="doctor/profile" element={<Profile />} />
              <Route
                path="doctor/schedule"
                element={<AppointmentsPage doctor />}
              />
              <Route
                path="doctor/history"
                element={<AppointmentsPage doctor history />}
              />
              <Route
                path="doctor/prescription/:id"
                element={<DoctorAction />}
              />
              <Route
                path="doctor/no-show/:id"
                element={<DoctorAction noShow />}
              />
              <Route
                path="doctor/medical-records"
                element={<MedicalRecords />}
              />
              <Route
                path="doctor/medical-records/:patient/new"
                element={<AddRecord />}
              />
              <Route
                path="doctor/treatment-plans/:patient/new"
                element={<NewTreatment />}
              />
              <Route
                path="doctor/treatment-session/:id"
                element={<EditSession />}
              />
              <Route path="ai/summary/:patient" element={<Summary />} />
            </Route>
            <Route element={<Protected roles={["admin"]} />}>
              <Route path="administrator/dashboard" element={<Dashboard />} />
              <Route
                path="administrator/patients"
                element={
                  <ResourcePage
                    title="Patients"
                    endpoint={rest("users/")}
                    columns={[
                      { key: "name", label: "Name" },
                      { key: "email", label: "Email" },
                      { key: "contact", label: "Contact" },
                    ]}
                  />
                }
              />
              <Route
                path="administrator/doctors"
                element={
                  <ResourcePage
                    title="Doctors"
                    endpoint={rest("doctors/")}
                    columns={[
                      { key: "name", label: "Doctor" },
                      { key: "clinicname", label: "Clinic" },
                      { key: "city", label: "City" },
                      { key: "consultationfee", label: "Consultation fee" },
                    ]}
                  />
                }
              />
              <Route
                path="administrator/appointments"
                element={
                  <ResourcePage
                    title="All appointments"
                    endpoint={rest("appointments/")}
                    columns={bookingCols}
                  />
                }
              />
              <Route path="administrator/reports" element={<Reports />} />
              <Route
                path="administrator/reports/new"
                element={<GenerateReport />}
              />
              <Route
                path="administrator/report-schedules"
                element={<ReportSchedulePage />}
              />
              <Route path="administrator/exports" element={<Exports />} />
              <Route
                path="administrator/audit"
                element={
                  <ResourcePage
                    title="Audit history"
                    endpoint={web("audit/")}
                    columns={[
                      { key: "action", label: "Action" },
                      { key: "resource_type", label: "Resource" },
                      { key: "description", label: "Description" },
                      { key: "timestamp", label: "Time" },
                    ]}
                  />
                }
              />
              <Route path="ai/insights" element={<Insights />} />
            </Route>
          </Route>
        </Route>
        <Route path="*" element={<NotFound />} />
      </Routes>
    </BrowserRouter>
  );
}
