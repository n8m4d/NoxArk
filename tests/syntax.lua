for _,f in ipairs({'config/hypr/hyprland.lua','config/nvim/init.lua'}) do
  assert(loadfile(f))
end
local bindings={}
local function stub() end
local function value(x) return x end
hl={monitor=stub,config=stub,on=stub,bind=function(key,action)
 assert(not bindings[key],key)
 bindings[key]=action
end,dsp={exec_cmd=value,focus=value,window={
 close=function() return "close" end,float=value,drag=stub,resize=stub,move=value}}}
local getenv=os.getenv
os.getenv=function(k) if k=="NOXARK_HOME" then return "/dev/null" end return getenv(k) end
dofile("config/hypr/hyprland.lua")
for k,v in pairs({Q="nx-ui term",E="nx-ui files",F="nx-ui web",C="close",A="nx-ui menu"}) do
 assert(bindings["SUPER + "..k]==v,k)
end
print("OK · Super + Q, E, F, C, A")
