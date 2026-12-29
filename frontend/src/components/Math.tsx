import katex from "katex";
import "katex/dist/katex.min.css";

/**
 * Renders text with math between `$` signs. The backend writes a dollar amount as `\$`.
 * Invalid LaTeX is shown as plain text.
 */
export default function Math({ children }: { children?: string | null }) {
  const text = children ?? "";
  const parts = text.split(/(?<!\\)\$/);
  return (
    <span>
      {parts.map((p, i) =>
        i % 2 === 1 ? (
          <span
            key={i}
            dangerouslySetInnerHTML={{
              __html: katex.renderToString(p, { throwOnError: false }),
            }}
          />
        ) : (
          <span key={i}>{p.replace(/\\\$/g, "$")}</span>
        ),
      )}
    </span>
  );
}
