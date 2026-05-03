/**
 * Browser: use same-origin + Next rewrites when NEXT_PUBLIC_API_BASE_URL is unset.
 * Server: always call the API process directly (localhost or INTERNAL_API_URL).
 */
export function getBrowserApiBase(): string {
  if (process.env.NEXT_PUBLIC_API_BASE_URL) {
    return process.env.NEXT_PUBLIC_API_BASE_URL;
  }
  return "";
}

export function getServerApiBase(): string {
  return process.env.INTERNAL_API_URL ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}
