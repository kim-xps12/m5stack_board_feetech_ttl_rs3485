# AGENTS.md

M5Stack から Feetech のシリアルバスサーボ（STS3215，HD-1910，HL-2915）を動かす基板 v1.0（50 × 35 mm，2 層）の KiCad 9 プロジェクトです．DYNAMIXEL 用の基板 `m5stack_board_dynamixel_ttl_rs3485` の v2.0 から作り，2026-12-04 にこのリポジトリへ移しました（最初のコミットが元の基板のファイル）．版は同じ日に v3.0 から v1.0 に付け直しました（それより前のコミットのメッセージと記録では v3.0）．JLCPCB の部品実装（PCBA）にそのまま発注できる状態を保ちます．

## 参照先

| ファイル | 読むとき |
| --- | --- |
| `docs/design.md` | 部品，ピン配置，配置，銅箔，回路図，製造ルールを変える前．決めたことと理由，利用者の指摘と対応，未決事項 |
| `README.md` | 仕様，ピン配置，BOM（利用者向け） |
| `tools/checks/README.md` | このフォルダの表と，`check_all.sh` が作者の harness から呼ぶ検査の一覧 |
| `work/README.md` | 基板を作るスクリプトと作業ファイル（git 管理外．ない環境もある） |
| 作者の harness の skill `pcb-layout`，`pcb-circuit-design`（作者の Mac の `$HOME/Projects/fff-robot-design-harness` だけにある．`PCB_HARNESS` で場所を変えられる） | 基板と回路の一般的な決まりと，その根拠，ほかの基板のリポジトリの一覧．`check_all.sh` が呼ぶ検査のスクリプト，寸法図のスクリプト，`tools/jlcpcb_export.py` の原本 |

## コマンド

```bash
tools/check_all.sh   # 変更のたびに実行し，最後が "== ALL OK" であることを確かめる（約 15 秒）
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/jlcpcb_export.py   # 発注ファイルだけ作る
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 ~/Projects/fff-robot-design-harness/skills/pcb-layout/scripts/render_dimensions.py \
    m5stack_board_feetech_ttl_rs3485.kicad_pcb --out=docs/images/dimensions.png   # 寸法図を作る（外形か取付穴を変えたら）
```

- `check_all.sh` は次を順に実行する．結果は `production/checks/` に残る．検査のスクリプトは作者の harness にあり，`check_all.sh` がそのパスで呼ぶ（harness のない環境では止まる）．
  - DRC（回路図との整合を含む．JLCPCB の設計ルール `m5stack_board_feetech_ttl_rs3485.kicad_dru` で調べる）と ERC．どちらも警告まで 0 件
  - 全部品の全ピンのネット，LCSC 番号，表のシルクのコネクタのラベルを，データシートから書いた仕様表 `tools/checks/pin_spec.py` と照合（harness の `pincheck.py`）
  - ベタの塗り直し漏れ，ベタの細い帯，ビアによるベタの出っ張り
  - 銅箔の鋭い角（内角 105° 以下．`tools/checks/accepted_corners.txt` に理由を書いたものを除く），配線の端のはみ出し
  - 異なるネットの間隔（0.2 mm 以上），BAT と +3.3V，BAT と +5V の間隔（0.5 mm 以上，並べて走らせない）
  - JLCPCB の発注ファイルの出力と CPL の照合（`tools/jlcpcb_export.py`．補正の表は `tools/jlcpcb_table.py`）
  - M3 の座金（直径 8 mm）の下と四隅の切り欠きの中，部品本体と基板の端（2.5 mm 以上．LCSC の外形でも）
- KiCad の場所は `KICAD_CLI` と `KICAD_PYTHON` で変えられる（既定は macOS の KiCad 9 のアプリ）．

## 編集のルール

- **正本**: リポジトリ直下の KiCad ファイルが正本．基板は `work/kicad/build_pcb_feetech.py` で作った．
  - スクリプトで直すときは，スクリプトを直して作り直し，`check_all.sh` を通す．作り直すと部品の UUID が変わる．
  - 2026-12-04 の J2 の文字の入れ替えから，基板は KiCad のファイルを直接直している．スクリプトは基板と一致していないので，再実行しない（`docs/design.md` §4）．
  - 基板を KiCad で直接直したら，以後スクリプトは再実行しない（直接の変更が消える）．どちらで直したかを `docs/design.md` に書く．
