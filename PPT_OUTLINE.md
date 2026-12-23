# 計算機結構期末簡報：從 NAND 閘到作業系統（逐頁內容與講稿）

> 共 17 頁，預估 10～12 分鐘。內容全部對應 `_co` 倉庫裡的檔案；詳細出處請看 [`FINAL_REPORT.md`](FINAL_REPORT.md)。
> 配色建議：底層硬體用藍色、系統軟體用綠色、作業系統用橘色，讓「由下而上」的層次一眼就看得出來。

---

## 第 1 頁｜封面：從 NAND 閘到作業系統

**重點**
- 計算機結構期末總結（115 學年上學期）
- 指導老師：陳鍾誠｜金門大學資訊工程系
- 報告人：張鎧任（資工二，111410547）
- 倉庫：github.com/zren7526-eng/_co

**視覺建議**：左邊放一顆 NAND 閘符號，用箭頭往右延伸到一個 Pong 遊戲畫面，暗示「從一顆閘到一個遊戲」。

**講稿**
> 大家好，我是張鎧任。今天要報告這學期計算機結構的學習成果。這門課用的是 nand2tetris，目標是從最基本的 NAND 閘開始，一層一層自己蓋出一台電腦，再往上做組譯器、虛擬機、編譯器，最後到作業系統。接下來我會照「由下而上」的順序，說明我在每一層實際做了什麼、學到什麼，也會老實講哪些部分還沒完成。

---

## 第 2 頁｜學習地圖：十層抽象

**重點**
- 硬體：邏輯閘 → ALU → 記憶體 → CPU／Computer
- 工具鏈：組譯器 → VM 轉譯器 → Jack 編譯器
- 系統：Jack OS → 應用程式
- 原則：每層只用下一層，並把更好用的介面交給上一層

**視覺建議**：直立的金字塔或堆疊圖（最下面 `01` NAND，最上面 `09` Pong），每一層標資料夾編號，自己做的層用實心色塊，只有範本的層用虛線框。

**講稿**
> 這張是整學期的學習地圖。最下面是邏輯閘，往上是 ALU 和記憶體，組成 CPU 和整台電腦。接著是軟體工具鏈：組譯器把組合語言變成機器碼，VM 轉譯器把堆疊機指令變成組合語言，Jack 編譯器把高階語言變成 VM 指令。最上面是作業系統和應用程式。每一層只用下面那層提供的東西，再把更好用的介面交給上面，這就是這門課最核心的觀念。

---

## 第 3 頁｜邏輯閘：一切從 NAND 開始（01）

**重點**
- `Not = Nand(in, in)`，`And = Nand + Not`
- `Or` 用德摩根定律：`Nand(¬a, ¬b)`
- `Mux = (a∧¬sel) ∨ (b∧sel)`，DMux 反過來分流
- Mux8Way16 用「分組賽 → 總決賽」重複利用 Mux4Way16
- 15 顆晶片全部完成，HDL 裡都有中文註解

**視覺建議**：左半邊放 NAND → Not／And／Or 的推導樹；右半邊放 Mux8Way16 的兩層淘汰賽圖。

**講稿**
> 第一章只給一顆 NAND。我先用 NAND 接在一起做出 NOT，再做 AND；OR 則用德摩根定律，先把兩個輸入反相再 NAND。多工器 Mux 的想法是：sel 是 0 就讓 a 通過，sel 是 1 就讓 b 通過。比較有趣的是 Mux8Way16，我把它想成比賽：先用低位的 sel 在上下兩半各選一個冠軍，再用最高位決定總冠軍。這種重複利用小晶片的想法，後面做記憶體時一直用到。

---

## 第 4 頁｜ALU：六個控制位元的運算核心（02）

**重點**
- 加法器：HalfAdder → FullAdder → 16 位元漣波進位 Add16
- ALU 控制位元：zx、nx、zy、ny、f、no
- 每一步都是「兩種結果都算，再用 Mux 選」
- `out[15]` 直接當 `ng`；兩顆 Or8Way 判斷 `zr`
- ⚠️ Inc16 還沒做

**視覺建議**：ALU 方塊圖，6 條控制線從上方進來。旁邊放程式碼：

```hdl
Mux16(a=x, b=false, sel=zx, out=x1);
Mux16(a=x1, b=notx1, sel=nx, out=x2);
Add16(a=x2, b=y2, out=addOut);
And16(a=x2, b=y2, out=andOut);
Mux16(a=andOut, b=addOut, sel=f, out=fOut);
Mux16(a=fOut, b=notFOut, sel=no, out=out, out[15]=ng);
```

