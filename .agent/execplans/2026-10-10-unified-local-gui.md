# KaruFile 統合ローカルWeb GUI

この文書はliving documentである。2026-10-11に通常軽量化GUIの実装開始が明示承認された。
利用者の依頼は「それを実装しよう。0から考えるのではなく成功事例から真似して。まずは調査」。
実装中はProgress、Discoveries、Decision Log、Validation、Outcomesを更新する。

## Goal

Windows PCの担当者が、ローカルの日本語画面で用途・入力・保存先を選び、
PDF/通常画像/明示選択Excel/compact動画とWeb掲載用画像を、既存の安全契約に沿って実行し、
処理状態、成功・保護・失敗、完成物を確認できるようにする。
現在の工程は、調査済みのNiceGUI構成で通常軽量化の初版を実装し、実操作と回帰を検証することである。

## Acceptance Criteria

- 調査: 3参考例の現在のREADME・LICENSE・manifest・保守情報と、参考操作、不適合、未確認事項が記録される。
- 調査: 現行CLI/GUIと責務境界に対して、参考操作と次の検証条件が対応づけられる。
- 実装: コマンド入力なしで準備済みPCから起動し、日本語で入力・設定・結果を確認できる。
- 実装: 原本不変、出力分離、path/report/hash/request検証、明示許可、各processorの責務を維持する。
- 実装: 二重開始、tab切断、部分失敗、report欠落、source変更、前回結果の混入を扱う。
- 検証: 影響suiteと全体の必要な検証、ブラウザーの実操作、提供された実データの受入を分けて記録する。

## Scope

### In Scope

- CP-001の既存実装調査、一次資料/公式画像の確認、参考例比較、資料と出典台帳の作成。
- 以降のCPは実装へ向けた工程案。具体的な設計と実装範囲はCP-002で確定する。
- 2026-10-11の実装承認後はCP-002の初版設計に従い、通常軽量化GUI・結果通知・起動・検証・文書を実装する。
- 同じPCのloopbackで動く統合画面、既存NiceGUIの利用検討。

### Out of Scope

- 調査フェーズでの本体code変更、dependency追加。実装承認後のGUI用依存追加は範囲内。
- commit/push/PR、公開/本番deploy。
- 共有・公開サーバー、認証と利用者分離、外部への原本送信、NAS権限変更。
- 新しい処理形式、OCR、原本削除、既存の圧縮recipe変更。

## Current State / Facts

2026-10-11実装開始時: HEAD `efd0863319af840c399dec0fb3d6f337d5e67ebf`、mainの未コミット実装。
開始時の既存差分はAGENTS.mdのみ。これを編集せず保持した。
通常GUI・検証済みresult/event境界は実装済み。現在の検証は下記2026-10-11の記録を参照。
次の箇条書きは2026-10-10調査開始時点の履歴。

- 根拠HEAD: `15fa6597eb63c1e41dfd285abc126bdc682e596a`、branch `main`。
- 開始worktree: `.gitignore`の既存変更、`KaruFile_Codex_Pilot_20261008.zip`の既存削除。双方を保持する。
- 通常rootはorchestratorと各processorの独立したprojectを使用する。root Python projectはない。
- 画像掲載用のNiceGUI、prepared起動cmd、controllerとpreview排他が既にある。
- rootはフォルダー/PDF1冊を受け取り、mainはexit codeを返す。統合GUI向けの全体result/event公開境界はない。
- rootの集計には各report/manifestと原本・出力の照合が必要。stdout解析へ置換できない。
- 詳細な事実と一次資料は [調査資料](../../docs/research/2026-10-10-unified-local-gui.md) と [出典台帳](../../docs/research/2026-10-10-unified-local-gui.sources.json) を参照。

## Inferences / Assumptions / Unknowns

- 推論: NiceGUIを活かす案は、別のUI基盤や共有サーバーを新設する案より現行資産を使いやすい。
- 仮定: 初期対象は同じWindows PCの担当者。日本語、1ジョブの実行、フォルダー/PDF1冊を優先する。
- 未確定: GUI projectの配置、request/result/event、child環境同期、詳細許可、停止と追加予約、任意混在ファイル選択。
- 未確認: 参考製品の実操作/変換、統合GUIの実装、利用者テスト、実写真/NASと実資料受入。

