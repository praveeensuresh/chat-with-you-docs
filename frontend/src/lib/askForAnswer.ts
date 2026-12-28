export type Turn = { question: string; answer: string };

export type Citation = { document_name: string; page: number; text: string };

export type Answer = {
  text: string;
  found: boolean;
  citations: Citation[];
  input_tokens: number;
  output_tokens: number;
};

export type Problem = { title: string; status: number; detail?: string };

export type AskResult = { ok: true; answer: Answer } | { ok: false; problem: Problem };

const NETWORK_ERROR: Problem = {
  title: "Network error",
  status: 0,
  detail: "The server did not reply. Check that the backend is running, then try again.",
};

export async function askForAnswer(question: string, turns: Turn[]): Promise<AskResult> {
  const reply = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/answers`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history: turns.slice(-6) }),
  }).catch(() => null);
  if (!reply) return { ok: false, problem: NETWORK_ERROR };
  const body = await reply.json().catch(() => null);
  if (reply.ok && body) return { ok: true, answer: body as Answer };
  if (typeof body?.title === "string") {
    return { ok: false, problem: { title: body.title, status: reply.status, detail: body.detail } };
  }
  return {
    ok: false,
    problem: {
      title: reply.statusText || "Unreadable reply",
      status: reply.status,
      detail: "The server sent a reply the page cannot read. Try again.",
    },
  };
}