- **書き換える前**: `~*.lck` があれば，ユーザが KiCad で開いている．ファイルを書き換える前にユーザに伝える．
- **pcbnew で保存するとき**: 保存の前にゾーンを塗り直す（`pcbnew.ZONE_FILLER(board).Fill(board.Zones())`）．銅箔の角の面取りを足したら，もう一度塗り直す．保存で `.kicad_pro` が書き直されたら，意図しない差分を戻す．
- **回路図**: KiCad 7 の形式（version 20230121）．スクリプトで記号を足すときは，その書式で `lib_symbols` に記号を埋め込む（`work/kicad/add_c4.py` が例）．KiCad 標準にない記号（U1 の MAX3485，Q1 の 2SA1162．部品はそれぞれ同じピン配置の SP3485EN と S8550）はプロジェクトの `Library.kicad_sym`（`sym-lib-table` で `Library`）にある．
- **部品を足すとき**: `LCSC` フィールドに品番を入れる．JLCPCB のランドパターンを `tools/jlc_land_patterns.pretty/<LCSC>.kicad_mod` に取り（3D モデルの行は丸ごと消す），`tools/jlcpcb_table.py` の `CORRECTION` を求め直す（作者の harness の `pcb-layout/scripts/jlc_fit.py` で当てはめる）．極性のある部品は，KiCad と LCSC の 1 番ピンが同じ側かを確かめる．`tools/checks/pin_spec.py` に，データシートのピン配置を出典付きで書く．
- **部品，ピン配置，ネットを意図して変えたら**: 先に `tools/checks/pin_spec.py` をデータシートから直す．回路図から写さない（写すと誤りも写る）．
- **`tools/jlcpcb_export.py`**: 作者の harness の原本の写し．このリポジトリで直接直さず，原本を直して写し直す（README が公開の読者に実行を案内するので，写しをリポジトリに置く）．
- **DRC と ERC**: 警告も含めて 0 件を保つ．
- **JLCPCB に出すファイル**: `tools/jlcpcb_export.py` の出力（`production/v1.0/`）だけを使う．KiCad のプラグインや基板ファイルの直接アップロードは，補正がないので使わない．発注時は配置プレビューで，U1 の 1 番ピン，C4 の極性（+ が左の J1 側），コネクタの向きを確かめる．
- **`check_all.sh` では見つけられない制約**: 守るか，変えるならユーザに確認する．
  - 外形 50 × 35 mm（角 R1），M3 の穴 4 か所（40 × 25 mm），四隅の銅箔の切り欠き（端から 9 × 9 mm，内側の角と端の角を 45° で面取り）．
  - コネクタの並び（機種ごとに 2 個を縦に重ね，左から STS3215，HD-1910，HL-2915），全部上から差す縦型．J1（JST XH），J2（Grove．LCSC のピン番号），J5〜J10 のピン番号．
  - JP1（BAT と +5V をつなぐはんだジャンパ）は戻さない．BAT と +5V / +3.3V は基板の上でつながない．
  - 線幅は役割で決める（`docs/design.md` §3）．2 端子部品は両方の端子の幅をそろえる．表面実装の GND パッドはベタにつながず，自前の配線でビアかベタへ出す．
  - 配線に 90° の曲がりや入り隅，鋭角の合流を作らない（45° で折り，合流は 90° にしてから面取り）．
  - 電圧の違う電源（BAT と +3.3V，BAT と +5V）を並べて走らせない．
  - シルクは文字 1.0 mm・線幅 0.15 mm 以上．パッドとシルク，ビアとシルク，シルクどうしは 0.15 mm 以上（DRC が調べる）．シルクの位置の直しは確認なしでしてよい（検査と前後の画像で確かめて報告する）．

## やりとり

- 回答と報告は日本語の です・ます で書く．用語は説明してから使い，平易に書く．
- 仕様，部品，配置，外観の判断は推測で決めない．選択肢と推奨を添えて，ユーザに質問する．案は試しに作って（`work/` やスクラッチパッドの写しで）検査に通してから示す．
- 指摘を受けたら，同じ種類のものを基板全体から検査で探して全部直し，直した数と残したもの（理由付き）を報告する．
- 直し方は作法（製造業者，部品メーカー，IPC の資料）を調べてから決め，根拠（数値と出典）を添える．前の判断を変えるときは，前の案も含めて同じ基準で比べてから変える．
- 変更したら，変更前と変更後の同じ範囲の画像を自分で見て確かめてから示す．画像には絶対パスを書く．
- README（リポジトリ直下）は日本語だけで書く（2026-12-04 に日英併記をやめた．利用者の指示）．日本語の句読点は「，」「．」．

## Git

- remote は GitHub の `kim-xps12/m5stack_board_feetech_ttl_rs3485`（Public）．push はユーザに頼まれたときだけ行う．
- 作業はブランチで行い，PR で `main` に入れる．PR のマージはユーザがブラウザで行う．
- コミットはユーザに頼まれたときだけ作る．1 コミット = 1 つの論理的な変更．
- コミットメッセージは英語で書く．件名は命令形，本文に理由を書く．PR の説明文は，見出しも含めて日本語で書く．