## Options Considered / Recommended Decision

推奨案はローカルNiceGUIを活かした統合画面。参考例3件はいずれも `reference_only`。
用途別入口はStirling PDF、プリセットとジョブ表示はHandBrake、ファイル別結果はConvertXを参考にする。
独立デスクトップUIは新しい基盤と配布責任、共有Webは認証・保存・資源・権限の設計が増えるため初期案にしない。

## Risks / Stop Conditions

- 原本保護、path/report検証、明示許可、recipeを弱める案は採用しない。
- 処理が別processorの責務へ移る、結果をstdoutから推測する、古いreportを成功扱いする場合は設計を修正する。
- License境界不明のコード/画像の移植は採用を確定しない。
- 共有サービス、外部書込み、秘密/原本の外部送信、権限変更が必要なら、その工程前に権限と範囲を確認する。
- ブラウザーや実データが不足する場合はその検証を未実施と記録する。資料取得や合成テストと混同しない。

## Checkpoints

### CP-001: 成功例と現行実装の調査

- Status: 完了（調査フェーズのみ）。
- Objective: 実在する参考操作と採用候補の根拠を揃える。
- Dependencies: 現行HEAD、CLI/GUI、AGENTS、一次資料。
- Files or components: docs/researchの調査資料/出典台帳、この計画、各索引。
- Actions: catalog検索、候補限定のDeep Check、公式画面確認、KaruFileの入力/結果/責務確認。
- Completion criteria: 3参考例の資料と状態を確認し、取り入れる操作・不適合・未確認・次の試験を記録する。
- Validation: 出典SHA照合、JSON/相対リンク/記述の静的確認、CLI help、git diff --check、変更範囲確認。
- Failure conditions: 資料未取得や環境不足を取得/検証成功と記録する。
- Recovery: 不足を明示し、その候補の推奨範囲を限定する。既存変更を保持する。

### CP-002: 画面と実行境界の設計

- Status: 完了（2026-10-11、下記初版設計）。
- Objective: 画面、request/result/event、起動・終了・準備をreview可能な設計にする。
- Dependencies: CP-001。
- Files or components: 設計資料、この計画。実装配置はこの工程で確定。
- Actions: 基本/詳細設定、確認内容、結果の意味、有限な通知、prepared環境、jobとtabの寿命を定義する。
- Completion criteria: 初期機能、境界、異常系、受入条件に未解決の重大な矛盾がない。
- Validation: 調査資料の必須条件と設計を対応づけ、利用者が画面の流れと影響を確認できる。
- Failure conditions: CLI契約にない選択/停止を実装済みと扱う、旧reportの流用、責務の越境。
- Recovery: 設計を局所修正し、未対応範囲を明示する。

### CP-003: 検証済み結果と状態の連携

- Status: 完了（2026-10-11、CLI回帰475件とGUI回帰21件）。
- Objective: 現行の検証を維持してGUIへ実行状態・結果を渡す。
- Dependencies: CP-002。
- Files or components: orchestrator、設計で確定したGUI実行controller、影響テスト。
- Actions: 検証後の結果通知、実行識別、異常終了、更新していないreport、source変更、部分失敗を扱う。
- Completion criteria: 画面が今回の検証済み結果だけを表示し、CLI結果と一致する。
- Validation: source/output/request改変、report欠落、unknown、dry-run、単一PDF、各processorの異常系と回帰。
- Failure conditions: stdoutによる集計、入力/出力不一致を成功扱い、既存output破壊。
- Recovery: 追加した連携だけを修正/戻し、現行CLIと既存結果を保持する。

### CP-004: ローカル日本語GUIと起動

- Status: 完了（2026-10-11、prepared Windows起動・ブラウザー実操作）。Web掲載用は別launcherの案内。
- Objective: 用途・入力・設定・処理状態・結果をブラウザーで操作できるようにする。
- Dependencies: CP-003。
- Files or components: 専用GUI、launcher/環境、既存web-public入口との接続、影響テスト。
- Actions: 参考操作を実装し、loopback/Host/Origin、二重開始、tab再接続、preview排他を検証する。
- Completion criteria: 準備済みPCの基本操作が通り、原本不変と選択・結果の意味を確認できる。
- Validation: ブラウザー実操作、複数tab/二重開始/切断/欠落ツール/異常job、画像GUI回帰。
- Failure conditions: 暗黙のExcel/動画/PDF許可、NAS static公開、起動時install、長い処理でUIが停止する。
- Recovery: 起動/画面の追加を局所修正し、CLIと既存画像GUIの利用を維持する。