**講稿**
> 第二章先用 XOR 和 AND 做半加器，兩個半加器組成全加器，再串 16 個變成 Add16。ALU 有六個控制位元，我的寫法是每一步都把兩種結果算出來，再用 Mux 選。負數旗標 ng 不用另外算，二補數的最高位就是答案；zr 則是把 16 位元拆成兩半，各用一顆 Or8Way，只要有任何一位是 1 就不是零。這裡也要誠實說明，Inc16 目前還沒寫，之後會補齊。

---

## 第 5 頁｜記憶體：從一個 Bit 到 16K（03）

**重點**
- `Bit = Mux + DFF`，回授讓電路「記得」
- Register = 16 × Bit；RAM8 = DMux8Way + 8 Register + Mux8Way16
- RAM64 → RAM512 → RAM16K：位址高位選區塊，低位往下傳
- ⚠️ PC、RAM4K 還是空白範本

**視覺建議**：俄羅斯娃娃式的巢狀方塊（Bit ⊂ Register ⊂ RAM8 ⊂ RAM64 …），旁邊標上位址的切法 `address[3..5] | address[0..2]`。

**講稿**
> 第三章開始有時間的概念。Bit 只要兩行：一顆 Mux 決定要保留舊值還是吃新值，一顆 DFF 把結果延遲一個時脈再拉回來，電路就有記憶了。接著 16 個 Bit 變成 Register，8 個 Register 加上 DMux 和 Mux 就是 RAM8。之後每一層都是同一個模式：位址高位選哪一塊，低位交給下一層。PC 和 RAM4K 我還沒完成，這是我要補的部分。

---

## 第 6 頁｜機器語言與記憶體映射 I/O（04 + 05 Memory）

**重點**
- Hack 指令只有兩種：A 指令 `@value`、C 指令 `dest=comp;jump`
- `mult.asm`、`Fill.asm`：目前只有範本，還沒實作
- Memory.hdl 用 `address[13..14]` 分成 RAM／Screen／Keyboard
- 鍵盤唯讀；螢幕從 16384 開始，鍵盤在 24576

**視覺建議**：一條 0～24576 的位址長條，切成三段上色（RAM 16K／Screen 8K／KBD 1 個字），旁邊放 DMux4Way 的接線。

**講稿**
> 第四章是 Hack 機器語言，只有 A 指令和 C 指令兩種。老實說，乘法和填滿螢幕這兩個程式我還只有範本，沒有寫完。不過記憶體映射的觀念我在第五章的 Memory 晶片有實際做到：用位址最高兩位，把空間分成 RAM、螢幕和鍵盤三塊。寫入時用 DMux4Way 分配 load，讀取時用 Mux4Way16 選擇。鍵盤是唯讀的，所以它的 load 不接到任何地方。CPU 不需要特殊的 I/O 指令，讀寫位址就能控制螢幕和鍵盤。

---

## 第 7 頁｜CPU 與 Computer：手繪圖對上 HDL（05 + redmemid）

**重點**
- A.load = isA ∨ (isC ∧ d1)；D.load = isC ∧ d2；writeM = isC ∧ d3
- PC.load = isC ∧ [(j1∧ng) ∨ (j2∧zr) ∨ (j3∧¬ng∧¬zr)]
- 7 種跳躍只靠 zr／ng 加三個 AND 組合出來
- Computer = ROM32K + CPU + Memory，三行完成

**視覺建議**：左邊放 `redmemid/1.jpeg` 手繪資料路徑圖，右邊放 HDL 片段，用彩色連線標出對應關係：

```hdl
Or(a=isA, b=instruction[5], out=loadA);
And(a=instruction[15], b=instruction[3], out=writeM);
And(a=instruction[2], b=ng,  out=jLT);
And(a=instruction[1], b=zr,  out=jEQ);
And(a=instruction[0], b=pos, out=jGT);
And(a=instruction[15], b=jump, out=loadPC);
```

