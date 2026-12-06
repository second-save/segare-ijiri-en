-- Save a savestate at the frames listed in AT (--var "AT={1000,1450}") as OUT/st_<frame>.state, then
-- tools/state_vram.py extracts VRAM/RAM (this PCSX-Redux build has no GPU.getVRAM).
local at = {}
for _, f in ipairs(AT or {}) do at[f] = true end
L.on_frame(function(f) if at[f] then L.save_state(OUT .. string.format("st_%06d.state", f)); L.shot(string.format("d%06d", f)) end end)
