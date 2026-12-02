# DYNAMIXEL TTL interface board for M5Stack

## About
M5StackからDYNAMIXEL TTL対応のシリアルサーボを操作するためのオリジナル基板です．KiCAD 7で設計しました．

このブランチは v3.0 の Feetech 専用版です．DYNAMIXEL X 用の JST EH コネクタを外し，Feetech のシリアルバスサーボ（STS3215，HD-1910，HL-2915）用のコネクタを 2 個ずつ載せています．コネクタは機種ごとに 2 個を縦に重ねて 1 列にし，左から STS3215，HD-1910，HL-2915 の順に 3 列並べています．基板の外形は Unitree サーボ用基板と同じ 50 × 35 mm（角は半径 1 mm の丸み）で，M3 の取付穴は四隅（40 × 25 mm 間隔，各辺から 5 mm）にあります．銅箔（配線，ビア，GND のベタ）は，四隅で基板の端から 9 × 9 mm の矩形に切り欠き（内側の角は 2 mm の 45° 面取り），穴のまわりの直径 8 mm（M3 の平座金の外径）の円がこの中に収まるようにしています．部品とシルクも，この円の中には置いていません．v3.0 の基板ファイルは KiCad 9 形式です．以下の画像（Appearance，Schematics，Pin assign，Layout）は v2.0 のものです．

## Appearance

![assembled board](docs/board_assembled.jpg)

## Usage

配線と動作の様子はこちら．

https://www.youtube.com/watch?v=RdcbOagrEI8

## Schematics

![](./docs/schematics.png)

## Pin assign

![](./docs/pin_assign.png)

## Layout

unit: millimetre

![](./docs/size.png)

## Connectors (v3.0)

すべてのコネクタは BAT・GND・信号を共有しています．表面のシルクには各列の機種名を，裏面のシルクには部品番号（上段 J5，J7，J9，下段 J6，J8，J10）を印刷しています．**一度に接続するサーボは 1 種類だけにしてください．** 電圧の違うサーボを同時につなぐと，電圧の低いサーボが壊れます．

| Symbol | 対象サーボ | 電源電圧 | コネクタ | ピン 1 / 2 / 3 |
| --- | --- | --- | --- | --- |
| J5, J6 | Feetech STS3215 など | 4–7.4 V | Molex Mini-SPOX (5264) 2.5 mm | GND / BAT / SIG |
| J7, J8 | Feetech HD-1910 | 4–8.4 V | TE AMP CT 2.0 mm（Feetech 表記 AMP2.0） | SIG / BAT / GND |
| J9, J10 | Feetech HL-2915 | 9–14 V | Molex PicoBlade 1.25 mm（Feetech 表記 PH1.25），上から差す縦型 | GND / BAT / SIG |

- C4（100 µF・35 V のアルミ電解）は，BAT と GND の間のコンデンサです．サーボの電流の急な変化で BAT の電圧が下がるのを抑えます．耐圧 35 V は HL-2915 の上限 14 V の 2.5 倍で，電池をつないだ瞬間の電圧の跳ね上がりにも余裕があります．
- BAT（J1）と M5Stack の 5 V（J2 の V）は，基板の上ではつながっていません．サーボの電源は J1 に，M5Stack の電源は M5Stack 側に，それぞれ別に入れてください．v2.0 にあった JP1（BAT を 5 V につなぐはんだジャンパ）は，電圧の高い BAT で短絡すると M5Stack と U2 が壊れるため，v3.0 で廃止しました．
- J2（Grove）のピン番号は，実装する部品 ZX-HY2.0-4PZZ（C7429580）の番号に合わせて，右端から 1 = GND，2 = 5 V，3 = TX，4 = RX です．v2.0 とは番号の振り方が逆ですが，ピンの並び（左から Rx，Tx，V，G）とハウジングの向きは v2.0 と同じです．フットプリントは Unitree サーボ用基板（m5stack_board_unitree_brushless_digital_servo）と同じものです．
- HL-2915 のコネクタ（PicoBlade）の定格は 1 ピンあたり 1 A です．HL-2915 の停動電流は 12 V で 1.5 A なので，複数台をつなぐときは電源を別に入れてください．
- J7, J8 のピンの並びは，HD-1910 仕様書のヘッダの図と TE 292133 の図面を照らし合わせて決めました（四角いパッドの 1 番が SIG）．付属ケーブルは，両端のロックが逆の面を向いていること（1 番どうしがつながる形）を実物で確かめました．サーボをつないで電源を入れる確認は，まだしていません．

