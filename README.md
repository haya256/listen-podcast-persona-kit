# Podcast Knowledge Kit

LISTEN で配信されているポッドキャストの発言を整理し、「この人ならなんと答えるか」に**根拠付きで**答えられるようにするための道具一式。

AI（Claude Code）と一緒に使うことを前提にしている。番組を1話ずつ整理していくと、トピック別のスタンスと人物像が溜まっていき、質問に対して「いつ・どの回の・何分何秒の発言か」を示しながら答えられるようになる。

## Claude Code とは

[Claude Code](https://claude.com/claude-code) は、Anthropic の AI「Claude」に、手元のファイルの読み書きやコマンドの実行をさせられる道具。話しかけるだけで作業を進めてくれるので、このキットでは、エピソード一覧の作成、文字起こしの取得、まとめの作成、git へのコミットまで、会話しながら任せられる。git や Python の使い方を自分で覚えなくてもよい。

- **無料では使えない**: Claude の無料プランには Claude Code が含まれていない。Pro・Max などの有料プランに入るか、Anthropic の API を従量課金で使う。料金は[公式の料金ページ](https://claude.com/pricing)で確認する
- **使う場所**: ターミナルで `claude` コマンドとして使うほか、Claude のデスクトップアプリからも使える

## どんなことができるか

整理が溜まったところで、たとえば「<ホスト>に質問。好きな映像作品は？」と聞くと、次の形で答えが返る。

- **回答**: ホストの話し方をまねた文章。過去の発言から言えないことは推測と明記する
- **根拠**: 使った発言の「タイトル（公開日） mm:ss」とエピソードURL
- **補足**: 発言の時期（今も同じとは限らないもの）、プライバシーに配慮して答えなかったことなど

関係する回がまだ整理されていなければ、エピソード一覧のタイトルとタグから候補の回を挙げ、整理を提案してくる。その回を整理すると、そのまま答えられるようになる。

## 何が入っているか

| | |
|---|---|
| `CLAUDE.md` | AIへの指示。回答の作り方、根拠の示し方、整理のルール |
| `scripts/setup.py` | 番組の設定・エピソード一覧・整理データの git をまとめて用意 |
| `.claude/settings.json` | 番組が未設定のときに案内を始めるフックと、LISTEN のリモート MCP の更新系ツールの禁止 |
| `scripts/sync_episodes.py` | RSSからエピソード一覧（`episodes.csv`）を作成・最新化 |
| `scripts/fetch_transcripts.py` | 指定した回の文字起こし（VTT）を取得（LISTEN MCP Server が使えればそれで、なければ公開の文字起こしから） |
| `scripts/listen_mcp.py` | （応用編・任意）LISTEN の公式ツール「LISTEN MCP Server」で、限定回・有料回を含む文字起こしを取得。公開日時の補完と、番組の持ち主なら確認済みの誤認識の直しを LISTEN に反映することも |
| `scripts/listen_title.py` | （応用編・任意。番組の持ち主向け）エピソードタイトルを、LISTEN の REST API で変更 |
| `scripts/whisper_transcribe.py` | （応用編・任意）LISTEN に文字起こしがない回を、音声から Whisper で文字起こし |
| `scripts/check_knowledge.py` | 整理済みデータ（`episodes.csv` と `knowledge/`）の整合性を検査 |
| `scripts/check_public.py` | 公開前に番組固有の情報の混入を検査 |
| `scripts/podcast_config.py` / `scripts/episodes_csv.py` | 上のスクリプトが共用する部品（設定とパス、CSVの読み書き） |
| `templates/` | 設定と整理データの雛形 |

番組のデータそのものはこのリポジトリに入らない。`config/` `data/` `pmo/` は `.gitignore` 済み。

## 動作環境

- Python 3.9 以上。標準ライブラリだけで動くので、依存パッケージのインストールは不要
- [Claude Code](https://claude.com/claude-code)（整理と回答をAIに任せる部分。有料。「Claude Code とは」を参照）
- （任意）Whisper。LISTEN に文字起こしがない番組で、音声から文字起こしするときだけ必要（「応用編: Whisper で文字起こし（任意）」）

## 安全のために

このリポジトリの `CLAUDE.md` は、Claude Code が「このプロジェクトでの指示」として読み込む。他人が作ったリポジトリで Claude Code を起動するのは、その作者が書いた指示で AI を動かすことと同じなので、次の点に気をつける。

- 起動する前に、`CLAUDE.md` と `scripts/` に目を通す（スクリプトも、実行すれば手元で何でもできる）
- `.claude/settings.json` にも目を通す。Claude Code の起動時に `scripts/setup.py --hook` が自動で動く設定が入っている（番組が未設定かどうかを見て案内を出すだけで、通信もファイルの作成もしない）
- 確認を省くモード（`--dangerously-skip-permissions` など）で起動しない。通常のモードなら、コマンドの実行やファイルの書き換えのたびに許可を求められるので、見覚えのない操作は断れる
- 更新を取り込む（`git pull`）ときも、`CLAUDE.md`・`scripts/`・`.claude/` の変更に目を通す（「更新を取り込む」を参照）

## セットアップ

### 1. クローンする

1つの番組につき1つ、このリポジトリをクローンする。ディレクトリ名は番組に合わせておく（例: LISTEN の番組 URL `https://listen.style/p/<番組slug>` の slug を使って `podcast-<番組slug>`）。複数の番組を扱っても取り違えず、Claude Code の会話履歴やメモリもディレクトリごとに分かれる。

```bash
git clone https://github.com/haya256/listen-podcast-persona-kit.git podcast-<番組slug>
cd podcast-<番組slug>
```

デフォルトの名前（`listen-podcast-persona-kit`）でクローン済みなら、あとから名前を変えればよい。Claude Code を起動する前に変えておく（起動後に変えると、それまでの会話履歴やメモリが新しい名前のディレクトリに引き継がれない）。

```bash
mv listen-podcast-persona-kit podcast-<番組slug>
```

### 2. Claude Code を起動して話しかける

```bash
claude
```

「こんにちはー」などと話しかければ、Claude Code が対象の番組を聞いてくる。LISTEN の番組 URL を伝え、番組名とホスト名を確かめれば、設定・エピソード一覧・整理データの git の用意まで進めてくれる。終わったら、「〇〇の回を整理して」「ホストなら〜になんて答える？」のように話しかける（詳しくは「使い方」）。

API トークンや Node.js は要らない。番組の URL は、LISTEN で番組のページを開いてコピーする。

### 自分で進める場合

Claude Code に任せず手で進めるときも、コマンドは同じ。

```bash
python3 scripts/setup.py https://listen.style/p/<番組slug>                            # 試し実行（何も作らない）
python3 scripts/setup.py https://listen.style/p/<番組slug> --host <ホスト名> --apply  # 作成する
python3 scripts/setup.py --check                                                      # 状態を確かめる（通信しない）
```

次の3つができる。既にあるものは上書きせず、足りないものだけを作る。

- `config/podcast.md` — 番組の設定。番組名は RSS から取る。扱うときの注意などは、あとから書き足せる
- `data/private/episodes.csv` — エピソード一覧。新しい回が配信されたら `python3 scripts/sync_episodes.py --apply` で最新化する（タグなど手で書いた列は上書きされない）
- `data/private` の git リポジトリ — 整理データは別の git で管理する（理由は「データの置き場所」を参照）

## 更新を取り込む

すでに使っているクローンに、このキットの新しい版を取り込む手順。Claude Code に「更新を取り込んで」と頼んでもよい。`config/` と `data/` は git 管理外なので、番組の設定と整理データは変わらない。

```bash
git status                                                  # キットのファイルを変更していないか
git fetch
git diff HEAD origin/main -- CLAUDE.md scripts .claude      # 変更に目を通す
git pull --ff-only
python3 scripts/setup.py --check                            # 状態を確かめる
```

終わったら Claude Code を起動し直す。セットアップをやり直す必要はなく、API トークンを使った方法もそのまま使える。

- `CLAUDE.md` を書き換えていた場合は、番組固有のルールを `data/private/policy.md` に移してから取り込む
- 自分で作った `.claude/settings.json` があると、`git pull` が止まる。中身を `.claude/settings.local.json` に移してから取り込む
- それ以外の理由で `git pull` が止まったときは、強制せずに `git status` で状況を確かめる

## 使い方

### 1話ずつ整理する

整理したい回の文字起こしを取る。公開日時キー・slug・CSVの公開日時表記のどれでも指定できる。

```bash
python3 scripts/fetch_transcripts.py 20260705-073500
```

番組によっては、文字起こしの VTT ファイルが公開されておらず、エピソードページにだけ表示されている。その場合はページに表示されている文字起こしから VTT を組み立てる。どちらもない番組では、Whisper を入れておけば音声から文字起こしできる（「応用編: Whisper で文字起こし（任意）」）。

あとは Claude Code に「この回を整理して」と頼む（タイトルや日付で伝えれば、AIが一覧から回を特定して文字起こしの取得から進める）。`CLAUDE.md` の手順に従って、次のものが作られる・更新される。

- `knowledge/episodes/<キー>.md` — その回の要約、`[mm:ss]` 付きの発言、文字起こしの誤認識メモ
- `knowledge/topics/<トピック>.md` — トピックごとのスタンスの要点と関連エピソード
- `knowledge/persona.md` — 話し方・価値観・プロフィール
- `episodes.csv` のタグ列

**一括取得はしない設計にしている。** 1話ずつ、気になった回から手を付けるのが続けるコツ。

### 整理が済んだら検査する

```bash
python3 scripts/check_knowledge.py --fix
```

整理を重ねると、ファイル同士の食い違いが起きやすくなる。コミットの前にこれを実行し、問題が0件になるまで直す。`--fix` を付けると、トピックの関連エピソード・人物の登場エピソードの並び順（日付の新しい順）だけは自動で直す。検査するのは次の点。

- `episodes.csv` の改行コードが CRLF のままか
- まとめの frontmatter（`key` / `published` / `topics`）が、ファイル名や `episodes.csv` と合っているか
- 整理済みの回の文字起こし列が「あり」か
- トピックのファイルがあり、その関連エピソードにまとめへのリンクがあるか
- 各トピックの関連エピソードが日付の新しい順か
- 関連エピソード・登場エピソードのリンク行が `- [YYYY-MM-DD](../episodes/<キー>.md)` の形で始まっているか
- トピックと人物像のリンク先が存在するか

### 質問する

「<ホスト>に質問。〇〇は？」のように聞く。答え方のルールは `CLAUDE.md` にある。主なものは次のとおり。

- 根拠は必ず発言から取る。発言から直接言えないことは「推測」と書き、どの発言から類推したかを示す
- 関係する発言がなければ、作らずに「まだ話していない（または未整理）」と答える
- 習慣や好みなど時期で変わりうることは、補足に発言時期を書く。時期の違う発言で内容が変わっていれば、新しいほうを優先する
- 住んでいる場所、家族、健康など、身バレや私生活の露出につながる情報は、データにあっても答えない
- フォロワー限定回・有料回の内容は答えに使わない（次の節を参照）

## 限定回・有料回の扱い

フォロワー限定回と有料回（`episodes.csv` の「フォロワー限定」列が `TRUE`、または「有料」列に金額が入っている回）は、文字起こしが手に入れば整理してよい。ただし回答には使わない。

- MCP Server を使わないときの `fetch_transcripts.py` は公開の文字起こししか取れないので、これらの回はスキップする。番組の持ち主なら、応用編の LISTEN MCP Server 連携（API トークンを使う）で取れる
- まとめの frontmatter に `access: followers` または `access: paid` を入れる
- 中身はその回のまとめファイルだけに書き、トピックには「回答には使わない」と添えたリンクだけを置く
- 関係する発言があるときは、回答の補足で「限定公開（または有料）の回で話している」とだけ伝え、公開日・タイムスタンプ・まとめファイルのパスを示す。タイトル・URL・中身は書かない

## 応用編: リモート MCP（任意）

LISTEN のリモート MCP（`https://listen.style/mcp`）を Claude Code につなぐと、自分の番組・フォロー中の番組を探したり、エピソードの情報を見たりするのを会話の中で頼める。API トークンも Node.js も要らず、ブラウザで許可するだけで使える。つながなくても他の機能はすべて動く。

```bash
claude mcp add --transport http --scope local listen https://listen.style/mcp
```

このクローンのディレクトリで実行し、Claude Code を起動し直して `/mcp` から `listen` を選び、ブラウザで許可する。

- 許可画面では、書き込みを許可しない既定のままでよい
- 複数のクローンで使うときは、クローンごとに `claude mcp add` を実行する。ブラウザでの許可は、同じパソコンなら最初の1回だけでよい（`claude mcp list` で `listen` が Connected になっていれば使える）
- 番組の一覧で分かるのは番組名や ID などで、番組の URL は含まれない。セットアップに使う URL は、LISTEN の番組ページからコピーする
- フォロー中の番組は、一部（20件ほど）しか返らないことがある
- 名前は `listen` のままにする。`.claude/settings.json` で、文字起こしの書き換えやコメントの削除などの更新系ツールを、この名前で禁止しているため
- ここでの許可は `scripts/` のスクリプトからは使えない。限定回・有料回の文字起こしの取得、誤認識の直しの反映、タイトルの変更には、次の節の API トークンが要る
- やめるときは `claude mcp remove --scope local listen`

## 応用編: LISTEN MCP Server 連携（API トークンを使う・任意）

ここまでの機能は、LISTEN の API トークンがなくてもすべて使える。LISTEN の「API Tokens」設定ページでトークンを発行すると、LISTEN の公式ツール「[LISTEN MCP Server](https://listen.style/document/mcp_server)」を通して、次のことができる。

- 文字起こしを、エピソードページの HTML を読み取らずに取る（`fetch_transcripts.py` は、使えるときは自動でこちらを使う）
- 番組の持ち主なら、フォロワー限定回・有料回の文字起こしも取る
- 番組の持ち主なら、確認済みの誤認識の直しを LISTEN の文字起こしに反映する（`fix`。書き込みの権限があるトークンが要る）

必要なもの:

- 環境変数 `LISTEN_API_TOKEN`。`fix` 以外は読み取りだけなので read 権限で足りる。トークンはリポジトリやファイルに書かない
- `npx`（Node.js）。MCP Server は、ヘルプに書かれた版（v1.1.0）を `npx` で起動する

```bash
LISTEN_API_TOKEN=<トークン> python3 scripts/fetch_transcripts.py 20260705-073500     # MCP Server で取る
LISTEN_API_TOKEN=<トークン> python3 scripts/listen_mcp.py transcript 20260705-073500 # 同じ
LISTEN_API_TOKEN=<トークン> python3 scripts/listen_mcp.py sync                       # 公開日時の補完（ドライラン）
LISTEN_API_TOKEN=<トークン> python3 scripts/listen_mcp.py sync --apply               # 書き込む
LISTEN_API_TOKEN=<トークン> python3 scripts/listen_mcp.py fix 20260705-073500 fixes.json          # 直しの試し実行
LISTEN_API_TOKEN=<トークン> python3 scripts/listen_mcp.py fix 20260705-073500 fixes.json --apply  # LISTEN に反映
```

1Password に保存しているなら、`LISTEN_API_TOKEN="$(op read 'op://<保管庫>/<項目>/credential')" python3 scripts/...` のように、実行のときだけ渡せる。

- `transcript`: 指定した回の文字起こし（VTT）を取得する。指定の仕方は `fetch_transcripts.py` と同じ。エピソード ID は新しい50話の一覧から探し、見つからない古い回はエピソードページを1回だけ取得して探す
- `sync`: MCP Server のエピソード一覧は新しい50話だけで、slug・公開範囲・価格を返さない。そのため行は追加せず、公開日時が空の行を埋めることと、`episodes.csv` にない回（RSS に載らないフォロワー限定回など）を表示することだけをする
- 番組 ID は `config/podcast.md` の `podcast_id:` に書いておける。なければトークンの持ち主の番組から番組名で探し、見つからなければ番組名で検索する。1件に決まれば使って、書く値を表示する
- `fix`: 確認済みの直しを、1話ずつ LISTEN の文字起こしに反映する。直しは `[{"time": "01:22", "before": "ポットキャスト", "after": "ポッドキャスト"}]` のような JSON で渡す。`time` の前後15秒の発言に `before` がちょうど1か所あるときだけ、その語句を置き換える（発言を丸ごと書き換えない）。既定は試し実行（LISTEN にも dryRun で送る）で、`--apply` のときだけ反映し、反映したらその回の VTT を取り直す。文字起こしの版（version）が途中で変わったときやエラーのときは、再試行せずに止める
- 呼ぶのは読み取りのツールだけ。例外は `fix` で、そのときだけ文字起こしの本文を直すツール（`update_episode_transcript_segments`）を呼ぶ。ほかの更新系のツールは呼ばない
- LISTEN の GraphQL API は直接呼ばない。LISTEN の [API ドキュメント](https://listen.style/api-docs)で、スマホアプリ用の内部 API として「依存しないでください」とされているため

## 応用編: タイトルの変更（任意・番組の持ち主向け）

LISTEN MCP Server にはタイトルを変えるツールがないので、`listen_title.py` は LISTEN の [REST API](https://listen.style/api-docs)（`PATCH /api/v1/episodes/{ID}`）でタイトルを変える。

```bash
LISTEN_API_TOKEN=<トークン> python3 scripts/listen_title.py 20260705-073500 "新しいタイトル"          # 試し実行（何も変えない）
LISTEN_API_TOKEN=<トークン> python3 scripts/listen_title.py 20260705-073500 "新しいタイトル" --apply  # 変更して、episodes.csv も直す
```

- トークンには update 権限が要る。番組 ID は `config/podcast.md` の `podcast_id:` を使う（なければ `listen_mcp.py sync` で表示される値を書く）
- 1回に1話だけ。試し実行は、LISTEN の今のタイトルが `episodes.csv` と同じことを確かめて、新旧のタイトルを表示するだけ（API に試し実行の仕組みがないので、変更は送らない）
- `--apply` のときは、取得したときの revision を付けて送るので、途中で他の編集が入っていれば止まる。変更後にもう一度取得して確かめてから、`episodes.csv` を直す
- `title` は、API ドキュメントの PATCH の項目には載っていない（送ると変わることは確かめた）。使えなくなったら止まるので、そのときは LISTEN の画面から変える

## 応用編: Whisper で文字起こし（任意）

LISTEN に文字起こしがない番組（`fetch_transcripts.py` の結果が「なし」になる回）でも、[Whisper](https://github.com/openai/whisper) を入れておけば、RSS の音声から文字起こしできる。Whisper がなくても他の機能はすべて動く。

### 入れ方

`whisper` コマンドと ffmpeg が使えれば、入れ方は何でもよい。Ubuntu（WSL を含む）なら、ffmpeg 以外は sudo なしで次のように入れられる（PyTorch ごと入るので数GBある）。

```bash
sudo apt install ffmpeg   # 入っていなければ
python3 -m venv ~/.local/share/whisper-venv
~/.local/share/whisper-venv/bin/pip install -U openai-whisper
ln -s ~/.local/share/whisper-venv/bin/whisper ~/.local/bin/whisper   # ~/.local/bin が PATH にある前提
whisper --help
```

`pipx install openai-whisper` や `uv tool install openai-whisper` でもよい。モデルは初回の実行時に `~/.cache/whisper` へダウンロードされる。

### 使い方

```bash
python3 scripts/whisper_transcribe.py 20260705-073500
python3 scripts/whisper_transcribe.py 20260705-073500 --model large-v3
```

- 指定の仕方は `fetch_transcripts.py` と同じ。1話ずつ、整理したい回だけに使う
- 音声は一時ディレクトリにダウンロードし、終わったら消す。結果は `data/transcripts/<slug>.vtt` に保存し、`episodes.csv` の「文字起こし」列を `あり` にする
- フォロワー限定回・有料回は RSS に音声がないのでスキップする
- モデルの既定は `turbo`（`--model` か環境変数 `WHISPER_MODEL` で変えられる）。NVIDIA の GPU があれば数分で終わる。GPU がないとかなり遅いので、`small` などに下げるとよい
- 番組名とホスト名（`config/podcast.md`）をヒントとして渡しているが、固有名詞の誤認識は LISTEN の文字起こしより多くなりうる。整理のときに誤認識メモで補う

## データの置き場所

```
config/podcast.md          対象番組の設定（git管理外）
data/
├── transcripts/           文字起こしVTT（再取得できるので git 管理しない）
└── private/               整理データ。ここを別の git リポジトリにする
    ├── episodes.csv       全話の一覧（タグ列でテーマ別に探せる）
    └── knowledge/
        ├── persona.md     話し方・価値観・プロフィール
        ├── topics/        トピックごとのスタンス
        └── episodes/      回ごとの要約・発言
pmo/                       運用メモ（git管理外）
```

整理データには発言者のプライベートな内容が含まれるので、公開しない前提で扱う。`data/private/` は親の `.gitignore`（`data/`）で除外されているので、公開リポジトリ側に巻き込まれることはない。

`episodes.csv` の「公開日時」（JST、`YYYY-MM-DD HH:MM:SS`）が各回のキーになる。まとめのファイル名はこれを `YYYYMMDD-HHMMSS` にしたもの。話数は参考情報として残しているだけで、管理には使わない。既存の行の番号が公開日時の古い順に1からの連番にそろっていれば、`sync_episodes.py` が新しく追加した回に続きの番号を振る（RSS に出ないフォロワー限定回を手で足したときは、その後ろの回の番号を振り直す）。

## 公開前の確認

```bash
python3 scripts/check_public.py
```

`config/podcast.md` から番組名・ホスト名・URL・番組slugを読み取り、git が追跡しているファイルに混入していないか検査する。1件でも見つかれば終了コード1を返す。

## 環境変数

| 変数 | 既定値 | 用途 |
|---|---|---|
| `PODCAST_DATA_DIR` | `./data` | データの置き場所を別の場所にしたいとき |
| `LISTEN_API_TOKEN` | なし | 応用編の LISTEN MCP Server 連携（`listen_mcp.py`、`fetch_transcripts.py`）とタイトルの変更（`listen_title.py`）を使うときだけ必要 |
| `WHISPER_MODEL` | `turbo` | 応用編の `whisper_transcribe.py` で使う Whisper のモデル |

## LISTEN へのアクセスの作法

このキットは、LISTEN にアクセスするとき次のようにふるまう。

- 名乗る: User-Agent に、キットの名前とこのリポジトリの URL（`listen-podcast-persona-kit (+https://github.com/haya256/listen-podcast-persona-kit)`）を入れる。利用者個人の名前や連絡先は入れない
- 正面から使う: 文字起こしは、使えるときは LISTEN の公式ツール（LISTEN MCP Server）で取る。ページの HTML を読み取るのは、それが使えないときだけ
- 少しずつ: 取得は利用者が指定した1話ずつ。リクエストの間は空ける
- 断られたら止まる: 403・429 などのエラーが出たら、再試行せずに止まる。User-Agent を変えるなどして通そうとはしない

## 注意

- LISTEN の公式ツールではない。LISTEN の仕様が変わると、RSS や文字起こしの取得が動かなくなることがある
- 使う人は、LISTEN の[利用規約](https://listen.style/terms-of-service)（ヘルプやガイドラインを含む）と配信者の意向に従い、自分の責任で使うこと。このキットは MIT ライセンスで、無保証で提供している
- 文字起こしは LISTEN の自動生成なので、固有名詞の誤認識が多い。まとめの「誤認識メモ」に残していく
- 文字起こしと整理データは、番組の発言をもとにした個人用のデータとして扱う。原文の長い引用は避け、要約と短いフレーズにとどめる
- 自分以外の番組を対象にするときは、配信者の意向に配慮すること

## ライセンス

[MIT License](LICENSE)
