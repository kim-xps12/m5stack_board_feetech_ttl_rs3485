# DYNAMIXEL TTL interface board for M5Stack

## About
M5StackからDYNAMIXEL TTL対応のシリアルサーボを操作するためのオリジナル基板です．KiCAD 7で設計しました．

このブランチは v3.0 の Feetech 専用版です．DYNAMIXEL X 用の JST EH コネクタを外し，Feetech のシリアルバスサーボ（STS3215，HD-1910，HL-2915）用のコネクタを 2 個ずつ載せています．コネクタは機種ごとに 2 個を縦に重ねて 1 列にし，左から STS3215，HD-1910，HL-2915 の順に 3 列並べています．基板の外形は 50 × 36 mm で，M3 の取付穴は四隅（40 × 26 mm 間隔，各辺から 5 mm）にあります．v3.0 の基板ファイルは KiCad 9 形式です．以下の画像（Appearance，Schematics，Pin assign，Layout）は v2.0 のものです．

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

- BAT（J1）と M5Stack の 5 V（J2 の V）は，基板の上ではつながっていません．サーボの電源は J1 に，M5Stack の電源は M5Stack 側に，それぞれ別に入れてください．v2.0 にあった JP1（BAT を 5 V につなぐはんだジャンパ）は，電圧の高い BAT で短絡すると M5Stack と U2 が壊れるため，v3.0 で廃止しました．
- HL-2915 のコネクタ（PicoBlade）の定格は 1 ピンあたり 1 A です．HL-2915 の停動電流は 12 V で 1.5 A なので，複数台をつなぐときは電源を別に入れてください．
- J7, J8 のピンの並びは，HD-1910 仕様書のヘッダの図と TE 292133 の図面を照らし合わせて決めました（四角いパッドの 1 番が SIG）．付属ケーブルは，両端のロックが逆の面を向いていること（1 番どうしがつながる形）を実物で確かめました．サーボをつないで電源を入れる確認は，まだしていません．

## BOM (v3.0, JLCPCB / LCSC)
| Symbol | Model Number | LCSC Part # |
| --- | --- | --- |
| U1 | MAX3485EESA+T | C9943 |
| U2 | XC6206P332MR (Torex) | C5446 |
| Q1 | 2SA1162 (SOT-23) | C181059 |
| J1 | JST B2B-XH-A(LF)(SN) | C158012 |
| J2 | HY2.0-4PZZ | C7429580 |
| J5, J6 | Molex 22035035 (Mini-SPOX) | C45581067 |
| J7, J8 | TE 292133-3 (AMP CT) | C590678 |
| J9, J10 | Molex 53047-0310 (PicoBlade, vertical) | C122442 |
| R1 / R2 / R3, R4 / R5 | 0603: 7.5k / 20k / 2.2k / 10k | C23234 / C4184 / C4190 / C25804 |
| C1 / C2, C3 | 0603: 0.1u / 1u | C14663 / C15849 |

v2.0 からの変更: U2 を AP7333-33SAG（LCSC で在庫切れ）から XC6206P332MR に，Q1 を SC-59 の 2SA1162GR から SOT-23 の 2SA1162 に替えました．抵抗とコンデンサのパッドは手はんだ用から標準寸法に替えました．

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
v3.0 では，プロジェクトで使うフットプリント（`HY2.0-4P`，`TE_AMP-CT_292133-3_1x03_P2.00mm_Vertical`，Molex Mini-SPOX と PicoBlade）をプロジェクト内のライブラリ `Library.pretty` に入れています．追加の設定なしで開けます．

コネクタの 3D モデル（STEP）は `Library.3dshapes` に入れています．Mini-SPOX（C45581067），AMP CT（C590678），PicoBlade（C122442）は LCSC/EasyEDA の配布モデルを easyeda2kicad で取得したもの，Grove（HY2.0-4P）は同じ部品（C7429580）のモデルです．

From v3.0, the project-specific footprints are included in the project library `Library.pretty`, and the connector 3D models in `Library.3dshapes`.

## Distribution
本基板（完成品）はboothで頒布中です．よろしければご利用ください．

[https://b-sky-lab.booth.pm/items/5576375](https://b-sky-lab.booth.pm/items/5576375)

## Disclaimer
MITライセンスでの公開です．本設計および頒布した基板において生じた一切の損害等について作者は責任を負いません．予めご了承ください．

This is released under the MIT license. The author is not responsible for any damage caused to this design or the distributed board. Please note.
