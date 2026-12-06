interface FieldErrorProps {
  id: string;
  message?: string;
}

/** Error text shown next to a form field (Req 1.5). Renders nothing without a message. */
export function FieldError({ id, message }: FieldErrorProps) {
  if (!message) return null;
  return (
    <p id={id} role="alert" className="mt-1 text-sm text-red-700">
      {message}
    </p>
  );
}
