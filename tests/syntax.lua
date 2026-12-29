for _,f in ipairs({'config/hypr/hyprland.lua','config/nvim/init.lua'}) do
  assert(loadfile(f))
end
