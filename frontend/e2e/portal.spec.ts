import { test, expect, type Page } from "@playwright/test";
const password = process.env.DEMO_PASSWORD;
async function login(page: Page, role: string, email: string, pw: string) {
  await page.goto("/login");
  await page.getByLabel("Account type").selectOption(role);
  await page.getByLabel("Email or admin username").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(pw);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(
    new RegExp(
      role === "admin" ? "administrator/dashboard" : role + "/dashboard",
    ),
  );
}
test("patient appointment and doctor consultation workflow, responsive theme", async ({
  page,
}) => {
  test.skip(!password, "Synthetic demo password is required");
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: /Healthy smiles/ }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "View profile" }).first(),
  ).toBeVisible();
  await page.screenshot({
    path: "../docs/screenshots/react-home.png",
    fullPage: true,
  });
  await login(page, "patient", "patient@synthetic.example.test", password!);
  await expect(page.getByRole("heading", { name: /Welcome/ })).toBeVisible();
  await expect(
    page.getByText("Unread notifications", { exact: true }),
  ).toBeVisible();
  await page.screenshot({
    path: "../docs/screenshots/react-patient-dashboard.png",
    fullPage: true,
  });
  await page.getByRole("link", { name: "Find a dentist", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Find a dentist" }),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Book visit", exact: true })
    .first()
    .click();
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  await page.getByLabel("Date", { exact: true }).fill(tomorrow);
  await expect(
    page.getByRole("combobox", { name: "Available time" }),
  ).toBeVisible();
  await page
    .getByRole("combobox", { name: "Available time" })
    .selectOption({ index: 1 });
  await page.getByLabel("Payment preference").selectOption("Offline Payment");
  await page.getByRole("button", { name: "Confirm appointment" }).click();
  await expect(page).toHaveURL(/patient\/appointments/);
  await expect(page.getByText(tomorrow, { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Clinic support" }).click();
  await page.getByLabel("Your question").fill("When does the clinic open?");
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Send message" }).click();
  await expect(
    page.getByText("Clinic assistant", { exact: true }),
  ).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByRole("button", { name: "Open navigation" }),
  ).toBeVisible();
  await page.getByRole("button", { name: /Theme:/ }).click();
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    /light|dark/,
  );
  await expect
    .poll(async () =>
      page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    )
    .toBe(true);
  await page.screenshot({
    path: "../docs/screenshots/react-ai-mobile.png",
    fullPage: true,
  });
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/login/);
  await login(page, "doctor", "doctor2@synthetic.example.test", password!);
  await page.getByRole("link", { name: "Schedule", exact: true }).click();
  await page.getByRole("button", { name: "All visits" }).click();
  await expect(page.getByText(tomorrow, { exact: true })).toBeVisible();
  await page
    .getByRole("link", { name: "Prescription", exact: true })
    .first()
    .click();
  await page
    .getByLabel("Prescription and consultation notes")
    .fill("Synthetic completed consultation.");
  await page.getByRole("button", { name: "Complete appointment" }).click();
  await expect(page).toHaveURL(/doctor\/schedule/);
  await page.getByRole("link", { name: "Visit history" }).click();
  await expect(
    page.getByText("Synthetic completed consultation."),
  ).toBeVisible();
});
test("administrator can view live metrics and protected reports", async ({
  page,
}) => {
  const adminPassword = process.env.DJANGO_SUPERUSER_PASSWORD;
  test.skip(!adminPassword, "Synthetic administrator credentials are required");
  await login(page, "admin", "react-demo-admin", adminPassword!);
  await expect(
    page.getByRole("heading", { name: "Clinic overview" }),
  ).toBeVisible();
  await expect(
    page.getByText("Patients", { exact: true }).last(),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Reports", exact: true })
    .first()
    .click();
  await expect(page.getByRole("heading", { name: "Reports" })).toBeVisible();
  await page.getByRole("link", { name: "Generate report" }).click();
  await page.getByLabel("Report type").selectOption("doctor_performance");
  await page.getByLabel("Format").selectOption("pdf");
  await page.getByRole("button", { name: "Generate report" }).click();
  await expect(page).toHaveURL(/administrator\/reports$/);
  await expect(
    page.getByRole("link", { name: "Download" }).first(),
  ).toBeVisible();
});
