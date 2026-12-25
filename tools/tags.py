"""pkgs/ のパッケージに、公開用のタグ <名前>-v<版> をまとめて付ける。

    python3 tools/tags.py               付けるタグを並べるだけで、何も変えない
    python3 tools/tags.py --push        今のコミットに付けて、origin に送る
    python3 tools/tags.py --set 0.2.0   全パッケージの版を書き換える（package.blood と、README の導入コマンド）

版とコミットは全パッケージでそろえる。Blood は、同じリポジトリの別のコミットから来た依存を、
中身が同じでも両立させないので、タグごとにコミットが違うと一緒に使えない組ができる。
"""
from pathlib import Path
import argparse
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r'(?m)^(    version: ")([^"]+)(")')


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


def versions():
    return {p.parent.name: VERSION.search(p.read_text())[2] for p in sorted(ROOT.glob("pkgs/*/package.blood"))}


def set_version(new):
    if not re.fullmatch(r"\d+\.\d+\.\d+", new):
        raise SystemExit("版は 0.2.0 のように書いてください")
    for package in ROOT.glob("pkgs/*/package.blood"):
        package.write_text(VERSION.sub(rf"\g<1>{new}\g<3>", package.read_text(), count=1))
    for readme in [ROOT / "README.md", *ROOT.glob("pkgs/*/README.md")]:
        readme.write_text(re.sub(r"(blood-playground@\w+-v)\d+\.\d+\.\d+", rf"\g<1>{new}", readme.read_text()))
    print(f"{len(versions())} 個のパッケージを {new} にしました")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--push", action="store_true")
    parser.add_argument("--set", metavar="VERSION")
    args = parser.parse_args()
    if args.set:
        return set_version(args.set)
    found = versions()
    if len(set(found.values())) != 1:
        raise SystemExit(f"版がそろっていません: {sorted(set(found.values()))}。--set でそろえてください")
    head = git("rev-parse", "HEAD")
    remote = {ref.removeprefix("refs/tags/"): commit for commit, ref in map(str.split, git("ls-remote", "--tags", "origin").splitlines())}
    # 注釈付きのタグは、^{} の行が指すコミットで比べる。
    there = {name: remote.get(name + "^{}", commit) for name, commit in remote.items() if not name.endswith("^{}")}
    tags = [f"{name}-v{version}" for name, version in found.items()]
    moved = [tag for tag in tags if there.get(tag, head) != head]
    if moved:
        raise SystemExit(f"別のコミットに付いているタグがあります: {' '.join(moved)}\n--set で版を上げるか、消してからやり直してください")
    new = [tag for tag in tags if tag not in there]
    if not new:
        return print(f"{len(tags)} 個のタグは、すべて {head[:7]} に付いています")
    if not args.push:
        return print("\n".join(new) + f"\n\n{len(new)} 個を {head[:7]} に付けます。送るには --push を付けてください")
    if git("status", "--porcelain"):
        raise SystemExit("コミットしていない変更があります")
    git("fetch", "--quiet", "origin", "main")
    if subprocess.run(["git", "merge-base", "--is-ancestor", head, "origin/main"], cwd=ROOT).returncode:
        raise SystemExit(f"{head[:7]} は origin/main に入っていません")
    git("push", "--quiet", "--atomic", "origin", *(f"{head}:refs/tags/{tag}" for tag in new))
    print(f"{len(new)} 個のタグを {head[:7]} に付けて送りました")


if __name__ == "__main__":
    main()
