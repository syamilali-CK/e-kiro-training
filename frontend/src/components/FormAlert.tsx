interface FormAlertProps {
  message?: string | null;
}

/** One message area above a form's fields. Renders nothing without a message. */
export function FormAlert({ message }: FormAlertProps) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="mb-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800"
    >
      {message}
    </div>
  );
}
