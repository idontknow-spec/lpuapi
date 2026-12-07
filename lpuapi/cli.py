"""Command-line interface:  python -m lpuapi <command>

Config: put your session in config.json (see config.example.json) or set
LPU_USER_ID / LPU_ACCESS_TOKEN / LPU_DEVICE_ID (+ optional LPU_BEARER) in env.
"""
import argparse
import json
import os
import sys

from .client import LPUClient, Session


def _load_session(path: str) -> Session:
    if os.path.exists(path):
        return Session.from_file(path)
    try:
        return Session.from_env()
    except KeyError:
        sys.exit(f"No config. Create {path} (see config.example.json) "
                 f"or set LPU_USER_ID / LPU_ACCESS_TOKEN / LPU_DEVICE_ID.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="lpuapi", description="Unofficial LPU Touch API client")
    p.add_argument("-c", "--config", default="config.json")
    p.add_argument("--raw", action="store_true", help="print raw JSON")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("attendance", "timetable", "profile", "basic_info",
                 "academic_task_marks", "messages", "tiles", "marks", "result", "holidays"):
        sub.add_parser(name)
    d = sub.add_parser("attendance_detail"); d.add_argument("course_code")
    a = sub.add_parser("account_statement"); a.add_argument("session", help="e.g. 2026-2027")

    args = p.parse_args(argv)
    client = LPUClient(_load_session(args.config))

    if args.cmd == "attendance_detail":
        out = client.attendance_detail(args.course_code)
    elif args.cmd == "account_statement":
        out = client.account_statement(args.session)
    else:
        out = getattr(client, args.cmd)()

    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
