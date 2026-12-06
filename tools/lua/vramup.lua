-- Log LoadImage calls (0x8004fce4: a0 = RECT*, a1 = source) with the caller; optional XMIN/XMAX filter on x.
local ffi = require("ffi")
local m16 = ffi.cast("int16_t*", PCSX.getMemPtr())
local fr = 0
L.on_exec(0x8004fce4, function()
  local r = PCSX.getRegisters().GPR.n
  local i = bit.rshift(bit.band(r.a0, 0x1fffff), 1)
  local x, y, w, h = m16[i], m16[i + 1], m16[i + 2], m16[i + 3]
  if x >= (XMIN or 0) and x <= (XMAX or 2048) then
    L.log(string.format("f=%d LoadImage x=%d y=%d w=%d h=%d src=%08x ra=%08x", fr, x, y, w, h, r.a1, r.ra))
  end
end)
L.on_frame(function(f) fr = f end)
