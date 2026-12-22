import { ChevronLeft, ChevronRight } from "lucide-react";

interface PaginationProps {
  page: number;
  pageSize: number;
  totalItems: number;
  onPageChange: (nextPage: number) => void;
}

export function Pagination({
  page,
  pageSize,
  totalItems,
  onPageChange,
}: PaginationProps) {
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(1, page), totalPages);
  const start = totalItems === 0 ? 0 : (safePage - 1) * pageSize + 1;
  const end = Math.min(totalItems, safePage * pageSize);

  return (
    <div className="pagination-bar">
      <span>
        Showing <strong className="mono">{start}–{end}</strong> of{" "}
        <strong className="mono">{totalItems}</strong>
      </span>
      <div className="row-wrap" style={{ gap: 6 }}>
        <button
          type="button"
          className="btn btn-outline-ink btn-sm"
          disabled={safePage <= 1}
          onClick={() => onPageChange(safePage - 1)}
        >
          <ChevronLeft size={13} />
          Prev
        </button>
        <span className="mono" style={{ fontSize: 12, padding: "0 4px" }}>
          Page {safePage} / {totalPages}
        </span>
        <button
          type="button"
          className="btn btn-outline-ink btn-sm"
          disabled={safePage >= totalPages}
          onClick={() => onPageChange(safePage + 1)}
        >
          Next
          <ChevronRight size={13} />
        </button>
      </div>
    </div>
  );
}
