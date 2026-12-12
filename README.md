# M5Stack 用 Feetech サーボ基板（Feetech TTL Board）

## 概要

M5Stack から Feetech のシリアルバスサーボ（STS3215，HD-1910，HL-2915）を動かすための基板です．KiCad 9 で設計しました．1 枚でどの機種にも対応できるよう，機種ごとのコネクタを 2 個ずつ載せています．**一度につなぐサーボは 1 種類だけです**（電源の電圧が機種で違うため）．

M5Stackシリーズと接続するGrove端子はPORT.Cのピン配置に準拠し，Rx/Txの表記はPORT.Cを搭載するエンドデバイス（e.g. [UnitGPS](https://docs.m5stack.com/ja/unit/Unit_GPS)など）側に揃えています．

この基板を利用する際のサンプルコードは[kim-xps12/m5stack_uart_feetech](https://github.com/kim-xps12/m5stack_uart_feetech)にあります．

## 画像

3D の表示です（実物の写真ではありません）．

![斜めから見た 3D の表示](docs/images/board_3d.png)

| 表 | 裏（裏から見た向き） |
| --- | --- |
| ![表のパターン](docs/images/pattern_front.png) | ![裏のパターン](docs/images/pattern_back.png) |

![真上から見た 3D の表示](docs/images/board_3d_top.png)

![回路図](docs/images/schematic.png)

## 仕様

- 外形は 50 × 35 mm（角は半径 1 mm），2 層です．M3 の取付穴が四隅にあります（40 × 25 mm 間隔，各辺から 5 mm）．穴のまわりの直径 8 mm（M3 の平座金の外径）の円の中には，部品，銅箔，シルクを置いていません．
- U1 SP3485EN（3.3 V の RS-485 トランシーバ．MAX3485 とピン配置が同じ）で，M5Stack の UART とサーボの半二重の信号線をつなぎます．送信の切り替えは，M5Stack の TX の信号で Q1（S8550）が自動で行います．
- U2 XC6206（+5V → +3.3V）が U1 などに電源を供給します．M5Stack の 5 V（J2）は U2 と電源表示に使い，サーボの電源とはつながっていません．
- サーボの電源は J1 から入れます．C4（100 µF・35 V のアルミ電解）は，サーボの電流の急な変化で電圧が下がるのを抑えるコンデンサで，J1 のすぐ隣にあります．

### 電源表示

基板右側の緑色 LED は，上がモータ用電源（V+，J1），下が Grove の 5 V（5V，J2）です．各電源から独立して点灯します．電圧が低いと暗くなります．点灯していても，電圧がサーボの動作範囲にあるか，通信が正常かは分かりません．

## 寸法

![寸法図（外形，角の R，取付穴の位置と直径）](docs/images/dimensions.png)

## コネクタ

| 記号 | 対象 | 電源電圧 | コネクタ | ピン 1 / 2 / 3 |
| --- | --- | --- | --- | --- |
| J5, J6 | Feetech STS3215 など | 4–7.4 V | Molex Mini-SPOX (5264) 2.5 mm | GND / V+ / SIG |
| J7, J8 | Feetech HD-1910 | 4–8.4 V | TE AMP CT 2.0 mm（Feetech 表記 AMP2.0） | SIG / V+ / GND |
| J9, J10 | Feetech HL-2915 | 9–14 V | Molex PicoBlade 1.25 mm（Feetech 表記 PH1.25），上から差す縦型 | GND / V+ / SIG |
| J1 | サーボの電源 | — | JST XH 2.5 mm（B2B-XH-A） | V+ / GND |
| J2 | M5Stack（Grove） | 5 V | ZX-HY2.0-4PZZ | 1 GND，2 5V，3 Rx，4 Tx |

- すべてのサーボのコネクタは，V+（J1 から入れる電源．回路図のネット名は BAT），GND，信号を共有しています．電圧の違うサーボを同時につなぐと，電圧の低いサーボが壊れます．
- サーボのコネクタは 6 個とも，表から見て左から GND，V+，SIG の順に並んでいます．J7，J8 は 180° 回して置いているので，ピン番号は逆（1 番の SIG が右）ですが，並びはほかと同じです．
- 表のシルクには，各列の機種名，サーボのコネクタのピンの名前（各列の下の段のコネクタの下に「GND」「V+」「SIG」），J1 の「GND」「V+」，J2 のピンの名前（左から Tx，Rx，V，G）を印刷しています．裏のシルクには，部品番号と基板の名前を印刷しています．
- J2 の Rx と Tx は，この基板の側から見た名前です．M5Stack の本体の印字は本体の側から見た名前で，CoreS3 の PORT.C は左から R，T，V，G です（本体の T（送信）が 5V の隣）．Grove のケーブルは同じ位置どうしをつなぐので，本体の T がこの基板の Rx（3 番，5V の隣）に，この基板の Tx（4 番）が本体の R（受信）につながります．PORT.C の既定の割り当て（CoreS3 は受信 G18，送信 G17）のまま使えます．回路図のネット名は M5_TX（M5Stack が送信する線），M5_RX です．元の基板（v2.0）はこの 2 本を M5Stack の側から見た名前で印刷していたので，Rx と Tx の文字の位置が逆ですが，配線（ピンの並び）は同じです．
- J2 のピン番号は，実装する部品（ZX-HY2.0-4PZZ，LCSC C7429580）の番号に合わせています．元の基板（v2.0）とは番号の振り方が逆ですが，ピンの並びとハウジングの向きは同じです．
- HL-2915 のコネクタ（PicoBlade）の定格は 1 ピンあたり 1 A です．HL-2915 の停動電流は 12 V で 1.5 A です．
- J7, J8 のピンの並びは，HD-1910 の仕様書のヘッダの図と TE 292133 の図面を照らし合わせて決めました（四角いパッドの 1 番が SIG）．HD-1910 の付属ケーブルは，両端のロックが逆の面を向いていること（1 番どうしがつながる形）を実物で確かめました．
- J9, J10 は純正の Molex 53047 です．HL-2915 の付属ケーブルとの嵌合は，実物ではまだ確かめていません．

## 部品表（JLCPCB / LCSC）

| 記号 | 型番 | LCSC の品番 |
| --- | --- | --- |
| U1 | MaxLinear SP3485EN-L/TR | C8963 |
| U2 | XC6206P332MR（Torex） | C5446 |
| Q1 | CJ S8550（SOT-23，hFE 120〜200） | C105432 |
| J1 | JST B2B-XH-A(LF)(SN) | C158012 |
| J2 | Megastar ZX-HY2.0-4PZZ（Grove） | C7429580 |
| J5, J6 | Molex 22035035（Mini-SPOX） | C45581067 |
| J7, J8 | TE 292133-3（AMP CT） | C590678 |
| J9, J10 | Molex 53047-0310（PicoBlade，縦型） | C122442 |
| D1, D2 | KENTO KT-0805G（緑色，0805） | C2297 |
| R6 | 0603，4.7 kΩ（V+ 用） | C23162 |
| R1 / R2 / R3, R4, R7 / R5 | 0603：7.5k / 20k / 2.2k / 10k | C23234 / C4184 / C4190 / C25804 |
| C1 / C2, C3 | 0603：0.1u / 1u | C14663 / C15849 |
| C4 | KNSCHA RVE100UF35V67RV0072（100 µF・35 V のアルミ電解，φ6.3 × 7.7 mm） | C2836437 |

## JLCPCB で製造する

`tools/jlcpcb_export.py` を KiCad 9 同梱の Python で実行すると，JLCPCB の部品実装（PCBA）に使うファイルが `production/v1.0/`（git 管理外）に出力されます．

```
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/jlcpcb_export.py
```

- `gerber_v1.0.zip`：ガーバーとドリル
- `bom_jlcpcb.csv`：部品表
- `cpl_jlcpcb.csv`：部品の配置（JLCPCB のランドパターンに合わせて補正済み）
- `cpl_check.txt`：部品の配置の照合結果

JLCPCB は，LCSC の部品ごとのランドパターン（EasyEDA のフットプリント）を基準に部品を載せます．U1（SOIC-8）は KiCad と 270°，SOT-23 と J1，J5〜J10 は 180° 基準が違い，コネクタは原点も違います．スクリプトはこの補正を入れて部品の配置のファイル（CPL）を書き，`tools/jlc_land_patterns.pretty/` のランドパターンを CPL どおりに置いて，パッドの中心と外形枠の中心がどちらも 0.4 mm 以内に重なることを確かめます．外れた部品があると終了コード 1 で止まります．KiCad のプラグインや，基板ファイルをそのまま JLCPCB にアップロードする方法は，補正が入らないので使わないでください．発注時は，配置プレビューで U1 の 1 番ピン，C4 の極性（+ が J1 の側，シルクの「+」と外形の欠けた角の側），D1 と D2 の極性（2 番のカソードが右の文字側），コネクタの向きを確かめてください．

設計ルールは JLCPCB の公表値に合わせています（`m5stack_board_feetech_ttl_rs3485.kicad_dru`．挿入部品のランド幅 0.25 mm，線幅と間隔 0.15 mm，パッドやビアとシルク 0.15 mm など）．部品の本体は基板の端から 2.5 mm 以上離しています（最も近いのは C4 の 2.7 mm．LCSC の部品の外形で 2.59 mm）．シルクの文字は高さ 1.0 mm・線幅 0.15 mm です．銅箔の角は 45° で面取りし，表面実装部品の GND パッドはベタにつながず，自前の配線でビアかベタへ出しています（リフローで部品が立つのを防ぐため）．サーボの電源（V+）とロジックの電源（+3.3V）は表で 0.77 mm 以上，裏で 1.9 mm 以上，M5Stack の 5 V とは 0.9 mm 以上離し，並べて走らせていません．

## 検査

`tools/check_all.sh` を変更のたびに実行し，最後の行が `== ALL OK` であることを確かめます．DRC（回路図との整合と設計ルールを含む）と ERC はどちらも警告まで 0 件，全部品の全ピンのネットとデータシートの照合（`tools/checks/pin_spec.py`），ベタと銅箔の形，ネットの間隔，部品の配置の照合，座金の円，部品と基板の端の距離を調べます．設計の決定とその理由は `docs/design.md` にあります．

## 3D モデル

コネクタの 3D モデル（STEP）は，LCSC（EasyEDA）が配布しているもので，リポジトリに含めていません．3D ビューアで表示するにはリポジトリのルートで次を実行してください．`Library.3dshapes/` に保存されます（easyeda2kicad 1.0.1 で確認）．

```
pip install easyeda2kicad
easyeda2kicad --3d --lcsc_id C45581067 --output Library   # J5, J6 Mini-SPOX
easyeda2kicad --3d --lcsc_id C590678 --output Library     # J7, J8 AMP CT
easyeda2kicad --3d --lcsc_id C122442 --output Library     # J9, J10 PicoBlade
easyeda2kicad --3d --lcsc_id C7429580 --output Library    # J2 Grove
```

プロジェクトで使うフットプリントと回路図記号は，プロジェクト内のライブラリ（`Library.pretty`，`Library.kicad_sym`）に入っています．追加の設定なしで開けます．

## 免責

MIT ライセンスでの公開です．本設計において生じた一切の損害等について作者は責任を負いません．予めご了承ください．
