-- Ticker renderer test (needs --debugger): at the first main-font glyph() call after frame AFTER (default 1200),
-- write TEXT to RAM and divert that call into the ticker renderer (0x800357AC, out = 0x801C1900), then dump RAM.
-- tools/ticker_view.py turns ram_ticker.bin into a PNG.
local ffi = require("ffi")
local GLYPH, TICKER, STR, OUT = 0x80013FC4, 0x800357AC, 0x801B6E68, 0x801C1900
local after = AFTER or 1200
local frame, done, dumpAt = 0, false, nil
local text = TEXT or "This afternoon at 3:07, strong\nshaking hit the Seken region."
L.on_frame(function(f)
  frame = f
  if dumpAt and f >= dumpAt then L.dump_ram("ram_ticker.bin"); L.shot("ticker"); dumpAt = nil; L.finish(0) end
end)
L.on_exec(GLYPH, function()
  if done or frame < after then return end
  done = true
  local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
  for i = 1, #text do mem[STR - 0x80000000 + i - 1] = text:byte(i) end
  mem[STR - 0x80000000 + #text] = 0
  local r = PCSX.getRegisters()
  r.GPR.n.a0 = STR
  r.GPR.n.a1 = OUT
  r.pc = TICKER
  dumpAt = frame + 2
end)
