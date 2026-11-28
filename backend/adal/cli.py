"""CLI-заглушка: adal check --listings --registry --prices --out.

Логика проверки пока не реализована.
"""

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="adal", description="Adal Kodeks CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="Проверить объявления")
    check.add_argument("--listings", required=True, help="Файл с объявлениями")
    check.add_argument("--registry", required=True, help="Файл реестра объектов")
    check.add_argument("--prices", required=True, help="Файл с рыночными ценами")
    check.add_argument("--out", required=True, help="Куда записать результат")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        print(
            "adal check: not implemented yet\n"
            f"  listings={args.listings}\n"
            f"  registry={args.registry}\n"
            f"  prices={args.prices}\n"
            f"  out={args.out}",
            file=sys.stderr,
        )
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
