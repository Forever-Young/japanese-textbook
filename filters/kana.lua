-- Kana cards with stroke order.
--   ::: kana
--   あ a
--   い i
--   :::
-- Each line is "<kana> <romaji>". The filter builds a card with the kana, its reading
-- and the stroke-order strip from assets/strokes/ (KanjiVG, CC BY-SA 3.0).
local function card(kana, romaji)
  local code = string.format('%04x', utf8.codepoint(kana))
  return pandoc.Div({
    pandoc.Para({pandoc.Str(kana)}),
    pandoc.Para({pandoc.Str(romaji)}),
    pandoc.Plain({pandoc.Image({}, 'assets/strokes/' .. code .. '.svg', '', pandoc.Attr('', {'stroke'}))}),
  }, pandoc.Attr('', {'kana-card'}))
end

function Div(div)
  if not div.classes:includes('kana') then return nil end
  local cards = {}
  local buf = {}
  local function flush()
    local line = pandoc.utils.stringify(buf)
    buf = {}
    -- byte-wise %s/%S can split UTF-8 characters (e.g. byte 0xA0), so take the first character explicitly
    local k = line:match('^' .. utf8.charpattern)
    if k then
      local r = line:sub(#k + 1):match('^%s*(.-)%s*$')
      cards[#cards + 1] = card(k, r)
    end
  end
  for _, block in ipairs(div.content) do
    if block.t == 'Para' or block.t == 'Plain' then
      for _, inline in ipairs(block.content) do
        if inline.t == 'SoftBreak' or inline.t == 'LineBreak' then flush() else buf[#buf + 1] = inline end
      end
      flush()
    end
  end
  return pandoc.Div(cards, pandoc.Attr('', {'kana-grid'}))
end