### CP-005: 全体検証と文書・実環境受入

- Status: ローカル実装・文書・全体検証完了（2026-10-11）。未提供の実データ受入は未実施。
- Objective: 実装結果と現行文書・構成図を一致させ、検証限界を明記する。
- Dependencies: CP-004。
- Files or components: MANUAL、REFERENCE、README、AGENTS、component docs、guide、architecture、validation。
- Actions: 影響文書を更新し、必要なguide/Archify生成・画面確認、全体suite/compile/helpと実環境受入を行う。
- Completion criteria: 必須の自動/画面検証が成功し、提供された実環境受入を別証拠として記録する。
- Validation: AGENTSの必要な全体検証、light/dark等の画面確認、実写真/NAS/実資料は提供後に別検証。
- Failure conditions: 合成検証をPilot完了と扱う、図や手順が実装と不一致。
- Recovery: 不一致と失敗を修正し、必要な範囲を再検証する。未提供の受入は未実施を保つ。

## Progress

- [x] CP-001 調査と記録の検証
- [x] CP-002 設計
- [x] CP-003 結果/状態連携
- [x] CP-004 GUI/起動
- [x] CP-005 全体検証/文書（実写真/NAS/実資料の受入は未提供・未実施）

## Discoveries / Decision Log

- 2026-10-11: 現在HEADはefd0863319af840c399dec0fb3d6f337d5e67ebf、main。既存AGENTS.mdの変更を保持する。ユーザーは通常軽量化GUIの提案に「はい、実装開始」と回答。追加の設計承認を求めずローカル実装・検証を進める。commit/push/公開は範囲外。

## 2026-10-11 初版設計と受入条件

- `local-gui/`を独立Python 3.13/NiceGUI projectとし、rootの`run-karufile.cmd`からprepared環境で起動する。通常CLIと画像CLIへGUI依存を追加しない。
- loopbackは127.0.0.1:8090。画像専用GUIの8080を維持。HTTP Host/OriginとSocket.IO Originをローカルに限定し、ファイルを静的公開しない。
- 画面は用途（standard/compact）、入力フォルダー/PDF1冊、保存先、詳細設定、確認、実行状態、今回結果の順。画像形式/EXIF、明示選択Excel、compact音声除去/safe、PDF比較に対応。PDF字体置換/二値化等の追加許可は初版ではCLIに残す。
- orchestratorの事前検査を共用する。任意stdoutを解析せず、既存report/manifestの照合と最終source検証後にcopyした有限のevent/resultを渡す。observer失敗はCLIの変換・終了codeを変えない。
- GUIの実行は同時1件。tabと独立したcontrollerに今回request/job/resultを保持し、再接続で表示する。新実行開始時に前回結果を消す。サーバー終了は完了を待つ。安全な途中取消しは提供しない。
- GUIから子を起動するときはuvのno-sync/offlineでprepared環境を使う。不足環境/外部ツールは事前確認して日本語で示す。PDF既存qpdf自動取得の契約は維持して説明する。
- 実行前の一覧確認は完成物/report/stateを書かない。通常dry-runは既存のreport/state更新を明記する。dry-runの結果から完成フォルダーを開く操作を許可しない。
- 結果は成功・保護・失敗・未確認を区別する。復旧コピーを成功扱いしない。容量は根拠が揃った場合だけ示す。出力を開く直前に今回requestとpath/link/identityを再検査する。
- Web掲載用は既存画像専用launcherを案内し、通常recipeへ混ぜない。同時実行の別server間排他は初版の対象外とし、同じ入出力で同時利用しないよう案内する。
- CP-003受入: CLIとGUI通知の結果一致、report欠落/古いreport/source変更/observer例外を回帰試験で確認。
- CP-004受入: 日本語pathで一覧確認→dry-run→通常変換→結果、複数tab/二重開始/再接続/再実行失敗、Host/Origin拒否、port競合を試験。
- CP-005受入: 全suite（画像gui extra含む）、compile/help、文書/guide/architecture更新と実ブラウザー確認。実写真/NAS/表示印刷/実動画は未提供なら未実施と記録する。

