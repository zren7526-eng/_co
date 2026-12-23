# 計算機結構期末總結報告：從 NAND 閘到作業系統

| 欄位 | 內容 |
|---|---|
| 課程 | 計算機結構（學生作業與專案） |
| 學期 | 115 學年上學期 |
| 指導老師 | 陳鍾誠 |
| 學校系所 | 金門大學資訊工程系 |
| 學生 | 張鎧任（資工二） |
| 學號 | README 填寫為 `47`；`14hw/readme.md` 與手繪 CPU 圖上寫的是 `111410547` |
| 教材 | nand2tetris／*The Elements of Computing Systems*（Nisan & Schocken） |
| 倉庫 | https://github.com/zren7526-eng/_co |

> 本報告的內容都來自倉庫裡實際讀到的檔案與 git 紀錄。如果某個資料夾只有老師發的範本或官方測試檔，報告裡會直接寫出來，不會把它當成我做的。

---

## 目錄

1. [全學期學習地圖](#1-全學期學習地圖)
2. [第一階段：數位邏輯與硬體基石（01～03）](#2-第一階段數位邏輯與硬體基石0103)
3. [第二階段：機器語言與 Hack 電腦（04～05、redmemid）](#3-第二階段機器語言與-hack-電腦0405redmemid)
4. [第三階段：組譯器與 IC EDA（06）](#4-第三階段組譯器與-ic-eda06)
5. [第四階段：VM 轉譯器（07～08）](#5-第四階段vm-轉譯器0708)
6. [第五階段：Jack 語言與編譯器（09～11、jack/）](#6-第五階段jack-語言與編譯器0911jack)
7. [第六階段：作業系統與課程總結（12～13、14hw）](#7-第六階段作業系統與課程總結121314hw)
8. [每週作業檢核總表與 git 時間軸](#8-每週作業檢核總表與-git-時間軸)
9. [期末總結與反思](#9-期末總結與反思)
10. [附錄 A：完成度盤點](#附錄-a完成度盤點)
11. [附錄 B：繳交前可以順手修正的問題](#附錄-b繳交前可以順手修正的問題)

---

## 1. 全學期學習地圖

nand2tetris 的做法是「由下而上」：每一層只用下一層提供的東西，再把更好用的介面交給上一層。這學期倉庫裡的成果，依層次排列如下：

```mermaid
flowchart BT
    G["01 邏輯閘<br/>Nand → Not/And/Or/Xor/Mux/DMux"] --> A["02 算術<br/>HalfAdder → FullAdder → Add16 → ALU"]
    A --> M["03 時序與記憶體<br/>DFF → Bit → Register → RAM8…RAM16K"]
    M --> C["05 Hack 電腦<br/>CPU + Memory + ROM32K = Computer"]
    C --> L["04 機器語言<br/>Hack 組合語言 (A/C 指令)"]
    L --> AS["06 組譯器<br/>.asm → .hack"]
    AS --> VM["07–08 VM 轉譯器<br/>.vm → .asm（vmtranslator.py）"]
    VM --> JC["10–11 Jack 編譯器<br/>.jack → .vm（jack/ 五個模組）"]
    JC --> OS["12 Jack OS<br/>Math/Memory/Screen/Output/Keyboard/String/Array/Sys"]
    OS --> APP["09 Jack 應用程式<br/>Pong、Square…"]
```

| 層次 | 對應資料夾 | 這一層靠什麼（下一層） | 這一層提供什麼（給上一層） |
|---|---|---|---|
| 邏輯閘 | `01/` | 只用 `Nand` | 16 位元的 And／Or／Not、多工器 Mux、解多工器 DMux |
| 算術 | `02/` | `Xor`、`And`、`Mux16`、`Not16` | `Add16`、`ALU`（輸出 `zr`、`ng` 旗標） |
| 記憶體 | `03/` | `DFF`、`Mux`、`DMux8Way` | `Register`、`RAM8`～`RAM16K` |
| 電腦 | `05/`、`redmemid/` | ALU、暫存器、RAM | 可以執行機器碼的 `Computer` |
| 機器語言 | `04/` | Hack 指令集 | 組合語言程式（本學期這部分還沒寫，見 §3.1） |
| 組譯器 | `06/` | 指令格式 | 符號 → 二進位機器碼 |
| VM | `07/`、`08/` | Hack 組合語言 | 堆疊機、函式呼叫協定 |
| 編譯器 | `10/`、`11/`、`jack/` | VM 指令 | Jack 這種物件式高階語言 |
| 作業系統 | `12/` | Jack 語言與記憶體映射 I/O | 數學、記憶體配置、繪圖、文字、鍵盤等標準函式庫 |

`14hw/readme.md` 用一行 `c = a + b;` 把整條路從上走到下（OS+Compiler → VM → Machine → Register/ALU → Gates），剛好可以當成這張地圖的總結，詳見 §7.3。

---

## 2. 第一階段：數位邏輯與硬體基石（01～03）

### 2.1 布林邏輯閘（`01/`）

每顆晶片都只用 `Nand` 或已經做好的晶片拼出來，而且我在 HDL 裡用中文註解寫下了思路。

| 晶片 | 倉庫裡實際的寫法 |
|---|---|
| `Not` | `Nand(a=in, b=in, out=out)` |
| `And` | `Nand` 之後再接 `Not` |
| `Or` | 先把 a、b 各自 `Not`，再做 `Nand`（就是德摩根定律） |
| `Xor` | `(a ∧ ¬b) ∨ (¬a ∧ b)` |
| `Mux` | `(a ∧ ¬sel) ∨ (b ∧ sel)` |
| `DMux` | `a = in ∧ ¬sel`、`b = in ∧ sel` |
| `And16`／`Or16`／`Not16`／`Mux16` | 逐位元排 16 顆 1 位元的晶片 |
| `Or8Way` | 三層二元樹：8 → 4 → 2 → 1 |
| `Mux4Way16`／`Mux8Way16` | 用「淘汰賽」來想：先用低位 `sel` 分組，再用高位 `sel` 選出最後一個 |
| `DMux4Way`／`DMux8Way` | 方向跟 Mux 相反：先用最高位 `sel` 分上下兩半，再往下分流 |

[`Mux8Way16.hdl`](01/Mux8Way16.hdl) 的寫法是重複利用已經做好的晶片，這也是後面 RAM 能一路往上疊的基礎：

```hdl
// 第一層分組賽：sel[0..1] 在上下半部各選一個冠軍
Mux4Way16(a=a, b=b, c=c, d=d, sel=sel[0..1], out=outABCD);
Mux4Way16(a=e, b=f, c=g, d=h, sel=sel[0..1], out=outEFGH);
// 第二層總決賽：最高位 sel[2] 決定上半部或下半部勝出
Mux16(a=outABCD, b=outEFGH, sel=sel[2], out=out);
```

### 2.2 算術與 ALU（`02/`）

- **HalfAdder**：`sum = Xor(a,b)`、`carry = And(a,b)`。
- **FullAdder**：兩顆 HalfAdder 串起來，兩個進位再接 `Or`。
- **Add16**：漣波進位加法器（Ripple-Carry）。最低位用 HalfAdder，第 1～15 位用 FullAdder 一位一位傳進位，最高位的進位直接丟掉。
- **Inc16**：⚠️ 目前還是空白範本（`PARTS:` 下面沒有任何內容）。

[`ALU.hdl`](02/ALU.hdl) 用 6 個控制位元處理 x、y 兩個輸入，是整個 CPU 的運算核心：

```hdl
Mux16(a=x, b=false, sel=zx, out=x1);          // zx：x 歸零
Not16(in=x1, out=notx1);
Mux16(a=x1, b=notx1, sel=nx, out=x2);         // nx：x 反相
Add16(a=x2, b=y2, out=addOut);                // f=1 做加法
And16(a=x2, b=y2, out=andOut);                // f=0 做 AND
Mux16(a=andOut, b=addOut, sel=f, out=fOut);
Mux16(a=fOut, b=notFOut, sel=no, out=out,     // no：輸出反相
      out[0..7]=outLow, out[8..15]=outHigh, out[15]=ng);  // 二補數最高位就是 ng
```

這段設計的重點有三個：
- 每個控制位元都是「先把兩種結果都算出來，再用 Mux 選一個」。
- 利用二補數的特性，最高位元直接當作負數旗標 `ng`。
- `zr`（結果為 0）的做法是：把輸出拆成高 8 位、低 8 位，各接一顆 `Or8Way`，再 `Or` 起來、取 `Not`。

> 備註：[`02/Add16.hdl`](02/Add16.hdl) 原本第 15 位的 `FullAdder` 未寫完且混入了多餘說明文字，已在本次整理時修正為完整的 16 位元串接；建議再用 HardwareSimulator 重新驗證 Add16 與 ALU。

### 2.3 時序電路與階層式記憶體（`03/`）

| 晶片 | 實作方式 | 狀態 |
|---|---|---|
| `Bit` | `Mux(a=prev, b=in, sel=load)` 接 `DFF`，DFF 的輸出再拉回 Mux（回授） | ✅ |
| `Register` | 16 顆 `Bit` 共用同一個 `load` | ✅ |
| `RAM8` | `DMux8Way` 分配 load → 8 個 `Register` → `Mux8Way16` 選出讀取結果 | ✅ |
| `RAM64` | 位址拆兩段：`address[3..5]` 選哪一塊 RAM8，`address[0..2]` 交給 RAM8 | ✅ |
| `RAM512` | 8 × RAM64，用 `address[6..8]` 選擇 | ✅ |
| `RAM4K` | — | ⚠️ 空白範本 |
| `RAM16K` | 4 × RAM4K，用 `DMux4Way`／`Mux4Way16` 加 `address[12..13]` | ✅ 已寫，但依賴的 RAM4K 是空的 |
| `PC` | — | ⚠️ 空白範本（期中表上也寫了「第 3 章除 PC」） |

[`Bit.hdl`](03/a/Bit.hdl) 只有兩行，卻是電路「有記憶」的關鍵：

```hdl
Mux(a=prev, b=in, sel=load, out=muxOut);   // load=0 保留舊值，load=1 吃新值
DFF(in=muxOut, out=prev, out=out);         // DFF 讓輸出延遲一個時脈，形成回授
```

RAM 的每一層都是同一個模式（`DMux` 分配寫入、`Mux` 選出讀取、位址高位選區塊、低位往下傳）。這讓我理解到「階層式設計」的好處：學會一層，就能一直往上疊。

### 2.4 驗證機制：`.tst` 與 `.cmp`

每顆晶片旁邊都有官方的 `.tst`（測試腳本：設定輸入、`eval`／`tick`、`output`）和 `.cmp`（標準答案表）。HardwareSimulator 跑 `.tst` 產生 `.out`，再逐行和 `.cmp` 比對。倉庫裡只有 `01/Not.out` 這一份輸出被 commit 上來；其他晶片的測試結果沒有留下紀錄，所以本報告不會宣稱它們全部通過。

---

## 3. 第二階段：機器語言與 Hack 電腦（04～05、redmemid）

### 3.1 機器語言（`04/`）

[`04/mult/mult.asm`](04/mult/mult.asm) 和 [`04/fill/Fill.asm`](04/fill/Fill.asm) **目前都只有官方的註解範本，裡面沒有任何組合語言程式碼**（git 紀錄裡也沒有我修改 `04/` 的 commit）。照題目規格，兩個程式應該是：

- **Mult**：計算 `R2 = R0 × R1`。Hack 沒有乘法指令，要用迴圈把 R0 累加 R1 次。
- **Fill**：無窮迴圈一直讀 `KBD`（24576）。有按鍵就把 `SCREEN`（16384 起的 8192 個字）全部寫成 `-1`（黑），沒有按鍵就寫成 `0`（白）。

這兩個程式我還沒寫，但它們用到的概念（`@SCREEN`、`@KBD` 記憶體映射、`D;JGT` 條件跳躍）在後面的 `05/Memory.hdl`、`06` 組譯器的預定義符號，以及 `12` 的 Screen／Keyboard 設計裡都有實際碰到。

### 3.2 Hack 電腦整合（`05/`）

**[`Memory.hdl`](05/Memory.hdl)**：用位址最高兩位 `address[13..14]` 把 32K 位址空間切成三塊：

```hdl
DMux4Way(in=load, sel=address[13..14],
         a=loadRam1, b=loadRam2, c=loadScreen, d=loadKbd);  // 00/01→RAM，10→Screen，11→KBD
Or(a=loadRam1, b=loadRam2, out=loadRam);
RAM16K(in=in, load=loadRam, address=address[0..13], out=ramOut);
Screen(in=in, load=loadScreen, address=address[0..12], out=screenOut);
Keyboard(out=kbdOut);
Mux4Way16(a=ramOut, b=ramOut, c=screenOut, d=kbdOut, sel=address[13..14], out=out);
```

鍵盤是唯讀的，所以 `loadKbd` 不接到任何地方。這就是「記憶體映射 I/O」：CPU 不需要特別的 I/O 指令，讀寫特定位址就能控制螢幕和鍵盤。

**[`CPU.hdl`](05/CPU.hdl)**：指令解碼、A／D 暫存器、ALU 和 PC 全部接在一起：

```hdl
Mux16(a=instruction, b=aluOut, sel=instruction[15], out=aIn); // A 指令載入常數，C 指令載入 ALU 結果
Or(a=isA, b=instruction[5], out=loadA);                       // A.load = isA ∨ (isC ∧ d1)
Mux16(a=aOut, b=inM, sel=instruction[12], out=yIn);           // a 位元：選 A 或 M
And(a=instruction[15], b=instruction[3], out=writeM);         // writeM = isC ∧ d3
And(a=instruction[2], b=ng,  out=jLT);                        // j1 ∧ ng
And(a=instruction[1], b=zr,  out=jEQ);                        // j2 ∧ zr
And(a=instruction[0], b=pos, out=jGT);                        // j3 ∧ ¬ng ∧ ¬zr
And(a=instruction[15], b=jump, out=loadPC);                   // A 指令不可以跳躍
```

這裡最重要的觀念是：**7 種跳躍條件（JGT…JMP）不用一個一個判斷**。只要拿 ALU 回報的 `zr`、`ng` 和 j1j2j3 三個位元做 AND，再全部 OR 起來，就能組合出所有情況。

**[`Computer.hdl`](05/Computer.hdl)**：`ROM32K(address=pc)` → `CPU` → `Memory(in=outM, load=writeM, address=addressM)`，三行就組成一台完整的電腦。

> 備註：`05/` 資料夾裡沒有 ALU、PC、RAM16K 的 `.hdl`，所以模擬器會改用內建版本，不受 `02/`、`03/` 那些未完成檔案的影響。

### 3.3 期中成果：HackCPU 手繪電路圖（`redmemid/`）

[`redmemid/1.jpeg`](redmemid/1.jpeg) 是完整的 CPU 資料路徑圖（instruction → Mux16 → A register → Mux16(a 位元) → ALU → outM／addressM／PC）。[`redmemid/2.jpeg`](redmemid/2.jpeg) 整理了三張表：

| 控制訊號 | 手繪圖上的邏輯式 | 對應 `CPU.hdl` |
|---|---|---|
| MuxA 的 sel | `isC = i[15]` | `sel=instruction[15]` |
| MuxB 的 sel | `a = i[12]` | `sel=instruction[12]` |
| ALU 控制 | `zx nx zy ny f no = i[11..6]` | `zx=instruction[11]`…`no=instruction[6]` |
| A.load | `isA ∨ (isC ∧ d1)` | `Or(isA, instruction[5])` |
| D.load | `isC ∧ d2` | `And(instruction[15], instruction[4])` |
| writeM | `isC ∧ d3` | `And(instruction[15], instruction[3])` |
| PC.load | `isC ∧ [(j1∧ng) ∨ (j2∧zr) ∨ (j3∧¬ng∧¬zr)]` | jLT／jEQ／jGT 做 OR 之後再 AND isC |
| PC.inc／reset | `1`／外部輸入 | `inc=true, reset=reset` |

圖上也列出了 ALU 旗標的意義（`zr`：結果 = 0；`ng`：結果 < 0；`¬ng∧¬zr`：結果 > 0）和 JGT～JMP 的 j1j2j3 編碼表。**手繪圖和 HDL 的每一條控制線都一一對得上**，代表 CPU 是先把邏輯想清楚、畫出來之後才寫成程式碼的。

---

## 4. 第三階段：組譯器與 IC EDA（06）

### 4.1 Hack 組譯器（[`06/readme.md`](06/readme.md)）

readme 寫得很完整（210 行），說明了用 C# 實作的組譯器：

| 模組 | 職責 |
|---|---|
| `Main` | 讀檔，控制兩輪流程，寫出 `.hack` |
| `Parser` | 清掉註解和空白，判斷指令類型，拆出 dest／comp／jump／symbol |
| `Code` | 把助憶符查表轉成二進位欄位 |
| `SymbolTable` | 存放符號和位址的對應 |

**兩輪掃描**：
1. **第一輪**：遇到 `(LABEL)` 就記錄「LABEL → 下一條指令的 ROM 位址」。標籤本身不佔位址。
2. **第二輪**：`@數字` 直接轉成 15 位元。`@符號` 先查表，查不到就當成新變數，從 RAM[16] 開始依序配置。C 指令組成 `111 a cccccc ddd jjj`。

readme 裡的「學習問答」把組譯器講成「查字典 + 拼字串」，還用 `D=A` 一步一步追蹤到 `1110110000010000`，也用一句話說明為什麼要掃兩輪：「`@LOOP` 可能出現在 `(LOOP)` 之前，所以要先找答案，再抄答案。」

> ⚠️ **readme 提到的 `HackAssembler.cs` 不在倉庫裡**。`06/` 底下只有官方的 `add/ max/ pong/ rect/*.asm`（來自老師的 commit `c8e97f0`），也沒有任何組譯產生的 `.hack`。`final.md` 第 10 週的連結指向 `06/`，老師點進去只會看到文件，看不到程式。**建議繳交前把 `HackAssembler.cs` 補上。**

### 4.2 EDA 軟體報告（[`06/edareport`](06/edareport)，第 8 週）

**一、EDA 是什麼**：Electronic Design Automation（電子設計自動化），是用軟體完成晶片設計、驗證和製造準備的工具總稱。現代晶片有幾百萬到幾百億顆電晶體，不可能手工畫，必須靠 EDA 把「功能描述」一步步轉成「可以製造的實體佈局」。

**二、IC 設計流程與對應工具**（報告中的表格）：

| 階段 | 做什麼 | 工具類型 |
|---|---|---|
| 設計輸入 | 用 HDL（Verilog、VHDL、Veryl）描述 RTL | 編輯器、語法檢查 |
| 功能模擬 | 用 testbench 驗證邏輯 | 模擬器 |
| 邏輯合成 | RTL → 閘級網表 | 合成器 |
| 技術映射 | 對應到 FPGA 的 LUT 或 ASIC 標準元件 | Technology mapping |
| 佈局 | 決定每個元件放在哪裡 | Placer |
| CTS／繞線 | 分配時脈、連接線路 | Router |
| 時序分析 STA | 檢查有沒有達到時脈頻率要求 | STA 工具 |
| 功耗／IR Drop | 估計功耗和電壓降 | Power 分析 |
| 簽核輸出 | FPGA 的 bitstream，或 ASIC 的 DEF／GDSII | Signoff |

報告也提到：商用工具由 Synopsys、Cadence、Siemens EDA 三大廠主導；開源工具有 Yosys（合成）、OpenROAD（ASIC 佈局繞線）。

**三、實際操作：veryl2chip**
- 工具特色：針對 Veryl HDL 的 EDA，用 Rust 撰寫、編譯成 WebAssembly，打開瀏覽器就能用。涵蓋模擬、合成、FPGA 流程（目標晶片 iCE40UP5K，一路做到 bitstream）和 ASIC 流程。
- 我做的設計：**Moore 式「101」序列偵測器 `Seq101`**。
  - 用 `enum St` 定義三個狀態：`S0`（還沒比對到）、`S1`（已看到 `1`）、`S2`（已看到 `10`）。
  - `always_ff` 處理狀態轉移；`o_hit = (st == S2) && i_sig`。
- 測試：`#[test(seq101_test)]` testbench 依序輸入 `1,0,1` 並 `$assert(hit)`；中斷之後 `$assert(!hit)`；再輸入 `1,1,0,1` 驗證「重新開始之後也能命中」。
- 結果：IDE 顯示「**模擬完成 10 ms**」。

```veryl
SeqPkg::St::S1: {
    if (i_sig) { st = SeqPkg::St::S1; } else { st = SeqPkg::St::S2; }
}
SeqPkg::St::S2: {
    if (i_sig) { st = SeqPkg::St::S1; } else { st = SeqPkg::St::S0; }
}
...
assign o_hit = (st == SeqPkg::St::S2) && i_sig;
```

**四、心得與觀察**（報告原文重點）：
1. 同一份 HDL 走同一條流程就能變成 FPGA 或 ASIC，EDA 的核心是「抽象層次一步步降低」。
2. 合成之後可以用同一個 testbench 做閘級模擬，確認合成沒有改變功能，這就是驗證的意義。
3. 時序分析（STA）決定晶片能跑多快，是設計能不能收斂的關鍵。

**五、結論**：EDA 是 IC 設計的基礎設施；veryl2chip 把整個流程搬到瀏覽器上，很適合用來學習每個階段在做什麼。

**和 nand2tetris 的連結**：`01`～`05` 用 HDL 描述、用 `.tst` 驗證，對應的正是 EDA 流程的「設計輸入 + 功能模擬」。veryl2chip 則讓我看到後面還有合成、佈局、繞線、時序分析這些步驟。`Seq101` 也是第 3 章 DFF 時序電路觀念的延伸應用。

---

## 5. 第四階段：VM 轉譯器（07～08）

### 5.1 程式架構（[`08/vmtranslator.py`](08/vmtranslator.py)，193 行，Python）

| 元件 | 職責 |
|---|---|
| `parse(path)` | 用 `split("//")[0].strip()` 去掉註解和空白行，把每行切成 token 清單 |
| `CodeWriter` | 把每個 VM 指令翻成 Hack 組合語言，內部用 `emit()` 累積輸出 |
| `translate_file()` | 依指令種類分派給 `write_push_pop`／`write_label`／`write_call`… |
| `main()` | 可以輸入單一 `.vm` 或整個資料夾；資料夾裡有 `Sys.vm` 才加 bootstrap；支援 `--no-init` |

### 5.2 實作重點

**堆疊算術**：二元運算先 pop 到 D，再直接和新的堆疊頂端運算：

```python
if cmd in ("add", "sub", "and", "or"):
    op = {"add": "D+M", "sub": "M-D", "and": "D&M", "or": "D|M"}[cmd]
    self.emit("@SP", "AM=M-1", "D=M", "A=A-1", f"M={op}")
elif cmd in ("eq", "gt", "lt"):
    jump = {"eq": "JEQ", "gt": "JGT", "lt": "JLT"}[cmd]
    n = self.label_id; self.label_id += 1          # 產生不重複的 TRUE_n / END_n
    self.emit("@SP", "AM=M-1", "D=M", "A=A-1", "D=M-D",
              f"@TRUE_{n}", f"D;{jump}", ...)      # 成立就寫 -1（true），不成立寫 0
```

**記憶體區段對應**：

| VM 區段 | Hack 實作 |
|---|---|
| `local／argument／this／that` | 基底指標 `LCL／ARG／THIS／THAT` 加上 i（pop 時先把位址暫存在 `R13`） |
| `temp i` | `RAM[5+i]` |
| `pointer i` | `RAM[3+i]`（0 → THIS，1 → THAT） |
| `static i` | 組合語言符號 `檔名.i`，交給組譯器從 RAM[16] 開始配置 |
| `constant i` | `@i`、`D=A` |

**流程控制**：`label`／`goto`／`if-goto` 的標籤會加上前綴，變成 `函式名$標籤`，避免不同函式的標籤撞名。`if-goto` 會 pop 堆疊頂端，用 `D;JNE` 判斷要不要跳。

**函式呼叫與 Call Frame**：

```python
def write_call(self, name, n):
    ret = f"{name}$ret.{self.ret_id}"; self.ret_id += 1
    self.emit(f"@{ret}", "D=A", "@SP", "A=M", "M=D", "@SP", "M=M+1")      # push 返回位址
    for reg in ("LCL", "ARG", "THIS", "THAT"):                            # 保存呼叫者的 frame
        self.emit(f"@{reg}", "D=M", "@SP", "A=M", "M=D", "@SP", "M=M+1")
    self.emit("@SP", "D=M", f"@{int(n) + 5}", "D=D-A", "@ARG", "M=D",     # ARG = SP - n - 5
              "@SP", "D=M", "@LCL", "M=D",                                # LCL = SP
              f"@{name}", "0;JMP", f"({ret})")
```

`write_return` 的步驟是：`FRAME = LCL`（存在 R13）→ **先**取出 `RET = *(FRAME-5)`（存在 R14）→ `*ARG = pop()` → `SP = ARG+1` → 依序還原 `THAT／THIS／ARG／LCL` → 跳回 R14。「先保存返回位址」這一步很關鍵：函式沒有參數時，`*ARG = pop()` 會把返回位址那一格蓋掉。

### 5.3 測試結果

| 項目 | 狀態 |
|---|---|
| 倉庫裡 commit 的產出 | `07/.../SimpleAdd.asm`＋`.out`（RAM[0]=257、RAM[256]=15，和 `.cmp` 一致）；`08/.../BasicLoop.asm`＋`.out`（RAM[0]=257、RAM[256]=6，和 `.cmp` 一致） |
| `08/readme.md` 的進度勾選 | 只勾了 BasicLoop，第 7 章的 5 項都沒勾 |
| **這次整理報告時的補充驗證** | 我在暫存目錄用 `vmtranslator.py` 重新翻譯了全部 11 個測試，再用一個自己寫的小型 Hack 組譯器加 CPU 模擬器（非官方工具），依照各測試 `.tst` 的初始 RAM 和週期數執行，最後和官方 `.cmp` 比對：**SimpleAdd、StackTest、BasicTest、PointerTest、StaticTest、BasicLoop、FibonacciSeries、SimpleFunction、NestedCall、FibonacciElement、StaticsTest 全部一致**。為了確認比對器真的會抓錯，我故意把 `JGT` 改成 `JLT`，比對器有正確回報 FAIL。 |

> 建議用官方的 CPUEmulator 再跑一次確認，然後把 `08/readme.md` 的勾選更新成實際進度（見附錄 B）。

---

## 6. 第五階段：Jack 語言與編譯器（09～11、jack/）

### 6.1 三個資料夾的演進

| 資料夾 | 內容 | 是不是我做的 |
|---|---|---|
| `09/` | Average、ComplexArrays、ConvertToBin、Fraction、HelloWorld、List、Pong、Square 等 Jack 範例程式 | 全部是官方範例（老師 commit `c8e97f0`），**我沒有自己寫的 Jack 應用程式** |
| `10/` | ArrayTest、ExpressionLessSquare、Square 的 `.jack`，加上 `*T.xml`（token 串）和 `*.xml`（剖析樹） | 全部是官方的**比對答案**。我的編譯器沒有輸出 XML 的模式，所以這一章是直接把「詞法 + 語法分析」整合進第 11 章的編譯器 |
| `11/` | 6 個測試專案，以及**我的編譯器產生的 `.vm`**（commit `cc37c3f`） | ✅ `.vm` 是我產生的 |

### 6.2 `jack/` 五個模組的資料流

```mermaid
flowchart LR
    SRC[".jack 原始碼"] --> TK["JackTokenizer<br/>regex 切 token"]
    TK -->|"advance / peek"| CE["CompilationEngine<br/>遞迴下降"]
    CE <-->|"define / kindOf / indexOf"| ST["SymbolTable<br/>class 與 subroutine 兩層範圍"]
    CE -->|"writePush / writeCall…"| VW["VMWriter"]
    VW --> OUT[".vm"]
    MAIN["jackcompiler.py<br/>檔案或資料夾"] --> TK
```

| 模組 | 行數 | 實作細節 |
|---|---|---|
| [`jacktokenizer.py`](jack/jacktokenizer.py) | 88 | 一個 `re.VERBOSE` 正規表示式，依序比對 comment／string／int／word／symbol／ws。註解寫明：「comment 要排在 symbol 前面，否則 `/` 會被當成除號」。另外提供 `peek()` 讓剖析器往前看一個 token |
| [`symboltable.py`](jack/symboltable.py) | 42 | `class_table`（static、field）和 `sub_table`（arg、var）分開；查詢時先查子程式範圍；`startSubroutine()` 清空子程式範圍 |
| [`vmwriter.py`](jack/vmwriter.py) | 43 | `SEGMENT = {static→static, field→this, arg→argument, var→local}` |
| [`compilationengine.py`](jack/compilationengine.py) | 307 | 每個 `compileXxx` 對應一條文法規則，一邊剖析一邊輸出 VM |
| [`jackcompiler.py`](jack/jackcompiler.py) | 36 | 輸入資料夾時，把每個 `.jack` 編成同名 `.vm` |

### 6.3 程式碼生成重點（對照 `11/readme.md`）

**constructor／method 開頭**：

```python
self.vm.writeFunction(f'{self.class_name}.{name}', n_locals)
if sub_kind == 'constructor':
    self.vm.writePush('constant', self.st.varCount('field'))  # 依 field 數量配置記憶體
    self.vm.writeCall('Memory.alloc', 1)
    self.vm.writePop('pointer', 0)                            # this = 新物件
elif sub_kind == 'method':
    self.vm.writePush('argument', 0)                          # argument 0 就是 this
    self.vm.writePop('pointer', 0)
```

**陣列賦值 `a[i] = x`**：

```python
if is_array:
    self.vm.writePop('temp', 0)      # 先把右邊的值存起來
    self.vm.writePop('pointer', 1)   # THAT = a + i
    self.vm.writePush('temp', 0)
    self.vm.writePop('that', 0)      # *(a+i) = 值
```

先把右邊的值暫存到 `temp 0`，是因為右邊的運算式本身也可能用到陣列，會改掉 `pointer 1`。

其他重點：
- `*`／`/` 編譯成 `call Math.multiply 2`／`call Math.divide 2`。
- `true` 是 `push constant 0` 加 `not`。
- 字串常數用 `String.new` 加上逐字元 `appendChar`。
- `do` 呼叫之後 `pop temp 0`，把回傳值丟掉。
- void 函式回傳前 `push constant 0`。
- `if`／`while` 的標籤是 `IF_FALSE{n}`、`IF_END{n}`、`WHILE_EXP{n}`、`WHILE_END{n}`，每個子程式重新編號。
- 呼叫分三種情況：`obj.method()` 會先 push 物件、參數數量 +1；`Class.function()` 直接呼叫；`method()` 視為 `this.method()`。

以 `11/Seven/Main.vm` 為例，`1 + (2 * 3)` 編譯後是 `push 1, push 2, push 3, call Math.multiply 2, add`，接著 `call Output.printInt 1`。

### 6.4 測試結果

`11/readme.md` 記錄用 VM Emulator 2.5 測試 Seven、ConvertToBin、Square、Average、ComplexArrays、Pong **6 個專案都通過**。整理報告時，我在暫存目錄重新編譯這 6 個專案，產生的 `.vm` 和倉庫裡 commit 的版本**完全一樣**（`git diff` 沒有差異），代表倉庫裡的結果可以重現。

---

## 7. 第六階段：作業系統與課程總結（12～13、14hw）

### 7.1 Jack OS 八大模組（依 [`12/README.md`](12/README.md) 整理）

| 類別 | 職責 | 核心演算法／怎麼和硬體互動 |
|---|---|---|
| `Sys` | 啟動、停止、等待 | `init` 依序呼叫 Memory／Math／Screen／Output／Keyboard 的 `init`，再呼叫 `Main.main()`，結束後 `halt` |
| `Math` | 乘、除、平方根等 | 乘法：位移相加；除法：遞迴 `q = divide(x, 2y)`；sqrt：逐位元二分搜尋，要注意平方溢位。都是 O(n)，n = 16 |
| `Memory` | peek／poke、alloc／deAlloc | 把一個 Array 指向位址 0 就能存取任意 RAM；heap 在 2048–16383，用 free list 加 first-fit 配置，deAlloc 不做合併 |
| `Array` | 陣列 | 建構時向 `Memory.alloc` 要空間，`dispose` 時歸還 |
| `String` | 可變長度字串 | 記錄字元、長度、最大長度，支援整數和字串互轉 |
| `Screen` | 繪圖 | 像素位址 `16384 + y*32 + x/16`，位元 `x mod 16`。畫線用累積誤差法（不需要乘除），畫圓用一條條水平線填滿，半徑上限 181（避免溢位） |
| `Output` | 文字 | 每個字元是 8×11 點陣；畫面 23 列 × 64 字 |
| `Keyboard` | 輸入 | 讀位址 24576；`readChar` 要等按鍵放開；`readLine` 處理換行（128）和退格（129） |

**實際完成度**：倉庫裡的 8 個 `.jack` 只有 `Output.jack` 帶有官方提供的字元點陣表（`initMap` 裡的 `Output.create(...)`）；`Math.multiply` 等其他函式主體**都是空的範本**。`12/README.md` 裡也自己寫了：「多數 OS 函式目前仍是待完成的空函式範本……並不表示 OS 已完整實作」。所以這一章的成果是**設計文件與演算法分析**，不是能通過測試的程式。

README 的心得寫到：「乘法和除法居然要自己寫」「記憶體是自己管的（跟 C 的 malloc/free 很像）」「畫圖其實就是改記憶體」，也承認目前的理解主要來自閱讀，希望之後能把 `Math`、`Memory`、`Screen` 實際寫完並通過測試。

### 7.2 第 13 章（`13/`）

只有官方的 `more fun to go.txt`（"See Chapter 13. It's your call!"），**沒有自己的延伸作品**。

### 7.3 第 14 週總結：從 Compiler 到 Gate（[`14hw/readme.md`](14hw/readme.md)）

這份是我自己寫的課程總結，分三個部分：
1. **五層流程**：OS + Compiler → VM → Machine（CPU 不斷「抓指令 → 解碼 → 執行」，記憶體映射 I/O）→ Register + Memory + ALU（時脈和 DFF 帶來記憶）→ Gates（只靠 NAND 拼出一切）。
2. **用 `c = a + b;` 走一遍**：Compiler 翻成 `push a`、`push b`、`add`、`pop c` → 轉譯、組譯成 0/1 → CPU 從 RAM 取出 a、b → 加法器算出結果，下一個 Clock 寫回 → 最底層全是邏輯閘裡電位的變化。
3. **心得**：最難的是 Gate 層，要把理所當然的功能拆成 0/1 和電路接法；最有感的是軟硬體測試，親眼看到自己做的模組真的能跑。

---

## 8. 每週作業檢核總表與 git 時間軸

### 8.1 自評檢核表（合併 `redmemid/readme.md` 和 `final.md`）

| 週 | 習題內容 | 準時 | 連結 | 實際檔案狀態 |
|---|---|---|---|---|
| 3 | 第 1、2 章 | 是 | `01`、`02` | 01 都完成；02 的 `Add16` 已修正，`Inc16` 仍是空的 |
| 4 | 第 3 章（PC 除外） | 是 | `03` | Bit～RAM512、RAM16K 完成；`RAM4K` 是空的 |
| 5 | 第 4 章 | 是 | `04` | ⚠️ `mult.asm`、`Fill.asm` 都是空白範本 |
| 6 | HackCPU 電路圖 | 是 | `redmemid/1.jpeg`、`2.jpeg` | ✅ |
| 7 | 第 5 章 | 是 | `05` | ✅ Memory／CPU／Computer |
| 8 | EDA 軟體報告 | 是 | `06/edareport` | ✅ |
| 9 | （表上沒有填） | — | — | git 有 11/05 的 commit（期中表和圖片） |
| 10 | 組譯器 | 是 | `06` | readme 完整；⚠️ `HackAssembler.cs` 沒有 commit |
| 11 | VM 轉譯器 | 是 | `08` | ✅ `vmtranslator.py`（全部測試都和 `.cmp` 一致，見 §5.3） |
| 12 | Jack 編譯器 | 是 | `11`、`jack` | ✅ `jack/` 加上 6 個專案的 `.vm` |
| 13 | nand2tetris README | 是 | `12/README.md` | ✅ 文件（OS 程式碼還沒實作） |
| 14 | 課程總結：從 Compiler 到 Gate | 是 | `14hw/readme.md` | ✅（已補入 `final.md`） |

### 8.2 git 時間軸（我自己的 21 次 commit）

| 日期 | 內容 |
|---|---|
| 09/17 | README 填入姓名學號；實作 And 閘 |
| 09/24 | 完成 Project 1 與 Project 2（ALU）的 HDL |
| 10/01 | 第 3 章 Bit／Register／RAM8／RAM64／RAM512／RAM16K |
| 10/15 | 完成 Project 5（CPU、Memory、Computer） |
| 10/29 | EDA 報告 `06/edareport` |
| 11/05 | 期中檢核表、HackCPU 手繪圖 |
| 11/12 | 組譯器 `06/readme.md`；修正期中表 |
| 11/19 | `vmtranslator.py`、SimpleAdd／BasicLoop 產出、`08/readme.md` |
| 11/26 | `jack/` 編譯器五個模組、`11/` 全部 `.vm`、`11/readme.md` |
| 12/03 | `12/README.md`（OS 設計與心得） |
| 12/10 | `14hw/readme.md`（課程總結） |
| 12/17 | `final.md`（期末檢核表） |

---

## 9. 期末總結與反思

**1. 把抽象層真的串起來了。** 這學期最大的收穫，是我親手確認了每一層怎麼承接下一層：`Nand` 組出 `Mux`；`Mux` 加上 `DFF` 就是會記憶的 `Bit`；`Bit` 一層層疊成 RAM；ALU 的 `zr`／`ng` 兩條線決定 CPU 要不要跳躍；VM 的 `eq` 又是靠 `D;JEQ` 這種跳躍指令做出來的；最後 Jack 的 `x * y` 會變成 `call Math.multiply`，要靠 OS 用位移加法完成。上面一層看起來理所當然的功能，底下都有人一步一步做出來。

**2. 硬體設計和系統軟體是同一套思維。** 寫 HDL 時用的「DMux 分配、Mux 選擇、位址拆高低位」，和寫軟體時用的「符號表分層查詢、標籤加前綴避免撞名、call frame 保存與還原」，本質上都是在管理「名字 → 位置」的對應。期中手繪的 CPU 控制訊號表能一行一行對應到 `CPU.hdl`，也讓我體會到先畫圖、把邏輯想清楚再寫程式的價值。

**3. 工具鏈就是一連串的翻譯。** `.jack → .vm → .asm → .hack → 電路`，每一段都是「剖析 → 查表 → 輸出」。組譯器是查字典加拼字串；VM 轉譯器把堆疊機展開成 Hack 指令；編譯器用遞迴下降把文法變成程式碼。EDA 報告則讓我看到，在 HDL 下面還有合成、佈局、繞線、時序分析這些步驟，nand2tetris 的 HardwareSimulator 只是這條路的第一段。

**4. 驗證讓抽象變具體。** 和 `14hw` 的心得一樣，最有感的是測試：`.tst`／`.cmp`、CPUEmulator、VM Emulator，以及 Veryl 的 `$assert`。整理這份報告時，我把所有 VM 測試重新跑過一遍並全部對上答案，也發現 readme 上的勾選進度落後實際成果，這提醒我「做完」和「有紀錄」是兩件事。

**5. 誠實面對還沒完成的部分。** `Inc16`、`PC`、`RAM4K`、`mult.asm`、`Fill.asm` 還是空的，組譯器原始碼沒有 commit，Jack OS 也只完成設計文件。這些是我接下來要補的：先補上 Inc16／PC／RAM4K，讓 01～05 全部通過；再補上 `HackAssembler.cs`；最後照 `12/README.md` 已經整理好的演算法，把 `Math`、`Memory`、`Screen` 寫出來。這樣就能真正把自己的編譯器、VM 轉譯器、組譯器串成一條完整的工具鏈。

---

## 附錄 A：完成度盤點

| 類別 | 自己寫的檔案 | 只有官方範本／測試 |
|---|---|---|
| 01 | 15 顆晶片全部完成 | — |
| 02 | HalfAdder、FullAdder、Add16、ALU | Inc16 |
| 03 | Bit、Register、RAM8、RAM64、RAM512、RAM16K | PC、RAM4K |
| 04 | — | mult.asm、Fill.asm |
| 05 | Memory、CPU、Computer | `.hack`、`.tst`、`.cmp` |
| 06 | readme.md、edareport | `*.asm`；`HackAssembler.cs` 沒有 commit |
| 07–08 | vmtranslator.py、readme.md、SimpleAdd／BasicLoop 的 `.asm`／`.out` | 其他測試的 `.vm`、`.tst`、`.cmp` |
| 09–10 | — | 全部 |
| 11 + jack/ | 5 個 Python 模組、6 個專案的 `.vm`、readme.md | `.jack` |
| 12 | README.md | 8 個 OS 類別都是範本 |
| 13 | — | more fun to go.txt |
| 14hw、redmemid | readme.md、手繪圖 2 張 | — |

---

## 附錄 B：繳交前可以順手修正的問題

| # | 位置 | 問題 | 建議／狀態 |
|---|---|---|---|
| 1 | `02/Add16.hdl` | 第 15 位 `FullAdder` 未寫完且混入多餘文字 | ✅ 已修正（建議再用 HardwareSimulator 重測 Add16 與 ALU） |
| 2 | `02/Inc16.hdl`、`03/a/PC.hdl`、`03/b/RAM4K.hdl` | 空白範本；RAM4K 是空的會讓 `03/b/RAM16K` 測試失敗 | 補上實作（Inc16 = `Add16(a=in, b[0]=true)`；RAM4K = 8 × RAM512） |
| 3 | `04/mult/mult.asm`、`04/fill/Fill.asm` | 空白範本，但期中表第 5 週標示已完成 | 補上程式，或在表上註明 |
| 4 | `06/` | readme 提到的 `HackAssembler.cs` 不在倉庫裡，也沒有 `.hack` 產出 | commit 原始碼和組譯結果 |
| 5 | `final.md` 表格 | 原本第 6～8 行結尾多了 `\|`、漏列第 14 週與 `jack/` 連結 | ✅ 已修正（補上第 14 週與 `jack/` 連結，清掉多餘 `\|`） |
| 6 | `redmemid/readme.md` 第 6～10 行 | 每列結尾多了 `\| ` | 刪掉每列結尾多的 `\|` |
| 7 | 兩份檢核表 | 欄位不一致（期中表是「補交」和「附上請假證明」兩欄，期末表合成一欄） | 統一格式 |
| 8 | `08/readme.md` 測試進度 | 只勾了 BasicLoop，但實際上全部測試都能和 `.cmp` 對上 | 用官方 CPUEmulator 確認後更新勾選 |
| 9 | `07/.../SimpleAdd.out`、`08/.../BasicLoop.out` | readme 自己說 `.out` 不需要進 Git | 加進 `.gitignore`，或保留當作測試證據（擇一並說明） |
| 10 | 多個資料夾的 `.DS_Store` | macOS 系統檔被 commit 進來 | `git rm --cached` 後加進 `.gitignore` |
| 11 | `README.md` 學號欄 | 寫 `47`，其他地方寫 `111410547` | 統一成完整學號 |
| 12 | `08/readme.md` 和 `11/readme.md` | 工具版本一個寫 2.7、一個寫 2.5 | 確認實際使用的版本 |
