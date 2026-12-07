-- Stage warp (needs --debugger): when the game runs its first stage-menu opcode (0x0301 rec, k, k reel sizes;
-- handler 0x80026F64), the script pointer (gp+0x65c) is moved to stage record REC's own menu opcode (--var REC=n),
-- so that stage's menu, reels and script then run as in normal play. Records 1..48 = stage menus in
-- text/script.tsv order. Logs menus (n = options), scripts, maps.
-- PICK=n (--var PICK=2): take the n-th option of every reel (down presses before each mash circle).
local ffi = require("ffi")
local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
local function u16(a) a = a - 0x80000000; return mem[a] + 256 * mem[a + 1] end
local function str(a) local t = {}; a = a - 0x80000000; while mem[a] ~= 0 and #t < 20 do t[#t+1] = string.char(mem[a]); a = a + 1 end; return table.concat(t) end
local SP = 0x8014FF44 + 0x65c   -- gp + 0x65c: script read pointer
local function find_menu(rec)   -- the args of "01 03 rec k sizes" in the script area
  for a = 0x800B5E08, 0x800C8000, 2 do
    if u16(a) == 0x0301 and u16(a + 2) == rec then
      local k = u16(a + 4)
      if k >= 1 and k <= 4 then return a + 2 end
    end
  end
end
local fr, warped = 0, false
L.on_frame(function(f) fr = f end)
-- AT=0x800c61ba: event warp instead. The first stage-menu opcode (0x0301) is run as 0x0302 (event call, handler
-- 0x80026FFC -> dispatcher 0x800488BC) reading its event number at AT, the args of a real 0302 in the script, so
-- the script carries on after it. 0x800c61ba = event 20, penguin karaoke; SONG=0..2 picks the song (gp+0x4ec).
L.on_exec(0x800265E0, function()
  if not AT or warped then return end
  local r = PCSX.getRegisters().GPR.n
  if r.v1 ~= 0x301 then return end
  warped = true
  r.v1 = 0x302
  local p = SP - 0x80000000
  for i = 0, 3 do mem[p + i] = bit.band(bit.rshift(AT, 8 * i), 0xFF) end
  if SONG then mem[0x8014FF44 + 0x4ec - 0x80000000] = SONG end
  MASH = 0   -- circle quits the karaoke: stop mashing once the event runs

  L.log(string.format("warp: event %d at %08x, song %s", u16(AT), AT, tostring(SONG)))
end)
L.on_exec(0x80026F64, function()
  if not REC or warped then return end
  local p = SP - 0x80000000
  local cur = mem[p] + 256 * mem[p + 1] + 65536 * mem[p + 2] + 16777216 * mem[p + 3]
  if u16(cur) == 0 then return end
  local to = find_menu(REC)
  if not to then L.log("warp: no menu opcode for rec " .. REC); return end
  warped = true
  for i = 0, 3 do mem[p + i] = bit.band(bit.rshift(to, 8 * i), 0xFF) end
  L.log(string.format("warp: menu %d -> %d (script %08x -> %08x)", u16(cur), REC, cur, to))
end)
L.on_exec(0x80026128, function()
  local r = PCSX.getRegisters().GPR.n
  L.log(string.format("menu rec=%d n=%d f=%d", r.a0, r.a1, fr))
end)
-- PICK > 1: after the warp, press down PICK-1 times in the 50 frames before each circle of the mash (MASH=150)
L.on_frame(function(f)
  if warped and (PICK or 1) > 1 and f % 150 == 90 then
    for _ = 2, PICK do L.press("down", 4); L.press("-", 12) end
  end
end)
L.on_exec(0x800263d4, function() L.log(string.format("script %x f=%d", PCSX.getRegisters().GPR.n.a0, fr)) end)
L.on_exec(0x8002B31C, function() local r = PCSX.getRegisters().GPR.n; L.log(string.format("map %s %s f=%d", str(r.a0), str(r.a1), fr)) end)