**講稿**
> 這是我期中畫的 HackCPU 電路圖。我先在紙上把每條控制訊號的邏輯式推出來，再寫成 HDL。左邊手繪的 A.load、D.load、writeM、PC.load，在右邊程式碼裡都能一行一行對上。我覺得最漂亮的是跳躍邏輯：七種跳躍條件不用一個一個判斷，只要拿 ALU 給的 zr 和 ng，跟 j1、j2、j3 各做一次 AND 再 OR 起來就好。最後 ROM、CPU、Memory 三顆晶片接起來，就是一台完整的電腦。

---

## 第 8 頁｜Hack 組譯器：查字典加拼字串（06）

**重點**
- 四個模組：Main、Parser、Code、SymbolTable（C# 實作）
- 第一輪：記錄 `(LABEL)` 的 ROM 位址
- 第二輪：A 指令轉 15 位元；新變數從 RAM[16] 開始配置
- C 指令 = `111` + a + comp + dest + jump
- ⚠️ `HackAssembler.cs` 還沒 commit 到倉庫

**視覺建議**：用 `D=A` 做逐步拆解動畫：清理 → 拆成 dest／comp／jump → 查表 → 拼成 `1110110000010000`。

**講稿**
> 從這一頁開始進入軟體。組譯器的工作，用我 readme 裡的話說，就是「查字典加拼字串」。為什麼要掃兩次？因為 @LOOP 可能在 (LOOP) 之前就出現，所以第一輪先把所有標籤的位址找出來，第二輪再替換。以 D=A 為例，拆成 dest 是 D、comp 是 A，各自查表後拼起來，就得到這串 16 位元的機器碼。另外要說明，我的 C# 原始碼還沒推上 GitHub，繳交前會補上。

---

## 第 9 頁｜EDA 報告：IC 設計的自動化流程（06/edareport）

**重點**
- EDA：用軟體把「功能描述」轉成「可以製造的佈局」
- 流程：RTL → 模擬 → 合成 → 技術映射 → 佈局 → 繞線 → STA → 簽核
- 三大廠：Synopsys、Cadence、Siemens；開源：Yosys、OpenROAD
- 實際使用 veryl2chip（Rust + WebAssembly，用瀏覽器就能跑）

**視覺建議**：橫向的 9 步流程箭頭，最後分成兩支：FPGA（bitstream）和 ASIC（GDSII）。用括號標出 nand2tetris 涵蓋的是「設計輸入 + 功能模擬」這兩步。

**講稿**
> 第八週我做了一份 EDA 報告。EDA 是電子設計自動化，因為現代晶片有幾十億顆電晶體，不可能手畫。流程從用 HDL 寫 RTL 開始，經過模擬、合成成閘級網表、對應到 FPGA 或 ASIC 元件、佈局繞線、時序分析，最後輸出 bitstream 或 GDSII。我發現我們在 nand2tetris 寫 HDL、跑 .tst，其實就是這條流程最前面的兩步。我實際用的工具是 veryl2chip，它編譯成 WebAssembly，開瀏覽器就能用。

---

## 第 10 頁｜EDA 實作：Seq101 序列偵測器

**重點**
- Moore 式 FSM：S0（沒有比對到）→ S1（看到 1）→ S2（看到 10）
- `o_hit = (st == S2) && i_sig`
- testbench：`1,0,1` 會命中；中斷後不命中；`1,1,0,1` 重新開始後也命中
- 結果：模擬完成（10 ms）
- 心得：同一個 testbench 可以拿來驗證合成前後功能一致

**視覺建議**：三個圓圈的狀態轉移圖（邊上標 0／1），右邊放 testbench 的 `$assert` 三行。

**講稿**
> 我在 veryl2chip 上做的設計是一個偵測「101」的狀態機。它有三個狀態：S0 代表還沒比對到，S1 代表看到 1，S2 代表看到 10。在 S2 時如果輸入是 1，輸出 hit 就會亮。我的 testbench 測了三種情況：正常的 101、中斷之後不能誤判，還有 1101 這種要重新開始比對的情況，模擬全部通過。我在報告裡寫的心得是：合成之後還能用同一個 testbench 做閘級模擬，這就是驗證的意義。

---

## 第 11 頁｜VM 轉譯器：堆疊機到組合語言（07–08）

**重點**
- `parse()` → `CodeWriter` → `main()`，193 行 Python
- 算術：`@SP, AM=M-1, D=M, A=A-1, M=D+M`
- eq／gt／lt 用 `TRUE_n`／`END_n` 不重複標籤
- 區段：LCL／ARG／THIS／THAT 加 i；temp = 5+i；pointer = 3+i；static = `檔名.i`
- 標籤加前綴 `函式名$標籤`，避免撞名

