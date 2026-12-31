for _,f in ipairs({'config/hypr/hyprland.lua','config/nvim/init.lua'}) do assert(loadfile(f)) end
local getenv=os.getenv
local function run(k, layout, variant, override)
 local bindings, configuration, callbacks, executed = {}, nil, {}, {}
 local function stub() end
 local function value(x) return x end
 hl={monitor=stub,config=function(c) configuration=c end,on=function(name,cb) callbacks[name]=cb end,
  exec_cmd=function(cmd) executed[#executed+1]=cmd end,
  bind=function(key,action,flags) assert(not bindings[key],key); bindings[key]={action=action,flags=flags} end,
  dsp={exec_cmd=value,focus=value,window={close=function()return "close" end,float=value,drag=function()return "drag"end,resize=function()return "resize"end,move=value}}}
 os.getenv=function(name) if name=="NOXARK_HOME" then return "/dev/null" end if name=="NOXARK_KB" then return k end return getenv(name) end
 local real_open=io.open
 io.open=function(path,mode)
  if path:match("/keyboard.override$") and override then return {read=function()return override end,close=function()end} end
  return real_open(path,mode)
 end
 dofile("config/hypr/hyprland.lua")
 io.open=real_open
 assert(configuration.input.kb_layout==layout and configuration.input.kb_variant==variant)
 for key,action in pairs({W="nx-ui wallpaper-toggle",Q="nx-ui term",E="nx-ui files",F="nx-ui web",C="close",A="nx-ui menu",L="nx-ui lock",M="nx-ui maintenance",P="nx-ui action",G="nx-ui guard",N="nx-ui edit",X="nx-ui session"}) do assert(bindings["SUPER + "..key].action==action,key) end
 assert(bindings["SUPER + SHIFT + M"].action=="nx-ui profile")
 assert(bindings["SUPER + SHIFT + Q"].action=="nx-ui emergency")
 assert(bindings["SUPER + mouse:272"].flags.mouse and bindings["SUPER + mouse:272"].action=="drag")
 assert(bindings["SUPER + mouse:273"].flags.mouse and bindings["SUPER + mouse:273"].action=="resize")
 assert(bindings["SUPER + V"].action.action=="toggle")
 for i=1,5 do assert(bindings["SUPER + "..i].action.workspace==i and bindings["SUPER + SHIFT + "..i].action.workspace==i) end
 callbacks["hyprland.start"]()
 assert(table.concat(executed,",")=="nx-ui wall,nx-ui bar,nx-ui dock,nx-ui notify,nx-ui services")
end
run(nil,"us","intl")
run("us-intl","us","intl")
run("us","us","")
run("es","es","")
run("latam","latam","")
run("latam","us","intl","us-intl\n")
run("us","us","","bad\n")
local success=pcall(run, "invalid","us","")
assert(not success)
os.getenv=getenv
print("OK · Lua: cuatro mapas, variante predeterminada, atajos y arranque simulados; rechazo de teclado inválido")
