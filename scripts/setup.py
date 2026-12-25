#!/usr/bin/env python3
"""対象の番組を設定し、使い始められる状態にする。

使い方:
    python3 scripts/setup.py https://listen.style/p/<番組slug>                        # 試し実行（何も作らない）
    python3 scripts/setup.py https://listen.style/p/<番組slug> --host <名前> --apply  # 作成する
    python3 scripts/setup.py --check                                                  # 通信せずに状態を表示する

- 作るもの: config/podcast.md、data/private/episodes.csv、data/private の git リポジトリ
- 番組名とホスト名の候補は RSS から取る（取得は1回だけ）。ホスト名は配信者の表記と呼び名が違うことがあるので、
  作成するときは確認した名前を --host で必ず指定する
- 既にあるものは上書きしない。足りないものだけを作る（設定済みなら URL は省略できる）
- エピソードの URL を渡しても、その番組の設定になる
- 403・429 などのエラーが出たら、再試行せずに止める
- --hook は .claude/settings.json の SessionStart フック用。未設定のときだけ、AI への案内を出す
"""

import argparse
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET

from podcast_config import (
    CONFIG_PATH,
    CSV_PATH,
    PRIVATE_DIR,
    PROJECT_ROOT,
    TEMPLATE_PATH,
    read_frontmatter,
)

ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
SLUG_RE = re.compile(r"[A-Za-z0-9_-]+")

HOOK_MESSAGE = """\
このクローンは、対象の番組がまだ設定されていません（config/podcast.md がない）。
ユーザーの最初のメッセージが挨拶だけでも、最初の返答でセットアップを案内し、対象の番組の LISTEN の URL を聞いてください。
進め方は CLAUDE.md の「セットアップ」にあります。
ただし、ユーザーの用件がキット自体の開発や質問なら、そちらを優先してください。"""


class SetupError(Exception):
    pass


def display(path):
    """プロジェクト内なら相対パスで表す（PODCAST_DATA_DIR で外に置いた場合は絶対パス）。"""
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def slug_from_url(url):
    """番組・エピソード・RSS の URL から番組 slug を取り出す。LISTEN の番組でなければ SetupError。"""
    parsed = urllib.parse.urlparse(url.strip())
    parts = [p for p in parsed.path.split("/") if p]
    if (
        parsed.scheme not in ("http", "https")
        or parsed.hostname not in ("listen.style", "rss.listen.style")
        or len(parts) < 2
        or parts[0] != "p"
        or not SLUG_RE.fullmatch(parts[1])
    ):
        raise SetupError(f"LISTEN の番組 URL ではありません: {url}\n（例: https://listen.style/p/<番組slug>）")
    return parts[1]


def one_line(text):
    return " ".join((text or "").split())


def load_feed(rss_url):
    """RSS を1回取得し、(番組名, 配信者名, エピソードの一覧) を返す。"""
    from fetch_transcripts import STOP_HINT
    from sync_episodes import fetch_rss, parse_items

    try:
        raw = fetch_rss(rss_url)
    except urllib.error.HTTPError as e:
        raise SetupError(f"RSS を取得できませんでした（{rss_url} が HTTP {e.code}）\n{STOP_HINT}")
    except OSError as e:
        raise SetupError(f"RSS に接続できませんでした（{rss_url}）: {e}\n{STOP_HINT}")
    try:
        channel = ET.fromstring(raw).find("channel")
    except ET.ParseError as e:
        raise SetupError(f"RSS として読めませんでした（{rss_url}）: {e}")
    if channel is None:
        raise SetupError(f"RSS に番組の情報がありませんでした（{rss_url}）")
    author = channel.findtext(f"{ITUNES}author") or channel.findtext(f"{ITUNES}owner/{ITUNES}name")
    return one_line(channel.findtext("title")), one_line(author), parse_items(raw)


def config_text(values):
    """templates/podcast.md の frontmatter と見出しに値を入れる。"""
    lines, fences = [], 0
    for line in TEMPLATE_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip() == "---":
            fences += 1
        key = line.partition(":")[0]
        if fences == 1 and key in values:
            line = f"{key}: {values[key]}"
        elif line == "# 番組名":
            line = f"# {values['name']}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def has_private_git():
    return (PRIVATE_DIR / ".git").exists()


