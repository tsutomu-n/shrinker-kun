# 通常軽量化GUIのローカル実装・検証

2026-10-11、日本時間。基準HEAD `efd0863319af840c399dec0fb3d6f337d5e67ebf`、branch main。
以下は未コミットの作業ツリーに対する検証。commit/push/PR/デプロイを示すものではない。
この冒頭と従来の画面証拠は最初の実装検証時点の記録。後続のポート強化・Git統合・運用反映は末尾へ追記する。
開始時からあるAGENTS.mdの変更は保持し、本作業では編集していない。

## 実装

[local-gui](../../../local-gui/README.md)はPython 3.13/NiceGUIの独立project。
[run-karufile.cmd](../../../run-karufile.cmd)からprepared環境で起動する。
用途→入力/保存先→確認→実行→今回結果の日本語操作を提供する。
詳細設定は通常画像の形式/EXIF、明示選択Excel、compact動画の音声除去/safe、PDF比較。
字体置換などの追加PDF許可は既存CLIに残す。Web掲載用は画像専用GUIの別入口を案内する。

orchestratorの事前検査と最終report/manifest/source/output/request/SHA照合を共用し、
有限の通知だけをGUIへコピーする。stdoutの解析や過去のreportによる成功判定はしない。
1ジョブのcontrollerはtabと独立し、二重開始を拒否し、新実行で前回結果を消す。
HTTP Host/OriginとSocket.IO Originをloopbackに限定。入力ファイルの静的公開は行わない。
成功・原本保持・失敗・未確認、容量増加、復旧コピーを区別する。
完成フォルダーを開く直前に出力identity/path/link/SHAを再確認する。

実行前の一覧確認は書込みなし。通常dry-runは状態/レポートを更新する場合がある。
子processor起動はuv `--no-sync --offline`。既存PDFのqpdf自動取得は維持し画面でも説明する。
8081は既存の別プロセスで使用されていたため、通常GUIは8090を使用する。既存プロセスには変更なし。

## 自動検証

rootで実行。orchestratorだけそのディレクトリで実行した。

| 実行コマンド | 結果 |
|---|---|
| `uv run --project pdf-shrink python -m pytest -q pdf-shrink/tests` | 471 passed / 4 skipped / 1 warning |
| `uv run --project media-shrink-tool --extra gui --extra dev python -m pytest -q media-shrink-tool/tests` | 215 passed |
| `uv run --project excel-shrink python -m pytest -q excel-shrink/tests` | 187 passed |
| `uv run --project video-shrink python -m pytest -q video-shrink/tests` | 113 passed |
| orchestrator: `uv run --with pytest python -m pytest -q` | 475 passed |
| `uv run --project local-gui --extra dev python -m pytest -q local-gui/tests` | 21 passed |
| 各projectのsrc/tests、karufile.py/orchestrator、local-guiのcompileall | exit 0 |
| `uv run --script karufile.py --help` | exit 0 |
| `uv lock --project local-gui --check` | exit 0、55 packages |
| `git diff --check` | exit 0 |

合計 **1482 passed / 4 skipped**。PDFのwarningは既存フォームのpikepdf PageCopyWarning。
skipを実資料の表示・印刷確認として扱わない。

新しい回帰にはobserver例外/改変、report欠落、source変更、復旧コピー、prepared子起動、
二重開始、終了待ち、再実行失敗、結果欠落、unknown容量、容量増加、画像decode失敗案内、
Excelの入力切替直後の選択消去、動画保護コピーの再利用、実prepared画像pipelineを含む。
独立レビューの2件を修正し、再レビューに重大指摘なし。

## 実ブラウザー・ローカル実行

Windowsのprepared Pythonで起動し、Playwright CLIのheaded Chromeで操作した。
以下の画像/PDFは今回作った合成fixtureであり、利用者の実資料ではない。

- 日本語・空白を含む入力pathで一覧確認、既定出力名、対象件数を確認。
- 画像の一覧→dry-run→通常変換→再利用。原本SHA不変とdry-run時の完成画像なしはGUI integration testでも検証。
- 正常画像2件＋壊れた画像1件を処理し、成功2件/失敗1件、未確認容量、失敗の日本語案内を確認。容量が増えた行も表示。
- 開始直後にreloadし、終了後の同じjob結果を確認。別tabにも同じjob識別と結果を表示。
- PDF1冊を入力し、隣の壊れたPDFを探索しないことを確認。図形を含む1ページPDFは原本保持コピー。
- 音声付き3秒の合成動画をGUIのcompactで変換し、成功1件・62.5%削減を確認。音声除去を明示した別runも成功1件・63.9%削減、ffprobeで音声streamなしを確認。これは利用者の実動画の品質受入ではない。
- 不正Host/外部OriginはHTTP 403、正当なloopback Hostは200。実Socket.IO WebSocketでもlocal Originの接続成功、外部Originの403拒否を確認。
- Pythonの実行環境からFFmpeg/ffprobeを検出。PowerShellのコマンド探索だけで不足と判定しない。
- 実Windows cmdのport競合は日本語案内で非ゼロ終了し、依存の導入を行わない。
- 1440pxと390pxでページの横はみ出しなし。最終操作中のpageerrorは0。

