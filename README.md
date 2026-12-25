# VIVANTQR

VIVANTQR は、ブラウザのカメラを利用する QR コード関連の Web アプリです。PWA の仕組みを備え、対応ブラウザではホーム画面に追加してアプリのように利用できる構成になっています。

**公開版:** https://vivantgrid.pages.dev

**GitHub Pages:** https://socratesyama.github.io/VIVANTQR/（初回有効化・workflow成功後）

> **公開版について:** 開発者によると、公開版は現在のリポジトリと同じファイル構成を使ってビルドし、Cloudflare Pages にデプロイしたものです。公開版の存在や実装を疑うものではありません。一方、GitHub の `main` ブランチの追跡対象には `assets/index-bc919941.js` と `assets/index-c6bc1b01.css` が含まれていません。つまり、公開時のビルドで生成・配置されたファイル、またはデプロイ手順の一部が GitHub 上では追跡できない状態です。アプリの動作と、GitHub から同じ成果物を再生成できるかは分けて評価しています。

## プロジェクトの概要

VIVANTQR は、ブラウザ上でカメラを扱う QR 関連アプリです。ネイティブアプリのインストールに依存せず、Web/PWA として配信する構成を採用しています。

公開版の画面・各操作の詳細については、[VIVANTQR](https://vivantgrid.pages.dev) を参照してください。なお、このリポジトリのコードだけでは読み取り方式、対応する QR データ形式、画像入力・生成機能などの詳細までは確定できないため、未確認の機能はここでは断定していません。

## 構成

| ファイル | 役割 |
| --- | --- |
| `index.html` | アプリの HTML エントリーポイント。画面のマウント先 `#app` とビルド済み JavaScript/CSS を指定 |
| `manifest.webmanifest` | アプリ名、起動 URL、表示モード、アイコンなどの PWA 設定 |
| `sw.js` | アプリシェルの事前キャッシュ、オフライン時の応答、Service Worker の更新制御 |
| `_headers` | Content Security Policy、Permissions Policy、キャッシュ制御などの HTTP レスポンスヘッダー設定 |
| `icon.svg` / `icon-180.png` / `icon-192.png` / `icon-512.png` | SVG、Apple touch icon、PWA用の各サイズのアイコン |
| `robots.txt` | 検索エンジンによる巡回を禁止 |
| `scripts/mirror-pages-assets.py` | Cloudflare Pages の公開ビルドから GitHub Pages 用アセットを取得 |\n| `tests/service-worker.test.mjs` | Service Worker のキャッシュ・更新テスト |\n| `tests/test_mirror_pages_assets.py` | アセットミラーのパス処理テスト |\n| `.github/workflows/pages.yml` | テストと GitHub Pages デプロイ |\n| `README.md` | プロジェクト概要、構成、開発・運用上の注意 |

## PWA・オフライン設計

`manifest.webmanifest` は `display: standalone` を指定しています。対応ブラウザでは、ホーム画面に追加し、ブラウザの通常タブとは異なるアプリ風の表示で起動するための設定です。

`sw.js` には次の処理があります。

- インストール時に `./`、HTML、JavaScript、CSS、アイコン、マニフェストを Cache Storage に事前キャッシュする。
- 同一オリジンへの GET リクエストではキャッシュを優先して返す。
- キャッシュにないナビゲーション要求では、キャッシュ済みの `./` をフォールバックとして返す。
- `skip` メッセージを受け取ったときに限り `skipWaiting()` を実行する。
- VIVANTQR専用のキャッシュだけを検索し、更新時もVIVANTQRの旧キャッシュだけを削除する。

これはアプリシェルをオフラインでも利用できるようにするための設計です。ただし、QR 処理そのものがオフラインで完結するかどうかは、アプリ本体のコードや利用ライブラリを確認する必要があります。

## セキュリティ・プライバシー

確認できる配信設定には、次の制限があります。

- Content Security Policy の `default-src 'none'` を基本に、スクリプト・スタイル・画像・接続先などを制限する。
- `connect-src 'self'` により、通常の接続先を同一オリジンに限定する。
- Permissions Policy でカメラは同一オリジンに許可し、マイク、位置情報、決済、USB などは無効にする。
- `X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy: no-referrer` などを設定する。
- `X-Robots-Tag` と `robots.txt` によって検索エンジンへのインデックス登録を抑止する。

ただし、これらは主にブラウザと配信側の制限です。カメラ映像や読み取ったデータの保存・送信の有無は、アプリ本体のソースを確認しなければ判断できません。「すべて端末内で処理される」「データを一切送信しない」といったプライバシー上の保証は、現状のリポジトリからは確認できていません。

カメラと Service Worker の利用には、原則として HTTPS の配信環境が必要です（ローカル開発環境を除く）。カメラの使用には利用者によるブラウザ権限の許可も必要です。

## 開発・ビルド・デプロイ

現在の `main` ブランチには、`package.json`、ロックファイル、アプリのソースコード、`vite.config.ts`、ビルドスクリプトがありません。そのため、このリポジトリから開発環境を構築する手順やビルドコマンドを特定できません。

`index.html` は次のファイルを読み込むように設定されています。

- `assets/index-bc919941.js`
- `assets/index-c6bc1b01.css`

また、`sw.js` はこの JavaScript/CSS を事前キャッシュ対象にしています。しかし、これらのファイルは GitHub の現在のツリーには含まれていません。よって、**現在の main ブランチのファイルだけをそのままデプロイした場合**、HTML がアプリ本体を読み込めず、Service Worker の `cache.addAll()` も失敗します。

公開版が動作していることと矛盾するものではありません。Cloudflare Pages に別途アップロードしたビルド成果物、別のビルド元、あるいはリポジトリに未反映のデプロイ設定によって公開版が構成されている可能性があります。実際にどの経路で公開版が作られているかを確定するには、Cloudflare Pages のビルド／デプロイ設定と成果物を確認する必要があります。

今後、GitHub を正本として継続開発するなら、次のいずれかを整備してください。

1. アプリのソースコード、依存関係、ロックファイル、ビルド設定をこのリポジトリに追加し、Cloudflare Pages と接続する。
2. ビルド済み成果物を管理する方針なら、再現可能な生成手順と、HTML の参照先・Service Worker のキャッシュ一覧が一致する仕組みを用意する。

`_headers` は静的ホスティングサービス向けのヘッダー設定です。デプロイ先がこの形式をサポートしていることを確認してください。サブディレクトリに配置する場合は、HTML の相対パス、マニフェストの `start_url` / `scope`、Service Worker のスコープも検証が必要です。

## コードレビュー

| 優先度 | 指摘 | 影響・改善案 |
| --- | --- | --- |
| **P1（再現性）** | 公開版のアプリ本体の元ソース・依存関係・ビルド設定が GitHub の main にない | GitHub Pages は公開済みの成果物をミラーできるが、元ソースから独立して再ビルドするにはソースとロックファイルの管理が必要 |
| **対応済み（Pagesデプロイ）** | GitHub の追跡対象にハッシュ付きアセットがない | Pages workflow が公開中のCloudflareビルドから参照アセットを取得し、欠落時はデプロイを失敗させる |
| **P1** | アプリ本体のデータ処理を監査できない | カメラ映像や読み取りデータの保存・送信、QR データの取り扱い、依存ライブラリの安全性を検証できない。ソースと依存関係を公開・管理する |
| **対応済み** | Service Worker のキャッシュが他アプリと共有されていた | `vivantqr-` 接頭辞を付け、VIVANTQR専用キャッシュのみ検索・削除するよう変更。Node.jsテストを追加 |
| **P2** | CSP が HTML の meta タグと `_headers` の両方に記述されている | 将来設定がずれる可能性がある。ヘッダー側を正として管理し、meta 側との整合性を確認する |
| **対応済み（実機確認は未実施）** | Apple touch icon が SVG のみだった | 180px PNGを追加し、PWA用に192px・512px PNGもマニフェストへ登録 |
| **P2（運用）** | `noindex` / `Disallow: /` により検索流入を抑止している | 意図的な非公開運用なら問題ないが、一般公開・検索での発見を望む場合は設定を見直す |

### 検証状況

このレビューは、2026-12-23 時点の GitHub `main` ブランチにあるファイルを対象としています。

| 項目 | 状態 |
| --- | --- |
| GitHub リポジトリの構成・静的設定の確認 | **確認済み** |
| 公開版のURL | **開発者提供： https://vivantgrid.pages.dev** |
| 公開版の生成元（現在のファイル構成を使用） | **開発者確認済み** |
| 公開版の画面・カメラ操作 | **今回のレビューでは未検証** |
| GitHub main からの再ビルド | **未実施**（ソース・ビルド定義なし） |
| QR 処理・データの保存／送信 | **未検証**（アプリ本体のソースなし） |
| Service Worker のブラウザ実行 | **未検証** |
| 実機・ブラウザ間の互換性 | **未検証** |

## 次に優先したいこと

1. 公開版のアセットURLが、実際にJavaScript/CSSを返すことを確認し、GitHub Pagesのミラー処理を通せるようにする。
2. ビルド時に HTML の参照ファイルと Service Worker のキャッシュ一覧の存在を検証する。
3. カメラ映像・QRデータの保存先と送信先をコードで確認し、README にプライバシー方針として明記する。
4. Service Worker のキャッシュ削除範囲をアプリ固有に限定する。（対応済み）
5. QR 読み取り、権限拒否時、オフライン、更新適用などをブラウザ・実機でテストする。

---

**レビュー基準:** GitHub `main` ブランチ（2026-12-23）。公開版は現在のファイル構成からビルドされたとの開発者確認を踏まえ、GitHub 上でビルド手順・成果物を再現できるかを中心に評価しています。実行テスト・実機テストを通過したことを示すものではありません。


## GitHub Pagesへのデプロイ

`.github/workflows/pages.yml` は `main` への push と手動実行で動きます。HTML・マニフェスト・Service Worker・アイコンはリポジトリから取得し、HTMLやService Workerが参照するハッシュ付きJS/CSS、およびそれらが参照するローカル依存アセットは、公開中のCloudflare Pagesからミラーします。Node.js / Pythonのテストを実行し、参照ファイルがすべて存在する場合だけPages artifactをデプロイします。

これはCloudflare Pagesの公開済みビルドをミラーする方式であり、ソースコードから再ビルドする方式ではありません。Cloudflare側に参照アセットがなければデプロイを失敗させます。

**現在のデプロイ状況（2026-12-25）:** Service Workerテスト6件とアセットミラーのユニットテスト6件はすべて成功しています。一方、Actions run #4 では `https://vivantgrid.pages.dev/assets/index-bc919941.js` が JavaScript ではなく HTTP 200 の `text/html`（アプリのHTML）を返したため、アセット取得を安全に中断しました。ブラウザ相当のリクエストヘッダーでも結果は変わりませんでした。したがって GitHub Pages への公開はまだ完了していません。公開元が該当パスでビルド済みJS/CSSを直接返す状態になった後、workflowを再実行します。HTMLをJSとして配置するような不完全なデプロイは行いません。

初回はGitHubの **Settings → Pages → Build and deployment → Source** を **GitHub Actions** に設定してください。workflowが成功すると、公開先は https://socratesyama.github.io/VIVANTQR/ です。

**配信ヘッダーの差:** GitHub PagesはCloudflare Pagesの`_headers`を解釈しません。HTML meta CSPとreferrer設定は適用されますが、Permissions Policy、X-Frame-Options、COOP/CORP、X-Robots-Tag、細かなCache-ControlなどはCloudflare版と同等になりません。セキュリティヘッダーを含めて運用する本番配信先にはCloudflare Pagesを推奨します。

### 追加テスト

```bash
node --check sw.js
node --test tests/service-worker.test.mjs
python -m unittest discover -s tests -p 'test_*.py'
python -m py_compile scripts/mirror-pages-assets.py
```



**GitHub Pages公開状況:** 未公開。最新の実行結果は [GitHub Actions](https://github.com/socratesyama/VIVANTQR/actions/workflows/pages.yml) で確認できます。
