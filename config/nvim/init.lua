vim.opt.termguicolors=true
vim.opt.number=true
vim.opt.cursorline=true
vim.opt.showtabline=2
vim.opt.laststatus=2
vim.opt.statusline=' NOXARK   %f %m %= %y   %l:%c  '
vim.cmd('syntax enable')
local colors={
 Normal={'#e6edf7','NONE'},LineNr={'#72809b'},CursorLine={'NONE','#182338'},
 CursorLineNr={'#00e5ff'},Comment={'#8191ac'},Statement={'#b78aff'},
 Identifier={'#00e5ff'},Function={'#00e5ff'},String={'#67e9b4'},Constant={'#ffc66b'},
 Type={'#66aaff'},Special={'#ff819b'},Visual={'NONE','#453167'},
 StatusLine={'#00e5ff','#121626'},TabLineSel={'#00e5ff','#172238'},
 TabLineFill={'#93a1b9','#121626'},TabLine={'#93a1b9','#121626'}}
for k,v in pairs(colors) do vim.api.nvim_set_hl(0,k,{fg=v[1],bg=v[2]}) end
