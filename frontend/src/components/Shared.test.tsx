import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { Form, Table } from "./Shared";

describe("shared forms", () => {
  it("validates required fields before submitting", async () => {
    const submit = vi.fn(async () => {});
    render(
      <Form
        fields={[{ name: "name", label: "Full name" }]}
        onSubmit={submit}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Required")).toBeInTheDocument();
    expect(submit).not.toHaveBeenCalled();
  });
  it("submits entered information", async () => {
    const submit = vi.fn(async () => {});
    render(
      <Form
        fields={[{ name: "name", label: "Full name" }]}
        onSubmit={submit}
      />,
    );
    fireEvent.change(screen.getByLabelText("Full name"), {
      target: { value: "Synthetic patient" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() =>
      expect(submit).toHaveBeenCalledWith({ name: "Synthetic patient" }),
    );
  });
});
describe("record list", () => {
  it("shows a real empty state", () => {
    render(<Table data={[]} columns={[{ key: "name", label: "Patient" }]} />);
    expect(screen.getByText("No records to display.")).toBeInTheDocument();
  });
});
