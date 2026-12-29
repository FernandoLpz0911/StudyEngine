import "katex/dist/katex.min.css";
import ReactMarkdown from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkMath from "remark-math";

/** Renders theory notes: markdown with `$…$` and `$$…$$` math. */
export default function Markdown({ children }: { children?: string | null }) {
  return (
    <div className="md">
      <ReactMarkdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>
        {children ?? ""}
      </ReactMarkdown>
    </div>
  );
}
