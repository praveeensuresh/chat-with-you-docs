export type Turn = { question: string; answer: string };

export type Citation = { document_name: string; page: number; text: string };

export type Answer = {
  text: string;
  found: boolean;
  citations: Citation[];
  input_tokens: number;
  output_tokens: number;
};

export type AskResult = { ok: true; answer: Answer };

export async function askForAnswer(question: string, turns: Turn[]): Promise<AskResult> {
  const reply = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/answers`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history: turns.slice(-6) }),
  });
  return { ok: true, answer: (await reply.json()) as Answer };
}
