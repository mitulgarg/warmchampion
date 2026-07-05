/** A drafted message block. */
export function DraftMessage({ label, message }: { label: string; message: string }) {
  return (
    <figure className="draft">
      <figcaption className="draft__label">{label}</figcaption>
      <blockquote className="draft__body">{message}</blockquote>
    </figure>
  );
}
