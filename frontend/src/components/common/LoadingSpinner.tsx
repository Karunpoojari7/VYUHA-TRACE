import React from "react";
import { Loader2 } from "lucide-react";

export const LoadingSpinner: React.FC<{ label?: string }> = ({ label = "Loading..." }) => (
  <div className="flex items-center justify-center gap-2.5 py-8 text-sm text-slate-500">
    <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
    <span>{label}</span>
  </div>
);
