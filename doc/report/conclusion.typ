#import "@preview/ethz-iis-thesis:1.0.1": *

= Conclusion <chp:conclusion>

This thesis added four #acr("DFT") techniques to Croc, all reached through the existing #acr("JTAG") port, so the chip needs no additional pins:

- *Boundary scan:* all 40 signal pins can be driven and observed over #acr("JTAG"), so the board wiring can be checked without probes.
- *Block isolation:* #acr("JTAG") drives and reads all nine crossbar ports, so the crossbar can be tested on its own.
- *Memory #acr("BIST"):* a March MSS controller in every #acr("SRAM") macro detects all static simple faults and reports every failing address.
- *#acr("VAD") observability:* debug registers make every stage of the accelerator visible to software.

Together they cost 14.4 kGE (+9.7 %) of area, and all paths still meet the 10 ns clock. As a bonus, the #acr("VAD") changes raise its scan fault coverage from 67.1 % to 88.7 %.

== Future Work <sec:future-work>

- *Technology exploration:* adapt the design to other process nodes, and use features of vendor #acr("SRAM") macros, such as built-in row and column redundancy for memory repair. Not every macro offers a dedicated #acr("BIST") port like the IHP macros used here. For such macros, the wrapper needs a fallback that multiplexes the March signals into the memory inputs, at the cost of one multiplexer delay on every memory access.
- *Protocol standardization:* extend the design to more complex interconnect protocols, such as ARM AMBA AXI and CHI, for broader #acr("SoC") compatibility.
