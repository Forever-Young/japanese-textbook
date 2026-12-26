-- PDF: let the page layout fit table columns to their content.
-- When a table has long lines in the source, Pandoc fixes every column to a
-- share taken from the dashes under the header, usually an equal one, whatever
-- the column holds. Tables without such shares are already fitted by content.
-- A table repeated side by side (A | B | A | B) gets equal halves.

-- Length of a text in Latin letters: a kana or kanji is about two wide.
local function length(text)
  local n = 0
  for _, c in utf8.codes(text) do n = n + (c >= 0x2E80 and 2 or 1) end
  return n
end

-- Size of the repeated group of headers: 2 for "A | B | A | B".
local function repeated_group(head)
  local n = #head
  for size = 2, n // 2 do
    if n % size == 0 then
      local same = true
      for i = size + 1, n do same = same and head[i] == head[i - size] end
      if same then return size end
    end
  end
end

function Table(tbl)
  for i, spec in ipairs(tbl.colspecs) do tbl.colspecs[i] = {spec[1]} end

  local head = {}
  for _, row in ipairs(tbl.head.rows) do
    for i, cell in ipairs(row.cells) do head[i] = pandoc.utils.stringify(cell.contents) end
  end
  local group = repeated_group(head)
  if not group then return tbl end

  local longest, total = {}, 0
  for i = 1, group do longest[i] = length(head[i]) end
  for _, body in ipairs(tbl.bodies) do
    for _, row in ipairs(body.body) do
      for i, cell in ipairs(row.cells) do
        local k = (i - 1) % group + 1
        longest[k] = math.max(longest[k], length(pandoc.utils.stringify(cell.contents)))
      end
    end
  end
  -- The constant stands for the padding of a cell.
  for k = 1, group do longest[k] = longest[k] + 3; total = total + longest[k] end
  for i, spec in ipairs(tbl.colspecs) do
    local share = longest[(i - 1) % group + 1] / total / (#tbl.colspecs // group)
    tbl.colspecs[i] = {spec[1], share}
  end
  return tbl
end
