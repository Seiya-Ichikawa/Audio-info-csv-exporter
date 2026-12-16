# 音声ファイル情報のCSV出力ツール

指定したフォルダの中にある音声ファイルを読み取り、ファイルの識別情報と、ファイル内に記録されているメタデータをCSVへ書き出します。

著作権の調査では、手元のファイルを一覧にする、同じ内容のファイルをSHA-256で突き合わせる、ファイル内のタイトルや著作権表示を人が確認する、といった作業に使えます。権利者や許諾の有無を自動で判定するツールではありません。

## 抽出できる情報

- ファイルの場所、ファイル名、拡張子、サイズ
- SHA-256
- 再生時間、ビットレート、サンプリング周波数、チャンネル数
- タイトル、アーティスト、アルバム、作曲者、著作権表示、出版社・レーベル、ISRC
- 上記以外も含む、読み取れたメタデータの全項目

技術情報と共通項目は [Mutagen](https://mutagen.readthedocs.io/) が読めた範囲だけ入ります。記録されていない項目は空欄です。

## 動作環境

- Windows
- Python 3.10以降（公式インストーラーの Pythonランチャー `py` を使用します）
- ライブラリ: Mutagen（`mutagen>=1.47,<2`）

通信機能やGUIはありません。調査対象の音声ファイルは読み取るだけで、変更、削除、名前の変更、変換は行いません。

## インストール

1. [Pythonの公式サイト](https://www.python.org/downloads/) から Python 3.10以降をインストールします。インストール時に **py launcher** を有効にしてください。
2. スタートメニューから PowerShell を開き、このツール一式があるフォルダへ移動します。
3. 次を実行します。

```powershell
py -3 -m pip install -r requirements_audio_metadata.txt
```

`python` と入力して Microsoft Store が開く場合は、Store版の案内ではなく、上記の公式インストーラーで入れ直してください。

## 実行方法

### バッチファイル

`run_audio_metadata.bat` をダブルクリックします。調査するフォルダのパスを入力して Enter を押します。エクスプローラーからフォルダを黒い画面へドラッグしても指定できます。

結果は、バッチファイルと同じ場所にできる `audio_metadata_output` フォルダへ保存されます。

### PowerShell

```powershell
py -3 .\extract_audio_metadata.py "D:\調査するフォルダ"
```

この場合、CSVはコマンドを実行したフォルダの `audio_metadata_output` に保存されます。保存先を変えるときは次のようにします。

```powershell
py -3 .\extract_audio_metadata.py "D:\調査するフォルダ" --output "D:\結果"
```

パスにスペースや日本語が含まれていても指定できます。指定したフォルダが無いとき、またはファイルを指定したときは、処理を始めずにエラーを表示します。

サブフォルダの中も検索します。同じCSV名で再実行すると、前回のCSVは上書きされます。

一部のファイルを読めなかったときは、その行だけ `status` が `error` になり、他のファイルの処理は続きます。そのときの終了コードは 1 です。すべて読めたときは 0、フォルダ指定が不正なときは 2 です。

## 対象にするファイル

次の拡張子を対象にします。大文字と小文字は区別しません。

`mp3` `wav` `ogg` `flac` `m4a` `mp4` `aac` `aif` `aiff` `wma`

これ以外のファイルはCSVに出ません。拡張子が対象でも中身を解釈できないときは、一覧には残り、`status` が `error` になります。SHA-256は、ファイルを開けた場合に記録されます。

## CSV出力

どちらも文字コードは UTF-8（BOM付き）です。

セルの先頭が `=` `+` `-` `@` の値には、表計算ソフトが式として扱わないように、先頭へ `'` を付けて保存します。

### audio_summary.csv

音声ファイル1件につき1行です。形式ごとに違うタグ名を、共通の列へまとめています。

| 列名 | 意味 |
| --- | --- |
| relative_path | 指定フォルダからの相対パス。区切り文字は `/` |
| file_name | ファイル名 |
| extension | 拡張子（小文字） |
| size_bytes | ファイルサイズ（バイト） |
| sha256 | SHA-256（16進数64文字） |
| duration_seconds | 長さ（秒）。小数第3位まで |
| bitrate_bps | ビットレート（bps） |
| sample_rate_hz | サンプリング周波数（Hz） |
| channels | チャンネル数 |
| audio_type | Mutagenが判定した種類（例: MP3、WAVE、OggVorbis、MP4、FLAC、AIFF、AAC、ASF） |
| title | タイトル |
| artist | アーティスト |
| album | アルバム |
| composer | 作曲者 |
| copyright | 著作権表示 |
| publisher | 出版社、レーベル、組織名 |
| isrc | ISRC |
| status | `ok` または `error` |
| error | エラーの内容。問題がなければ空欄 |

共通列へ入れるときの主なタグ名は次のとおりです。

| 列 | 探しているタグ名 |
| --- | --- |
| title | TIT2、title、©nam、WM/Title |
| artist | TPE1、artist、©ART、WM/Author |
| album | TALB、album、©alb、WM/AlbumTitle |
| composer | TCOM、composer、©wrt、WM/Composer |
| copyright | TCOP、copyright、copyrightnotice、©cpy、cprt、WM/Copyright |
| publisher | TPUB、publisher、organization、WM/Publisher |
| isrc | TSRC、isrc、iTunesのISRC、WM/ISRC |

MP3などのID3、OGGやFLACのVorbisコメント、M4A/MP4のタグ、AIFFのID3、WMA（ASF）の `WM/` で始まる項目が、この対応の対象です。

### audio_metadata_details.csv

読み取れたメタデータ1件につき1行です。共通列に入らない項目も、ここにはタグ名のまま出ます。メタデータが無いファイルは、summaryには行があり、detailsには行がありません。

| 列名 | 意味 |
| --- | --- |
| relative_path | summaryと同じ相対パス |
| sha256 | そのファイルのSHA-256 |
| tag_key | ファイル内のタグ名 |
| tag_value | タグの値。画像などのバイナリは中身を書かず、バイト数などの短い表示にします |

## 注意事項

- 調査対象の音声ファイルは開き、内容を読むだけです。上書きや削除はしません。
- このツールは、著作権者、原盤、許諾の有無を特定しません。CSVの内容は人が確認する材料です。
- メタデータはファイルに入っていないことがあります。空欄でも、権利が無いという意味ではありません。
- SHA-256は、ファイルの内容が同じかどうかを見る値です。曲名や配信元の検索はしません。音が似ていても、データが違えば値は違います。ハッシュだけでは元の音源は分かりません。
- フォルダのシンボリックリンクとジャンクションは、中へ入りません。ファイルのシンボリックリンクは開かず、CSVには `error` として出します。指定したフォルダ自身がジャンクションのときは、その実体を調査します。
- 読めないサブフォルダは警告を出して飛ばし、他のフォルダは続けます。
- メタデータに人名や権利者名が含まれることがあります。CSVの公開範囲に注意してください。生成されたCSVと調査対象の音声ファイルは、GitHubへ含めないでください。
- 利用ライブラリの Mutagen は GPL-2.0-or-later です。このリポジトリ自体のライセンスファイルはまだありません。

## ファイル構成

| ファイル | 内容 |
| --- | --- |
| extract_audio_metadata.py | 抽出スクリプト |
| run_audio_metadata.bat | ダブルクリック用の起動ファイル |
| requirements_audio_metadata.txt | インストールするライブラリ |
| README.md | この説明 |
| README_audio_metadata.txt | 英語の短い手順 |
| .gitignore | 実行結果や音声ファイルをGitの対象外にする設定 |
