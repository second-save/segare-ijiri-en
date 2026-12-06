-- Stage warp (needs --debugger): the first stage menu the game opens (0x80026128, a0 = menu record) is replaced by
-- record REC (--var REC=n). Records: 0 = settings, 1..48 = stage menus in text/script.tsv order (the block after
-- each "Txx xx"); the menu's "Txx xx" string is the stage map that then loads. Logs menus, scripts, maps.
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function str(a) local t = {}; a = a - 0x80000000; while mem[a] ~= 0 and #t < 20 do t[#t+1] = string.char(mem[a]); a = a + 1 end; return table.concat(t) end
local fr, warped = 0, false
L.on_frame(function(f) fr = f end)
L.on_exec(0x80026128, function()
  local r = PCSX.getRegisters().GPR.n
  if REC and not warped and r.a0 ~= 0 then warped = true; L.log(string.format("warp: menu %d -> %d", r.a0, REC)); r.a0 = REC end
  L.log(string.format("menu rec=%d f=%d", r.a0, fr))
end)
L.on_exec(0x800263d4, function() L.log(string.format("script %x f=%d", PCSX.getRegisters().GPR.n.a0, fr)) end)
L.on_exec(0x8002B31C, function() local r = PCSX.getRegisters().GPR.n; L.log(string.format("map %s %s f=%d", str(r.a0), str(r.a1), fr)) end)
