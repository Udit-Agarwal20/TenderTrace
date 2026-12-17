import Link from "next/link";
export function Brand() {
  return (
    <Link href="/" className="brand">
      <svg aria-hidden viewBox="0 0 36 36" width="36" height="36">
        <path fill="#087468" d="M2 3h32v8H21v19l-8 4V11H2z" />
        <path fill="#3ca990" d="M2 14h8v14l-8-5zm22 0h10v4l-10 7z" />
      </svg>
      TenderTrace
    </Link>
  );
}
