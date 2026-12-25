"""pkgs/ のパッケージのうち、前の公開から変わったものだけに、新しいタグ <名前>-v<版> を付ける。

    python3 tools/tags.py                    公開の状態を表示する（何も変えない）
    python3 tools/tags.py --bump patch       変わったパッケージの版を上げる（0.1.0 → 0.1.1。minor と major もある）
    python3 tools/tags.py --bump minor css   css と、一緒に公開するパッケージだけ版を上げる
    python3 tools/tags.py --push             まだタグのない版を、今のコミットに付けて origin に送る

依存でつながったパッケージは 1 つの組にして、版とコミットをそろえる。Blood は、同じリポジトリの別のコミットから
来た依存を、中身が同じでも両立させない。変わったものだけを新しいコミットに付けると、組の残りと一緒に使えなくなる。
README とテストだけの変更は、パッケージを使う側には関係がないので、変わったとは数えない。
"""
from pathlib import Path
import argparse
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r'(?m)^(    version: ")(\d+)\.(\d+)\.(\d+)(")')


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


def git_ok(*args):
    return subprocess.run(["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL).returncode == 0


def dotted(version):
    return ".".join(map(str, version))


def read_packages():
    """名前ごとの版と、依存でつながった組。"""
    texts = {p.parent.name: p.read_text() for p in sorted(ROOT.glob("pkgs/*/package.blood"))}
    versions = {name: tuple(map(int, VERSION.search(text).groups()[1:4])) for name, text in texts.items()}
    group = {name: {name} for name in texts}
    for name, text in texts.items():
        for other in re.findall(r'Dep \{ name: "(\w+)"', text):
            # Blood 本体の xml などは、このリポジトリのタグと関係がない。
            if other in group and group[other] is not group[name]:
                group[name] |= group[other]
                for member in group[other]:
                    group[member] = group[name]
    return versions, sorted({id(g): sorted(g) for g in group.values()}.values())


def read_tags():
    """origin にあるタグと、それが指すコミット。"""
    lines = git("ls-remote", "--tags", "origin").splitlines()
    tags = {ref.removeprefix("refs/tags/"): commit for commit, ref in map(str.split, lines)}
    # 注釈付きのタグは、^{} の行が指すコミットを使う。
    return {name: tags.get(name + "^{}", commit) for name, commit in tags.items() if not name.endswith("^{}")}


def changed_since(commit):
    """commit から変わったパッケージ。コミットしていない変更も数える。"""
    paths = git("diff", "--name-only", "--no-renames", "-z", commit, "--", "pkgs").split("\0")
    paths += git("ls-files", "--others", "--exclude-standard", "-z", "--", "pkgs").split("\0")
    return {p.split("/")[1] for p in paths if p and not p.endswith(("/README.md", "_tests.blood"))}


def survey():
    """組を、変わっていない (same)、版を上げる必要がある (stale)、タグを付けられる (ready) に分ける。"""
    versions, groups = read_packages()
    tags = read_tags()
    released = {name: tags.get(f"{name}-v{dotted(version)}") for name, version in versions.items()}
    # 取得していないコミットは、手元のタグを増やさずに取り寄せる。
    source = {commit: f"refs/tags/{name}-v{dotted(versions[name])}" for name, commit in released.items() if commit}
    absent = [ref for commit, ref in source.items() if not git_ok("cat-file", "-e", commit + "^{commit}")]
    if absent:
        git("fetch", "--quiet", "--no-tags", "origin", *absent)
    changed = {commit: changed_since(commit) for commit in source}
    same, stale, ready = [], [], []
    for group in groups:
        aligned = len({versions[name] for name in group}) == 1
        commits = {released[name] for name in group}
        why = [name for name in group if released[name] is None or name in changed[released[name]]]
        if aligned and commits == {None}:
            ready.append(group)
        elif aligned and len(commits) == 1 and not why:
            same.append(group)
        else:
            stale.append((group, why))
    return versions, same, stale, ready


def bump(versions, stale, level, names):
    """版を上げ、README にある導入コマンドも合わせる。"""
    unknown = [name for name in names if not any(name in group for group, _ in stale)]
    if unknown:
        raise SystemExit(f"版を上げる必要がありません: {' '.join(unknown)}")
    chosen = [group for group, _ in stale if not names or set(names) & set(group)]
    if not chosen:
        return print("版を上げる必要のあるパッケージはありません")
    readmes = {path: path.read_text() for path in [ROOT / "README.md", *ROOT.glob("pkgs/*/README.md")]}
    for group in chosen:
        major, minor, patch = max(versions[name] for name in group)
        new = dotted({"major": (major + 1, 0, 0), "minor": (major, minor + 1, 0), "patch": (major, minor, patch + 1)}[level])
        for name in group:
            path = ROOT / "pkgs" / name / "package.blood"
            path.write_text(VERSION.sub(rf"\g<1>{new}\g<5>", path.read_text(), count=1))
        command = re.compile(rf"(@(?:{'|'.join(group)})-v)\d+\.\d+\.\d+")
        readmes = {path: command.sub(rf"\g<1>{new}", text) for path, text in readmes.items()}
        print(f"{new}: {' '.join(group)}")
    for path, text in readmes.items():
        if text != path.read_text():
            path.write_text(text)


def push(tags):
    if git("status", "--porcelain"):
        raise SystemExit("コミットしていない変更があります")
    head = git("rev-parse", "HEAD")
    git("fetch", "--quiet", "origin", "main")
    if not git_ok("merge-base", "--is-ancestor", head, "origin/main"):
        raise SystemExit(f"{head[:7]} は origin/main に入っていません")
    git("push", "--quiet", "--atomic", "origin", *(f"{head}:refs/tags/{tag}" for tag in tags))
    print(f"{len(tags)} 個のタグを {head[:7]} に付けて送りました")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--bump", choices=["patch", "minor", "major"])
    action.add_argument("--push", action="store_true")
    parser.add_argument("names", nargs="*", metavar="NAME", help="--bump の対象を絞る")
    args = parser.parse_args()
    if args.names and not args.bump:
        parser.error("名前は --bump と一緒に使ってください")
    versions, same, stale, ready = survey()
    if args.bump:
        return bump(versions, stale, args.bump, args.names)
    tags = [f"{name}-v{dotted(versions[name])}" for group in ready for name in group]
    if args.push and tags:
        push(tags)
    elif tags:
        print("\n".join(tags) + f"\n{len(tags)} 個のタグを付けられます。main に入れてから --push を付けてください\n")
    for group, why in stale:
        reason = f"{' '.join(why)} が変わりました" if why else "版かコミットがそろっていません"
        print(f"版を上げる必要があります: {' '.join(group)}（{reason}）")
    if stale:
        print("--bump patch などで版を上げてください\n")
    print(f"公開済みで変わっていないもの: {sum(map(len, same))} 個")
    if args.push and not tags:
        print("新しく付けるタグはありません")
    # 版の上げ忘れに気付けるように、--push では失敗として終わる。
    raise SystemExit(bool(args.push and stale))


if __name__ == "__main__":
    main()
