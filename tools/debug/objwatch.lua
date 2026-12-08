-- Log the first frame each watched model part's face data is read (= drawn). --var PARTS='"name:lo:hi,..."'
local seen = {}
for spec in string.gmatch(PARTS, "[^,]+") do
  local name, lo, hi = spec:match("([^:]+):([^:]+):([^:]+)")
  L.on_read(tonumber(lo), tonumber(hi), function(addr)
    if not seen[name] then seen[name] = true; L.log(string.format("drawn %s f%d", name, L.frame)) end
  end)
end