## BOM (v3.0, JLCPCB / LCSC)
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

v2.0 からの変更: U2 を AP7333-33SAG（LCSC で在庫切れ）から XC6206P332MR に，Q1 を SC-59 の 2SA1162GR から SOT-23 の 2SA1162 に替えました．抵抗とコンデンサのパッドは手はんだ用から標準寸法に替えました．

## JLCPCB で製造する (v3.0)

`tools/jlcpcb_export.py` を KiCad 9 同梱の Python で実行すると，JLCPCB の部品実装（PCBA）に使うファイルが `production/v3.0-feetech/`（git 管理外）に出力されます．

```
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/jlcpcb_export.py
```

- `gerber_v3.0-feetech.zip`: ガーバーとドリル
- `bom_jlcpcb.csv`: BOM
- `cpl_jlcpcb.csv`: 部品の配置（JLCPCB のランドパターンに合わせて回転と原点を補正済み）
- `cpl_check.txt`: CPL の照合結果

JLCPCB は，LCSC の部品ごとのランドパターン（EasyEDA のフットプリント）を基準に部品を載せます．U1（SOIC-8）は KiCad と 270°，SOT-23 と J1，J5〜J10 は 180° 基準が違い，コネクタは原点も違います（KiCad は 1 番ピン，JLCPCB はピン列の中央）．スクリプトはこの補正を入れて CPL を書き，`tools/jlc_land_patterns.pretty/` のランドパターンを CPL どおりに置いて，パッドの中心と外形枠の中心がどちらも 0.4 mm 以内に重なることを確かめます．外れた部品があると終了コード 1 で止まります．部品を替えたときは，ランドパターンを取り直し，補正を求め直してください（手順はスクリプトの先頭に書いてあります）．

部品の本体は，JLCPCB の組立規約に合わせて基板の端から 2.5 mm 以上離しています（KiCad の部品外形で最も近いのは J1 の 3.0 mm．JLCPCB が使う LCSC の部品データの外形で測っても 2.9 mm 以上）．部品を動かすときはこの距離を保ってください．シルクの文字は高さ 1.0 mm・線幅 0.15 mm，線は幅 0.15 mm にそろえています（JLCPCB で判読できる最小）．銅箔の角は 45° で面取りしています（配線の曲がり，配線どうしの T 字，配線とパッド・ビア・ベタの合流，サーマルリリーフのスポークの付け根，四隅の切り欠き）．面取りは同じネットの銅箔の多角形として基板ファイルに入っているので，KiCad で配線を動かしたときは，その付近の多角形も直してください．表面実装部品の GND パッドはベタにつながず，もう一方の端子と同じ幅の配線でビアかベタへ出しています（リフローで部品が立つのを防ぐため）．線幅は役割で決めています：サーボの信号線は 0.6 mm，U1 まわりの信号と抵抗・トランジスタは 0.4 mm，U1・U2 の電源と GND と C1〜C3 は 0.5 mm（U1 の GND ピンだけは，ランドの形の都合で 0.3 mm），サーボの電源（BAT）は 1.3〜1.5 mm（J9・J10 のピン間はピンの幅に合わせて 0.8 mm）．異なるネットの銅箔どうしは 0.2 mm 以上離し，サーボの電源（BAT）とロジックの電源（+3.3V）は 0.6 mm 以上（裏面では 1.7 mm 以上）離して，並べて走らせていません．

KiCad のプラグインや，基板ファイルをそのまま JLCPCB にアップロードする方法は使わないでください．補正が入らず，U1 や SOT-23 の部品，コネクタの向きが逆になります．発注時は，JLCPCB の配置プレビューで U1 の 1 番ピン，C4 の極性（+ が左の J1 側，シルクの「+」と外形の欠けた角の側），コネクタの向き（ハウジングの外形がシルクの外形に重なること）を確かめてください．

