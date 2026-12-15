/**
 * Parse a backend UTC ISO timestamp (which may lack a trailing 'Z')
 * and format it in Indian Standard Time (Asia/Kolkata).
 */
export function formatIST(isoTimestamp: string): string {
  const hasOffset = /([zZ]|[+-]\d{2}:\d{2})$/.test(isoTimestamp);
  const utcString = hasOffset ? isoTimestamp : `${isoTimestamp}Z`;
  return new Date(utcString).toLocaleTimeString('en-IN', {
    timeZone: 'Asia/Kolkata',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  });
}