**視覺建議**：左邊是 VM 指令 `push constant 7 / push constant 8 / add`，右邊是翻譯出來的 Hack 程式碼；下面畫堆疊從 SP=256 到 257 的變化（RAM[256]=15）。

**講稿**
> 第七、八章我用 Python 寫了 VM 轉譯器。架構很單純：parse 把每行切開，CodeWriter 負責翻譯。像 add 這種二元運算，就是把堆疊頂端 pop 到 D，再跟下一格相加。比較運算需要跳躍，所以我用計數器產生不重複的標籤。記憶體區段的部分，local、argument 這些是基底指標加上偏移，temp 固定從 5 開始，static 則變成「檔名.i」這樣的符號，交給組譯器配置位址。

---

## 第 12 頁｜函式呼叫：Call Frame 與 Return（08）

**重點**
- call：push 返回位址、LCL、ARG、THIS、THAT
- `ARG = SP − n − 5`、`LCL = SP`，跳到函式
- return：**先**把返回位址存到 R14，再 `*ARG = pop()`
- 依序還原 THAT／THIS／ARG／LCL，跳回呼叫者
- 11 個官方測試都和 `.cmp` 一致（用自寫模擬器重新驗證）

**視覺建議**：堆疊示意圖，從下到上：參數 → 返回位址 → LCL → ARG → THIS → THAT → 區域變數，用箭頭標出 ARG 和 LCL 指向哪裡。旁邊放程式碼：

```python
self.emit(f"@{ret}", "D=A", "@SP", "A=M", "M=D", "@SP", "M=M+1")
for reg in ("LCL", "ARG", "THIS", "THAT"):
    self.emit(f"@{reg}", "D=M", "@SP", "A=M", "M=D", "@SP", "M=M+1")
self.emit("@SP", "D=M", f"@{int(n) + 5}", "D=D-A", "@ARG", "M=D",
          "@SP", "D=M", "@LCL", "M=D", f"@{name}", "0;JMP", f"({ret})")
```

**講稿**
> 第八章最難的是函式呼叫。call 的時候要把返回位址和呼叫者的四個指標都存到堆疊上，再把 ARG 指到參數開頭、LCL 指到目前的 SP。return 的時候有一個陷阱：一定要先把返回位址存起來，因為如果函式沒有參數，把回傳值寫到 ARG 時會蓋掉它。這次整理報告時，我把 11 個官方測試全部重新翻譯，用自己寫的小模擬器跑過，結果和 .cmp 全部一致，比我 readme 上勾選的進度還完整。

---

## 第 13 頁｜Jack 編譯器：五個模組的資料流（10–11、jack/）

**重點**
- Tokenizer：一個正規表示式切出 5 種 token（comment 要排在 symbol 前面）
- CompilationEngine：遞迴下降，每條文法規則對應一個 `compileXxx`
- SymbolTable：class 和 subroutine 兩層範圍，子程式優先
- VMWriter：field→this、var→local、arg→argument
- 09、10 是官方範例和 XML 答案；我直接一次產生 `.vm`

**視覺建議**：流程圖 `.jack → Tokenizer → CompilationEngine ⇄ SymbolTable → VMWriter → .vm`，每個方塊標行數（88／307／42／43）。

**講稿**
> 第十到十一章是 Jack 編譯器，我拆成五個 Python 模組。Tokenizer 用一個正規表示式切 token，有個小細節是註解必須排在符號前面，不然斜線會被當成除號。CompilationEngine 用遞迴下降，一邊剖析一邊直接輸出 VM 指令。SymbolTable 分成類別和子程式兩層，查詢時先找子程式。另外說明一下，第九、十章資料夾裡的是官方範例和 XML 標準答案，我沒有另外輸出 XML，而是直接做完整的編譯器。

---

## 第 14 頁｜程式碼生成的關鍵技巧

**重點**
- constructor：`push field 數量` → `Memory.alloc` → `pop pointer 0`
- method：`push argument 0` → `pop pointer 0`（設定 this）
- 陣列 `a[i]=x`：先把 x 存到 temp 0，再透過 pointer 1 和 that 0 寫入
- `*`／`/` → `Math.multiply`／`Math.divide`；`true` = `0` 加 `not`
- 6 個測試專案全部通過，重新編譯結果和 commit 的 `.vm` 完全一樣

