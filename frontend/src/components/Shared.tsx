import { useId, useState, type ReactNode } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { AlertCircle, Inbox, Eye, EyeOff, LoaderCircle } from "lucide-react";
import { Button } from "./ui/button";
import { Card, Badge } from "./ui/card";
import { humanize } from "@/utils";
import type { Row } from "@/api/client";

export function Heading({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap justify-between items-start gap-4">
      <div>
        <h1 className="page-title">{title}</h1>
        {description && <p className="page-intro">{description}</p>}
      </div>
      {action}
    </div>
  );
}
export function ErrorMessage({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <div role="alert" className="error flex gap-2 items-start">
      <AlertCircle size={18} />
      <span>{error instanceof Error ? error.message : String(error)}</span>
    </div>
  );
}
export function Empty({
  message = "No records to display.",
}: {
  message?: string;
}) {
  return (
    <div className="empty">
      <Inbox size={26} />
      <p>{message}</p>
    </div>
  );
}
export function Loading() {
  return (
    <div aria-label="Loading" className="stack">
      <div className="skeleton" />
      <div className="skeleton" />
    </div>
  );
}
export function Status({ value }: { value: unknown }) {
  return <Badge>{humanize(String(value ?? "unknown"))}</Badge>;
}
export function format(value: unknown): ReactNode {
  if (value == null || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
export type Column = {
  key: string;
  label: string;
  render?: (item: Row) => ReactNode;
};
export function Table({
  data,
  columns,
  actions,
  empty,
}: {
  data: Row[];
  columns: Column[];
  actions?: (item: Row) => ReactNode;
  empty?: string;
}) {
  if (!data.length) return <Empty message={empty} />;
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key} scope="col">
                {c.label}
              </th>
            ))}
            {actions && <th scope="col">Actions</th>}
          </tr>
        </thead>
        <tbody>
          {data.map((item, index) => (
            <tr key={item.id ?? item.email ?? index}>
              {columns.map((c) => (
                <td key={c.key}>
                  {c.render ? c.render(item) : format(item[c.key])}
                </td>
              ))}
              {actions && (
                <td>
                  <div className="flex flex-wrap gap-2">{actions(item)}</div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export type Field = {
  name: string;
  label: string;
  type?: string;
  required?: boolean;
  options?: { value: string; label: string }[];
  default?: string;
  placeholder?: string;
  min?: string;
  max?: string;
};
export function options(items: string[]) {
  return items.map((value) => ({ value, label: humanize(value) }));
}
export function Form({
  fields,
  onSubmit,
  submitLabel = "Save",
  children,
}: {
  fields: Field[];
  onSubmit: (data: Record<string, string>) => Promise<void>;
  submitLabel?: string;
  children?: ReactNode;
}) {
  const formId = useId();
  const [error, setError] = useState<unknown>(null),
    [visible, setVisible] = useState<Record<string, boolean>>({});
  const schema = z.object(
    Object.fromEntries(
      fields.map((f) => [
        f.name,
        f.required === false
          ? z.string()
          : f.type === "email"
            ? z.email("Enter a valid email")
            : z.string().min(1, "Required"),
      ]),
    ),
  );
  const form = useForm<Record<string, string>>({
    resolver: zodResolver(schema) as any,
    defaultValues: Object.fromEntries(
      fields.map((f) => [f.name, f.default ?? ""]),
    ),
  });
  const submit = form.handleSubmit(async (data) => {
    setError(null);
    try {
      await onSubmit(data);
    } catch (e) {
      setError(e);
    }
  });
  return (
    <form className="form-grid" onSubmit={submit}>
      <ErrorMessage error={error} />
      {fields.map((f) => (
        <label key={f.name} htmlFor={formId + f.name}>
          {f.label}
          {f.options ? (
            <select id={formId + f.name} {...form.register(f.name)}>
              <option value="">Select {f.label.toLowerCase()}</option>
              {f.options.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          ) : f.type === "textarea" ? (
            <textarea
              id={formId + f.name}
              rows={4}
              placeholder={f.placeholder}
              {...form.register(f.name)}
            />
          ) : f.type === "password" ? (
            <span className="flex gap-2">
              <input
                id={formId + f.name}
                type={visible[f.name] ? "text" : "password"}
                {...form.register(f.name)}
              />
              <Button
                type="button"
                variant="outline"
                size="icon"
                aria-label={visible[f.name] ? "Hide password" : "Show password"}
                onClick={() =>
                  setVisible((v) => ({ ...v, [f.name]: !v[f.name] }))
                }
              >
                {visible[f.name] ? <EyeOff size={17} /> : <Eye size={17} />}
              </Button>
            </span>
          ) : (
            <input
              id={formId + f.name}
              type={f.type || "text"}
              min={f.min}
              max={f.max}
              placeholder={f.placeholder}
              {...form.register(f.name)}
            />
          )}
          {form.formState.errors[f.name]?.message && (
            <small className="text-red-600">
              {String(form.formState.errors[f.name]?.message)}
            </small>
          )}
        </label>
      ))}
      {children}
      <Button type="submit" disabled={form.formState.isSubmitting}>
        {form.formState.isSubmitting && (
          <LoaderCircle className="animate-spin" size={16} />
        )}{" "}
        {form.formState.isSubmitting ? "Working…" : submitLabel}
      </Button>
    </form>
  );
}
export function FormPage({
  title,
  description,
  fields,
  onSubmit,
  submitLabel,
  children,
}: {
  title: string;
  description?: string;
  fields: Field[];
  onSubmit: (data: Record<string, string>) => Promise<void>;
  submitLabel?: string;
  children?: ReactNode;
}) {
  return (
    <div className="stack max-w-2xl">
      <Heading title={title} description={description} />
      <Card>
        <Form fields={fields} onSubmit={onSubmit} submitLabel={submitLabel}>
          {children}
        </Form>
      </Card>
    </div>
  );
}
