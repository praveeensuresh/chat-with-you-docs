import Markdown, { type Components } from "react-markdown";
import { CitationChip } from "@/components/CitationChip";
import type { Citation } from "@/lib/askForAnswer";

const MARKER = /\[(\d+)\]/g;
const CITE_HREF = /^#cite-(\d+)$/;
const CODE = /(```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)|`[^`\n]+`)/;

function linkMarkers(text: string) {
  return text
    .split(CODE)
    .map((part, index) => (index % 2 ? part : part.replace(MARKER, "[$1](#cite-$1)")))
    .join("");
}

export function AnswerText({ text, citations }: { text: string; citations: Citation[] }) {
  const components: Components = {
    a({ href, children }) {
      const number = Number(href?.match(CITE_HREF)?.[1]);
      const citation = citations[number - 1];
      if (citation) return <CitationChip number={number} citation={citation} />;
      if (number) return <>[{number}]</>;
      return <a href={href}>{children}</a>;
    },
  };
  return (
    <div className="flex max-w-[68ch] flex-col gap-4 leading-[1.6] text-ink [&_code]:font-outlier [&_code]:text-[0.875em] [&_h1,&_h2,&_h3,&_h4]:text-[1.125rem] [&_h1,&_h2,&_h3,&_h4]:leading-[1.3] [&_h1,&_h2,&_h3,&_h4]:font-medium [&_h1,&_h2,&_h3,&_h4]:tracking-normal [&_li]:pl-1 [&_li+li]:mt-2 [&_ol]:list-decimal [&_ol]:pl-6 [&_p]:max-w-none [&_strong]:font-semibold [&_ul]:list-disc [&_ul]:pl-6">
      <Markdown components={components}>{linkMarkers(text)}</Markdown>
    </div>
  );
}
