# 統合ローカルWeb GUI: 成功例からの設計調査

調査日: 2026-10-10（東京、日本）。状態: 調査段階、本体未実装。
ローカル実装の根拠: `15fa6597eb63c1e41dfd285abc126bdc682e596a`。
取得日時・資料SHA・候補の現在情報は [出典台帳](2026-10-10-unified-local-gui.sources.json) に記録する。

## 結論

既存のNiceGUIを活かした、同じWindows PCのブラウザーで動く統合画面を推奨する。
参考にするのは、Stirling PDFの用途別入口、HandBrakeのプリセットとジョブ表示、
ConvertXの複数ファイル一覧とファイル別結果である。利用形態は3件とも `reference_only`。
各製品をKaruFileの処理エンジンとして組み込む案は採用しない。

KaruFileのPDF・通常画像・明示選択Excel・compact動画は、現在のorchestratorと各処理系へ委譲する。
Web掲載用マスターは既存の独立した画像処理経路を使う。統合画面の入口から双方へ案内する構成が有力である。
具体的なモジュール配置と結果通知の方法は次の設計段階で確定する。

これは操作設計の推奨であり、候補のコード、画像、アイコンの移植可否を承認するものではない。
「ブラウザーで操作する」と「全処理をブラウザー内で行う」は異なる。今回の推奨では処理はローカルPython側で行う。

## 調査の問いと範囲

問い: 原本保護と既存の処理契約を維持したまま、担当者がコマンドを入力せずKaruFile全体を使うには、
どの実在製品の操作を参考にし、どの既存実装を再利用するのが適切か。

- 利用者: Windows PCの担当者。日本語で入力・用途・保存先・結果を確認する。
- 対象: 同じPCのローカルWeb GUI。社内共有サーバーや公開サービスは別段階の設計対象。
- 最新確認が必要な情報: 上流の保守状態、release、README、LICENSE、build manifest。
- ローカル確認で判断する情報: CLIの入力単位、責務境界、出力・検証・dry-run・原本保護契約。
- 調査の停止基準: 3参考例の一次資料、ライセンス、実装基盤、保守状況と、KaruFileへの対応・不適合が揃うこと。

## 方法と証拠の限界

`github-stars-oss doctor --smoke` はPASS。4096件、snapshotは `2026-09-13T03:44:06.749393Z`。
`PDF web app self hosted`、`video converter GUI queue`、`image compression browser local`で検索し、
追加検索でPython UI・Squoosh・HandBrakeも確認した。snapshotは候補発見用であり、現在の状態とは区別した。

Stirling PDFとConvertXはcatalog内で発見し、`enrich`でREADME・LICENSE・manifestを取得した。
`enrichment-summary.json` / `enrichment-index.json`ともFETCHED、2件、incomplete=0、repo_id一致。
HandBrakeを含めた最初のenrichは `CATALOG_MISS` だったため、該当2件だけをenrichし直した。
HandBrakeは長時間処理の参考としてStar外の公式資料・公開APIを別途確認した。

本調査での「成功例」は、公開された製品、維持された操作資料、release、現行ソース、
利用の広がりを示す公開情報を持つ参考事例という意味である。Star数だけで選定していない。
各製品の利用者テスト、業務成果、障害率、KaruFileでの使いやすさが実証されたという意味ではない。

ブラウザー接続は `No browser is available`、接続先一覧は空だった。
公式README/操作資料の画像と既存KaruFileの保存済み画面を目視確認したが、
参考製品の実操作・変換・通信・Windowsインストールは検証していない。
HandBrakeの公式画面画像は1.8.0時点の説明画像で、調査時点のreleaseは1.11.2。両者を混同しない。

## 参考例の比較

取得日は3件とも2026-10-10 JST。各資料の正確なUTC取得時刻は出典台帳を参照する。

