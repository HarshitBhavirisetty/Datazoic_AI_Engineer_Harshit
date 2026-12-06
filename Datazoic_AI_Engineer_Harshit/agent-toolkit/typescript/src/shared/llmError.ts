/** Defines llm error behavior for the PayPal Agent Toolkit. */

export class LlmError extends Error {
  readonly ok = false;
  readonly status?: number;
  readonly code: string;
  override readonly message: string;

  constructor({
    code,
    message,
    status,
  }: {
    code: string;
    message: string;
    status?: number;
  }) {
    super(message);
    this.code = code;
    this.message = message;
    this.status = status;


    Object.setPrototypeOf(this, LlmError.prototype);
  }


  toJSON() {
    return {
      ok: this.ok,
      status: this.status,
      code: this.code,
      message: this.message,
    };
  }
}


export function toLlmError(
  err: unknown,
  {
    code = "PAYPAL_TOOL_ERROR",
    status,
    maxDetailLen = 200,
  }: { code?: string; status?: number; maxDetailLen?: number } = {}
): LlmError {
  const raw =
    typeof err === "string"
      ? err
      : (err as any)?.message ||
        (err as any)?.error?.message ||
        (err as any)?.toString?.() ||
        "Unknown error";

  const message = String(raw).slice(0, maxDetailLen);


  const inferredStatus =
    status ??
    (typeof err === "object" && err !== null
      ? (err as any)?.response?.status
      : undefined);

  return new LlmError({ code, message, status: inferredStatus });
}
