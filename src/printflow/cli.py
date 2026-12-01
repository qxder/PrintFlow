"""Command-line entry point for PrintFlow."""

import argparse
from pathlib import Path
import sys

from . import __version__
from .layout import resolve_layout
from .pdf_io import PrintFlowError
from .pipeline import DPIS, MODES, convert_pdf, inspect_pdf


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="printflow", description="Prepare a local PDF for A4 printing.")
    parser.add_argument("input", type=Path, help="source PDF")
    parser.add_argument("-o", "--output", type=Path, help="new PDF (default: <input stem>-printflow.pdf)")
    parser.add_argument("--mode", choices=MODES, default="enhanced", help="processing mode (default: enhanced)")
    parser.add_argument("--nup", type=int, choices=(1, 2, 4, 8), default=1, help="pages per sheet (default: 1)")
    parser.add_argument("--paper", choices=("a4",), default="a4", help="paper size (default: a4)")
    parser.add_argument("--orientation", choices=("portrait", "landscape", "auto"), default="portrait",
                        help="sheet orientation (default: portrait)")
    parser.add_argument("--dpi", type=int, choices=DPIS, default=300, help="raster resolution (default: 300)")
    parser.add_argument("--margin", type=float, default=10, metavar="MM", help="outer margins (default: 10 mm)")
    parser.add_argument("--gap", type=float, default=4, metavar="MM", help="distance between cells (default: 4 mm)")
    parser.add_argument("--border", action="store_true", help="outline each occupied cell's fitted page")
    parser.add_argument("--contrast", type=float, default=1, metavar="0..2",
                        help="enhanced mode local contrast (default: 1)")
    parser.add_argument("--emphasis", type=float, default=1, metavar="0..2",
                        help="enhanced mode color emphasis (default: 1)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    output = args.output or args.input.with_name(f"{args.input.stem}-printflow.pdf")
    interactive = sys.stderr.isatty()

    def progress(done: int, total: int) -> None:
        if interactive or done in (0, total) or done % max(1, (total + 9) // 10) == 0:
            print(f"{'\r' if interactive else ''}Processing pages: {done}/{total}",
                  file=sys.stderr, end="" if interactive and done < total else "\n", flush=True)

    try:
        sizes = inspect_pdf(args.input)[1] if args.orientation == "auto" else []
        layout = resolve_layout(args.nup, args.orientation, args.margin, args.gap, sizes)
        convert_pdf(args.input, output, layout=layout,
                    mode=args.mode, dpi=args.dpi, contrast=args.contrast, emphasis=args.emphasis,
                    border=args.border, progress=progress)
    except ValueError as exc:
        parser.error(str(exc))
    except PrintFlowError as exc:
        print(f"\nprintflow: {exc}" if interactive else f"printflow: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nprintflow: cancelled.", file=sys.stderr)
        return 130
    print(f"Saved {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
