from .steam import *
import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command")
    parser.add_argument("--edition", choices=EDITIONS, default="classic")
    parser.add_argument("--profile", choices=["official", "base"], default="official")
    parser.add_argument("--data-dir")
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--verify-hashes", action="store_true")
    args = parser.parse_args()
    from .catalog import rebuild, verify, current
    from .progress import backup, restore, Bundle, init

    if args.command == "audit":
        if not current():
            parser.error("Import a catalog first.")
        report = verify(current())
        print(report["snapshot_id"], report["counts"], report["coverage"])
        return
    if args.command == "rebuild":
        if args.edition != "classic":
            parser.error("Classic only. Remastered needs separate verification.")
        print(rebuild(profile=args.profile, directory=args.data_dir))
        return
    if args.command in ("backup", "restore"):
        init()
        if args.command == "backup":
            print(backup())
            return
        if not args.preview or args.preview.stat().st_size > 32000000:
            parser.error("Use --preview FILE with an Atlas backup under 32 MB.")
        print(restore(Bundle.model_validate_json(args.preview.read_bytes())))
        return
    if args.command == "scan":
        d, b = locate(args.edition, args.data_dir)
        m = scan(args.edition, d, b, args.profile == "base")
        write(root() / "staging" / args.edition / "source-manifest.json", m)
        check_sources(d, m)
        print(
            m["build"],
            m["load_order"],
            m["warnings"],
            len(m["archives"]),
            m["files"][0],
        )
    else:
        parser.error("Unknown operation")


if __name__ == "__main__":
    main()
