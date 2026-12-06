-- Boot helper for warp.sh (needs --debugger): once the house intro script (0x346) has run and ended, wait WAIT frames
-- (default 4700, the rest of ng_house.txt) and save the state to STATE; then quit. Logs "house state saved".
local fr, intro, saveAt = 0, false, nil
L.on_exec(0x800263d4, function()
  local a = PCSX.getRegisters().GPR.n.a0
  if a == 0x346 then intro = true elseif intro and a == 0xffffffff and not saveAt then saveAt = fr + (WAIT or 4700) end
end)
L.on_frame(function(f)
  fr = f
  if saveAt and f >= saveAt then L.save_state(STATE); L.log("house state saved f=" .. f); saveAt = nil; L.finish(0) end
end)