[PC画面](gui-desktop.png)・[狭い画面](gui-mobile.png)は最終の部分失敗結果。
縦スクロールは意図した動作。名前・結果・理由を確認でき、操作や文字の重なりはない。
fixture/完成画像/内部reportはignoredのoutput/playwrightに置き、公開用の記録へ混ぜていない。
機械証拠と合成PDFの原本/出力SHAは[browser-check.json](browser-check.json)に記録する。

## 文書と生成物

MANUAL/REFERENCE/root・component READMEとExecPlanを実装に合わせた。
guideはtemplateからbuild/check/render-printを実行し、5幅・リンク・offline・console・A4全8ページを確認。
全8ページとPC/狭幅を目視し、[guide REVIEW](../../guide/REVIEW.md)へ記録した。
構成図はarchitecture JSONから再生成し、showcase9/9、errors/warnings 0、4幅containment成功。
最小/最大の明暗4画像を確認し、[構成図review](../../architecture/karufile-runtime.compact.review.md)へ記録した。
現在のコード・JSON・HTMLのSHAは[worktree snapshot](../../architecture/karufile-runtime.compact.worktree.json)を参照。

## 未確認・初版の範囲

実写真/NAS（UNC・割当drive・切断）/実PDF・Excel表示と印刷/実動画・音声/利用者本人の操作受入は未実施。
実資料の動画/音声の受入は合成動画の変換とは区別する。
nativeファイル選択dialogの実NAS操作、Explorer表示、実プリンターも未確認。
安全な途中取消し、サーバー再起動後のjob復元、別GUIサーバーとの入出力排他は提供しない。
起動ウィンドウを処理完了まで保ち、別のGUIと同じ入力・保存先で同時実行しないこと。
既存outputには過去のファイルが残る場合があるため、今回結果の成功/保護/失敗を確認して使う。

ローカル実装と検証は完了。実運用の受入には利用者の実資料・NAS・表示/再生環境による別検証が必要。

## ポート競合処理の追加検証と運用反映

2026-10-11の追加依頼でcommit/pushと、このPCの通常GUI（127.0.0.1:8090）への反映を承認。
反映前の8090にはlistenerがなかったため、終了する既存の通常GUIプロセスはなかった。
起動前にWindowsの排他的bindを検査し、使用中/予約・アクセス制限/その他の失敗を分けて日本語案内する。
事前検査後にportが占有されるraceも、実NiceGUI/Uvicornの失敗を捕捉して案内・非ゼロ終了する。
finallyでcontrollerをcloseする。URL、起動済みKaruFileの確認、SEへの依頼、エラーコードを表示する。
port/Host/Originの固定、依存のprepared起動を維持。既存processの自動停止や権限変更はしない。

GUI suiteは28 passed。7件の追加ケースで実socket競合、誤ったエラー分類、起動例外後のclose、
実frameworkのbind race、正常起動のloopback/Originを確認した。
全体再実行: PDF 471 passed/4 skipped/1既存warning、画像GUI込み215 passed、Excel 187 passed、
動画113 passed、orchestrator 475 passed、通常GUI 28 passed。合計 **1489 passed/4 skipped**。
各processor・root/orchestrator・GUIのcompileall、root CLI help、GUI lock確認、diff確認も成功。
Git/稼働確認は反映後の記録を参照。

2026-10-11 19:23（東京）、runtimeを`2a07770`としてmainへ直接commitし、origin/mainへpushした。
merge commitではない。AGENTS.mdの既存変更は収録せず保持した。
`run-karufile.cmd`をこのPCで背景起動し、127.0.0.1:8090のlistenerと日本語GUIを確認。
正当HostはHTTP 200、不正Host/外部Originは403、実Socket.IOはlocal成功/外部403。
さらに実ランチャーの二重起動が日本語案内・exit1となり、稼働中の元serverがHTTP 200のまま残ることを確認した。
稼働ファイルは収録済みruntimeとGitの正規化比較で一致し、記録時のremote mainとも一致した。
PID・時刻・runtime revision・raw SHAは[deployment.json](deployment.json)に記録している。
この文書・索引・source snapshotの後続commitは運用証拠の追加だけで、runtimeコードを変えない。
この反映はこのWindows PCの通常GUIを対象とし、外部の公開サイトへのdeployや実資料の品質受入を示さない。
