import { LoaderCircle } from "lucide-react";

export function LoadingState({ children }) {
  return <span role="status"><LoaderCircle className="spin" />{children}</span>;
}

export function ErrorState({ message }) {
  return message && <p className="error" role="alert">{message}</p>;
}
