# Feetech TTL interface board for M5Stack

## About

M5Stack から Feetech のシリアルバスサーボ（STS3215，HD-1910，HL-2915）を動かすための基板です．KiCad 9 で設計しました．1 枚でどの機種にも対応できるよう，機種ごとのコネクタを 2 個ずつ載せています．**一度につなぐサーボは 1 種類だけです**（電源の電圧が機種で違うため）．

この基板は，DYNAMIXEL 用の基板 [m5stack_board_dynamixel_ttl_rs3485](https://github.com/kim-xps12/m5stack_board_dynamixel_ttl_rs3485) の v2.0 を元に作りました．版の番号は v1.0 から付け直しました（元のリポジトリで作っていた間は v3.0 と呼んでいました）．このリポジトリの最初のコミットが元の基板のファイルで，その後のコミットが Feetech 用に作り直した履歴です．

**状態**: 発注の前です．製造と，サーボをつないだ動作の確認はまだしていません．

This is an interface board to drive Feetech serial bus servos (STS3215, HD-1910 and HL-2915) from an M5Stack, designed with KiCad 9. It carries two connectors for each servo type, so one board serves any of them. **Connect one servo type at a time** (their supply voltages differ).

The board was derived from version 2.0 of the DYNAMIXEL board [m5stack_board_dynamixel_ttl_rs3485](https://github.com/kim-xps12/m5stack_board_dynamixel_ttl_rs3485), and its version number starts again at v1.0 (it was called v3.0 while it was built in that repository). The first commit of this repository holds the files of that board; the commits after it are the Feetech work.

**Status**: not yet ordered. Neither the manufactured board nor its operation with servos has been checked.

## Images

3D の表示です（実物の写真ではありません）．/ 3D renders, not photographs.

![3D view](docs/images/board_3d.png)

| 表 / Front | 裏（裏から見た向き）/ Back (seen from the back) |
| --- | --- |
| ![front](docs/images/pattern_front.png) | ![back](docs/images/pattern_back.png) |

![top view](docs/images/board_3d_top.png)

![schematic](docs/images/schematic.png)

## Specifications

- 外形は 50 × 35 mm（角は半径 1 mm），2 層です．M3 の取付穴が四隅にあります（40 × 25 mm 間隔，各辺から 5 mm）．穴のまわりの直径 8 mm（M3 の平座金の外径）の円の中には，部品，銅箔，シルクを置いていません．
- U1 MAX3485（3.3 V の RS-485 トランシーバ）で，M5Stack の UART とサーボの半二重の信号線をつなぎます．送信の切り替えは，M5Stack の TX の信号で Q1（2SA1162）が自動で行います．
- U2 XC6206（+5V → +3.3V）が U1 などに電源を供給します．M5Stack の 5 V（J2）は U2 にだけ使い，サーボの電源とはつながっていません．
- サーボの電源は J1 から入れます．C4（100 µF・35 V のアルミ電解）は，サーボの電流の急な変化で電圧が下がるのを抑えるコンデンサで，J1 のすぐ隣にあります．

- Outline 50 x 35 mm (corner radius 1 mm), 2 layers. M3 mounting holes in the corners (40 x 25 mm apart, 5 mm from each edge). Nothing (parts, copper, silkscreen) lies within the 8 mm circle of an M3 flat washer around each hole.
- U1 MAX3485 (3.3 V RS-485 transceiver) joins the M5Stack UART and the half-duplex servo signal line. Q1 (2SA1162) switches it to transmit from the M5Stack's TX signal.
- U2 XC6206 (+5V to +3.3V) supplies U1 and the parts around it. The M5Stack 5 V (J2) only feeds U2 and is not connected to the servo power.
- Servo power goes into J1. C4 (100 uF, 35 V aluminium electrolytic), right next to J1, keeps the voltage from dropping when the servo current changes quickly.

## Connectors

| Symbol | 対象 / Servo | 電源電圧 / Supply | コネクタ / Connector | ピン 1 / 2 / 3 |
| --- | --- | --- | --- | --- |
| J5, J6 | Feetech STS3215 など / and similar | 4–7.4 V | Molex Mini-SPOX (5264) 2.5 mm | GND / V+ / SIG |
| J7, J8 | Feetech HD-1910 | 4–8.4 V | TE AMP CT 2.0 mm（Feetech 表記 AMP2.0） | SIG / V+ / GND |
| J9, J10 | Feetech HL-2915 | 9–14 V | Molex PicoBlade 1.25 mm（Feetech 表記 PH1.25），上から差す縦型 / vertical | GND / V+ / SIG |
| J1 | サーボの電源 / servo power in | — | JST XH 2.5 mm（B2B-XH-A） | V+ / GND |
| J2 | M5Stack（Grove） | 5 V | ZX-HY2.0-4PZZ | 1 GND，2 5V，3 TX，4 RX |

- すべてのサーボのコネクタは，V+（J1 から入れる電源．回路図のネット名は BAT），GND，信号を共有しています．電圧の違うサーボを同時につなぐと，電圧の低いサーボが壊れます．
- 表のシルクには，各列の機種名，J1 の「GND」「V+」，J2 のピンの名前（左から Rx，Tx，V，G）を印刷しています．裏のシルクには，部品番号とピンの表（「PIN 1/2/3 STS3215, HL-2915: GND/V+/SIG」「HD-1910: SIG/V+/GND」）を印刷しています．
- J2 のピン番号は，実装する部品（ZX-HY2.0-4PZZ，LCSC C7429580）の番号に合わせています．元の基板（v2.0）とは番号の振り方が逆ですが，ピンの並びとハウジングの向きは同じです．
- HL-2915 のコネクタ（PicoBlade）の定格は 1 ピンあたり 1 A です．HL-2915 の停動電流は 12 V で 1.5 A です．
- J7, J8 のピンの並びは，HD-1910 の仕様書のヘッダの図と TE 292133 の図面を照らし合わせて決めました（四角いパッドの 1 番が SIG）．HD-1910 の付属ケーブルは，両端のロックが逆の面を向いていること（1 番どうしがつながる形）を実物で確かめました．
- J9, J10 は純正の Molex 53047 です．HL-2915 の付属ケーブルとの嵌合は，実物ではまだ確かめていません．

- All servo connectors share V+ (the supply from J1; the net is called BAT in the schematic), GND and the signal. Connecting servos of different voltages at the same time damages the lower-voltage ones.
- The front silkscreen names the servo of each column, the J1 pins (GND, V+) and the J2 pins (Rx, Tx, V, G from the left). The back carries the reference designators and the pin tables.
- J2 is numbered as its part (ZX-HY2.0-4PZZ, LCSC C7429580). The numbering is reversed from v2.0, but the pin order and the housing orientation are the same.
- The PicoBlade connectors of HL-2915 are rated 1 A per pin; HL-2915 stalls at 1.5 A at 12 V.
- The J7/J8 pin order follows the header drawing of the HD-1910 specification and the TE 292133 drawing (pin 1, the square pad, is SIG). The HD-1910 cable was checked to have its locks facing opposite ways, which joins pin 1 to pin 1.
- J9/J10 are genuine Molex 53047; their fit with the HL-2915 cables has not been checked yet.

## BOM (JLCPCB / LCSC)

| Symbol | Model Number | LCSC Part # |
| --- | --- | --- |
| U1 | MAX3485EESA+T | C9943 |
| U2 | XC6206P332MR (Torex) | C5446 |
| Q1 | 2SA1162 (SOT-23) | C181059 |
| J1 | JST B2B-XH-A(LF)(SN) | C158012 |
| J2 | Megastar ZX-HY2.0-4PZZ (Grove) | C7429580 |
| J5, J6 | Molex 22035035 (Mini-SPOX) | C45581067 |
| J7, J8 | TE 292133-3 (AMP CT) | C590678 |
| J9, J10 | Molex 53047-0310 (PicoBlade, vertical) | C122442 |
| R1 / R2 / R3, R4 / R5 | 0603: 7.5k / 20k / 2.2k / 10k | C23234 / C4184 / C4190 / C25804 |
| C1 / C2, C3 | 0603: 0.1u / 1u | C14663 / C15849 |
| C4 | KNSCHA RVE100UF35V67RV0072 (100u 35V aluminium electrolytic, D6.3 x L7.7) | C2836437 |

## JLCPCB で製造する / Ordering from JLCPCB

`tools/jlcpcb_export.py` を KiCad 9 同梱の Python で実行すると，JLCPCB の部品実装（PCBA）に使うファイルが `production/v1.0/`（git 管理外）に出力されます．

```
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/jlcpcb_export.py
```

- `gerber_v1.0.zip`: ガーバーとドリル / Gerber and drill files
- `bom_jlcpcb.csv`: BOM
- `cpl_jlcpcb.csv`: 部品の配置 / placement (corrected for the JLCPCB land patterns)
- `cpl_check.txt`: CPL の照合結果 / result of the CPL check

JLCPCB は，LCSC の部品ごとのランドパターン（EasyEDA のフットプリント）を基準に部品を載せます．U1（SOIC-8）は KiCad と 270°，SOT-23 と J1，J5〜J10 は 180° 基準が違い，コネクタは原点も違います．スクリプトはこの補正を入れて CPL を書き，`tools/jlc_land_patterns.pretty/` のランドパターンを CPL どおりに置いて，パッドの中心と外形枠の中心がどちらも 0.4 mm 以内に重なることを確かめます．外れた部品があると終了コード 1 で止まります．KiCad のプラグインや，基板ファイルをそのまま JLCPCB にアップロードする方法は，補正が入らないので使わないでください．発注時は，配置プレビューで U1 の 1 番ピン，C4 の極性（+ が J1 の側，シルクの「+」と外形の欠けた角の側），コネクタの向きを確かめてください．

設計ルールは JLCPCB の公表値に合わせています（`m5stack_board_feetech_ttl_rs3485.kicad_dru`．挿入部品のランド幅 0.25 mm，線幅と間隔 0.15 mm，パッドやビアとシルク 0.15 mm など）．部品の本体は基板の端から 2.5 mm 以上離しています（最も近いのは C4 の 2.7 mm．LCSC の部品の外形で 2.59 mm）．シルクの文字は高さ 1.0 mm・線幅 0.15 mm です．銅箔の角は 45° で面取りし，表面実装部品の GND パッドはベタにつながず，自前の配線でビアかベタへ出しています（リフローで部品が立つのを防ぐため）．サーボの電源（V+）とロジックの電源（+3.3V）は表で 2.9 mm 以上，裏で 1.9 mm 以上，M5Stack の 5 V とは 0.9 mm 以上離し，並べて走らせていません．

To make the files for JLCPCB assembly, run `tools/jlcpcb_export.py` with the Python bundled with KiCad 9 (command above); they are written to `production/v1.0/`. The CPL is corrected for the JLCPCB land patterns and checked against them (pad and courtyard centres within 0.4 mm). Do not use KiCad plugins or a direct upload of the board file: they miss the corrections. When ordering, check the placement preview (U1 pin 1, the polarity of C4 with + on the J1 side, the connectors).

The design rules follow JLCPCB's published values (`m5stack_board_feetech_ttl_rs3485.kicad_dru`: 0.25 mm annular ring for through-hole pads, 0.15 mm tracks and clearance, 0.15 mm between pads or vias and silkscreen, and more). Every component body is at least 2.5 mm from the board edge (closest: C4, 2.7 mm; 2.59 mm with the LCSC outline). Silkscreen text is 1.0 mm high with a 0.15 mm stroke. Copper corners are chamfered at 45 degrees; SMD GND pads are not joined to the pour but lead to a via or the pour through their own track (prevents tombstoning). Servo power (V+) keeps 2.9 mm from the logic supply (+3.3V) on the front, 1.9 mm on the back, and 0.9 mm from the M5Stack 5 V, and never runs beside them.

## Checks

`tools/check_all.sh` を変更のたびに実行し，最後の行が `== ALL OK` であることを確かめます．DRC（回路図との整合と設計ルールを含む）と ERC はどちらも警告まで 0 件，全部品の全ピンのネットとデータシートの照合（`tools/checks/pin_spec.py`），ベタと銅箔の形，ネットの間隔，CPL の照合，座金の円，部品と基板の端の距離を調べます．設計の決定とその理由は `docs/design.md` にあります．

Run `tools/check_all.sh` after every change; its last line must be `== ALL OK`. It runs the DRC (with schematic parity and the design rules) and the ERC, both with no warnings, checks every pin of every part against a table written from the datasheets (`tools/checks/pin_spec.py`), the pour and copper shapes, net clearances, the CPL, the washer circles and the distance of the parts from the board edge. The design decisions and their reasons are in `docs/design.md`.

## 3D models

コネクタの 3D モデル（STEP）は，LCSC（EasyEDA）が配布しているもので，再配布してよいかが分からないためリポジトリに含めていません．3D ビューアで表示するには，リポジトリのルートで次を実行してください．`Library.3dshapes/` に保存されます（easyeda2kicad 1.0.1 で確認）．

The connector 3D models (STEP) come from LCSC (EasyEDA). Their redistribution terms are unknown, so they are not in this repository. To show them in the 3D viewer, run the following in the repository root; they are saved in `Library.3dshapes/` (checked with easyeda2kicad 1.0.1).

```
pip install easyeda2kicad
easyeda2kicad --3d --lcsc_id C45581067 --output Library   # J5, J6 Mini-SPOX
easyeda2kicad --3d --lcsc_id C590678 --output Library     # J7, J8 AMP CT
easyeda2kicad --3d --lcsc_id C122442 --output Library     # J9, J10 PicoBlade
easyeda2kicad --3d --lcsc_id C7429580 --output Library    # J2 Grove
```

プロジェクトで使うフットプリントと回路図記号は，プロジェクト内のライブラリ（`Library.pretty`，`Library.kicad_sym`）に入っています．追加の設定なしで開けます．

The footprints and symbols used by the project are in the project libraries (`Library.pretty`, `Library.kicad_sym`); the project opens without extra settings.

## Disclaimer

MIT ライセンスでの公開です．本設計において生じた一切の損害等について作者は責任を負いません．予めご了承ください．

This is released under the MIT license. The author is not responsible for any damage caused by this design.
