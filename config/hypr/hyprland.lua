hl.monitor({output="", mode="preferred", position="auto", scale=1})
hl.config({
 general={layout="master", gaps_in=7, gaps_out=16, border_size=2,
          col={active_border="rgba(00e5ffff)", inactive_border="rgba(494663aa)"}},
 master={mfact=0.56},
 decoration={rounding=14, blur={enabled=true,size=5,passes=2}},
 misc={disable_hyprland_logo=true}
})
hl.on("hyprland.start", function()
 for _,cmd in ipairs({"wall","bar","dock","notify"}) do hl.exec_cmd("nx-ui "..cmd) end
end)
hl.window_rule({match={class="noxark-fetch"}, float=true, center=true, size={"(monitor_w*0.75)","(monitor_h*0.72)"}})
for key,cmd in pairs({Return="term",E="files",R="menu",N="edit",F="fetch",B="web",X="session"}) do
 hl.bind("SUPER + "..key,hl.dsp.exec_cmd("nx-ui "..cmd))
end
hl.bind("SUPER + Q",hl.dsp.window.close())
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
