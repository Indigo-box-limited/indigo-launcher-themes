# Indigo Launcher Themes

Indigo Launcher の公式テーマ。ランチャーの「設定 › 見た目 › 色とテーマ › テーマ」の「公式からインストール」は、このリポジトリの `main` ブランチにある `index.json` を読んで一覧を出す。

| テーマ | 説明 |
| --- | --- |
| Indigo Light (`indigo-light`) | 明るい藍色の背景と白いパネル。標準テーマ |
| Indigo Dark (`indigo-dark`) | 濃紺の背景と落ち着いた藍色のパネル。標準テーマ |
| Solarized Light (`solarized-light`) | Solarized の配色 (Ethan Schoonover 氏) のライト版。クリーム色の背景に青のアクセント |
| Solarized Dark (`solarized-dark`) | Solarized の配色 (Ethan Schoonover 氏) のダーク版。深い青緑の背景にシアンのアクセント |

標準テーマ (`info.json` の `"default": true`) はランチャーにも同梱する。初回起動時に端末のダークモードに合わせてどちらかを反映し、無料版のインストール数 (3 つまで) には数えない。
ランチャーの「設定 › 見た目 › 色とテーマ › テーマ」の「ダークモード」で、端末のライト・ダークに合わせてテーマを自動で切り替えられる (オンにしたときは Indigo Light / Indigo Dark を選ぶ)。

## 構成

```
index.json                    ランチャーが読む一覧 (tools/build.py が作る。手で書き換えない)
themes/<id>/info.json         名前・説明・作者・版
themes/<id>/src/theme.json    見た目 (色は "#AARRGGBB" で書ける。桁が違うとビルドが失敗する)
themes/<id>/src/assets/       背景などの画像 (使うときだけ)
themes/<id>/preview.png       一覧に出す見本 (あれば)
themes/<id>/<id>.zip          ランチャーが入れる ZIP (tools/build.py が作る)
tools/build.py                ZIP と index.json を作る
tools/test_build.py           tools/build.py のテスト
```

`index.json` の形式 (`format: 1`):

```json
{
  "format": 1,
  "themes": [
    {
      "id": "indigo-light",
      "name": {"en": "Indigo Light", "ja": "Indigo Light"},
      "description": {"en": "...", "ja": "..."},
      "author": "Indigo Box",
      "version": 1,
      "default": true,
      "zip": "themes/indigo-light/indigo-light.zip",
      "size": 533,
      "sha256": "...",
      "preview": "themes/indigo-light/preview.png"
    }
  ]
}
```

ランチャーは ZIP を落としたあと `size` と `sha256` を確かめ、ZIP 読み込みと同じ検査 (画像の再エンコード、圧縮率や入れ子のアーカイブの拒否など) を通してから入れる。
`id` は英小文字・数字・ハイフン、パスはこのリポジトリの中の相対パスだけが使える。

## テーマを足す・直す

1. `themes/<id>/` を作り、`info.json` と `src/theme.json` を置く (既存のテーマを写すのが早い)
2. 見た目を直したら `info.json` の `version` を 1 つ上げる (入れた人に「更新」が出る)
3. ZIP と一覧を作り直す

   ```sh
   python3 tools/build.py
   python3 tools/build.py --check   # 作り直し忘れが無いか (CI 向け)
   ```

   色は `#AARRGGBB` (16 進 8 桁) で書く。`#RRGGBB` など、`#` で始まるほかの文字があると、場所を表示して失敗する。
   `tools/build.py` を直したら、テスト `python3 -m unittest discover -s tools` を通す
4. 見本はランチャーで反映したホーム画面のスクリーンショットを `themes/<id>/preview.png` に置く
5. 標準テーマを変えたときは、ランチャーのリポジトリで `scripts/sync_official_themes.sh` を実行して同梱分も揃える

`theme.json` はランチャーの「設定 › 見た目 › 色とテーマ › テーマ」の「書き出す」で作った ZIP の中身と同じ形式。ランチャーで作ったテーマを書き出し、その `theme.json` を `src/` に置いてもよい。