- 2026-10-10: 3参考例の操作を組み合わせ、現行NiceGUIと処理経路を活かす案を推奨。
- 2026-10-10: rootのmainはexit codeを返し、統合GUI向けの公開result/event境界がない。既存の照合を再利用する設計が必要。
- 2026-10-10: ブラウザー接続先は0件。公式画像の目視を実操作の証拠として扱わない。

## Validation Evidence / Outcomes / Remaining Issues

2026-10-11の追加依頼: ポート競合のエラー処理強化後、commit/pushとこのPCの通常GUIへの運用反映を明示承認。
開始時に8090のlistenerなしを確認。既存AGENTS.mdの差分を保持し、通常GUI変更だけを収録する。
使用中とアクセス制限の識別、bind競合のrace、起動失敗時のcontroller解放を追加検証する。
反映はprepared launcherから127.0.0.1:8090へ起動し、HTTP/Socket Originと現在コードを確認する。
Git統合・再起動の実績は同日の検証記録へ追記する。

追加工程完了: runtimeを`2a07770`としてmainへ直接commit/push。このPCのprepared launcherから背景起動。
1489 passed/4 skipped、compile/help/lock成功。HTTP 200、Host/Origin拒否、Socket local成功/外部403、
既存listenerを保持する二重起動拒否を確認。運用証拠は[deployment.json](../../docs/validation/2026-10-11-local-gui/deployment.json)。
開始時の8090にはlistenerがなく、別processを停止する必要はなかった。AGENTS.mdの既存差分は収録せず保持。
実写真/NAS/実資料品質受入は依然未実施。外部hostingのdeployではなくこのPCの通常GUIへの反映である。

2026-10-11の実装と検証は[通常GUI検証記録](../../docs/validation/2026-10-11-local-gui/README.md)を正とする。

- 全体: 1482 passed / 4 skipped / PDF既存warning 1。各processor・orchestrator・GUIのcompile、CLI help、lock確認成功。
- 実ブラウザー: 合成画像の一覧→dry-run→変換→再利用→部分失敗、開始直後のreload、別tabの同じ結果、単一PDFの保護コピー、合成動画のcompact変換と音声除去を確認。日本語pathを使用。
- UIの独立レビューでExcel選択の入力切替競合と動画の保護コピー再利用表示を修正。再レビューで重大指摘なし。
- guideはtemplateから再生成し、5幅・offline・リンク・A4全8ページを検査・目視。構成図はshowcase9/9と4明暗画像の確認、現在のSHA・worktree証拠を保存。
- 原本不変・request/report/hash検証・通常CLIの既定・別画像GUIを維持。出力を開く前にも今回の出力identity/SHAを照合する。
- 実写真、NAS/切断、実PDF/Excel表示・印刷、実動画/音声は未提供。安全な途中取消し、サーバー再起動後のjob復元、別GUIサーバーとの排他は初版範囲外。
- AGENTS.mdの既存変更を保持。commit/push/PR/公開なし。外部書込み・原本外部送信なし。

以下は2026-10-10調査フェーズの履歴。

2026-10-10に次を確認した。

- `uv run --script karufile.py --help`: exit 0。
- `github-stars-oss doctor --smoke`: PASS。catalog 4096件、retrieval smoke 5/5。
- 候補2件のenrich: FETCHED、incomplete=0、repo_id一致。HandBrakeは公式資料を別途取得。
- 保存した出典のSHA照合: PASS。enrichの11ファイルとHTTP取得資料を照合。
- Markdown静的検証: 4ファイル、相対参照71件、UTF-8/末尾改行/行末空白を確認、PASS。
- 出典台帳: JSON、3候補、3非prerelease release、local SHA8件とHEADを確認、PASS。
- `git diff --check`: exit 0。
- 変更範囲: 調査資料/出典台帳/計画/索引のみ追加・変更。既存.gitignore差分とZIP削除を保持。index変更なし。

2026-10-10時点ではCP-001のみ完了、CP-002以降は未着手だった。
この時点の未実施項目を、2026-10-11の現在の実装・検証結果として扱わない。