| 候補・利用形態 | 確認した操作とKaruFileへの適合（適合判断は推論） | 根拠・取得状態 | 懸念 | 最小の次検証 |
|---|---|---|---|---|
| [Stirling PDF](https://github.com/Stirling-Tools/Stirling-PDF) / reference_only | 用途からツールを選び、入力→設定→実行→結果へ進む。KaruFileも用途別入口と詳細設定の整理に利用できる | [README](https://github.com/Stirling-Tools/Stirling-PDF/blob/main/README.md)、[LICENSE](https://github.com/Stirling-Tools/Stirling-PDF/blob/main/LICENSE)、[build.gradle](https://github.com/Stirling-Tools/Stirling-PDF/blob/main/build.gradle): FETCHED | MITを基本にディレクトリ別の例外を持つopen-core。Java/Spring等の処理基盤は現行KaruFileと異なる | 通常処理・動画を含む処理・Web掲載用を選び、対象と出力先が実際の契約どおり表示される |
| [HandBrake](https://github.com/HandBrake/HandBrake) / reference_only | プリセット選択、ジョブの状態・入力・出力・設定要約、詳しいログの分離。長いPDF/動画処理で画面が応答する設計の参考 | [README](https://github.com/HandBrake/HandBrake/blob/master/README.markdown)、[LICENSE](https://github.com/HandBrake/HandBrake/blob/master/LICENSE)、[Windows project](https://github.com/HandBrake/HandBrake/blob/master/win/CS/HandBrakeWPF/HandBrakeWPF.csproj): FETCHED | GPLv2を中心に複数license。Windows GUIはWPF。多重実行・待ち行列・停止をそのまま導入するとKaruFile側の追加契約が必要 | 長い1ジョブ中も画面が操作に応答し、タブの再接続で同じ実行を表示する。二重開始は拒否する |
| [ConvertX](https://github.com/C4illin/ConvertX) / reference_only | 複数ファイルをまとめ、形式を選び、ファイル別statusと結果への操作を表示。結果一覧と失敗分の区別の参考 | [README](https://github.com/C4illin/ConvertX/blob/main/README.md)、[LICENSE](https://github.com/C4illin/ConvertX/blob/main/LICENSE)、[package.json](https://github.com/C4illin/ConvertX/blob/main/package.json): FETCHED | AGPLv3。アップロードを前提にする。既定の定期削除と無制限並列はKaruFileの採用条件に合わない | 成功1件・保護1件・失敗1件の入力で、3件を区別し、失敗分には完成ファイルへの操作を出さない |

現行ソースは3件ともarchived=false。最新の非prerelease公開版は次のとおり（公開日はUTC）。

| 製品 | release | 公開日 | 一次資料 |
|---|---|---|---|
| Stirling PDF | v3.1.0 | 2026-10-05 | [release](https://github.com/Stirling-Tools/Stirling-PDF/releases/tag/v3.1.0) |
| ConvertX | v0.19.0 | 2026-09-26 | [release](https://github.com/C4illin/ConvertX/releases/tag/v0.19.0) |
| HandBrake | 1.11.2 | 2026-06-07 | [release](https://github.com/HandBrake/HandBrake/releases/tag/1.11.2) |

HandBrakeのmaster上のproject内versionはrelease値と異なる。manifestから公開版を推測せず、release APIで確認した。
Stirling PDFのREADMEの広いローカル処理説明より、[現行ガイド](https://docs.stirlingpdf.com/)の処理場所の説明を優先する。
同ガイドはクラウド/接続サーバーへ送る経路も説明しており、デスクトップ利用だけで常にPC内完結とは判断できない。

### 操作の根拠

- Stirling PDF: [用途別ツール一覧](https://docs.stirlingpdf.com/functionality/)、[圧縮手順](https://docs.stirlingpdf.com/Functionality/Compress/)、[公式入口画像](https://raw.githubusercontent.com/Stirling-Tools/Stirling-PDF/main/docs/images/home-light.png)。画面の両側に多数の機能を並べる構成全体を移す必要はなく、用途から選べる部分を参考にする。
- HandBrake: [Queue](https://handbrake.fr/docs/en/latest/advanced/queue.html)、[process isolation](https://handbrake.fr/docs/en/latest/technical/process-isolation.html)、[公式Windows Queue画像](https://handbrake.fr/docs/en/images/windows/queue-1.8.0.png)。Queue資料ではジョブごとに出力名を区別する。分離資料には有効化/無効化の説明に食い違いがあるため、その設定可否は根拠にしない。
- ConvertX: [公式入力画面](https://raw.githubusercontent.com/C4illin/ConvertX/main/images/preview.png)、[結果画面source](https://github.com/C4illin/ConvertX/blob/main/src/pages/results.tsx)、[ジョブ開始source](https://github.com/C4illin/ConvertX/blob/main/src/pages/convert.tsx)。失敗行で出力への操作を無効にする処理を確認。ジョブの終了と全ファイル成功は区別する必要がある。
- 補助例: [Squoosh](https://squoosh.app/)の画像確認の流れは比較表示の参考。ただし画像専用であり、KaruFile全体の基盤候補にはしない。今回の最終候補3件には含めない。

## KaruFileの確認済み現状

1. [karufile.py](../../karufile.py)はstdlibのorchestratorを呼ぶ。`uv run --script karufile.py --help`はexit 0。
2. [orchestrator](../../orchestrator/shrink_all.py)の`build_parser` / `main`は入力フォルダーまたはPDF1冊を受け取り、各処理系を順に呼ぶ。任意の混在ファイルをチェックして一括選択するroot機能はない。
3. root standardは動画を探索・コピーしない。Excelは`--excel-pattern`で明示選択したxlsxだけを処理する。
4. PDF/画像/Excel/動画のレポート読取りと`*_matches_inputs`による検証、最後のsource baseline照合を現在のmainが所有する。mainの返り値はexit codeで、統合結果は表示される。統合GUIが使う全体の構造化結果/進捗通知は現在ない。
5. [画像GUI](../../media-shrink-tool/src/media_shrink/gui.py)には画面から独立したcontroller、二重開始防止、tab切断後の実行継続、previewとの排他、結果リセット、Host/Originチェックがある。
6. [起動cmd](../../media-shrink-tool/run-web-public.cmd)は準備済みのcomponent .venvを使用する。[pyproject](../../media-shrink-tool/pyproject.toml)のNiceGUIはoptional gui extra。各処理系は独立したprojectで、root Python projectはない。
7. 現在の[マニュアル](../../MANUAL.md)と[AGENTS](../../AGENTS.md)で、PDF・Excel・動画のGUIは未提供。新GUI実装時にはこの記述と関連文書の更新が必要。
8. 2026-10-07の[保存済みKaruFile画面](../validation/2026-10-07-web-public/web-public-running.png)を確認。これは既存画面の証拠であり、本調査で起動/変換した証拠ではない。

## 必須条件と次の検証の対応

以下は今後実装時に実行する試験条件である。本調査で合格した実装テストを意味しない。

| 必須条件とローカル根拠 | 対応案 | 最小検証の入力・期待結果 |
|---|---|---|
| Windows、日本語、準備済み環境。rootとcomponent環境は別（AGENTS / 起動cmd / pyproject） | NiceGUIを活かし、統合GUIの依存と起動は専用の所有者を設ける | 準備済みPCで起動。未準備環境は準備手順を表示。起動時に依存をインストールしない |
| 原本を変更/削除せず、別output。nested・link・hardlinkを拒否（AGENTS / orchestrator guards） | ファイルパスを現在の検証経路へ渡す。画面は検証を代替しない | 正常inputのSHAが不変。input=output、入れ子、junction等は開始前に拒否 |
| 通常経路は各processorが所有、集計はreport照合（AGENTS / orchestrator main） | orchestratorの検証済み結果をGUIへ構造化して渡す境界を設計 | 各reportのsource/output/hash/requestを改変すると失敗。stdoutの見かけの成功数で補わない |
| root入力はフォルダー/PDF1冊、standardは動画なし、Excelは明示選択（CLI help） | 入力単位と対象一覧を先に表示。Excel許可を別に選ぶ | 混在フォルダーをstandard実行し動画/未選択Excelを処理しない。PDF1冊は隣のPDFを拾わない |
| PDFのlossy許可・字体置換等は明示選択（AGENTS / parser） | 関連する詳細設定と変更内容の確認を表示 | 置換や二値化を未選択なら追加許可しない。preserve優先と競合拒否を維持 |
| web-publicは画像専用の独立経路、固定recipe（AGENTS / gui.py） | ホーム入口を共通化し、既存の掲載用処理を保持 | 横幅1400、photo JPEG/graphic PNG、独立run/manifestを維持。通常presetへ混ぜない |
| dry-runの完成物なしとreport/state更新を区別（CLI help / AGENTS） | 「実行前の検査」で何を書き込むか表示する | 通常dry-runは完成物なし。web-public dry-runは書込みゼロ。前回正常結果を今回の結果に数えない |
| 独立ファイル継続、非zero失敗、unknownと0の区別（AGENTS / validators） | 成功・保護・失敗・未確認を分ける結果一覧 | 成功/保護/失敗の混在、report欠落、source変更で、必要な非zeroと既存output保持を確認 |
| 二重実行防止、tab再接続、preview排他（gui controller） | UIから独立したジョブ。初期版は同時に1ジョブ | 二重click/複数tabで重複開始しない。切断後も実行と結果を保持。処理中にpreview decodeを重ねない |
| loopbackとHost/Originの制限、NASのstatic mount禁止（AGENTS / gui main） | 同一PCのpath選択。検証済みの今回結果だけを開く | 非ローカルHost/Originを拒否。任意NASファイルをURLで読めない。完了結果へのリンク差替えを拒否 |
| qpdf/FFmpeg等の外部ツールはPython依存とは別（AGENTS / child command） | ツール準備状況を事前確認し、失敗を日本語で示す | ツール未準備時に原因を表示。部分成功と失敗を区別し、無断downloadや有音fallbackを新設しない |
| 実写真/NAS/実PDF・Excel・動画の受入は別証拠（AGENTS / validation資料） | 合成テストと実環境受入を段階分けする | 実データ提供後に画面と結果を確認。未提供の場合は未実施と記録し、成功と扱わない |

## 推奨する画面の流れ（設計案）

1. ホームで「通常の軽量化」「動画を含む軽量化」「Web掲載用画像」を選ぶ。
2. 入力フォルダーまたはPDF1冊を選び、対象数と保存先を確認する。Excelは明示選択する。
3. 基本設定を先に表示し、PDFの追加許可・画像形式・動画音声等の詳細設定は必要な項目だけ開く。
4. 選択した処理の内容と影響を確認し、必要なら実行前の検査を行う。
5. 処理中は現在の工程と確実に分かる件数を表示する。根拠のない全体完了率や残り時間は表示しない。
6. 成功・保護・失敗と容量を分けて表示し、今回の完成フォルダーと既存の比較結果を開く。

```mermaid
flowchart LR
    Home[用途を選ぶ] --> Input[入力と保存先を確認]
    Input --> Settings[基本設定と必要な詳細設定]
    Settings --> Confirm[変更内容を確認]
    Confirm --> Job[工程と処理状態]
    Job --> Results[成功・保護・失敗の結果]
    Results --> Open[今回の完成物と比較結果を開く]
```

## 構成案の比較

| 案 | 利点 | 追加費用・制約 | 判断 |
|---|---|---|---|
| 既存NiceGUIを活かしたローカル統合画面 | 現行Python、ブラウザー、日本語GUI、ローカルpath選択を利用できる | result/event境界、専用起動環境、表示用の安全な結果経路が必要 | 推奨 |
| Qt/Tauri等で独立デスクトップUIを新設 | OSへの統合を深める余地がある | 新しいUI基盤と配布・テストの責任が増える。現行GUIをそのまま活かしにくい | 初期版の優先度は低い |
| 社内共有Webサーバーを先に構築 | 複数PCから共通入口へアクセスできる | 認証、利用者分離、アップロード、保存期限、処理資源、NAS権限の設計が追加される | 別段階 |

新UIは現在の画像componentへPDF/Excel/動画処理を移さない。
orchestratorからの結果通知は、既存検証の後に通知する方式を優先して検討する。
GUIからstdoutを解析して結果を作る方式は現在の契約に合わない。
CLIを別processとして動かす場合は、検証済み結果を受け取る有限な通信/記録の設計が必要。

## 未確定事項と次の工程

- 統合GUIのproject配置、prepared環境の起動、childの`uv run`による同期との扱い。
- request/result/eventをGUIへ渡す方式とschema。保存先・run識別・サイズ上限・異常終了時の扱い。
- 処理中の安全な停止は現在の公開root機能ではない。初期版の終了動作を明確にし、未対応の停止を約束しない。
- 初期版で画面に出すPDF詳細許可の範囲、任意の混在ファイル選択、追加予約ジョブの必要性。
- 同一PCの利用者操作テスト、実写真/NAS/実資料の受入。

次はこの調査を基に、画面構成と実行・結果通知の境界をreview可能な設計にする。
実装と検証の工程は [ExecPlan](../../.agent/execplans/2026-10-10-unified-local-gui.md) に記録する。
本調査で本体code・依存関係・現行の製品契約は変更していない。
