import React from "react";
import { AlertCircle } from "lucide-react";

export const ErrorAlert: React.FC<{ message: string; onDismiss?: () => void }> = ({
  message,
  onDismiss,
}) => (
  <div
    role="alert"
    className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
  >
    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
    <div className="flex-1">{message}</div>
    {onDismiss && (
      <button
        type="button"
        onClick={onDismiss}
        className="text-xs font-medium text-rose-700 hover:text-rose-900"
      >
        Dismiss
      </button>
    )}
  </div>
);
