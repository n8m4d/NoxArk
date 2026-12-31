-- User-facing identifier maps to an XKB layout + variant. Do not pass us-intl as a layout.
local keyboards = {
  ["us-intl"] = {kb_layout="us", kb_variant="intl"},
  us = {kb_layout="us", kb_variant=""},
  latam = {kb_layout="latam", kb_variant=""},
  es = {kb_layout="es", kb_variant=""}
}
local keyboard = keyboards[os.getenv("NOXARK_KB") or "us-intl"]
assert(keyboard, "NoxArk: invalid keyboard option")
hl.monitor({output="", mode="preferred", position="auto", scale=1})
hl.config({
 input={kb_layout=keyboard.kb_layout,kb_variant=keyboard.kb_variant,touchpad={natural_scroll=true}},
 gestures={workspace_swipe_create_new=false},
 general={layout="master", gaps_in=7, gaps_out=16, border_size=2,
          col={active_border="rgba(00e5ffff)", inactive_border="rgba(494663aa)"}},
 master={mfact=0.56},
 decoration={rounding=14, blur={enabled=true,size=5,passes=2}},
 misc={disable_hyprland_logo=true}
})
hl.on("hyprland.start", function()
 for _,cmd in ipairs({"wall","bar","dock","notify","services","welcome-first"}) do hl.exec_cmd("nx-ui "..cmd) end
end)
for key,cmd in pairs({W="wallpaper-toggle",Q="term",E="files",A="menu",N="edit",F="web",X="session",M="maintenance",L="lock",P="privacy"}) do
 hl.bind("SUPER + "..key,hl.dsp.exec_cmd("nx-ui "..cmd))
end
-- Bind the hardware's XF86 events, never the plain F1-F12 keys or Fn itself.
for key,cmd in pairs({XF86AudioRaiseVolume="volume-up",XF86AudioLowerVolume="volume-down",
  XF86MonBrightnessUp="brightness-up",XF86MonBrightnessDown="brightness-down",
  XF86KbdBrightnessUp="kbd-up",XF86KbdBrightnessDown="kbd-down"}) do
 hl.bind(key,hl.dsp.exec_cmd("nx-ui media "..cmd),{repeating=true})
end
for key,cmd in pairs({XF86AudioMute="volume-mute",XF86AudioMicMute="mic-mute",
  XF86AudioPlay="play",XF86AudioPause="pause",XF86AudioStop="stop",
  XF86AudioNext="next",XF86AudioPrev="previous",XF86WLAN="wifi-toggle",
  XF86Bluetooth="bluetooth-toggle",XF86RFKill="radio-menu"}) do
 hl.bind(key,hl.dsp.exec_cmd("nx-ui media "..cmd))
end
hl.bind("Print",hl.dsp.exec_cmd("nx-ui screenshot"))
hl.bind("SUPER + Print",hl.dsp.exec_cmd("nx-ui screenshot-full"))
hl.bind("SUPER + SHIFT + R",hl.dsp.exec_cmd("nx-ui recording"))
hl.gesture({fingers=3,direction="horizontal",action="workspace"})
hl.bind("SUPER + G",hl.dsp.exec_cmd("nx-ui guard"))
hl.bind("SUPER + SHIFT + Q",hl.dsp.exec_cmd("nx-ui emergency"))
hl.bind("SUPER + C",hl.dsp.window.close())
hl.bind("SUPER + V",hl.dsp.window.float({action="toggle"}))
hl.bind("SUPER + mouse:272",hl.dsp.window.drag(),{mouse=true})
hl.bind("SUPER + mouse:273",hl.dsp.window.resize(),{mouse=true})
for i=1,5 do
 hl.bind("SUPER + "..i,hl.dsp.focus({workspace=i}))
 hl.bind("SUPER + SHIFT + "..i,hl.dsp.window.move({workspace=i}))
end
local file=os.getenv("NOXARK_HOME").."/../local.lua"
local f=io.open(file,"r")
if f then f:close() dofile(file) end

-- Optional user selection, only within this deployment; other local.lua options stay untouched.
local pref=io.open(os.getenv("NOXARK_HOME").."/keyboard.override","r")
if pref then
 local choice=(pref:read(32) or ""):match("^%s*(.-)%s*$")
 pref:close()
 if keyboards[choice] then hl.config({input=keyboards[choice]}) end
end
