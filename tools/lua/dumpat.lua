-- Dump RAM + VRAM at frames listed in AT (Lua table), e.g. --var "AT={2000,3000}"
local at = {}
for _, f in ipairs(AT or {}) do at[f] = true end
L.on_frame(function(f)
  if at[f] then L.dump_ram(string.format("ram_%06d.bin", f)); L.dump_ppu(string.format("v_%06d", f)); L.shot(string.format("d%06d", f)) end
end)