def check():
    """通信せずに状態を表示する。足りないものがあれば 1 を返す。"""
    config = read_frontmatter() if CONFIG_PATH.exists() else {}
    missing_keys = [k for k in ("name", "listen_url", "rss_url", "host") if not config.get(k)]
    config_ok = CONFIG_PATH.exists() and not missing_keys
    note = f"（{', '.join(missing_keys)} が空）" if CONFIG_PATH.exists() and missing_keys else ""
    results = [
        (config_ok, f"番組の設定: {display(CONFIG_PATH)}{note}"),
        (CSV_PATH.exists(), f"エピソード一覧: {display(CSV_PATH)}"),
        (has_private_git(), f"整理データの git: {display(PRIVATE_DIR)}"),
    ]
    for ok, label in results:
        print(f"{'OK  ' if ok else '未  '}{label}")

    if has_private_git():
        remotes = subprocess.run(
            ["git", "-C", str(PRIVATE_DIR), "remote"], capture_output=True, text=True
        ).stdout.split()
        if remotes:
            print(f"注意: 整理データの git に remote があります（{', '.join(remotes)}）。公開しない前提のデータです")

    if all(ok for ok, _ in results):
        print("\nセットアップ済みです")
        return 0
    if note:
        print(f"\n{display(CONFIG_PATH)} の空の項目を書いてください")
    elif config_ok:
        print("\n`python3 scripts/setup.py --apply` で、足りないものだけを作れます")
    else:
        print("\n`python3 scripts/setup.py <番組URL>` で始められます")
    return 1


def setup(args):
    configured = CONFIG_PATH.exists()
    slug = slug_from_url(args.url) if args.url else None

    if configured:
        config = read_frontmatter()
        if not config.get("rss_url") or not config.get("listen_url"):
            raise SetupError(f"{display(CONFIG_PATH)} に listen_url か rss_url がありません。書き足してください")
        if slug and slug != slug_from_url(config["listen_url"]):
            raise SetupError(
                f"このクローンは別の番組（{config['listen_url']}）に設定済みです。"
                "番組ごとに別のクローンを作ってください"
            )
        if args.name or args.host:
            print(f"設定済みなので、--name / --host は使いません（変えるときは {display(CONFIG_PATH)} を直接直す）")
        rss_url = config["rss_url"]
    else:
        if not slug:
            raise SetupError("番組の URL を指定してください（例: https://listen.style/p/<番組slug>）")
        rss_url = f"https://rss.listen.style/p/{slug}/rss"

    need_csv, need_git = not CSV_PATH.exists(), not has_private_git()
    if configured and not need_csv and not need_git:
        print("セットアップ済みです。変更はありません")
        return 0

    values, items = None, []
    if not configured or need_csv:
        feed_name, author, items = load_feed(rss_url)
        if not configured:
            values = {
                "name": one_line(args.name) or feed_name,
                "listen_url": f"https://listen.style/p/{slug}",
                "rss_url": rss_url,
                "host": one_line(args.host),
            }
            if not values["name"]:
                raise SetupError("RSS に番組名がありませんでした。--name で指定してください")
            unspecified = f"未指定（配信者の表記: {author or '不明'}）"
            print(f"番組名: {values['name']}")
            print(f"ホスト名: {values['host'] or unspecified}")
        print(f"エピソード: {len(items)} 件")

    if not configured:
        print(f"作る: {display(CONFIG_PATH)}")
    if need_csv:
        print(f"作る: {display(CSV_PATH)}")
    if need_git:
        print(f"作る: {display(PRIVATE_DIR)} の git リポジトリ")

    if not args.apply:
        print("\n試し実行です（何も作っていません）。番組名とホスト名を確かめ、--host <名前> --apply を付けて実行してください"
              if not configured else "\n試し実行です（何も作っていません）。作るには --apply を付けてください")
        return 0
    if values and not values["host"]:
        raise SetupError("ホスト名を --host で指定してください（回答するときの一人称の主になります）")

    if values:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(config_text(values), encoding="utf-8")
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    if need_csv:
        from episodes_csv import FIELDNAMES, save_rows
        from sync_episodes import merge

        rows = []
        merge(rows, items)
        save_rows(rows, FIELDNAMES)
    if need_git:
        try:
            result = subprocess.run(["git", "init", str(PRIVATE_DIR)], capture_output=True, text=True)
        except FileNotFoundError:
            raise SetupError("git が見つかりません。git を入れてから、もう一度実行してください")
        if result.returncode != 0:
            raise SetupError(f"git init に失敗しました: {result.stderr.strip()}")

    print("\nセットアップできました。次は、気になる1話を選んで「〇〇の回を整理して」と頼んでください")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url", nargs="?", help="LISTEN の番組 URL")
    parser.add_argument("--name", help="番組名（省略時は RSS の番組名）")
    parser.add_argument("--host", help="ホスト名（作成するときは必須）")
    parser.add_argument("--apply", action="store_true", help="実際に作る（指定しなければ試し実行）")
    parser.add_argument("--check", action="store_true", help="通信せずに状態を表示する")
    parser.add_argument("--hook", action="store_true", help="SessionStart フック用。未設定のときだけ案内を出す")
    args = parser.parse_args()

    if args.hook:
        if not CONFIG_PATH.exists():
            print(HOOK_MESSAGE)
        return 0
    if args.check:
        return check()
    try:
        return setup(args)
    except SetupError as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