**視覺建議**：放程式碼，旁邊配 Pong 遊戲截圖：

```python
if sub_kind == 'constructor':
    self.vm.writePush('constant', self.st.varCount('field'))
    self.vm.writeCall('Memory.alloc', 1)
    self.vm.writePop('pointer', 0)
elif sub_kind == 'method':
    self.vm.writePush('argument', 0)
    self.vm.writePop('pointer', 0)
```

**講稿**
> 這一頁是幾個我覺得最關鍵的實作。constructor 要先依照 field 的數量向 Memory.alloc 要空間，再把位址設成 this。method 的 this 是第 0 個參數，所以開頭要先把它放進 pointer 0。陣列賦值比較容易出錯：右邊的運算式可能也用到陣列，所以要先把值暫存到 temp 0，再設定 that 指標。用 VM Emulator 測試，Seven、Square、Average、ComplexArrays、ConvertToBin 到 Pong 六個專案全部能正確執行。

---

## 第 15 頁｜Jack OS：作業系統其實是一包函式庫（12）

**重點**
- Math：位移加法做乘法、遞迴做除法、二分搜尋做 sqrt
- Memory：heap 2048–16383，free list 加 first-fit
- Screen：像素位址 `16384 + y*32 + x/16`；畫線用累積誤差法
- Output 8×11 點陣；Keyboard 讀 24576；Sys.init 依序初始化
- 目前完成的是設計文件和演算法分析，OS 程式還沒實作

**視覺建議**：8 個模組的方格圖，用箭頭標出 Sys.init 的呼叫順序，Screen／Keyboard 再連到第 6 頁的位址長條。

**講稿**
> 第十二章讓我最大的感想是：作業系統沒有想像中神秘，在 Hack 上它就是一包用 Jack 寫的函式庫。因為 ALU 沒有乘法，所以乘法要用位移相加；記憶體配置用 free list，跟 C 的 malloc 很像；畫一個點就是算出位址，把那一位改成 1。這些我都整理在 README 裡。不過要誠實說明，八個 OS 類別目前還是空的範本，這是我下一步最想完成的部分。

---

## 第 16 頁｜課程總結：一行 `c = a + b;` 走到底（14hw）

**重點**
- Compiler：翻成 `push a`、`push b`、`add`、`pop c`
- VM → 組合語言 → 機器碼
- CPU 抓指令、解碼、從 RAM 取出 a 和 b
- ALU 的加法器算出結果，下一個 Clock 寫回 RAM
- 最底層：電位穿過一層層邏輯閘

**視覺建議**：垂直的五層瀑布圖，每層右邊寫出 `c = a + b` 在這一層長什麼樣子（Jack → VM → asm → 二進位 → 閘電路）。

**講稿**
> 第十四週的總結作業，我用一行 c 等於 a 加 b，從上走到下。編譯器把它翻成 push、push、add、pop 四條 VM 指令；VM 轉譯器和組譯器再把它變成 0 和 1；CPU 抓到這些指令後，從 RAM 把 a 和 b 搬出來，送進 ALU 裡的加法器；等下一個時脈，結果寫回 c 的位址。而加法器本身，就是我第二章用邏輯閘拼出來的那顆。這一行程式碼，剛好把整學期串在一起。

---

## 第 17 頁｜心得、反思與下一步

**重點**
- 收穫：親手確認每一層怎麼承接下一層
- 體會：硬體和軟體都在管理「名字 → 位置」的對應
- 最難：Gate 層的 0/1 思維；最有感：跑測試、看到成果真的動起來
- 待補：Inc16／PC／RAM4K、mult／Fill、HackAssembler.cs
- 目標：完成 Jack OS，串起完全自製的工具鏈

**視覺建議**：左右兩欄：「已完成」打勾清單、「下一步」路線圖。最後一行放「謝謝聆聽，歡迎提問」。

**講稿**
> 最後是我的心得。這學期最大的收穫，是我不只是知道電腦有很多層，而是親手確認每一層怎麼用下一層做出來。我也發現，不管是硬體的位址解碼，還是軟體的符號表和標籤，其實都在處理「名字對應到位置」這件事。對我來說最難的是邏輯閘層，最有感的是跑測試看到成果動起來。接下來我會先把幾個還沒做的晶片和組譯器補好，再完成作業系統，讓整條工具鏈都是自己做的。謝謝大家，歡迎提問。