To make the files for JLCPCB assembly (Gerber, BOM, CPL), run `tools/jlcpcb_export.py` with the Python bundled with KiCad 9 (command above). The files are written to `production/v3.0-feetech/`. The CPL is corrected for the JLCPCB land patterns and checked against them (pad and courtyard centres within 0.4 mm). Every component body is at least 2.5 mm from the board edge, as JLCPCB's assembly rules require (closest: J1, 3.0 mm with the KiCad outline; 2.9 mm or more with the outline of the LCSC land patterns). Silkscreen text is 1.0 mm high with a 0.15 mm stroke and silkscreen lines are 0.15 mm wide (JLCPCB's minimum for legible print). Copper corners are chamfered at 45 degrees (track bends, T-junctions, track-to-pad, -via and -pour joins, thermal-relief spoke roots, the corner notches); the chamfers are copper polygons in the board file, so fix them when you move tracks in KiCad. SMD GND pads are not joined to the pour; a track of the same width as on the other pad leads to a via or the pour (prevents tombstoning). Track widths by role: the servo signal 0.6 mm; logic signals around U1, resistors and Q1 0.4 mm; supply and GND of U1, U2 and C1-C3 0.5 mm (U1's GND pin 0.3 mm because of its land shape); servo power (BAT) 1.3-1.5 mm (0.8 mm between the J9/J10 pins). Copper of different nets is at least 0.2 mm apart; servo power (BAT) and the logic supply (+3.3V) are at least 0.6 mm apart (1.7 mm on the back) and do not run side by side. Nothing (parts, copper, silkscreen) lies within the 8 mm circle of an M3 flat washer around each mounting hole; the copper is cut back from each corner as a 9 x 9 mm rectangle with a 2 mm chamfer on its inner corner. Do not use KiCad plugins or a direct upload of the board file: they miss the corrections. Check the placement preview when ordering (U1 pin 1, the polarity of C4: + on the left, connectors).

## Exammple code

### Arduino IDE

1. Dynamixel2Arduinoライブラリをインストールします．ROBOTIS e-manualを参照してください．
    Install Dynamixel2Arduino library from ROBOTIS e-manual.
   
    ROBOTIS e-manual : [日本語](https://emanual.robotis.com/docs/en/software/arduino_ide_jp/), [English](https://emanual.robotis.com/docs/en/software/arduino_ide/)

3. Arduino IDEで[同封のサンプルコード](example_m5core2_dynamixel_arduino_ide/example_m5core2_dynamixel_arduino_ide.ino)を開いて，M5Stack Core2へ書き込みます．
    Open the enclosed [example code](example_m5core2_dynamixel_arduino_ide/example_m5core2_dynamixel_arduino_ide.ino) with Arduino IDE and write it to M5Stack Core2.

4. [Usage](#usage) の動画を参考に配線して電源を投入してください．
    Please refer to the Usage video to wire and turn on the power.

### PlatformIO

comming soon :)

## NOTE
v3.0 では，プロジェクトで使うフットプリント（`HY2.0-4P_1x04_P2.00mm_Vertical`，`TE_AMP-CT_292133-3_1x03_P2.00mm_Vertical`，Molex Mini-SPOX と PicoBlade）をプロジェクト内のライブラリ `Library.pretty` に入れています．追加の設定なしで開けます．

コネクタの 3D モデル（STEP）は `Library.3dshapes` に入れています．Mini-SPOX（C45581067），AMP CT（C590678），PicoBlade（C122442）は LCSC/EasyEDA の配布モデルを easyeda2kicad で取得したもの，Grove（ZX-HY2.0-4PZZ）は同じ部品（C7429580）のモデルで，Unitree サーボ用基板と同じものです．

From v3.0, the project-specific footprints are included in the project library `Library.pretty`, and the connector 3D models in `Library.3dshapes`.

## Distribution
本基板（完成品）はboothで頒布中です．よろしければご利用ください．

[https://b-sky-lab.booth.pm/items/5576375](https://b-sky-lab.booth.pm/items/5576375)

## Disclaimer
MITライセンスでの公開です．本設計および頒布した基板において生じた一切の損害等について作者は責任を負いません．予めご了承ください．

This is released under the MIT license. The author is not responsible for any damage caused to this design or the distributed board. Please note.
