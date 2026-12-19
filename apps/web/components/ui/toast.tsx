import { Check } from "lucide-react";

export function Toast({ message }: { message: string }) {
  return (
    <div className="toast-region" role="status">
      {message && (
        <div className="toast">
          <Check className="icon" aria-hidden />
          {message}
        </div>
      )}
    </div>
  );
}
